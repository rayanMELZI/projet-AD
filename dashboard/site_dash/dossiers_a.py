"""Dossiers 1 à 4 du site (box-office, genres, popularité, franchises), portés en Python.

Chaque dossier : clé, titre, question, introduction, KPI et cartes. Une carte a une fonction
render(cx, c, P) qui renvoie (figure ou HTML, légende). cx = sélection filtrée, c = valeurs des
menus de la carte, P = paramètres du dossier.
"""
from __future__ import annotations

from .core import (film_a, fam_of_genre, FAMILIES, FAM, TYPES, TYP, PAL, MONO, FONT, fig, fin, lg, lgpop, median, mean, quantile, ssum, std,
                   spearman, pearson, corr_p, strength, fmt_p, linfit, mann_whitney, nf, f2, money, big, pct, esc, hexA,
                   group_by)

D: list[dict] = []

SEQ = [[0, "#1b0c10"], [0.35, "#4a2a12"], [0.7, "#b8862e"], [1, "#f5d78e"]]
DIV = [[0, "#4f9dff"], [0.5, "#2a1519"], [1, "#ff8a3d"]]
ROI_TICKS = dict(tickvals=[-1, lg(0.5), 0, lg(2.5), 1, lg(50), 2], ticktext=["×0,1", "×0,5", "×1", "×2,5", "×10", "×50", "×100"])


def MONEY_AX(t):
    return dict(type="log", title=dict(text=t), tickvals=[1e4, 1e5, 1e6, 1e7, 1e8, 1e9],
                ticktext=["10K", "100K", "1M", "10M", "100M", "1B"], tickprefix="$")


def money_(m):
    return m["hasMoney"]


def med(a):
    return median([x for x in a if fin(x)])


def corr_text(x, y, a, b):
    n = len(x)
    if n < 8:
        return "Pas assez de films pour estimer la corrélation."
    rs, rp = spearman(x, y), pearson(x, y)
    p = corr_p(rs, n)
    sign = " positive" if rs > 0 else " négative" if rs < 0 else ""
    return (f'{a} et {b} : ρ de Spearman = <b class="ac">{f2(rs)}</b> (association {strength(rs)}{sign}, {fmt_p(p)}), '
            f"r de Pearson = {f2(rp)}, n = {nf(n)}.")


def boxes(groups, points=False):
    return [dict(type="box", name=g["name"], y=g["values"], marker=dict(color=g["color"], size=3, opacity=.5),
                 line=dict(color=g["color"], width=1.5), fillcolor=hexA(g["color"], .14),
                 boxpoints="outliers" if points else False, boxmean=True, hoverinfo="y+name")
            for g in groups if g["values"]]


def hover_film(cx, m):
    return (f"<b>{esc(m['title'])}</b> ({m['year']})<br>Budget {money(cx.budget(m))} · Recettes {money(cx.revenue(m))}"
            f"<br>Note {f2(m.get('vote_average'), 1)} · {nf(m.get('vote_count'))} votes")


def by_type(M, fn=lambda m: True):
    return [(t, [m for m in M if m["type"] == t["key"] and fn(m)]) for t in TYPES]


def years_of(M):
    ys = [m["year"] for m in M]
    return list(range(min(ys), max(ys) + 1)) if ys else []


def symbol(t):
    return "diamond" if t["shape"] == "diamond" else "circle-open-dot" if t["shape"] == "ring" else "circle"


# =====================================================================  01 BOX-OFFICE
def _bo_kpis(cx):
    M = cx.M
    mm = [m for m in M if money_(m)]
    roi = [m["roi"] for m in mm]
    return [[nf(len(mm)), "films avec budget & recettes"], [pct(len(mm) / max(1, len(M))), "couverture financière"],
            [money(med([cx.revenue(m) for m in mm])), "recettes médianes", 1], ["×" + f2(med(roi), 1), "multiplicateur médian"],
            [pct(sum(1 for r in roi if r >= 2.5) / max(1, len(roi))), "films « rentables » (≥ ×2,5)"]]


def _bo_scatter(cx, c, P):
    mm = [m for m in cx.M if money_(m)]
    log = c["scale"] == "log"
    tr = [dict(type="scattergl", mode="markers", name=t["label"], x=[cx.budget(m) for m in M], y=[cx.revenue(m) for m in M],
               text=[hover_film(cx, m) for m in M], hoverinfo="text",
               marker=dict(color=t["color"], size=6, opacity=.7, symbol=symbol(t), line=dict(width=1, color=t["color"])))
          for t, M in by_type(mm)]
    lo, hi = 1e5, max([cx.budget(m) for m in mm] + [1e8])
    tr.append(dict(x=[lo, hi], y=[lo, hi], mode="lines", name="Recettes = budget", line=dict(color=PAL["ink2"], dash="dot", width=1), hoverinfo="skip"))
    tr.append(dict(x=[lo, hi], y=[lo * 2.5, hi * 2.5], mode="lines", name="Seuil ×2,5", line=dict(color=PAL["yellow"], dash="dash", width=1), hoverinfo="skip"))
    F = fig(tr, dict(xaxis=MONEY_AX("Budget") if log else dict(title=dict(text="Budget ($)")),
                     yaxis=MONEY_AX("Recettes mondiales") if log else dict(title=dict(text="Recettes ($)"))))
    x = [lg(cx.budget(m)) for m in mm]
    y = [lg(cx.revenue(m)) for m in mm]
    fit = linfit(x, y)
    return F, corr_text(x, y, "Log-budget", "log-recettes") + (
        f" Élasticité estimée : <b>+10 % de budget ↔ {f2((1.1 ** fit['slope'] - 1) * 100, 1)} % de recettes</b> en moyenne "
        f"(pente log-log = {f2(fit['slope'])}). Association, pas causalité : les gros budgets ont aussi plus de promotion et de salles.")


def _bo_roi(cx, c, P):
    mm = [m for m in cx.M if money_(m)]
    x = [lg(m["roi"]) for m in mm]
    F = fig([dict(type="histogram", x=x, nbinsx=60, marker=dict(color=PAL["cyan"], line=dict(color=PAL["bg"], width=1)),
                  hovertemplate="%{y} films<extra></extra>")],
            dict(xaxis=dict(title=dict(text="Multiplicateur (recettes / budget)"), range=[-1.6, 2.3], **ROI_TICKS),
                 yaxis=dict(title=dict(text="Films")), bargap=0.02,
                 shapes=[dict(type="line", x0=v, x1=v, yref="paper", y0=0, y1=1,
                              line=dict(color=PAL["yellow"] if i else PAL["ink2"], dash="dot", width=1)) for i, v in enumerate([0, lg(2.5)])]))
    below = sum(1 for m in mm if m["roi"] < 1)
    return F, (f'Multiplicateur médian <b class="ac">×{f2(med([m["roi"] for m in mm]), 2)}</b>. <b>{pct(below / len(mm))}</b> des films '
               f"ne remboursent même pas leur budget de production, et {pct(sum(1 for m in mm if m['roi'] >= 10) / len(mm))} le multiplient "
               "par 10 ou plus : la distribution est très asymétrique (d'où l'usage du log et de la médiane).")


def _bo_rank(cx, c, P):
    f = dict(rev=lambda m: cx.revenue(m), profit=lambda m: (cx.revenue(m) - cx.budget(m)) if m["hasMoney"] else None,
             roi=lambda m: m["roi"] if (m.get("budget") or 0) >= 1e6 else None, votes=lambda m: m.get("vote_count"))[c["m"]]
    top = sorted([m for m in cx.M if fin(f(m)) and (c["m"] == "votes" or m["hasMoney"])], key=lambda m: -f(m))[:15][::-1]
    txt = [("×" + f2(f(m), 1)) if c["m"] == "roi" else nf(f(m)) if c["m"] == "votes" else money(f(m)) for m in top]
    F = fig([dict(type="bar", orientation="h", y=[f"{m['title']} ({m['year']})" for m in top], x=[f(m) for m in top],
                  marker=dict(color=[TYP[m["type"]]["color"] for m in top]), text=txt, textposition="outside",
                  textfont=dict(family=MONO, size=10, color=PAL["ink2"]), hovertemplate="%{y}<extra></extra>", cliponaxis=False)],
            dict(margin=dict(l=10, r=60, t=10, b=30), yaxis=dict(automargin=True, tickfont=dict(family=FONT, size=11, color=PAL["ink2"])),
                 xaxis=dict(showticklabels=False)))
    n = {k: sum(1 for m in top if m["type"] == k) for k in TYP}
    return F, (f"Dans ce top 15 : <b>{n['Franchise']}</b> films de franchise, <b>{n['Original']}</b> originaux, "
               f"<b>{n['Adaptation JV']}</b> adaptation(s) de jeu vidéo. Couleur = type de film.")


def _bo_years(cx, c, P):
    mm = [m for m in cx.M if money_(m)]
    ys = years_of(mm)
    g = group_by(mm, lambda m: m["year"])
    v = lambda y: [cx.revenue(m) for m in g.get(y, [])]
    if c["m"] == "sum":
        tr = [dict(type="bar", x=ys, y=[ssum(v(y)) for y in ys], marker=dict(color=PAL["yellow"]), hovertemplate="%{x} : %{y:$.3s}<extra></extra>")]
    else:
        tr = [dict(x=ys, y=[quantile(v(y), .75) for y in ys], mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False),
              dict(x=ys, y=[quantile(v(y), .25) for y in ys], mode="lines", line=dict(width=0), fill="tonexty",
                   fillcolor=hexA(PAL["yellow"], .12), name="IQR", hoverinfo="skip"),
              dict(x=ys, y=[median(v(y)) for y in ys], mode="lines+markers", name="Médiane", line=dict(color=PAL["yellow"], width=2),
                   marker=dict(size=5), hovertemplate="%{x} : %{y:$.3s}<extra>médiane</extra>")]
    F = fig(tr, dict(yaxis=dict(title=dict(text="Recettes ($ constants 2025)" if cx.infl else "Recettes ($ courants)"), tickprefix="$"), showlegend=False))
    pre = med([cx.revenue(m) for m in mm if m["year"] == 2019])
    cov = med([cx.revenue(m) for m in mm if m["year"] == 2020])
    t = (f"Effet COVID : la médiane passe de <b>{money(pre)}</b> (2019) à <b>{money(cov)}</b> (2020), soit {pct(cov / pre - 1)}. "
         if fin(pre) and fin(cov) else "")
    return F, t + "Activez « dollars constants » dans les filtres pour neutraliser l'inflation."


def _bo_corr(cx, c, P):
    V = [("Budget", lambda m: lg(cx.budget(m))), ("Recettes", lambda m: lg(cx.revenue(m))), ("Rentab.", lambda m: lg(m["roi"])),
         ("Note", lambda m: m["vote_average"]), ("Votes", lambda m: lg(m["vote_count"] + 1)), ("Vues Wiki", lgpop),
         ("Durée", lambda m: m["runtime"]), ("Année", lambda m: m["year"])]
    mm = [m for m in cx.M if m["hasMoney"] and m.get("runtime") and m.get("popularity")]
    cols = [[fn(m) for m in mm] for _, fn in V]
    fn = spearman if c["m"] == "spearman" else pearson
    Z = [[fn(a, b) for b in cols] for a in cols]
    names = [v[0] for v in V]
    F = fig([dict(type="heatmap", z=Z, x=names, y=names, zmin=-1, zmax=1, colorscale=DIV, text=[[f2(v) for v in r] for r in Z],
                  texttemplate="%{text}", textfont=dict(family=MONO, size=10, color=PAL["ink"]),
                  hovertemplate="%{y} × %{x} : %{z:.2f}<extra></extra>",
                  colorbar=dict(thickness=8, tickfont=dict(family=MONO, size=9, color=PAL["muted"]), outlinewidth=0))],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=70, r=10, t=10, b=60)))
    best = (0, "", "")
    for i in range(len(V)):
        for j in range(i + 1, len(V)):
            if abs(Z[i][j]) > abs(best[0]):
                best = (Z[i][j], names[i], names[j])
    return F, (f"Association la plus forte : <b>{best[1]} × {best[2]}</b> ({f2(best[0])}). Bleu = négatif, orange = positif. "
               "Spearman est robuste aux valeurs extrêmes, fréquentes au box-office.")


def _bo_quint(cx, c, P):
    mm = [m for m in cx.M if money_(m)]
    b = [cx.budget(m) for m in mm]
    q = [quantile(b, p) for p in (0.2, 0.4, 0.6, 0.8)]
    lab = ["Q1 (plus petits)", "Q2", "Q3", "Q4", "Q5 (plus gros)"]
    cls = lambda m: sum(1 for v in q if cx.budget(m) > v)
    g = [dict(name=lab[i], color=PAL["yellow"] if i == 4 else PAL["cyan"], values=[cx.revenue(m) for m in mm if cls(m) == i]) for i in range(5)]
    F = fig(boxes(g), dict(yaxis=MONEY_AX("Recettes"), showlegend=False))
    roiQ = [med([m["roi"] for m in mm if cls(m) == i]) for i in (0, 4)]
    return F, (f"Les recettes augmentent avec le budget, mais la <b>rentabilité médiane</b> évolue à l'inverse : ×{f2(roiQ[0], 1)} "
               f"pour le 1er quintile contre ×{f2(roiQ[1], 1)} pour le dernier. Les petits budgets sont plus risqués mais peuvent "
               "rapporter proportionnellement davantage.")


MOIS = ["Janv", "Févr", "Mars", "Avr", "Mai", "Juin", "Juil", "Août", "Sept", "Oct", "Nov", "Déc"]


def _bo_month(cx, c, P):
    g = group_by(cx.M, lambda m: m["month"])

    def f(mo):
        a = g.get(mo, [])
        mm = [m for m in a if money_(m)]
        if c["m"] == "n":
            return len(a)
        if c["m"] == "rev":
            return med([cx.revenue(m) for m in mm])
        return sum(1 for m in mm if m["roi"] >= 2.5) / (len(mm) or 1)
    y = [f(mo) for mo in range(1, 13)]
    mx = max(v for v in y if fin(v))
    ht = "%{x} : %{y:.0%}<extra></extra>" if c["m"] == "roi" else "%{x} : %{y:$.3s}<extra></extra>" if c["m"] == "rev" else "%{x} : %{y}<extra></extra>"
    F = fig([dict(type="bar", x=MOIS, y=y, marker=dict(color=[PAL["yellow"] if v == mx else PAL["cyan"] for v in y]), hovertemplate=ht)],
            dict(yaxis=dict(tickformat=".0%") if c["m"] == "roi" else dict(tickprefix="$") if c["m"] == "rev" else {}))
    return F, (f"Mois le plus élevé : <b>{MOIS[y.index(mx)]}</b>. Les studios placent leurs blockbusters l'été et en fin d'année ; "
               "un mois « fort » reflète donc aussi le type de films qui y sortent.")


def _bo_famroi(cx, c, P):
    mm = [m for m in cx.M if money_(m)]
    rows = []
    for f in FAMILIES:
        a = [m for m in mm if m["fam"] == f["key"]]
        rows.append(dict(f=f, n=len(a), v=sum(1 for m in a if m["roi"] >= 2.5) / (len(a) or 1)))
    rows = sorted([r for r in rows if r["n"] >= 5], key=lambda r: r["v"])
    F = fig([dict(type="bar", orientation="h", y=[r["f"]["label"] for r in rows], x=[r["v"] for r in rows],
                  marker=dict(color=[r["f"]["color"] for r in rows]), text=[pct(r["v"]) + "  · n=" + str(r["n"]) for r in rows],
                  textposition="outside", textfont=dict(family=MONO, size=10, color=PAL["ink2"]), cliponaxis=False,
                  hovertemplate="%{y} : %{x:.0%}<extra></extra>")],
            dict(xaxis=dict(tickformat=".0%", range=[0, max(r["v"] for r in rows) * 1.35]), margin=dict(l=10, r=20, t=10, b=30)))
    t = rows[-1]
    return F, (f"<b>{t['f']['label']}</b> en tête avec {pct(t['v'])} de films rentables. L'horreur est historiquement le genre au "
               "meilleur rapport coût / recettes (petits budgets, public fidèle).")


D.append(dict(key="boxoffice", kpis=_bo_kpis, charts=[
    dict(ctrls=[("scale", [("log", "Échelle log"), ("linear", "Échelle linéaire")])], render=_bo_scatter),
    dict(render=_bo_roi),
    dict(ctrls=[("m", [("rev", "Recettes"), ("profit", "Recettes − budget"), ("roi", "Rentabilité (budget ≥ 1 M$)"), ("votes", "Nombre de votes")])], render=_bo_rank),
    dict(ctrls=[("m", [("med", "Médiane + IQR"), ("sum", "Total annuel")])], render=_bo_years),
    dict(ctrls=[("m", [("spearman", "Spearman"), ("pearson", "Pearson")])], render=_bo_corr),
    dict(render=_bo_quint),
    dict(ctrls=[("m", [("rev", "Recettes médianes"), ("n", "Nombre de sorties"), ("roi", "Taux de films ≥ ×2,5")])], render=_bo_month),
    dict(render=_bo_famroi),
]))


# =====================================================================  02 GENRES
def _genre_groups(M, fn=lambda m: m):
    g: dict = {}
    for m in M:
        for x in m["genres"]:
            g.setdefault(x, []).append(fn(m))
    return g


def _ge_kpis(cx):
    M = cx.M
    g = _genre_groups(M)
    arr = [(k, a) for k, a in g.items() if len(a) >= 15]
    top = max(arr, key=lambda r: len(r[1])) if arr else None
    bestN = max(arr, key=lambda r: med([m["vote_average"] for m in r[1]])) if arr else None
    bestR = max(arr, key=lambda r: (lambda v: v if fin(v) else -1e9)(med([m["roi"] for m in r[1] if money_(m)]))) if arr else None
    return [[len(g), "genres distincts"], [top[0] if top else "—", "genre le plus fréquent"],
            [bestN[0] if bestN else "—", "meilleure note médiane", 1], [bestR[0] if bestR else "—", "meilleure rentabilité médiane"]]


def _ge_notes(cx, c, P):
    g = _genre_groups(cx.M, lambda m: m["vote_average"])
    rows = sorted([(k, a) for k, a in g.items() if len(a) >= 10], key=lambda r: -median(r[1]))
    col = lambda k: FAM[fam_of_genre(k)]["color"]
    F = fig([dict(type="box", name=k, y=a, marker=dict(color=col(k)), line=dict(color=col(k), width=1.2), fillcolor=hexA(col(k), .14),
                  boxpoints=False, boxmean=True) for k, a in rows], dict(showlegend=False, yaxis=dict(title=dict(text="Note IMDb"))))
    a, z = rows[0], rows[-1]
    mw = mann_whitney(a[1], z[1])
    return F, (f"<b>{a[0]}</b> obtient la meilleure médiane ({f2(median(a[1]), 1)}), <b>{z[0]}</b> la plus basse ({f2(median(z[1]), 1)}). "
               f"Test de Mann-Whitney entre les deux : {fmt_p(mw['p'])}. Attention : les notes IMDb reflètent les utilisateurs qui votent sur la plateforme.")


def _ge_weight(cx, c, P):
    M = cx.M
    ys = years_of(M)
    g = group_by(M, lambda m: m["year"])
    tot = lambda y: len(g.get(y, [])) or 1
    share = c["m"] == "share"
    tr = [dict(x=ys, y=[sum(1 for m in g.get(y, []) if m["fam"] == f["key"]) / (tot(y) if share else 1) for y in ys],
               name=f["label"], stackgroup="one", mode="lines", line=dict(width=.5, color=f["color"]), fillcolor=hexA(f["color"], .75),
               hovertemplate=f"{f['label']} · %{{x}} : {'%{y:.1%}' if share else '%{y}'}<extra></extra>") for f in FAMILIES]
    F = fig(tr, dict(yaxis=dict(tickformat=".0%", range=[0, 1]) if share else dict(title=dict(text="Films")), legend=dict(orientation="h", y=1.16)))

    def sh(k, a):
        arr = [m for m in M if a <= m["year"] <= a + 4]
        return sum(1 for m in arr if m["fam"] == k) / (len(arr) or 1)
    y0, y1 = ys[0], ys[-1] - 4
    ch = sorted([(f, sh(f["key"], y1) - sh(f["key"], y0)) for f in FAMILIES], key=lambda r: -r[1])
    return F, (f"Plus forte progression entre {y0}–{y0 + 4} et {y1}–{y1 + 4} : <b>{ch[0][0]['label']}</b> "
               f"({'+' if ch[0][1] > 0 else ''}{f2(ch[0][1] * 100, 1)} pts). Plus fort recul : <b>{ch[-1][0]['label']}</b> ({f2(ch[-1][1] * 100, 1)} pts).")


def _ge_heat(cx, c, P):
    M = cx.M
    per = lambda y: y // 5 * 5
    ps = sorted({per(m["year"]) for m in M})

    def f(a):
        if c["m"] == "n":
            return len(a)
        if c["m"] == "note":
            return mean([m["vote_average"] for m in a])
        if c["m"] == "roi":
            return med([m["roi"] for m in a if money_(m)])
        return med([cx.revenue(m) for m in a if money_(m)])
    Z = [[(lambda a: f(a) if len(a) >= 3 else None)([m for m in M if m["fam"] == fm["key"] and per(m["year"]) == p]) for p in ps] for fm in FAMILIES]
    fmt = lambda v: "" if v is None or not fin(v) else money(v) if c["m"] == "rev" else nf(v) if c["m"] == "n" else ("×" + f2(v, 1)) if c["m"] == "roi" else f2(v, 1)
    F = fig([dict(type="heatmap", z=Z, x=[f"{p}–{p + 4}" for p in ps], y=[f["label"] for f in FAMILIES], colorscale=SEQ, hoverongaps=False,
                  text=[[fmt(v) for v in r] for r in Z], texttemplate="%{text}", textfont=dict(family=MONO, size=9.5),
                  hovertemplate="%{y} · %{x} : %{text}<extra></extra>",
                  colorbar=dict(thickness=8, outlinewidth=0, tickfont=dict(family=MONO, size=9, color=PAL["muted"])))],
            dict(margin=dict(l=140, r=10, t=10, b=40)))
    return F, "Plus la case est dorée, plus la valeur est élevée. Cases vides : moins de 3 films."


def _ge_budrev(cx, c, P):
    g = _genre_groups([m for m in cx.M if money_(m)])
    rows = [(k, a) for k, a in g.items() if len(a) >= 8]
    F = fig([dict(type="scatter", mode="markers+text", x=[med([cx.budget(m) for m in a]) for _, a in rows],
                  y=[med([cx.revenue(m) for m in a]) for _, a in rows], text=[k for k, _ in rows], textposition="top center",
                  textfont=dict(size=10.5, color=PAL["ink2"]),
                  marker=dict(size=[len(a) ** .5 * 2.2 for _, a in rows], color=[FAM[fam_of_genre(k)]["color"] for k, _ in rows], opacity=.85,
                              line=dict(color=PAL["bg"], width=2)),
                  hovertemplate="<b>%{text}</b><br>Budget médian %{x:$.3s}<br>Recettes médianes %{y:$.3s}<extra></extra>")],
            dict(xaxis=dict(type="log", title=dict(text="Budget médian"), tickprefix="$"), yaxis=dict(type="log", title=dict(text="Recettes médianes"), tickprefix="$")))
    return F, "Les genres au-dessus de la tendance générale rapportent plus que leur budget ne le laisserait prévoir."


def _ge_cooc(cx, c, P):
    M = cx.M
    cnt: dict = {}
    for m in M:
        for g in m["genres"]:
            cnt[g] = cnt.get(g, 0) + 1
    top = [k for k, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:12]]
    sets = [set(m["genres"]) for m in M]
    Z = [[None if a == b else sum(1 for s in sets if a in s and b in s) for b in top] for a in top]
    F = fig([dict(type="heatmap", z=Z, x=top, y=top, colorscale=SEQ, hoverongaps=False, hovertemplate="%{y} + %{x} : %{z} films<extra></extra>",
                  colorbar=dict(thickness=8, outlinewidth=0, tickfont=dict(family=MONO, size=9, color=PAL["muted"])))],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=100, r=10, t=10, b=80)))
    best = (0, "", "")
    for i in range(len(top)):
        for j in range(i + 1, len(top)):
            if Z[i][j] > best[0]:
                best = (Z[i][j], top[i], top[j])
    return F, f"Association la plus fréquente : <b>{best[1]} + {best[2]}</b> ({best[0]} films)."


def _ge_runtime(cx, c, P):
    M = cx.M
    F = fig([dict(type="violin", name=f["label"].split(" ")[0], y=[m["runtime"] for m in M if m["fam"] == f["key"] and m.get("runtime")],
                  line=dict(color=f["color"], width=1), fillcolor=hexA(f["color"], .25), meanline=dict(visible=True), points=False, spanmode="hard")
             for f in FAMILIES], dict(showlegend=False, yaxis=dict(title=dict(text="Durée (min)"))))
    r = sorted([(f["label"], med([m.get("runtime") for m in M if m["fam"] == f["key"]])) for f in FAMILIES],
               key=lambda x: -(x[1] if fin(x[1]) else -1))
    r = [x for x in r if fin(x[1])]
    return F, (f"Films les plus longs : <b>{r[0][0]}</b> (médiane {nf(r[0][1])} min). Les plus courts : <b>{r[-1][0]}</b> ({nf(r[-1][1])} min).")


D.append(dict(key="genres", kpis=_ge_kpis, charts=[
    dict(render=_ge_notes),
    dict(ctrls=[("m", [("share", "Part (%)"), ("n", "Nombre de films")])], render=_ge_weight),
    dict(ctrls=[("m", [("rev", "Recettes médianes"), ("note", "Note moyenne"), ("roi", "Rentabilité médiane"), ("n", "Nombre de films")])], render=_ge_heat),
    dict(render=_ge_budrev),
    dict(render=_ge_cooc),
    dict(render=_ge_runtime),
]))


# =====================================================================  03 POPULARITÉ
def _po_kpis(cx):
    a = [m for m in cx.M if m.get("popularity")]
    p = [lg(m["popularity"]) for m in a]
    n = [m["vote_average"] for m in a]
    q9 = quantile([m["popularity"] for m in a], .9)
    mn = median(n)
    top = [m for m in a if m["popularity"] >= q9]
    return [["ρ " + f2(spearman(p, n)), "vues Wikipédia × note", 1], ["ρ " + f2(spearman([lg(m["vote_count"]) for m in a], n)), "nb de votes × note"],
            [pct(sum(1 for m in top if m["vote_average"] >= mn) / max(1, len(top))), "top 10 % les plus consultés au-dessus de la note médiane"],
            [f2(mn, 1), "note médiane IMDb"]]


def _po_scatter(cx, c, P):
    a = [m for m in cx.M if m.get("popularity")]
    mp, mn = median([m["popularity"] for m in a]), median([m["vote_average"] for m in a])
    tr = [dict(type="scattergl", mode="markers", name=t["label"], x=[m["popularity"] for m in M], y=[m["vote_average"] for m in M],
               text=[hover_film(cx, m) for m in M], hoverinfo="text", marker=dict(color=t["color"], size=5.5, opacity=.65)) for t, M in by_type(a)]
    q = lambda fx, fy: sum(1 for m in a if fx(m["popularity"]) and fy(m["vote_average"]))
    ann = [dict(xref="paper", yref="paper", x=x, y=y, xanchor="right" if x > .5 else "left", yanchor="top" if y > .5 else "bottom", showarrow=False,
                text=f"{t} · {n}", font=dict(family=MONO, size=10, color=PAL["muted"]))
           for x, y, t, n in [(.98, .98, "CONSULTÉ & APPRÉCIÉ", q(lambda v: v >= mp, lambda v: v >= mn)), (.02, .98, "PÉPITES DISCRÈTES", q(lambda v: v < mp, lambda v: v >= mn)),
                              (.98, .02, "CONSULTÉ MAIS MAL NOTÉ", q(lambda v: v >= mp, lambda v: v < mn)), (.02, .02, "NI L'UN NI L'AUTRE", q(lambda v: v < mp, lambda v: v < mn))]]
    F = fig(tr, dict(xaxis=dict(type="log", title=dict(text="Vues Wikipédia / mois (12 derniers mois, log)")), yaxis=dict(title=dict(text="Note moyenne")),
                     annotations=ann, shapes=[dict(type="line", x0=mp, x1=mp, yref="paper", y0=0, y1=1, line=dict(color=PAL["dim"], dash="dot", width=1)),
                                              dict(type="line", y0=mn, y1=mn, xref="paper", x0=0, x1=1, line=dict(color=PAL["dim"], dash="dot", width=1))]))
    return F, corr_text([m["popularity"] for m in a], [m["vote_average"] for m in a], "Vues Wikipédia", "note IMDb") + \
        " Une corrélation faible signifie que la popularité <b>ne suffit pas</b> à prédire la note : de nombreux films très consultés sont moyennement notés."


def _po_density(cx, c, P):
    a = [m for m in cx.M if m["vote_count"] >= 5]
    F = fig([dict(type="histogram2dcontour", x=[lg(m["vote_count"]) for m in a], y=[m["vote_average"] for m in a], colorscale=SEQ, ncontours=14,
                  contours=dict(coloring="fill", showlines=False), showscale=False, hovertemplate="log votes %{x:.1f} · note %{y:.1f}<extra></extra>")],
            dict(xaxis=dict(title=dict(text="Nombre de votes IMDb"), tickvals=[4, 4.5, 5, 5.5, 6, 6.5], ticktext=["10k", "30k", "100k", "300k", "1M", "3M"]),
                 yaxis=dict(title=dict(text="Note"))))
    return F, corr_text([m["vote_count"] for m in a], [m["vote_average"] for m in a], "Nombre de votes", "note") + \
        " Les films qui recueillent beaucoup de votes ont des notes moins dispersées."


def _po_decile(cx, c, P):
    a = [m for m in cx.M if m.get("popularity")]
    qs = [quantile([m["popularity"] for m in a], i / 10) for i in range(1, 10)]
    dec = lambda m: sum(1 for q in qs if m["popularity"] > q)
    g = [[m["vote_average"] for m in a if dec(m) == d] for d in range(10)]
    F = fig([dict(x=[f"D{i + 1}" for i in range(10)], y=[mean(v) for v in g], error_y=dict(type="data", array=[std(v) for v in g], color=PAL["dim"], thickness=1, width=3),
                  mode="lines+markers", line=dict(color=PAL["yellow"], width=2), marker=dict(size=7), hovertemplate="%{x} : %{y:.2f}<extra></extra>")],
            dict(yaxis=dict(title=dict(text="Note moyenne"))))
    return F, (f"Note moyenne du décile le moins populaire : <b>{f2(mean(g[0]))}</b> ; du plus populaire : <b>{f2(mean(g[9]))}</b>. "
               "Les barres montrent une forte dispersion à l'intérieur de chaque décile.")


def _po_types(cx, c, P):
    M = cx.M
    F = fig([dict(type="histogram", name=t["label"], x=[m["vote_average"] for m in M if m["type"] == t["key"] and m["vote_count"] >= 10],
                  histnorm="probability density", opacity=.55, marker=dict(color=t["color"]), xbins=dict(size=.2)) for t in TYPES],
            dict(barmode="overlay", xaxis=dict(title=dict(text="Note")), yaxis=dict(title=dict(text="Densité"))))
    return F, " · ".join(f"{t['label']} : médiane <b>{f2(med([m['vote_average'] for m in M if m['type'] == t['key']]), 1)}</b>" for t in TYPES)


def _po_extremes(cx, c, P):
    a = [m for m in cx.M if m.get("popularity")]
    mn = median([m["vote_average"] for m in a])
    r1 = sorted([m for m in a if m["vote_average"] < mn - .4], key=lambda m: -m["popularity"])[:10]
    r2 = sorted([m for m in a if m["vote_average"] >= 7], key=lambda m: m["popularity"])[:10]

    def tbl(rows, t):
        body = "".join(f'<tr class="click"><td>{film_a(m)} <small style="color:var(--dim)">{m["year"]}</small></td>'
                       f'<td class="num">{nf(m["popularity"])}</td><td class="num">{f2(m["vote_average"], 1)}</td></tr>' for m in rows)
        return (f'<div><div class="lh" style="margin:6px 0">{t}</div><table class="tbl"><tr><th>Film</th><th class="num">Vues Wiki / mois</th>'
                f'<th class="num">Note</th></tr>{body}</table></div>')
    return (f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">{tbl(r1, "Très consultés mais mal notés")}'
            f'{tbl(r2, "Pépites peu consultées (note ≥ 7)")}</div>'), "Cliquez sur un film pour ouvrir sa fiche (son fauteuil dans la salle)."


D.append(dict(key="popularity", kpis=_po_kpis, charts=[
    dict(render=_po_scatter), dict(render=_po_density), dict(render=_po_decile), dict(render=_po_types), dict(render=_po_extremes)]))


# =====================================================================  04 FRANCHISES
from .core import ALL, BASE  # noqa: E402
from urllib.parse import quote  # noqa: E402


def _fr_kpis(cx):
    M = cx.M
    fr = [m for m in M if m.get("collection")]
    mm = [m for m in M if money_(m)]
    frm = [m for m in mm if m.get("collection")]
    orr = [m for m in mm if not m.get("collection")]
    return [[pct(len(fr) / max(1, len(M))), "des films sont des franchises"],
            [pct(ssum([cx.revenue(m) for m in frm]) / (ssum([cx.revenue(m) for m in mm]) or 1)), "des recettes", 1],
            ["×" + f2(med([cx.revenue(m) for m in frm]) / med([cx.revenue(m) for m in orr]), 1), "recettes médianes vs films hors franchise"],
            [len({m["collection"] for m in fr}), "franchises distinctes"]]


def _fr_time(cx, c, P):
    M = cx.M
    ys = years_of(M)
    g = group_by(M, lambda m: m["year"])
    s1 = [sum(1 for m in g.get(y, []) if m.get("collection")) / (len(g.get(y, [])) or 1) for y in ys]
    s2 = []
    for y in ys:
        a = [m for m in g.get(y, []) if money_(m)]
        s2.append(ssum([cx.revenue(m) for m in a if m.get("collection")]) / (ssum([cx.revenue(m) for m in a]) or 1))
    F = fig([dict(x=ys, y=s2, name="Part des recettes", mode="lines+markers", line=dict(color=PAL["yellow"], width=2), marker=dict(size=5),
                  hovertemplate="%{x} : %{y:.0%}<extra>recettes</extra>"),
             dict(x=ys, y=s1, name="Part des sorties", mode="lines+markers", line=dict(color=PAL["cyan"], width=2), marker=dict(size=5),
                  hovertemplate="%{x} : %{y:.0%}<extra>sorties</extra>")], dict(yaxis=dict(tickformat=".0%", rangemode="tozero")))
    fit = linfit(ys, s2)
    return F, ("Les franchises captent une part des recettes bien supérieure à leur part des sorties. Tendance de la part des recettes : "
               f"<b>{'+' if fit['slope'] > 0 else ''}{f2(fit['slope'] * 1000, 1)} pts par décennie</b>.")


def _fr_tree(cx, c, P):
    g = group_by([m for m in cx.M if m.get("collection") and m["hasMoney"]], lambda m: m["collection"])
    g = sorted([dict(k=k, rev=ssum([cx.revenue(m) for m in a]), note=mean([m["vote_average"] for m in a]), n=len(a)) for k, a in g.items()],
               key=lambda r: -r["rev"])[:30]
    F = fig([dict(type="treemap", labels=[r["k"] for r in g], parents=["" for _ in g], values=[r["rev"] for r in g],
                  marker=dict(colors=[r["note"] for r in g], colorscale=SEQ, line=dict(color=PAL["bg"], width=2),
                              colorbar=dict(thickness=8, outlinewidth=0, tickfont=dict(family=MONO, size=9, color=PAL["muted"]))),
                  text=[f"{r['n']} films · {money(r['rev'])} · note {f2(r['note'], 1)}" for r in g], textinfo="label+text",
                  hovertemplate="<b>%{label}</b><br>%{text}<extra></extra>", textfont=dict(family=FONT, color=PAL["ink"]))],
            dict(margin=dict(l=0, r=0, t=0, b=0)))
    return F, (f"<b>{esc(g[0]['k'])}</b> domine avec {money(g[0]['rev'])} cumulés sur {g[0]['n']} films." if g
               else "Aucune franchise avec données financières dans la sélection.")


def _metric_fn(cx, k):
    return dict(rev=lambda m: cx.revenue(m) if m["hasMoney"] else None, roi=lambda m: m["roi"], note=lambda m: m["vote_average"],
                pop=lambda m: m.get("popularity"))[k]


def _fr_vs(cx, c, P):
    M = cx.M
    f = _metric_fn(cx, c["m"])
    g = [dict(name=n, color=col, values=[v for v in (f(m) for m in M if m["type"] == n) if fin(v)])
         for n, col in (("Original", PAL["cyan"]), ("Franchise", PAL["yellow"]), ("Adaptation JV", PAL["orange"]))]
    ya = MONEY_AX("Recettes") if c["m"] == "rev" else dict(type="log") if c["m"] in ("roi", "pop") else dict(title=dict(text="Note"))
    F = fig(boxes(g), dict(showlegend=False, yaxis=ya))
    mw = mann_whitney(g[1]["values"], g[0]["values"])
    fm = (lambda v: money(v)) if c["m"] == "rev" else (lambda v: f2(v))
    return F, (f"Médiane franchise <b>{fm(med(g[1]['values']))}</b> vs original <b>{fm(med(g[0]['values']))}</b>. "
               f"Mann-Whitney : {fmt_p(mw['p'])}, taille d'effet r = {f2(mw['effect'])}.")


def _fr_sequel(cx, c, P):
    inM = {m["id"] for m in cx.M}
    g = group_by([m for m in ALL if m.get("collection")], lambda m: m["collection"])
    pts = [[] for _ in range(6)]
    for a in g.values():
        a = sorted(a, key=lambda m: m["date"])
        base = cx.revenue(a[0]) if a[0]["hasMoney"] else None
        for i, m in enumerate(a[:6]):
            if m["id"] not in inM:
                continue
            if c["m"] == "note":
                pts[i].append(m["vote_average"])
            elif base and m["hasMoney"]:
                pts[i].append(cx.revenue(m) / base * 100)
    F = fig([dict(x=[f"Ép. {i}" for i in range(1, 7)], y=[med(p) for p in pts], mode="lines+markers+text", text=[f"n={len(p)}" for p in pts],
                  textposition="top center", textfont=dict(family=MONO, size=9, color=PAL["dim"]), line=dict(color=PAL["yellow"], width=2),
                  marker=dict(size=8), hovertemplate="%{x} : %{y:.1f}<extra></extra>")],
            dict(yaxis=dict(title=dict(text="Note médiane" if c["m"] == "note" else "Recettes (épisode 1 = 100)"))))
    if c["m"] == "note":
        return F, f"Note médiane : {f2(med(pts[0]), 1)} pour le premier épisode, {f2(med(pts[2]), 1)} pour le troisième."
    return F, f"Indice médian du 2e épisode : <b>{nf(med(pts[1]))}</b>. Au-delà de 100, la suite rapporte plus que l'original."


VG_TAG = '<span class="sig y">JEU VIDÉO</span>'


def _fr_table(cx, c, P):
    g = group_by([m for m in cx.M if m.get("collection")], lambda m: m["collection"])
    rows = sorted([dict(k=k, n=len(a), rev=ssum([cx.revenue(m) for m in a if money_(m)]), note=mean([m["vote_average"] for m in a]),
                        y0=min(m["year"] for m in a), y1=max(m["year"] for m in a), vg=any(m.get("is_vg") for m in a)) for k, a in g.items()],
                  key=lambda r: -r["rev"])
    body = "".join(f'<tr class="click"><td><a class="flink" href="{BASE}salle?q={quote(r["k"])}">{esc(r["k"])}</a></td><td class="num">{r["n"]}</td>'
                   f'<td class="num">{money(r["rev"])}</td><td class="num">{f2(r["note"], 1)}</td><td>{r["y0"]}–{r["y1"]}</td>'
                   f'<td>{VG_TAG if r["vg"] else ""}</td></tr>' for r in rows)
    return (f'<div class="tblwrap"><table class="tbl"><tr><th>Franchise</th><th class="num">Films</th><th class="num">Recettes cumulées</th>'
            f'<th class="num">Note moy.</th><th>Période</th><th>Origine</th></tr>{body}</table></div>'), f"{len(rows)} franchises dans la sélection."


D.append(dict(key="franchises", kpis=_fr_kpis, charts=[
    dict(render=_fr_time), dict(render=_fr_tree),
    dict(ctrls=[("m", [("rev", "Recettes"), ("roi", "Rentabilité"), ("note", "Note IMDb"), ("pop", "Vues Wikipédia")])], render=_fr_vs),
    dict(ctrls=[("m", [("rev", "Recettes (indice)"), ("note", "Note médiane")])], render=_fr_sequel),
    dict(render=_fr_table)]))
