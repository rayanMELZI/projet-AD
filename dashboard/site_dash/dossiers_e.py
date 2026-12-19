"""Dossiers 10 à 12 : laboratoire de régression, explorateur, sources & qualité (port de site/js/dossiers.js)."""
from __future__ import annotations

import math

import numpy as np

from .core import (ALL, BY_ID, META, PAL, MONO, FONT, TYP, fig, fin, lg, lgpop, median, mean, quantile, ssum, ols, percentile,
                   nf, f2, money, big, pct, esc, hexA, group_by, film_a, BASE)
from .dossiers_a import money_, years_of

D: list[dict] = []

# ---------------------------------------------------------------- 10 RÉGRESSION
GENRES_REG = ["Action", "Comédie", "Drame", "Horreur", "Animation", "Science-Fiction", "Familial", "Thriller"]


def RPRED(cx):
    return ([("lb", "Budget (log)", lambda m: lg(cx.budget(m)) if m["hasMoney"] else None, 0), ("rt", "Durée (min)", lambda m: m.get("runtime"), 0),
             ("yr", "Année", lambda m: m["year"], 0), ("nt", "Note", lambda m: m["vote_average"], 0), ("lv", "Votes (log)", lambda m: lg(m["vote_count"] + 1), 0),
             ("lp", "Vues Wikipédia (log)", lgpop, 0), ("fr", "Franchise", lambda m: int(m["type"] == "Franchise"), 1),
             ("vg", "Adaptation JV", lambda m: int(bool(m.get("is_vg"))), 1), ("en", "Anglophone", lambda m: int(m.get("original_language") == "en"), 1),
             ("su", "Sortie mai–août", lambda m: int(5 <= m["month"] <= 8), 1)]
            + [("g_" + g, g, (lambda g: lambda m: int(g in m["genres"]))(g), 1) for g in GENRES_REG])


RPRED_LABELS = [(k, l) for k, l, _, _ in RPRED(None)]


def RTARGET(cx):
    return dict(lr=("log10(Recettes)", lambda m: lg(cx.revenue(m)) if m["hasMoney"] else None, lambda v: money(10 ** v)),
                nt=("Note", lambda m: m["vote_average"], lambda v: f2(v, 2)),
                lroi=("log10(Rentabilité)", lambda m: lg(m["roi"]) if m["roi"] else None, lambda v: "×" + f2(10 ** v, 2)),
                lp=("log10(Vues Wikipédia)", lgpop, lambda v: nf(10 ** v) + " vues/mois"))


RTARGET_LABELS = [("lr", "log10(Recettes)"), ("nt", "Note"), ("lroi", "log10(Rentabilité)"), ("lp", "log10(Vues Wikipédia)")]
REG_DEFAULT = dict(y="lr", x=["lb", "rt", "yr", "nt", "fr", "vg", "g_Horreur", "g_Animation", "g_Drame"])
_REG_CACHE: dict = {}


def regression(cx, P):
    y = P.get("y") or "lr"
    xs = set(P.get("x") or REG_DEFAULT["x"])
    Pr = [p for p in RPRED(cx) if p[0] in xs and not (y == "nt" and p[0] == "nt") and not (y == "lp" and p[0] == "lp")]
    key = (y, tuple(p[0] for p in Pr), id(cx))
    if key in _REG_CACHE:
        return _REG_CACHE[key]
    fy = RTARGET(cx)[y][1]
    rows = []
    for m in cx.M:
        yv = fy(m)
        xv = [p[2](m) for p in Pr]
        if fin(yv) and all(fin(v) for v in xv):
            rows.append(dict(m=m, y=yv, x=xv))
    keep = [len({r["x"][j] for r in rows}) > 1 for j in range(len(Pr))]
    P2 = [p for j, p in enumerate(Pr) if keep[j]]
    X = [[v for j, v in enumerate(r["x"]) if keep[j]] for r in rows]
    o = ols(X, [r["y"] for r in rows], [p[1] for p in P2]) if len(rows) > len(P2) + 5 else None
    res = dict(o, P=P2, rows=rows, X=X) if o else None
    if len(_REG_CACHE) > 64:
        _REG_CACHE.clear()
    _REG_CACHE[key] = res
    return res


def reg_kpis(cx, P):
    r = regression(cx, P)
    if not r:
        return []
    return [[f2(r["r2"], 3), "R²", 1], [f2(r["adjR2"], 3), "R² ajusté"], [nf(r["n"]), "observations"], [len(r["P"]), "prédicteurs"], [f2(r["rmse"], 3), "RMSE"]]


def _rg_coefs(cx, c, P):
    r = regression(cx, P)
    if not r:
        return '<p class="sub">Modèle non estimable (trop peu d\'observations ou colinéarité).</p>', ""
    idx = sorted(range(1, len(r["names"])), key=lambda i: r["beta"][i])
    F = fig([dict(type="scatter", mode="markers", y=[r["names"][i] for i in idx], x=[r["beta"][i] for i in idx],
                  error_x=dict(type="data", array=[1.96 * r["se"][i] for i in idx], color=PAL["dim"], thickness=1.2, width=4),
                  marker=dict(size=9, color=[PAL["yellow"] if r["p"][i] < .05 else PAL["muted"] for i in idx]), hovertemplate="%{y} : %{x:.4f}<extra></extra>")],
            dict(xaxis=dict(title=dict(text="Coefficient"), zeroline=True, zerolinecolor=PAL["ink2"]),
                 yaxis=dict(automargin=True, tickfont=dict(family=FONT, size=11.5, color=PAL["ink2"])), margin=dict(l=10, r=20, t=10, b=40)))
    sig = [r["names"][i] for i in idx if r["p"][i] < .05]
    return F, (f'R² = <b class="ac">{f2(r["r2"], 3)}</b> : le modèle explique {pct(r["r2"])} de la variance de {RTARGET(cx)[P.get("y") or "lr"][0]}. '
               f"Prédicteurs significatifs : {', '.join('<b>' + esc(s) + '</b>' for s in sig) if sig else 'aucun'}.")


def _rg_table(cx, c, P):
    r = regression(cx, P)
    if not r:
        return "", ""
    star = lambda p: ('<span class="sig y">' + ("***" if p < .001 else "**" if p < .01 else "*") + "</span>") if p < .05 else '<span class="sig n">n.s.</span>'
    body = "".join(f'<tr><td>{esc(n)}</td><td class="num">{f2(r["beta"][i], 4)}</td><td class="num">{f2(r["se"][i], 4)}</td><td class="num">{f2(r["t"][i], 2)}</td>'
                   f'<td class="num">{"<0,001" if r["p"][i] < .001 else f2(r["p"][i], 3)}</td><td>{star(r["p"][i])}</td></tr>' for i, n in enumerate(r["names"]))
    return (f'<div class="tblwrap"><table class="tbl"><tr><th>Variable</th><th class="num">β</th><th class="num">Err. type</th><th class="num">t</th>'
            f'<th class="num">p</th><th></th></tr>{body}</table></div>'), f"n = {nf(r['n'])} · R² ajusté = {f2(r['adjR2'], 3)} · *** p<0,001 · ** p<0,01 · * p<0,05"


def _rg_pred(cx, c, P):
    r = regression(cx, P)
    if not r:
        return "", ""
    y = [x["y"] for x in r["rows"]]
    lo, hi = min(y + r["yhat"]), max(y + r["yhat"])
    F = fig([dict(type="scattergl", mode="markers", x=r["yhat"], y=y, text=[x["m"]["title"] for x in r["rows"]],
                  hovertemplate="%{text}<br>prédit %{x:.2f} · observé %{y:.2f}<extra></extra>", marker=dict(color=PAL["cyan"], size=4.5, opacity=.55)),
             dict(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(color=PAL["yellow"], dash="dash", width=1), hoverinfo="skip")],
            dict(showlegend=False, xaxis=dict(title=dict(text="Prédit")), yaxis=dict(title=dict(text="Observé"))))
    return F, f"Corrélation prédit/observé : {f2(math.sqrt(max(0, r['r2'])), 3)}."


def _rg_resid(cx, c, P):
    r = regression(cx, P)
    if not r:
        return "", ""
    e = np.asarray(r["resid"])
    F = fig([dict(type="histogram", x=r["resid"], nbinsx=50, marker=dict(color=PAL["violet"], line=dict(color=PAL["bg"], width=1)), hovertemplate="%{y}<extra></extra>")],
            dict(bargap=.02, xaxis=dict(title=dict(text="Résidu"))))
    sk = float(np.mean(e ** 3) / np.mean(e ** 2) ** 1.5)
    return F, (f"Moyenne des résidus ≈ {f2(float(e.mean()), 4)}, asymétrie = {f2(sk)}. "
               + ("Asymétrie marquée : envisager une transformation ou une régression robuste." if abs(sk) > 1 else "Pas d'asymétrie majeure."))


def sim_inputs(cx, P):
    """Bornes des curseurs du simulateur (percentiles 2–98 %) et valeurs par défaut (médianes)."""
    r = regression(cx, P)
    if not r:
        return None, []
    out = []
    for j, p in enumerate(r["P"]):
        col = [x[j] for x in r["X"]]
        if p[3]:
            out.append(dict(k=p[0], label=p[1], binary=True, value=0))
        else:
            out.append(dict(k=p[0], label=p[1], binary=False, lo=quantile(col, .02), hi=quantile(col, .98), value=median(col)))
    return r, out


def sim_label(k, v):
    if k == "lb":
        return money(10 ** v)
    if k == "lv":
        return nf(10 ** v)
    if k == "lp":
        return f2(10 ** v, 1)
    return f2(v, 0 if k in ("yr", "rt") else 1)


def sim_predict(cx, P, vals):
    r = regression(cx, P)
    if not r:
        return None
    pred = r["beta"][0] + sum(r["beta"][j + 1] * float(vals.get(p[0], 0) or 0) for j, p in enumerate(r["P"]))
    return RTARGET(cx)[P.get("y") or "lr"][2](pred), r


# ---------------------------------------------------------------- 11 EXPLORATEUR
EX_COLS = [("title", "Film"), ("year", "Année"), ("type", "Type"), ("g0", "Genre"), ("vote_average", "Note"), ("vote_count", "Votes"),
           ("budget", "Budget"), ("revenue", "Recettes"), ("roi", "×"), ("popularity", "Vues Wiki/mois")]


def explorer_rows(cx):
    return [dict(id=m["id"], title=m["title"], year=m["year"], type=m["type"], g0=m["g0"], vote_average=m["vote_average"], vote_count=m["vote_count"],
                 budget=cx.budget(m), revenue=cx.revenue(m), roi=round(m["roi"], 2) if m["roi"] else None, popularity=m.get("popularity"),
                 director=m.get("director") or "", collection=m.get("collection") or "") for m in cx.M]


def _ex_kpis(cx):
    return [[nf(len(cx.M)), "films dans la sélection", 1], [nf(sum(1 for m in cx.M if money_(m))), "avec données financières"]]


def compare_fig(cx, ids):
    if not ids:
        ids = [m["id"] for m in sorted([m for m in cx.M if money_(m)], key=lambda m: -m["vote_count"])[:3]]
    films = [BY_ID[i] for i in ids if i in BY_ID]
    ind = [("Budget", lambda m: m.get("budget")), ("Recettes", lambda m: m.get("revenue")), ("Rentabilité", lambda m: m["roi"]), ("Note", lambda m: m["vote_average"]),
           ("Votes", lambda m: m["vote_count"]), ("Vues Wiki", lambda m: m.get("popularity")), ("Durée", lambda m: m.get("runtime"))]
    dist = [[v for v in (f(m) for m in cx.M) if fin(v)] for _, f in ind]
    cols = [PAL["yellow"], PAL["cyan"], PAL["orange"], PAL["violet"]]
    tr = []
    for i, m in enumerate(films):
        r = [percentile(dist[j], f(m)) if fin(f(m)) else 0 for j, (_, f) in enumerate(ind)]
        tr.append(dict(type="scatterpolar", name=f"{m['title']} ({m['year']})", r=r + r[:1], theta=[x[0] for x in ind] + [ind[0][0]], fill="toself",
                       fillcolor=hexA(cols[i], .1), line=dict(color=cols[i], width=2), hovertemplate="%{theta} : percentile %{r:.0f}<extra>" + esc(m["title"]) + "</extra>"))
    F = fig(tr, dict(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=[0, 100], gridcolor="#33191e", tickfont=dict(size=8, color=PAL["dim"]), linecolor="#33191e"),
                                angularaxis=dict(gridcolor="#33191e", tickfont=dict(size=11.5, color=PAL["ink2"]), linecolor="#3d2026"))))
    cap = "<br>".join(f'<span style="color:{cols[i]}">●</span> <b>{esc(m["title"])}</b> : {money(cx.budget(m))} → {money(cx.revenue(m))}, note {f2(m["vote_average"], 1)}'
                      for i, m in enumerate(films))
    return F, cap


# ---------------------------------------------------------------- 12 QUALITÉ
def _q_kpis(cx):
    M = cx.M
    n = max(1, len(M))
    return [[nf(len(M)), "films dans la sélection", 1], [pct(sum(1 for m in M if m["hasMoney"]) / n), "budget & recettes connus"],
            [pct(sum(1 for m in M if m.get("popularity")) / n), "avec article Wikipédia"], [pct(sum(1 for m in M if m["netflix"]) / n), "vus ≥ 1 M h sur Netflix"]]


def _q_cover(cx, c, P):
    M = cx.M
    F_ = [("Note & votes (IMDb)", lambda m: m.get("vote_count")), ("Genres (IMDb)", lambda m: m["genres"] and m["genres"][0] != "Autre"), ("Durée (IMDb)", lambda m: m.get("runtime")),
          ("Date de sortie (Wikidata)", lambda m: m.get("release_date")), ("Réalisateur (Wikidata)", lambda m: m.get("director")), ("Acteurs (Wikidata)", lambda m: len(m["cast"])),
          ("Langue (Wikidata)", lambda m: m.get("original_language")), ("Budget (Wikidata)", lambda m: m.get("budget")), ("Recettes (Wikidata)", lambda m: m.get("revenue")),
          ("Budget ET recettes", lambda m: m["hasMoney"]), ("Franchise (Wikidata)", lambda m: m.get("collection")), ("Vues Wikipédia", lambda m: m.get("popularity")),
          ("Courbe autour de la sortie", lambda m: m.get("social") and m["social"].get("timeline")), ("Tweets (TweetAMovie)", lambda m: m.get("social") and m["social"].get("tweets")),
          ("Netflix ≥ 1 M h", lambda m: len(m["netflix"]))]
    v = [sum(1 for m in M if f(m)) / max(1, len(M)) for _, f in F_]
    F = fig([dict(type="bar", orientation="h", y=[x[0] for x in F_], x=v, marker=dict(color=[PAL["orange"] if x < .3 else PAL["yellow"] if x < .7 else PAL["cyan"] for x in v]),
                  text=[pct(x) for x in v], textposition="outside", cliponaxis=False, textfont=dict(family=MONO, size=10, color=PAL["ink2"]),
                  hovertemplate="%{y} : %{x:.1%}<extra></extra>")],
            dict(xaxis=dict(tickformat=".0%", range=[0, 1.15]), yaxis=dict(autorange="reversed"), margin=dict(l=10, r=20, t=10, b=30)))
    return F, ("Les analyses financières ne portent que sur les films dont budget <b>et</b> recettes (USD) sont renseignés dans Wikidata : un biais vers les productions "
               "importantes et anglophones. La franchise, les tweets et Netflix ne concernent par nature qu'une partie des films.")


def _q_years(cx, c, P):
    M = cx.M
    ys = years_of(M)
    g = group_by(M, lambda m: m["year"])
    F = fig([dict(x=ys, y=[sum(1 for m in g.get(y, []) if money_(m)) / (len(g.get(y, [])) or 1) for y in ys], mode="lines+markers", line=dict(color=PAL["yellow"], width=2),
                  marker=dict(size=5), hovertemplate="%{x} : %{y:.0%}<extra></extra>")], dict(yaxis=dict(tickformat=".0%", range=[0, 1])))
    return F, "Les films les plus récents ont souvent des recettes incomplètes ou non encore saisies dans Wikidata."


def _q_votes(cx, c, P):
    F = fig([dict(type="histogram", x=[lg(m["vote_count"]) for m in cx.M], nbinsx=50, marker=dict(color=PAL["cyan"], line=dict(color=PAL["bg"], width=1)),
                  hovertemplate="%{y} films<extra></extra>")],
            dict(bargap=.02, xaxis=dict(title=dict(text="Votes IMDb"), tickvals=[4.3, 4.5, 5, 5.5, 6, 6.5], ticktext=["20k", "30k", "100k", "300k", "1M", "3M"])))
    return F, "Le seuil de 20 000 votes écarte les films confidentiels, dont la note serait peu fiable, mais biaise la base vers les films à large audience."


def _q_sources(cx, c, P):
    cov = META.get("coverage") or {}
    covt = (f"Couverture : {nf(cov['both'])} films avec budget et recettes, {nf(cov['collection'])} dans une franchise, {nf(cov['vg'])} adaptations de jeux vidéo."
            if cov.get("both") is not None else "")
    return f"""<div class="prose">
<h3>Sources</h3><ul>
<li><b>IMDb Non-Commercial Datasets</b> — <a href="https://datasets.imdbws.com/" target="_blank" rel="noopener">datasets.imdbws.com</a> (title.basics, title.ratings) : titre, année, durée, genres, note moyenne, nombre de votes. Usage personnel et non commercial.</li>
<li><b>Wikidata</b> — <a href="https://query.wikidata.org/" target="_blank" rel="noopener">query.wikidata.org</a> (CC0), rattaché par l'identifiant IMDb (P345) : budget (P2130) et recettes (P2142) en dollars US, date de sortie (P577), réalisateur (P57), acteurs (P161), série (P179) / franchise (P8345), « basé sur » un jeu vidéo (P144), langue originale (P364).</li>
<li><b>Wikipédia — API Wikimedia Pageviews</b> — <a href="https://wikimedia.org/api/rest_v1/" target="_blank" rel="noopener">wikimedia.org/api/rest_v1</a> : vues de l'article anglophone (utilisateurs humains), moyenne mensuelle sur {esc(META.get('pv_window') or '12 mois')}, et vues hebdomadaires de 8 semaines avant à 12 semaines après la sortie (films sortis après août 2015).</li>
<li><b>TweetAMovie</b> — <a href="https://data.mendeley.com/datasets/n46hbnzhpy" target="_blank" rel="noopener">Mendeley Data, DOI 10.17632/n46hbnzhpy.1</a> : tweets en anglais mentionnant des films, avec score de sentiment ({esc(META.get('tweets_window') or 'fin 2019')}).</li>
<li><b>Netflix — What We Watched: A Netflix Engagement Report</b> — <a href="https://about.netflix.com/en/news/what-we-watched-a-netflix-engagement-report" target="_blank" rel="noopener">about.netflix.com</a> : heures vues par film, 5 semestres (2023-S2 → 2025-S2 ; le premier rapport, 2023-S1, ne sépare pas films et séries et a été écarté), films ≥ 1 M d'heures.</li>
<li><b>Inflation</b> — indice CPI-U du U.S. Bureau of Labor Statistics, série <a href="https://fred.stlouisfed.org/series/CPIAUCNS" target="_blank" rel="noopener">CPIAUCNS</a> via FRED, moyennes annuelles.</li></ul>
<p>Construction : <code>python scripts/build_real_data.py</code> (données générées le {esc(META.get('generated') or '')}). {covt}</p>
<h3>Rapprochements</h3><ul>
<li>Wikidata, Wikipédia, TweetAMovie : par identifiant IMDb (exact).</li>
<li>Netflix : par titre normalisé ; si Netflix indique une date de mise en ligne éloignée de plus d'un an de l'année IMDb, le titre est considéré comme un homonyme (production Netflix).</li>
<li>Budget : médiane des valeurs Wikidata en USD ; recettes : valeur maximale en USD (le plus souvent les recettes mondiales).</li></ul>
<h3>Méthodes (calculées en Python : <code>scripts/compute_analyses.py</code> et cette application Dash)</h3><ul>
<li><b>Exploration</b> (pandas, scipy) : nettoyage, describe, loi normale simulée, Shapiro-Wilk, corrélations de Pearson et de Spearman.</li>
<li><b>Clustering</b> (scikit-learn) : StandardScaler, K-means, Gaussian Mixture, DBSCAN, silhouette, méthode du coude, ACP.</li>
<li><b>Réseau</b> (networkx) : densité, transitivité, distances, comparaison avec un graphe aléatoire, centralités, Louvain ; export GraphML pour Gephi.</li>
<li><b>Transformations</b> (scikit-learn, numpy) : ACP recodée et vérifiée, t-SNE, similarité cosinus → graphe.</li>
<li><b>Tests du réseau</b> (networkx) : comparaison à 20 graphes aléatoires et à 10 graphes à degrés conservés (z-scores) ; centralité × succès (Spearman) ; profil des communautés (Kruskal-Wallis).</li>
<li><b>Régression</b> (numpy) : moindres carrés ordinaires, coefficients et p-values.</li>
<li><b>Tests de groupes</b> (scipy) : Mann-Whitney pour comparer deux groupes de films, car les variables ne sont pas normales.</li>
<li>Films similaires de la fiche : k plus proches voisins (scikit-learn NearestNeighbors).</li>
<li>Dans cette version Dash, <b>tous</b> les calculs qui suivent les filtres (corrélations des légendes, tests de Mann-Whitney, régressions du laboratoire et du studio) sont faits en Python côté serveur ; le navigateur ne fait qu'afficher.</li></ul>
<h3>Limites</h3><ul>
<li>Les recettes ne sont pas des bénéfices ; le budget de production exclut le marketing et la distribution.</li>
<li>Wikidata est collaboratif : budgets et recettes peuvent manquer, être arrondis ou ne couvrir qu'un marché.</li>
<li>Les notes IMDb reflètent les utilisateurs qui votent sur IMDb, pas l'ensemble des spectateurs.</li>
<li>Vues Wikipédia, tweets et heures Netflix mesurent des choses différentes : ne pas les additionner.</li>
<li>Les tweets TweetAMovie datent de fin 2019 et non de la sortie de chaque film.</li>
<li>Toutes les relations présentées sont des <b>associations</b>, pas des effets causaux.</li></ul>
</div>""", ""


D.append(dict(key="quality", kpis=_q_kpis, charts=[dict(render=_q_cover), dict(render=_q_years), dict(render=_q_votes), dict(render=_q_sources)]))
