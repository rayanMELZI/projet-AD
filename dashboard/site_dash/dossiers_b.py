"""Dossiers 5 à 7 du site (talents, jeux vidéo, réseaux sociaux), portés en Python."""
from __future__ import annotations

import random

from .core import (ALL, BY_ID, FAMILIES, FAM, TYPES, TYP, PAL, MONO, FONT, fig, fin, lg, median, mean, quantile, ssum,
                   spearman, mann_whitney, linfit, nf, f2, money, pct, esc, hexA, group_by, film_a, fmt_p)
from .dossiers_a import MONEY_AX, boxes, by_type, corr_text, hover_film, med, money_, years_of, DIV, _metric_fn

D: list[dict] = []


# =====================================================================  05 TALENTS
def top_people(cx, M, key, metric, mn):
    g: dict = {}
    for m in M:
        people = [m.get("director")] if key == "director" else (m.get("cast") or [])
        for p in people:
            if p:
                g.setdefault(p, []).append(m)
    f = dict(rev=lambda a: ssum([cx.revenue(m) for m in a if money_(m)]), note=lambda a: mean([m["vote_average"] for m in a]),
             n=lambda a: len(a), roi=lambda a: med([m["roi"] for m in a if money_(m)]))[metric]
    rows = [dict(p=p, a=a, v=f(a)) for p, a in g.items() if len(a) >= (1 if metric in ("n", "rev") else mn)]
    return sorted([r for r in rows if fin(r["v"])], key=lambda r: -r["v"])


def people_chart(key):
    def render(cx, c, P):
        r = top_people(cx, cx.M, key, c["m"], 3)[:15][::-1]
        lab = lambda x: (money(x["v"]) if c["m"] == "rev" else "×" + f2(x["v"], 1) if c["m"] == "roi" else f2(x["v"], 1) if c["m"] == "note" else str(x["v"])) + f" · {len(x['a'])} films"
        F = fig([dict(type="bar", orientation="h", y=[x["p"] for x in r], x=[x["v"] for x in r], marker=dict(color=PAL["violet"] if key == "director" else PAL["cyan"]),
                      text=[lab(x) for x in r], textposition="outside", cliponaxis=False, textfont=dict(family=MONO, size=9.5, color=PAL["ink2"]),
                      hovertemplate="%{y}<extra></extra>")],
                dict(margin=dict(l=10, r=90, t=10, b=20), xaxis=dict(showticklabels=False), yaxis=dict(automargin=True, tickfont=dict(family=FONT, size=11.5, color=PAL["ink2"]))))
        t = r[-1] if r else None
        return F, (f"<b>{esc(t['p'])}</b> arrive en tête ({len(t['a'])} films). Exemples : {', '.join(esc(m['title']) for m in t['a'][:3])}." if t else "")
    return dict(ctrls=[("m", [("rev", "Recettes cumulées"), ("note", "Note moyenne"), ("n", "Nombre de films"), ("roi", "Rentabilité médiane")])], render=render)


def _ta_kpis(cx):
    M = cx.M
    g = group_by(M, lambda m: m.get("director"))
    return [[len({m.get("director") for m in M}), "réalisateurs"], [len({p for m in M for p in m["cast"]}), "acteurs (3 premiers rôles)"],
            [f2(mean([len(a) for a in g.values()]), 1), "films par réalisateur (moy.)"]]


_CAST_CNT: dict = {}
for _m in ALL:
    for _p in _m["cast"]:
        _CAST_CNT[_p] = _CAST_CNT.get(_p, 0) + 1
_STAR_THR = quantile(list(_CAST_CNT.values()), .95)


def _ta_star(cx, c, P):
    stars = lambda m: sum(1 for p in m["cast"] if _CAST_CNT.get(p, 0) >= _STAR_THR)
    g = [dict(name=f"{k} star" + ("s" if k > 1 else ""), color=PAL["yellow"] if k else PAL["cyan"],
              values=[cx.revenue(m) for m in cx.M if m["hasMoney"] and min(3, stars(m)) == k]) for k in range(4)]
    F = fig(boxes(g), dict(showlegend=False, yaxis=MONEY_AX("Recettes")))
    return F, (f"Recettes médianes sans star : <b>{money(med(g[0]['values']))}</b> ; avec au moins une : "
               f"<b>{money(med(g[1]['values'] + g[2]['values'] + g[3]['values']))}</b>. Les stars sont aussi recrutées sur les plus gros projets (biais de sélection).")


def _ta_reg(cx, c, P):
    r = [x for x in top_people(cx, cx.M, "director", "n", 2) if len(x["a"]) >= 2]
    rv = [ssum([cx.revenue(m) for m in x["a"] if money_(m)]) for x in r]
    rnd = random.Random(7)
    notes = [mean([m["vote_average"] for m in x["a"]]) for x in r]
    F = fig([dict(type="scatter", mode="markers", x=[len(x["a"]) + (rnd.random() - .5) * .35 for x in r], y=notes, text=[x["p"] for x in r],
                  marker=dict(size=[4 + (v / 1e7) ** .5 for v in rv], color=PAL["violet"], opacity=.6, line=dict(color=PAL["bg"], width=1)),
                  hovertemplate="<b>%{text}</b><br>note moy. %{y:.2f}<extra></extra>")],
            dict(xaxis=dict(title=dict(text="Nombre de films")), yaxis=dict(title=dict(text="Note moyenne"))))
    return F, corr_text([len(x["a"]) for x in r], notes, "Nombre de films", "note moyenne du réalisateur")


D.append(dict(key="talents", kpis=_ta_kpis, charts=[people_chart("director"), people_chart("cast"), dict(render=_ta_star), dict(render=_ta_reg)]))


# =====================================================================  06 JEUX VIDÉO
def _vg_kpis(cx):
    M = cx.M
    vg = [m for m in M if m.get("is_vg")]
    ot = [m for m in M if not m.get("is_vg")]
    mw = mann_whitney([m["vote_average"] for m in vg], [m["vote_average"] for m in ot]) if len(vg) > 1 else dict(p=float("nan"))
    return [[len(vg), "adaptations de jeux vidéo", 1],
            [money(med([cx.revenue(m) for m in vg if money_(m)])) + " / " + money(med([cx.revenue(m) for m in ot if money_(m)])), "recettes médianes JV / autres"],
            [f2(med([m["vote_average"] for m in vg]), 1) + " / " + f2(med([m["vote_average"] for m in ot]), 1), "note médiane JV / autres"],
            [fmt_p(mw["p"]) if fin(mw["p"]) else "—", "test de Mann-Whitney (note)"]]


def _vg_vs(cx, c, P):
    f = _metric_fn(cx, c["m"])
    g = [dict(name=t["key"], color=t["color"], values=[v for v in (f(m) for m in cx.M if m["type"] == t["key"]) if fin(v)]) for t in TYPES]
    ya = MONEY_AX("Recettes") if c["m"] == "rev" else dict(title=dict(text="Note")) if c["m"] == "note" else dict(type="log")
    F = fig(boxes(g, points=True), dict(showlegend=False, yaxis=ya))
    vg, rest = g[2]["values"], g[0]["values"] + g[1]["values"]
    if len(vg) < 3:
        return F, "Pas assez d'adaptations dans la sélection."
    mw = mann_whitney(vg, rest)
    fm = money if c["m"] == "rev" else f2
    sig = '<b class="ac">différence significative</b> au seuil de 5 %' if mw["p"] < .05 else "différence <b>non significative</b> au seuil de 5 %"
    return F, (f"Adaptations JV vs autres films : médianes <b>{fm(med(vg))}</b> vs <b>{fm(med(rest))}</b>. Mann-Whitney U = {nf(mw['U'])}, "
               f"{fmt_p(mw['p'])} → {sig} (taille d'effet r = {f2(mw['effect'])}).")


def _vg_time(cx, c, P):
    M = cx.M
    vg = [m for m in M if m.get("is_vg")]
    ys = years_of(M)
    g = group_by(M, lambda m: m["year"])
    F = fig([dict(x=ys, y=[mean([m["vote_average"] for m in g.get(y, [])]) for y in ys], mode="lines", name="Note moyenne (tous films)",
                  line=dict(color=PAL["dim"], width=2, dash="dot"), hovertemplate="%{x} : %{y:.2f}<extra>tous films</extra>"),
             dict(x=[m["year"] + (m["month"] - 0.5) / 12 for m in vg], y=[m["vote_average"] for m in vg], mode="markers", name="Adaptations JV",
                  text=[hover_film(cx, m) for m in vg], hoverinfo="text",
                  marker=dict(symbol="diamond", color=PAL["orange"], size=[min(30, 7 + 16 * (cx.revenue(m) / 1e9) ** .5) if m["hasMoney"] else 7 for m in vg],
                              opacity=.85, line=dict(color=PAL["bg"], width=1)))],
            dict(xaxis=dict(title=dict(text="Date de sortie")), yaxis=dict(title=dict(text="Note"))))
    a = [m for m in vg if m["year"] < 2016]
    b = [m for m in vg if m["year"] >= 2016]
    return F, (f"Note médiane des adaptations : <b>{f2(med([m['vote_average'] for m in a]), 1)}</b> avant 2016 ({len(a)} films) contre "
               f"<b>{f2(med([m['vote_average'] for m in b]), 1)}</b> depuis ({len(b)} films).")


def _vg_count(cx, c, P):
    M = cx.M
    ys = years_of(M)
    g = group_by(M, lambda m: m["year"])
    n = [sum(1 for m in g.get(y, []) if m.get("is_vg")) for y in ys]
    F = fig([dict(type="bar", x=ys, y=n, marker=dict(color=PAL["orange"]), customdata=[pct(n[i] / (len(g.get(y, [])) or 1), 1) for i, y in enumerate(ys)],
                  hovertemplate="%{x} : %{y} adaptations (%{customdata} des sorties)<extra></extra>")], dict(yaxis=dict(title=dict(text="Adaptations"))))
    half = len(ys) // 2
    return F, f"{sum(n[:half])} adaptations sur {ys[0]}–{ys[half - 1]} contre <b>{sum(n[half:])}</b> sur {ys[half]}–{ys[-1]}."


def _vg_2016(cx, c, P):
    M = cx.M
    f = dict(rev=lambda a: med([cx.revenue(m) for m in a if money_(m)]), note=lambda a: med([m["vote_average"] for m in a]),
             roi=lambda a: med([m["roi"] for m in a if money_(m)]))[c["m"]]
    per = [("Avant 2016", lambda m: m["year"] < 2016), ("Depuis 2016", lambda m: m["year"] >= 2016)]
    tr = [dict(type="bar", name=n, x=[p[0] for p in per], y=[f([m for m in M if fn(m) and p[1](m)]) for p in per], marker=dict(color=col),
               hovertemplate=f"{n} · %{{x}} : {'%{y:$.3s}' if c['m'] == 'rev' else '%{y:.2f}'}<extra></extra>")
          for n, fn, col in (("Adaptations JV", lambda m: m.get("is_vg"), PAL["orange"]), ("Autres films", lambda m: not m.get("is_vg"), PAL["cyan"]))]
    F = fig(tr, dict(barmode="group", yaxis=dict(tickprefix="$") if c["m"] == "rev" else {}))
    return F, ("Comparer l'évolution des adaptations à celle des autres films permet de séparer l'effet « jeu vidéo » de la tendance générale du marché.")


def _vg_radar(cx, c, P):
    import bisect
    M = cx.M
    ind = [("Budget", lambda m: cx.budget(m) if m["hasMoney"] else None), ("Recettes", lambda m: cx.revenue(m) if m["hasMoney"] else None),
           ("Rentabilité", lambda m: m["roi"]), ("Note", lambda m: m["vote_average"]), ("Votes", lambda m: m["vote_count"]), ("Vues Wiki", lambda m: m.get("popularity"))]
    dist = [sorted(v for v in (f(m) for m in M) if fin(v)) for _, f in ind]
    pr = lambda arr, v: bisect.bisect_left(arr, v) / len(arr) * 100
    tr = []
    for t in TYPES:
        a = [m for m in M if m["type"] == t["key"]]
        r = [med([pr(dist[i], v) for v in (f(m) for m in a) if fin(v)]) for i, (_, f) in enumerate(ind)]
        tr.append(dict(type="scatterpolar", name=t["label"], r=r + r[:1], theta=[x[0] for x in ind] + [ind[0][0]], fill="toself",
                       fillcolor=hexA(t["color"], .12), line=dict(color=t["color"], width=2)))
    F = fig(tr, dict(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=[0, 100], gridcolor="#33191e", tickfont=dict(size=8, color=PAL["dim"]), linecolor="#33191e"),
                                angularaxis=dict(gridcolor="#33191e", tickfont=dict(size=11, color=PAL["ink2"]), linecolor="#3d2026"))))
    return F, "Lecture : un percentile de 70 en popularité signifie que le film médian du groupe est plus populaire que 70 % des films de la sélection."


def _vg_list(cx, c, P):
    vg = sorted([m for m in cx.M if m.get("is_vg")], key=lambda m: (-m["year"], -m["vote_count"]))
    body = "".join(f'<tr class="click"><td>{film_a(m)}</td><td class="num">{m["year"]}</td><td>{esc(m.get("collection") or "—")}</td>'
                   f'<td class="num">{money(cx.budget(m))}</td><td class="num">{money(cx.revenue(m))}</td><td class="num">{f2(m["roi"], 1) if m["roi"] else "—"}</td>'
                   f'<td class="num">{f2(m["vote_average"], 1)}</td><td class="num">{nf(m["vote_count"])}</td><td>{esc(m.get("vg_source") or "")}</td></tr>' for m in vg)
    return (f'<div class="tblwrap"><table class="tbl"><tr><th>Film</th><th class="num">Année</th><th>Franchise</th><th class="num">Budget</th>'
            f'<th class="num">Recettes</th><th class="num">×</th><th class="num">Note</th><th class="num">Votes</th><th>Jeu d\'origine</th></tr>{body}</table></div>'), \
        f"{len(vg)} adaptations dans la sélection."


D.append(dict(key="gaming", kpis=_vg_kpis, charts=[
    dict(ctrls=[("m", [("note", "Note IMDb"), ("rev", "Recettes"), ("roi", "Rentabilité"), ("pop", "Vues Wikipédia")])], render=_vg_vs),
    dict(render=_vg_time), dict(render=_vg_count),
    dict(ctrls=[("m", [("rev", "Recettes médianes"), ("note", "Note médiane"), ("roi", "Rentabilité médiane")])], render=_vg_2016),
    dict(render=_vg_radar), dict(render=_vg_list)]))


# =====================================================================  07 RÉSEAUX SOCIAUX
def _tl(s):
    return s.get("timeline") if s else None


def wpre(s):
    t = _tl(s)
    return sum(t[0:8]) if t else None


def wrel(s):
    t = _tl(s)
    return sum(t[8:11]) if t else None


def wpost(s):
    t = _tl(s)
    return sum(t[14:21]) if t else None


SOC_V = dict(wpre=("Vues Wikipédia avant la sortie (8 sem.)", wpre), wrel=("Vues Wikipédia à la sortie (sem. 0–2)", wrel),
             tweets=("Tweets (nov.–déc. 2019)", lambda s: s and s.get("tweets")), fav=("Favoris des tweets", lambda s: s and s.get("favorites")),
             rt=("Retweets", lambda s: s and s.get("retweets")))


def SUC_V(cx):
    return dict(rev=("Recettes", lambda m: cx.revenue(m) if m["hasMoney"] else None, True), note=("Note IMDb", lambda m: m["vote_average"], False),
                votes=("Votes IMDb", lambda m: m["vote_count"], True), roi=("Rentabilité", lambda m: m["roi"], True))


def with_tl(M):
    return [m for m in M if m.get("social") and _tl(m["social"]) and (wrel(m["social"]) or 0) > 0]


def with_tw(M):
    return [m for m in M if m.get("social") and m["social"].get("tweets")]


def pair_spearman(a, b):
    xy = [(u, v) for u, v in zip(a, b) if fin(u) and fin(v)]
    return [spearman([p[0] for p in xy], [p[1] for p in xy]), len(xy)] if len(xy) >= 15 else [None, len(xy)]


def _so_kpis(cx):
    t = with_tl(cx.M)
    tm = [m for m in t if money_(m)]
    w = with_tw(cx.M)
    return [[nf(len(t)), "films avec courbe Wikipédia"],
            ["ρ " + f2(spearman([wpre(m["social"]) for m in tm], [cx.revenue(m) for m in tm])), "attente Wikipédia × recettes", 1],
            ["ρ " + f2(spearman([wrel(m["social"]) for m in t], [m["vote_average"] for m in t])), "vues à la sortie × note"],
            [nf(len(w)), "films avec tweets (TweetAMovie)"]]


def _so_explore(cx, c, P):
    xl, fx = SOC_V[c["x"]]
    yl, fy, ylog = SUC_V(cx)[c["y"]]
    a = [m for m in cx.M if m.get("social") and (fx(m["social"]) or 0) > 0 and fin(fy(m)) and (not ylog or fy(m) > 0)]
    tr = [dict(type="scattergl", mode="markers", name=t["label"], x=[fx(m["social"]) for m in M], y=[fy(m) for m in M],
               text=[hover_film(cx, m) + f"<br>{xl} : {nf(fx(m['social']))}" for m in M], hoverinfo="text", marker=dict(color=t["color"], size=6, opacity=.7))
          for t, M in by_type(a)]
    lx = [lg(fx(m["social"])) for m in a]
    ly = [lg(fy(m)) if ylog else fy(m) for m in a]
    if len(a) > 5:
        fit = linfit(lx, ly)
        x0, x1 = min(lx), max(lx)
        yv = [fit["intercept"] + fit["slope"] * v for v in (x0, x1)]
        tr.append(dict(x=[10 ** x0, 10 ** x1], y=[10 ** v for v in yv] if ylog else yv, mode="lines", name="Régression",
                       line=dict(color=PAL["ink"], width=1.5, dash="dash"), hoverinfo="skip"))
    ya = (MONEY_AX(yl) if c["y"] == "rev" else dict(type="log", title=dict(text=yl))) if ylog else dict(title=dict(text=yl))
    F = fig(tr, dict(xaxis=dict(type="log", title=dict(text=xl)), yaxis=ya))
    return F, corr_text([fx(m["social"]) for m in a], [fy(m) for m in a], xl, yl.lower())


def _so_corr(cx, c, P):
    a = [m for m in cx.M if m.get("social")]
    V = [("Vues avant sortie", lambda m: wpre(m["social"])), ("Vues à la sortie", lambda m: wrel(m["social"])), ("Vues S6–S12", lambda m: wpost(m["social"])),
         ("Tweets", lambda m: m["social"].get("tweets")), ("Sentiment tweets", lambda m: m["social"].get("sentiment")),
         ("Recettes", lambda m: cx.revenue(m) if m["hasMoney"] else None), ("Note IMDb", lambda m: m["vote_average"]),
         ("Votes IMDb", lambda m: m["vote_count"]), ("Rentabilité", lambda m: m["roi"])]

    def val(n, f, m):
        x = f(m)
        return None if x is None or (x == 0 and n.startswith("Vues")) else x
    cols = [[val(n, f, m) for m in a] for n, f in V]
    R = [[pair_spearman(x, y) for y in cols] for x in cols]
    Z = [[v[0] for v in r] for r in R]
    names = [v[0] for v in V]
    F = fig([dict(type="heatmap", z=Z, x=names, y=names, zmin=-1, zmax=1, colorscale=DIV, hoverongaps=False,
                  text=[["" if v is None else f2(v) for v in r] for r in Z], texttemplate="%{text}", customdata=[[v[1] for v in r] for r in R],
                  textfont=dict(family=MONO, size=9.5, color=PAL["ink"]), hovertemplate="%{y} × %{x} : %{z:.2f} (n = %{customdata})<extra></extra>", showscale=False)],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=120, r=10, t=10, b=100)))
    return F, ("Les vues Wikipédia avant la sortie mesurent l'<b>attente</b> ; celles des semaines 6 à 12, la <b>persistance</b> (bouche-à-oreille). "
               "Cases vides : moins de 15 films en commun.")


WEEKS = list(range(-8, 13))


def _so_curve(cx, c, P):
    a = with_tl(cx.M)
    grp = [("Note ≥ 7,5", lambda m: m["vote_average"] >= 7.5, PAL["yellow"]), ("Note 6,5–7,5", lambda m: 6.5 <= m["vote_average"] < 7.5, PAL["cyan"]),
           ("Note < 6,5", lambda m: m["vote_average"] < 6.5, PAL["orange"])]
    curves = []
    for n, f, col in grp:
        b = [m for m in a if f(m)]
        if not b:
            continue
        y = [median([m["social"]["timeline"][i] / (max(m["social"]["timeline"]) or 1) for m in b]) for i in range(len(WEEKS))]
        curves.append(dict(n=n, col=col, y=y, k=len(b)))
    F = fig([dict(x=WEEKS, y=cv["y"], name=f"{cv['n']} (n={cv['k']})", mode="lines", line=dict(color=cv["col"], width=2, shape="spline"),
                  hovertemplate="S%{x} : %{y:.2f}<extra>" + cv["n"] + "</extra>") for cv in curves],
            dict(xaxis=dict(title=dict(text="Semaines relatives à la sortie"), zeroline=True, zerolinecolor=PAL["dim"]),
                 yaxis=dict(title=dict(text="Vues (pic = 1), médiane"))))
    at = " · ".join(f"{cv['n']} : <b>{f2(cv['y'][WEEKS.index(8)])}</b>" for cv in curves)
    return F, f"Niveau d'attention 8 semaines après la sortie (pic = 1) — {at}. Une décroissance plus lente traduit un bouche-à-oreille plus durable."


def timeline_opts(cx):
    t = sorted(with_tl(cx.M), key=lambda m: -max(m["social"]["timeline"]))[:100]
    return [(str(m["id"]), f"{m['title']} ({m['year']})") for m in t]


def _so_film(cx, c, P):
    m = BY_ID.get(int(c["f"])) if c.get("f") else None
    if not m or not m.get("social") or not _tl(m["social"]):
        t = with_tl(cx.M)
        m = t[0] if t else None
    if not m:
        return '<p class="sub">Aucune chronologie disponible.</p>', ""
    s = m["social"]
    F = fig([dict(type="bar", x=WEEKS, y=s["timeline"], marker=dict(color=[PAL["yellow"] if w == 0 else PAL["violet"] if w < 0 else PAL["cyan"] for w in WEEKS]),
                  hovertemplate="Semaine %{x} : %{y:,} vues<extra></extra>")],
            dict(xaxis=dict(title=dict(text=f"Semaines (0 = sortie le {m.get('release_date')})")), yaxis=dict(title=dict(text="Vues Wikipédia"))))
    tot = sum(s["timeline"])
    return F, (f"<b>{esc(m['title'])}</b> : {nf(tot)} vues sur 21 semaines, dont <b>{pct(wpre(s) / tot)}</b> avant la sortie (attente) · "
               f"note {f2(m['vote_average'], 1)} · recettes {money(cx.revenue(m))}. Violet = avant, jaune = semaine de sortie, cyan = après.")


def _so_wait(cx, c, P):
    a = with_tl(cx.M)
    x = [wpre(m["social"]) / sum(m["social"]["timeline"]) for m in a]
    F = fig([dict(type="scattergl", mode="markers", x=x, y=[m["vote_average"] for m in a], text=[hover_film(cx, m) for m in a], hoverinfo="text",
                  marker=dict(color=[TYP[m["type"]]["color"] for m in a], size=5.5, opacity=.65))],
            dict(xaxis=dict(tickformat=".0%", title=dict(text="Part des vues avant la sortie")), yaxis=dict(title=dict(text="Note IMDb"))))
    return F, corr_text(x, [m["vote_average"] for m in a], "Part d'attention avant la sortie", "note") + \
        " Une association négative suggère que les films très « attendus » déçoivent plus souvent, et que les films bien notés gagnent leur public après la sortie."


def _so_sent(cx, c, P):
    a = [m for m in with_tw(cx.M) if fin(m["social"].get("sentiment")) and m["social"]["tweets"] >= 5]
    F = fig([dict(type="scattergl", mode="markers", x=[m["social"]["sentiment"] for m in a], y=[m["vote_average"] for m in a],
                  text=[hover_film(cx, m) + f"<br>{nf(m['social']['tweets'])} tweets" for m in a], hoverinfo="text",
                  marker=dict(color=PAL["green"], size=5.5, opacity=.65))],
            dict(xaxis=dict(title=dict(text="Sentiment moyen des tweets")), yaxis=dict(title=dict(text="Note IMDb"))))
    return F, corr_text([m["social"]["sentiment"] for m in a], [m["vote_average"] for m in a], "Sentiment", "note") + " (films avec ≥ 5 tweets)"


D.append(dict(key="social", kpis=_so_kpis, charts=[
    dict(ctrls=[("x", [(k, v[0]) for k, v in SOC_V.items()]),
                ("y", [("rev", "Recettes"), ("note", "Note IMDb"), ("votes", "Votes IMDb"), ("roi", "Rentabilité")])], render=_so_explore),
    dict(render=_so_corr), dict(render=_so_curve),
    dict(ctrls=[("f", timeline_opts)], render=_so_film),
    dict(render=_so_wait), dict(render=_so_sent)]))
