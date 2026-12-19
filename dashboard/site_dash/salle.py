"""La salle : chaque fauteuil est un film (port Python de site/js/salle.js) + le billet (fiche film, ui.js)."""
from __future__ import annotations

import math

from dash import dcc, html

from .core import (AN, ALL, BY_ID, FAMILIES, FAM, TYPES, TYP, PAL, CLUSTER_COLORS, BASE, fin, median, percentile, nf, f2, money, pct,
                   name_clusters, film_href, fig)

VIEWS = [
    dict(key="annee", label="Par année", title="Une rangée par année", help="Les films les plus récents sont au premier rang, ceux de 2000 au fond. Au centre de chaque rangée, les films les plus votés : les meilleures places."),
    dict(key="genre", label="Par genre", title="Un bloc par famille de genre", help="Chaque bloc de rangées regroupe une famille de genre, de la plus nombreuse (devant) à la moins nombreuse (au fond)."),
    dict(key="boxoffice", label="Par box-office", title="Les recettes décident du rang", help="Les plus grosses recettes mondiales sont au premier rang. Seuls les films aux recettes connues ont un billet."),
    dict(key="note", label="Par note IMDb", title="Les mieux notés devant", help="Une tranche de note IMDb par bloc : les films les mieux notés sont au premier rang."),
    dict(key="profils", label="Par profil", title="Les familles de films (K-means)", help="Profils obtenus par K-means sur budget, recettes, rentabilité, note, votes, vues Wikipédia, durée et année. Films sans données financières : hors salle."),
]
VIEW = {v["key"]: v for v in VIEWS}

# géométrie (identique au site)
CY, R_SCREEN, R0 = -620, 540, 640
SP, ROW, GROUP_GAP, SEAT = 10.5, 12.5, 16, 7.2
TMAX, AISLE = 0.64, 0.215

CL = AN["clustering"]


def clusters(prof=None):
    """Profils de la salle : K-means k = 4 par défaut, ou le réglage choisi dans le dossier Profils."""
    prof = prof or {}
    algo, k, eps = prof.get("algo", "kmeans"), str(prof.get("k", 4)), str(prof.get("eps", "0.5"))
    r = CL["dbscan"]["runs"][eps] if algo == "dbscan" else CL[algo].get(k) or CL["kmeans"]["4"]
    names = name_clusters(r["centroids"], CL["vars"]) if r["centroids"] else []
    labels = list(r["labels"])
    if any(l < 0 for l in labels):
        labels = [len(names) if l < 0 else l for l in labels]
        names = names + ["Bruit (DBSCAN)"]
    return dict(names=names, byId={i: labels[j] for j, i in enumerate(CL["ids"])})


def cl_color(i, names):
    return "#6b5a5c" if names[i].startswith("Bruit") else CLUSTER_COLORS[i % len(CLUSTER_COLORS)]


def group_key(m, color_by, cl):
    if color_by == "type":
        return m["type"]
    if color_by == "cluster":
        return ("c" + str(cl["byId"][m["id"]])) if m["id"] in cl["byId"] else "none"
    return m["fam"]


def group_list(color_by, cl):
    if color_by == "type":
        return [dict(key=t["key"], label=t["label"], color=t["color"]) for t in TYPES]
    if color_by == "cluster":
        return [dict(key="c" + str(i), label=n, color=cl_color(i, cl["names"])) for i, n in enumerate(cl["names"])]
    return [dict(key=f["key"], label=f["label"], color=f["color"]) for f in FAMILIES]


def color_of(m, color_by, cl):
    if color_by == "type":
        return TYP[m["type"]]["color"]
    if color_by == "cluster":
        return cl_color(cl["byId"][m["id"]], cl["names"]) if m["id"] in cl["byId"] else PAL["dim"]
    return FAM[m["fam"]]["color"]


def _by_votes(m):
    return -(m.get("vote_count") or 0)


def groups_for(v, vis, cx, cl):
    if v == "annee":
        g: dict = {}
        for m in vis:
            g.setdefault(m["year"], []).append(m)
        return [dict(label=str(y), color=PAL["ink2"], items=sorted(g[y], key=_by_votes)) for y in sorted(g, reverse=True)]
    if v == "genre":
        g = {}
        for m in vis:
            g.setdefault(m["fam"], []).append(m)
        out = [dict(label=f["label"], color=f["color"], items=sorted(g[f["key"]], key=_by_votes)) for f in FAMILIES if f["key"] in g]
        return sorted(out, key=lambda x: -len(x["items"]))
    if v == "boxoffice":
        bins = [(1e9, math.inf, "Plus de 1 Md $"), (5e8, 1e9, "500 M – 1 Md $"), (2e8, 5e8, "200 – 500 M $"), (1e8, 2e8, "100 – 200 M $"),
                (5e7, 1e8, "50 – 100 M $"), (2e7, 5e7, "20 – 50 M $"), (5e6, 2e7, "5 – 20 M $"), (0, 5e6, "Moins de 5 M $")]
        mm = [m for m in vis if m.get("revenue")]
        out = [dict(label=l, color=PAL["yellow"], items=sorted([m for m in mm if lo <= cx.revenue(m) < hi], key=lambda m: -cx.revenue(m))) for lo, hi, l in bins]
        return [g for g in out if g["items"]]
    if v == "note":
        bins = [(8, 11, "Note ≥ 8"), (7.5, 8, "7,5 – 8"), (7, 7.5, "7 – 7,5"), (6.5, 7, "6,5 – 7"), (6, 6.5, "6 – 6,5"), (5.5, 6, "5,5 – 6"), (0, 5.5, "Moins de 5,5")]
        out = [dict(label=l, color=PAL["ink2"], items=sorted([m for m in vis if lo <= m["vote_average"] < hi], key=_by_votes)) for lo, hi, l in bins]
        return [g for g in out if g["items"]]
    if v == "profils":
        g = {}
        for m in vis:
            if m["id"] in cl["byId"]:
                g.setdefault(cl["byId"][m["id"]], []).append(m)
        out = [dict(label=n, color=cl_color(i, cl["names"]), items=sorted(g.get(i, []), key=_by_votes)) for i, n in enumerate(cl["names"])]
        return sorted([x for x in out if x["items"]], key=lambda x: -len(x["items"]))
    return []


def row_slots(r):
    step, gap = SP / r, (SP * 1.15) / r
    out, t = [], -TMAX
    while t <= TMAX + 1e-9:
        if abs(abs(t) - AISLE) >= gap:
            out.append(t)
        t += step
    return out


def pos(r, t):
    return r * math.sin(t), CY + r * math.cos(t)


def layout_seats(cx, view, cl):
    """Place chaque film de la sélection sur un fauteuil : renvoie seats {id: (x, y, rang, fauteuil)}, labels de groupes, places vides."""
    groups = groups_for(view, cx.M, cx, cl)
    r, rang = R0, 0
    seats, labels, empties = {}, [], []
    for g in groups:
        r0, i, items = r, 0, g["items"]
        while i < len(items):
            rang += 1
            slots = row_slots(r)
            by_angle = sorted(slots)
            center = sorted(slots, key=lambda a: (abs(a), a))
            used = set()
            for t in center:
                if i >= len(items):
                    break
                m = items[i]
                i += 1
                x, y = pos(r, t)
                seats[m["id"]] = (x, y, rang, by_angle.index(t) + 1, g["label"])
                used.add(t)
            for t in slots:
                if t not in used:
                    empties.append(pos(r, t))
            r += ROW
        lx, ly = pos(r0 + (r - ROW - r0) / 2, -TMAX - 26 / r0)
        labels.append(dict(x=lx, y=ly, label=g["label"], n=len(items), color=g["color"]))
        r += GROUP_GAP
    return seats, labels, empties, r


def match(m, q):
    q = q.lower()
    return (q in m["title"].lower() or q in (m.get("director") or "").lower() or q in (m.get("collection") or "").lower()
            or any(q in c.lower() for c in m["cast"]))


def salle_figure(cx, view, color_by, cl, highlight=None, q="", selected=None):
    seats, labels, empties, rmax = layout_seats(cx, view, cl)
    films = [BY_ID[i] for i in seats]
    sel = BY_ID.get(selected) if selected else None

    def dim(m):
        if q:
            return not match(m, q)
        if sel:
            return m["id"] != sel["id"] and not (sel.get("collection") and m.get("collection") == sel["collection"])
        if highlight:
            return group_key(m, color_by, cl) != highlight
        return False
    tr = [dict(type="scattergl", x=[e[0] for e in empties], y=[e[1] for e in empties], mode="markers", hoverinfo="skip",
               marker=dict(symbol="square-open", size=6, color="rgba(120,60,70,.35)", line=dict(width=1)))]
    for t in TYPES:
        a = [m for m in films if m["type"] == t["key"]]
        if not a:
            continue
        sym = "diamond" if t["key"] == "Adaptation JV" else "square"
        tr.append(dict(type="scattergl", mode="markers", name=t["label"], x=[seats[m["id"]][0] for m in a], y=[seats[m["id"]][1] for m in a],
                       customdata=[m["id"] for m in a],
                       text=[f"<b>{m['title']}</b> ({m['year']})<br>Rang {seats[m['id']][2]} · fauteuil {seats[m['id']][3]}<br>"
                             f"{FAM[m['fam']]['label']} · note {f2(m['vote_average'], 1)}<br>Recettes {money(cx.revenue(m))}" for m in a],
                       hoverinfo="text",
                       marker=dict(symbol=sym, size=8 if sym == "diamond" else 7, color=[color_of(m, color_by, cl) for m in a],
                                   opacity=[0.12 if dim(m) else 0.95 for m in a] if (q or sel or highlight) else 0.95,
                                   line=dict(width=1.6 if t["key"] == "Franchise" else 0, color=PAL["yellow"]))))
    # le fauteuil sélectionné ou les films trouvés
    hl = [m for m in films if (q and match(m, q))][:400] if q else ([sel] if sel and sel["id"] in seats else [])
    if hl:
        tr.append(dict(type="scattergl", mode="markers", x=[seats[m["id"]][0] for m in hl], y=[seats[m["id"]][1] for m in hl], customdata=[m["id"] for m in hl],
                       hoverinfo="skip", marker=dict(symbol="square-open", size=13, color=PAL["ink"], line=dict(width=2))))
    # l'écran
    ts = [-0.5 + i / 60 for i in range(61)]
    tr.append(dict(type="scatter", x=[R_SCREEN * math.sin(t) for t in ts], y=[CY + R_SCREEN * math.cos(t) for t in ts], mode="lines",
                   line=dict(color=PAL["yellow"], width=3), hoverinfo="skip"))
    ann = [dict(x=0, y=CY + R_SCREEN - 22, text="É C R A N", showarrow=False, font=dict(family="DM Mono, monospace", size=11, color=PAL["muted"]))]
    for g in labels:
        ann.append(dict(x=g["x"], y=g["y"], text=f"<b>{g['label']}</b>  <span style='color:{PAL['dim']}'>{g['n']}</span>", showarrow=False, xanchor="right",
                        font=dict(family="DM Sans, sans-serif", size=11, color=g["color"])))
    x0, x1 = math.sin(-TMAX) * rmax - 170, math.sin(TMAX) * rmax + 40
    F = fig(tr, dict(showlegend=False, xaxis=dict(visible=False, range=[x0, x1]), yaxis=dict(visible=False, range=[CY + rmax + 30, CY + R_SCREEN - 60], scaleanchor="x"),
                     margin=dict(l=0, r=0, t=0, b=0), annotations=ann, dragmode="pan", hovermode="closest", uirevision=view))
    return F, seats


# ---------------------------------------------------------------- le billet (fiche film)
SIM = AN.get("similar", {})


def similar(m, k=5):
    return [BY_ID[i] for i in SIM.get(str(m["id"]), []) if i in BY_ID][:k]


def _bars(vals, cols):
    mx = max(vals + [1])
    return html.Div([html.I(style=dict(flex="1", height=f"{max(2, v / mx * 100):.1f}%", background=c, borderRadius="1px")) for v, c in zip(vals, cols)],
                    className="tk-bars", style=dict(display="flex", alignItems="flex-end", gap="2px"))


def ticket(cx, m, seat=None, closable=True):
    if not m:
        return None
    peers = [x for x in ALL if x["fam"] == m["fam"]]

    def pr(f, v):
        if v is None or not fin(v):
            return None
        return percentile([f(x) for x in peers], v)
    pb = [("Budget", m.get("budget"), lambda x: x.get("budget")), ("Recettes", m.get("revenue"), lambda x: x.get("revenue")), ("Rentabilité", m["roi"], lambda x: x["roi"]),
          ("Note", m["vote_average"], lambda x: x["vote_average"]), ("Votes IMDb", m["vote_count"], lambda x: x["vote_count"]),
          ("Vues Wikipédia", m.get("popularity"), lambda x: x.get("popularity"))]
    bars = []
    for l, v, f in pb:
        p = pr(f, v)
        bars.append(html.Div([html.Span(l), html.Div(html.I(style=dict(width=f"{p or 0:.0f}%")), className="tr"), html.Em("—" if p is None else str(round(p)))], className="pctbar"))
    t = TYP[m["type"]]
    sims = similar(m)
    nfx = sorted(m["netflix"], key=lambda r: r["period"])
    roi_cls = "up" if (m["roi"] or 0) >= 2.5 else "down" if m["roi"] and m["roi"] < 1 else ""
    s = m.get("social") or {}
    secs = [html.Div([html.Div(f"Percentile parmi les films « {FAM[m['fam']]['label'].lower()} »", className="tk-h")] + bars, className="tk-sec")]
    if s.get("timeline"):
        secs.append(html.Div([html.Div("Vues Wikipédia autour de la sortie (semaines −8 à +12)", className="tk-h"),
                              _bars(s["timeline"], ["#8a1a2c" if w == 0 else "#b9a17a" if w < 0 else "#5b4a44" for w in range(-8, 13)])], className="tk-sec"))
    if s.get("tweets"):
        secs.append(html.Div([html.Div("TweetAMovie (fin 2019)", className="tk-h"),
                              html.P(f"{nf(s['tweets'])} tweets · {nf(s.get('favorites'))} favoris · {pct(s.get('pos_share'))} de tweets positifs", className="tk-meta")], className="tk-sec"))
    if nfx:
        secs.append(html.Div([html.Div(f"Netflix · heures vues par semestre ({', '.join(r['period'] for r in nfx)})", className="tk-h"),
                              _bars([r["hours"] for r in nfx], ["#8a1a2c"] * len(nfx))], className="tk-sec"))
    if m.get("vg_source"):
        secs.append(html.Div([html.Div("Adapté du jeu vidéo", className="tk-h"), html.P(html.B(m["vg_source"]), className="tk-meta")], className="tk-sec"))
    secs.append(html.Div([html.Div("Dans la même veine", className="tk-h"),
                          html.Ul([html.Li(dcc.Link(html.Button([s2["title"], html.Small(f"{s2['year']} · {f2(s2['vote_average'], 1)}")]), href=film_href(s2))) for s2 in sims],
                                  className="tk-sim")], className="tk-sec"))
    links = [html.A("IMDb ↗", href=f"https://www.imdb.com/title/{m['imdb_id']}/", target="_blank", rel="noopener")]
    if m.get("wiki"):
        links += [" · ", html.A("Wikipédia ↗", href="https://en.wikipedia.org/wiki/" + m["wiki"].replace(" ", "_"), target="_blank", rel="noopener")]
    meta = [", ".join(m["genres"]) + (f" · {m['runtime']} min" if m.get("runtime") else "") + (f" · {m['original_language'].upper()}" if m.get("original_language") else ""),
            html.Br(), "Réalisation ", html.B(m.get("director") or "—")]
    if m["cast"]:
        meta += [html.Br(), "Avec ", html.B(", ".join(m["cast"]))]
    top = [html.Span(f"CINÉMA 360 · billet n° {m['id']}")]
    if closable:
        top.append(dcc.Link("✕", href=BASE + "salle", className="tk-x", title="Fermer"))
    return html.Div([
        html.Div(top, className="tk-top"),
        html.Div([html.Div([html.Small("Rang"), html.B(seat[2] if seat else "—")]), html.Div([html.Small("Fauteuil"), html.B(seat[3] if seat else "—")]),
                  html.Div([html.Small("Séance"), html.B(m["year"])])], className="tk-seat"),
        html.Div(t["label"] + (" · " + m["collection"] if m.get("collection") else ""), className="tk-type", style={"--tc": t["color"]}),
        html.H2(m["title"]),
        html.P(meta, className="tk-meta"),
        html.Div([html.Div([html.Span("Budget"), html.B(money(cx.budget(m)))]), html.Div([html.Span("Recettes"), html.B(money(cx.revenue(m)))]),
                  html.Div([html.Span("Rentabilité"), html.B("×" + f2(m["roi"], 2) if m["roi"] else "—", className=roi_cls)]),
                  html.Div([html.Span("Note IMDb"), html.B(f2(m["vote_average"], 1))]), html.Div([html.Span("Votes IMDb"), html.B(nf(m["vote_count"]))]),
                  html.Div([html.Span("Vues Wiki / mois"), html.B(nf(m["popularity"]) if m.get("popularity") else "—")])], className="tk-grid"),
        *secs,
        html.Div(className="tk-tear"),
        html.Div([dcc.Link("⚔ Ajouter au duel", href=f"{BASE}jeux/duel?add={m['id']}", className="tk-btn"), html.Span(links, className="tk-links")], className="tk-stub"),
    ], className="tk in")
