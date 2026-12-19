"""Dossiers 8 à 12 du site (streaming, profils, régression, explorateur, qualité), portés en Python."""
from __future__ import annotations

import math
import random

from .core import (AN, ALL, BY_ID, META, NETFLIX, FAMILIES, FAM, TYPES, TYP, PAL, MONO, FONT, CLUSTER_COLORS, fig, fin, lg, lgpop,
                   median, mean, quantile, ssum, ols, nf, f2, money, big, pct, esc, hexA, group_by, film_a, name_clusters, BASE)
from .dossiers_a import MONEY_AX, by_type, corr_text, hover_film, med, money_, DIV, SEQ

D: list[dict] = []


# =====================================================================  08 STREAMING (graphiques d'origine)
def NF(cx):
    ids = {m["id"] for m in cx.M}
    return [r for r in NETFLIX["rows"] if not r.get("movie_id") or r["movie_id"] in ids]


def periods():
    return NETFLIX["meta"].get("periods") or sorted({r["period"] for r in NETFLIX["rows"]})


def p_year(p):
    return int(p[:4]) + (.75 if ("S2" in p or "H2" in p) else .25)


IN = ("Films de la base (IMDb ≥ 20 000 votes, 2000–2025)", True, PAL["cyan"])
OUT = ("Hors base (films moins connus ou antérieurs à 2000)", False, PAL["orange"])


def st_kpis(cx):
    r = NF(cx)
    h = ssum([x["hours"] for x in r])
    return [[big(h) + " h", "heures de visionnage", 1], [len({x["title"] for x in r}), "films"],
            [pct(ssum([x["hours"] for x in r if x["in_base"]]) / (h or 1)), "des heures : films de la base"], [len(periods()), "semestres"]]


def _st_hours(cx, c, P):
    r, ps = NF(cx), periods()
    F = fig([dict(type="bar", name=n, x=ps, y=[ssum([x["hours"] for x in r if x["period"] == p and bool(x["in_base"]) == o]) for p in ps],
                  marker=dict(color=col), hovertemplate="%{x} : %{y:.3s} h<extra>" + n + "</extra>") for n, o, col in (IN, OUT)],
            dict(barmode="stack", yaxis=dict(title=dict(text="Heures"))))
    s = NETFLIX["meta"].get("stats") or {}
    return F, "Part des heures réalisée par les films de la base vs le reste du catalogue. " + " · ".join(
        f"{p} : {v['rows']} films, {v['matched']} rapprochés" for p, v in s.items())


def period_opts(cx):
    return [("all", "Toutes périodes")] + [(p, p) for p in periods()]


def _st_top(cx, c, P):
    r = [x for x in NF(cx) if c["p"] == "all" or x["period"] == c["p"]]
    g = sorted([dict(t=t, h=ssum([x["hours"] for x in a]), o=a[0]["in_base"], y=a[0].get("release_year")) for t, a in group_by(r, lambda x: x["title"]).items()],
               key=lambda x: -x["h"])[:15][::-1]
    F = fig([dict(type="bar", orientation="h", y=[x["t"] + (f" ({x['y']})" if x["y"] else "") for x in g], x=[x["h"] for x in g],
                  marker=dict(color=[PAL["cyan"] if x["o"] else PAL["orange"] for x in g]), text=[big(x["h"]) + " h" for x in g], textposition="outside",
                  cliponaxis=False, textfont=dict(family=MONO, size=9.5, color=PAL["ink2"]), hovertemplate="%{y}<extra></extra>")],
            dict(margin=dict(l=10, r=60, t=10, b=20), xaxis=dict(showticklabels=False), yaxis=dict(automargin=True, tickfont=dict(family=FONT, size=11, color=PAL["ink2"]))))
    return F, "Cyan = film de la base, orange = hors base."


def _st_genres(cx, c, P):
    r = [x for x in NF(cx) if x["in_base"] and (c["p"] == "all" or x["period"] == c["p"])]
    rows = sorted([dict(f=f, h=ssum([x["hours"] for x in r if BY_ID.get(x["movie_id"]) and BY_ID[x["movie_id"]]["fam"] == f["key"]])) for f in FAMILIES],
                  key=lambda x: x["h"])
    tot = ssum([x["h"] for x in rows]) or 1
    F = fig([dict(type="bar", orientation="h", y=[x["f"]["label"] for x in rows], x=[x["h"] for x in rows], marker=dict(color=[x["f"]["color"] for x in rows]),
                  text=[pct(x["h"] / tot) for x in rows], textposition="outside", cliponaxis=False, textfont=dict(family=MONO, size=10, color=PAL["ink2"]),
                  hovertemplate="%{y} : %{x:.3s} h<extra></extra>")], dict(margin=dict(l=10, r=40, t=10, b=20), xaxis=dict(showticklabels=False)))
    return F, f"<b>{rows[-1]['f']['label']}</b> concentre {pct(rows[-1]['h'] / tot)} des heures des films de la base."


def _st_age(cx, c, P):
    r = [x for x in NF(cx) if x.get("release_year") and x["hours"] > 0]
    age = lambda x: max(0, p_year(x["period"]) - x["release_year"])
    rnd = random.Random(3)
    tr = []
    for n, o, col in (IN, OUT):
        a = [x for x in r if bool(x["in_base"]) == o]
        tr.append(dict(type="scattergl", mode="markers", name=n, x=[age(x) + (rnd.random() - .5) * .4 for x in a], y=[x["hours"] for x in a],
                       text=[f"{x['title']} ({x['release_year']}) · {x['period']}" for x in a], hovertemplate="%{text}<br>%{y:.3s} h<extra></extra>",
                       marker=dict(color=col, size=5, opacity=.6)))
    F = fig(tr, dict(xaxis=dict(title=dict(text="Âge du film (années)")), yaxis=dict(type="log", title=dict(text="Heures vues"))))
    old = [x for x in r if age(x) >= 5]
    rec = [x for x in r if age(x) < 2]
    return F, corr_text([age(x) for x in r], [x["hours"] for x in r], "Âge du film", "heures vues") + \
        f" Heures médianes : {big(med([x['hours'] for x in rec]))} (< 2 ans) vs {big(med([x['hours'] for x in old]))} (≥ 5 ans). Le seuil de 1 M h tronque la distribution."


def _st_regain(cx, c, P):
    r, ps = NF(cx), periods()
    best = []
    for t, a in group_by(r, lambda x: x["title"]).items():
        by = {x["period"]: x["hours"] for x in a}
        for i in range(1, len(ps)):
            v0, v1 = by.get(ps[i - 1]), by.get(ps[i])
            if v0 and v0 >= 2e6 and v1:
                best.append(dict(t=t, frm=ps[i - 1], to=ps[i], v0=v0, v1=v1, g=v1 / v0, y=a[0].get("release_year")))
    top = sorted(best, key=lambda b: -b["g"])[:10]
    F = fig([dict(x=[b["frm"], b["to"]], y=[b["v0"], b["v1"]], mode="lines+markers", name=f"{b['t']} ({b['y'] or '?'})",
                  line=dict(color=PAL["yellow"] if i < 3 else PAL["dim"], width=2 if i < 3 else 1), marker=dict(size=6),
                  hovertemplate=f"{esc(b['t'])} : %{{y:.3s}} h<extra>×{f2(b['g'], 1)}</extra>") for i, b in enumerate(top)],
            dict(yaxis=dict(type="log", title=dict(text="Heures vues")), showlegend=False))
    if not top:
        return F, ""
    b = top[0]
    return F, (f"Plus forte progression : <b>{esc(b['t'])}</b>{(' (sorti en ' + str(b['y']) + ')') if b['y'] else ''}, heures ×{f2(b['g'], 1)} "
               f"entre {b['frm']} et {b['to']}. Seuls les films présents (≥ 1 M h) dans deux semestres consécutifs sont comparables.")


def _st_salle(cx, c, P):
    a = [(m, ssum([x.get("hours") or 0 for x in m["netflix"]])) for m in cx.M if m["hasMoney"] and m["netflix"]]
    a = [x for x in a if x[1] > 0]
    F = fig([dict(type="scattergl", mode="markers", x=[cx.revenue(m) for m, _ in a], y=[v for _, v in a],
                  text=[hover_film(cx, m) + f"<br>Netflix : {big(v)} h" for m, v in a], hoverinfo="text",
                  marker=dict(color=[TYP[m["type"]]["color"] for m, _ in a], size=7, opacity=.75))],
            dict(xaxis=MONEY_AX("Recettes en salle"), yaxis=dict(type="log", title=dict(text="Heures Netflix cumulées"))))
    return F, corr_text([cx.revenue(m) for m, _ in a], [v for _, v in a], "Recettes en salle", "heures Netflix") + \
        " Attention : le catalogue Netflix varie selon les pays et les droits ; un blockbuster absent du catalogue n'apparaît pas."


def _st_heat(cx, c, P):
    r, ps = NF(cx), periods()
    top = sorted([dict(t=t, a=a, v=ssum([x["hours"] for x in a])) for t, a in group_by(r, lambda x: x["title"]).items()], key=lambda x: -x["v"])[:20]
    Z = [[next((y["hours"] for y in x["a"] if y["period"] == p), None) for p in ps] for x in top]
    F = fig([dict(type="heatmap", z=Z, x=ps, y=[x["t"] for x in top], colorscale=SEQ, hoverongaps=False, hovertemplate="%{y} · %{x} : %{z:.3s} h<extra></extra>",
                  colorbar=dict(thickness=8, outlinewidth=0, tickfont=dict(family=MONO, size=9, color=PAL["muted"])))],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=200, r=10, t=10, b=40)))
    return F, "Cases vides : moins de 1 M d'heures sur le semestre (ou absent du catalogue)."


STREAMING_ORIG = [dict(render=_st_hours), dict(ctrls=[("p", period_opts)], render=_st_top), dict(ctrls=[("p", period_opts)], render=_st_genres),
                  dict(render=_st_age), dict(render=_st_regain), dict(render=_st_salle), dict(render=_st_heat)]


# =====================================================================  09 PROFILS (résultats scikit-learn)
ALGOS = dict(kmeans="K-means", gmm="Gaussian Mixture", dbscan="DBSCAN")
CL = AN["clustering"]
_PROF_CACHE: dict = {}


def profile(P):
    algo, k, eps = P.get("algo", "kmeans"), int(P.get("k", 4)), str(P.get("eps", "0.5"))
    if algo == "gmm" and k < 2:
        k = 2
    key = (algo, k, eps)
    if key in _PROF_CACHE:
        return _PROF_CACHE[key]
    keep = [(BY_ID[i], j) for j, i in enumerate(CL["ids"]) if i in BY_ID]
    r = CL["dbscan"]["runs"][eps] if algo == "dbscan" else CL[algo][str(k)]
    ncl = len(r["centroids"])
    labels = [r["labels"][j] for _, j in keep]
    names = name_clusters(r["centroids"], CL["vars"]) if ncl else []
    has_noise = any(l < 0 for l in labels)
    if has_noise:
        labels = [ncl if l < 0 else l for l in labels]
        names.append("Bruit (DBSCAN)")
    ks = sorted(int(x) for x in CL["kmeans"])
    res = dict(V=list(zip(CL["vars"], CL["labels"])), base=[m for m, _ in keep], X=[CL["X"][j] for _, j in keep],
               km=dict(labels=labels, centroids=r["centroids"], sil=r.get("silhouette")), ncl=ncl,
               noise=sum(1 for l in labels if l == ncl) if has_noise else 0,
               pca=dict(values=CL["pca"]["values"], explained=CL["pca"]["explained"], loadings=CL["pca"]["loadings"],
                        scores=[CL["pca"]["scores"][j] for _, j in keep]),
               elbow=[dict(k=kk, inertia=CL["kmeans"][str(kk)]["inertia"], sil=CL["kmeans"][str(kk)].get("silhouette"),
                           gsil=CL["gmm"].get(str(kk), {}).get("silhouette"), bic=CL["gmm"].get(str(kk), {}).get("bic")) for kk in ks],
               names=names, k=len(names), algo=algo, kk=k, eps=eps)
    _PROF_CACHE[key] = res
    return res


def pr_kpis(cx, P):
    p = profile(P)
    return [[nf(len(p["base"])), "films analysés"], [ALGOS[p["algo"]], "algorithme"], [p["ncl"], "clusters", 1],
            [pct(p["pca"]["explained"][0] + p["pca"]["explained"][1], 1), "variance expliquée (axes 1+2)"], [f2(p["km"]["sil"]), "silhouette"]]


def ccol(p, i):
    return "#6b5a5c" if p["names"][i].startswith("Bruit") else CLUSTER_COLORS[i % len(CLUSTER_COLORS)]


def _pr_pca(cx, c, P):
    p = profile(P)
    three = c["d"] == "3"
    tr = []
    for k, n in enumerate(p["names"]):
        idx = [i for i, l in enumerate(p["km"]["labels"]) if l == k]
        t = dict(type="scatter3d" if three else "scattergl", mode="markers", name=f"{n} ({len(idx)})", x=[p["pca"]["scores"][i][0] for i in idx],
                 y=[p["pca"]["scores"][i][1] for i in idx], text=[hover_film(cx, p["base"][i]) for i in idx], hoverinfo="text",
                 marker=dict(color=ccol(p, k), size=2.6 if three else 5.5, opacity=.75))
        if three:
            t["z"] = [p["pca"]["scores"][i][2] if len(p["pca"]["scores"][i]) > 2 else 0 for i in idx]
        tr.append(t)
    ax = lambda i: f"Axe {i + 1} ({pct(p['pca']['explained'][i], 1)})"
    if three:
        sc = lambda i: dict(title=dict(text=ax(i)), gridcolor="#33191e", color=PAL["muted"])
        F = fig(tr, dict(scene=dict(bgcolor="rgba(0,0,0,0)", xaxis=sc(0), yaxis=sc(1), zaxis=sc(2)), margin=dict(l=0, r=0, t=0, b=0)))
    else:
        F = fig(tr, dict(xaxis=dict(title=dict(text=ax(0)), zeroline=True), yaxis=dict(title=dict(text=ax(1)), zeroline=True)))
    if p["algo"] == "dbscan":
        return F, (f'DBSCAN (eps = {p["eps"]}) trouve <b class="ac">{p["ncl"]}</b> cluster(s) et classe <b>{nf(p["noise"])}</b> films comme du bruit. '
                   "Les films forment un nuage continu, sans zones denses bien séparées : DBSCAN fusionne tout ou rejette les films isolés.")
    return F, (f'Les deux premiers axes résument <b class="ac">{pct(p["pca"]["explained"][0] + p["pca"]["explained"][1], 1)}</b> de la variance. '
               "Clusters nommés automatiquement d'après leurs centroïdes.")


def _pr_elbow(cx, c, P):
    p = profile(P)
    e = p["elbow"]
    F = fig([dict(type="bar", x=[r["k"] for r in e], y=[r["inertia"] for r in e], name="Inertie (K-means)",
                  marker=dict(color=[PAL["yellow"] if r["k"] == p["kk"] else "#553036" for r in e]), hovertemplate="k=%{x} : inertie %{y:.0f}<extra></extra>"),
             dict(x=[r["k"] for r in e if r["sil"] is not None], y=[r["sil"] for r in e if r["sil"] is not None], name="Silhouette K-means", yaxis="y2",
                  mode="lines+markers", line=dict(color=PAL["cyan"], width=2)),
             dict(x=[r["k"] for r in e if r["gsil"] is not None], y=[r["gsil"] for r in e if r["gsil"] is not None], name="Silhouette GMM", yaxis="y2",
                  mode="lines+markers", line=dict(color=PAL["orange"], width=2, dash="dot"))],
            dict(xaxis=dict(title=dict(text="k"), dtick=1), yaxis=dict(title=dict(text="Inertie")),
                 yaxis2=dict(overlaying="y", side="right", title=dict(text="Silhouette"), range=[0, .5]), legend=dict(orientation="h", y=1.15)))
    bs = max([r for r in e if r["sil"] is not None], key=lambda r: r["sil"])
    return F, (f"Meilleure silhouette K-means pour <b>k = {bs['k']}</b> ({f2(bs['sil'])}). GMM fait moins bien à k égal : "
               "ses clusters elliptiques se chevauchent davantage.")


def _pr_dbscan(cx, c, P):
    DB = CL["dbscan"]
    kd = DB["kdist"]
    F = fig([dict(x=list(range(len(kd))), y=kd, mode="lines", line=dict(color=PAL["yellow"], width=2), hovertemplate="distance %{y:.2f}<extra></extra>")],
            dict(xaxis=dict(title=dict(text="Films (triés)"), showticklabels=False), yaxis=dict(title=dict(text="Distance au k-ième voisin"))))
    rows = " · ".join(f"eps {e} : {r['n_clusters']} cluster(s), {r['noise']} bruit" for e, r in DB["runs"].items())
    return F, f"Le coude se situe vers 0,6 à 0,8. {rows}."


def _pr_eigen(cx, c, P):
    p = profile(P)
    e = p["pca"]["explained"]
    cum, acc = [], 0
    for v in e:
        acc += v
        cum.append(acc)
    xs = [f"F{i + 1}" for i in range(len(e))]
    F = fig([dict(type="bar", x=xs, y=e, marker=dict(color=PAL["cyan"]), name="Par axe", hovertemplate="%{x} : %{y:.1%}<extra></extra>"),
             dict(x=xs, y=cum, mode="lines+markers", name="Cumul", line=dict(color=PAL["yellow"], width=2), hovertemplate="%{x} : %{y:.1%}<extra>cumul</extra>")],
            dict(yaxis=dict(tickformat=".0%", range=[0, 1.05])))
    kaiser = sum(1 for v in p["pca"]["values"] if v > 1)
    return F, (f"Critère de Kaiser (valeur propre > 1) : <b>{kaiser} axe(s)</b> à retenir. Le dernier axe vaut 0 % : la rentabilité est exactement "
               "recettes − budget en log, donc une variable redondante.")


def _pr_circle(cx, c, P):
    p = profile(P)
    L = p["pca"]["loadings"]
    t = [i / 100 * 2 * math.pi for i in range(101)]
    tr = [dict(x=[math.cos(a) for a in t], y=[math.sin(a) for a in t], mode="lines", line=dict(color="#3d2026", width=1), hoverinfo="skip")]
    for j, v in enumerate(p["V"]):
        tr.append(dict(x=[0, L[0][j]], y=[0, L[1][j]], mode="lines+text", text=["", v[1]], textposition="middle right" if L[0][j] >= 0 else "middle left",
                       textfont=dict(size=10.5, color=PAL["ink"]), line=dict(color=PAL["yellow"], width=1.6), hoverinfo="skip"))
    F = fig(tr, dict(showlegend=False, xaxis=dict(range=[-1.25, 1.25], zeroline=True, title=dict(text="Axe 1")),
                     yaxis=dict(range=[-1.1, 1.1], zeroline=True, scaleanchor="x", title=dict(text="Axe 2"))))
    a1 = sorted([(v[1], L[0][j]) for j, v in enumerate(p["V"])], key=lambda x: -abs(x[1]))
    return F, f"L'axe 1 est surtout porté par <b>{a1[0][0]}</b> et <b>{a1[1][0]}</b>. Deux flèches proches = variables corrélées ; opposées = anti-corrélées."


def _pr_centroids(cx, c, P):
    p = profile(P)
    Z = p["km"]["centroids"]
    if not Z:
        return '<p class="sub">Aucun cluster pour ce réglage.</p>', ""
    F = fig([dict(type="heatmap", z=Z, x=[v[1] for v in p["V"]], y=p["names"][:len(Z)], zmid=0, zmin=-2, zmax=2, colorscale=DIV,
                  text=[[f2(v, 1) for v in r] for r in Z], texttemplate="%{text}", textfont=dict(family=MONO, size=10, color=PAL["ink"]),
                  hovertemplate="%{y} · %{x} : %{z:.2f} σ<extra></extra>", showscale=False)],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=170, r=10, t=10, b=80)))
    return F, "Orange = au-dessus de la moyenne, bleu = en dessous."


def _pr_parcoords(cx, c, P):
    p = profile(P)
    k = p["k"]
    cs = []
    for i in range(k):
        cs += [[i / k, ccol(p, i)], [(i + 1) / k, ccol(p, i)]]
    F = fig([dict(type="parcoords", line=dict(color=p["km"]["labels"], colorscale=cs, cmin=-.5, cmax=k - .5),
                  dimensions=[dict(label=v[1], values=[r[j] for r in p["X"]]) for j, v in enumerate(p["V"])],
                  labelfont=dict(family=MONO, size=10, color=PAL["ink2"]), tickfont=dict(family=MONO, size=9, color=PAL["muted"]),
                  rangefont=dict(size=9, color=PAL["dim"]))], dict(margin=dict(l=60, r=60, t=40, b=20)))
    return F, "Couleur = cluster (même légende que la projection ACP)."


def _pr_table(cx, c, P):
    p = profile(P)
    rows = []
    for k, n in enumerate(p["names"]):
        a = [m for i, m in enumerate(p["base"]) if p["km"]["labels"][i] == k]
        if not a:
            continue
        cnt = group_by(a, lambda m: m["fam"])
        fam = max(cnt.items(), key=lambda kv: len(kv[1]))[0]
        ex = ", ".join(film_a(m) for m in sorted(a, key=lambda m: -m["vote_count"])[:3])
        rows.append(f'<tr><td><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{ccol(p, k)};margin-right:8px"></i>{esc(n)}</td>'
                    f'<td class="num">{len(a)}</td><td class="num">{money(med([cx.budget(m) for m in a]))}</td><td class="num">{money(med([cx.revenue(m) for m in a]))}</td>'
                    f'<td class="num">×{f2(med([m["roi"] for m in a]), 1)}</td><td class="num">{f2(med([m["vote_average"] for m in a]), 1)}</td>'
                    f'<td>{esc(FAM[fam]["label"])}</td><td>{ex}</td></tr>')
    return (f'<div class="tblwrap"><table class="tbl"><tr><th>Cluster</th><th class="num">Films</th><th class="num">Budget méd.</th><th class="num">Recettes méd.</th>'
            f'<th class="num">Rentab.</th><th class="num">Note</th><th>Famille dominante</th><th>Exemples</th></tr>{"".join(rows)}</table></div>'), ""


PROFILE_CHARTS = dict(params="profiles", pca=dict(ctrls=[("d", [("2", "2D"), ("3", "3D (axes 1-2-3)")])], render=_pr_pca),
                      rest=[dict(render=_pr_elbow), dict(render=_pr_dbscan), dict(render=_pr_eigen), dict(render=_pr_circle),
                            dict(render=_pr_centroids), dict(render=_pr_parcoords), dict(render=_pr_table)])
