"""Dossiers « méthodes du cours » (exploration, réseau, carte des films, le projet), cartes du streaming
et interprétations ajoutées aux profils et à la régression (port de site/js/methodes.js)."""
from __future__ import annotations

import math

from .core import AN, ALL, BY_ID, FAM, PAL, MONO, CLUSTER_COLORS, BASE, fig, nf, pct, esc
from .dossiers_c import CL

D: list[dict] = []


def f2(v, d=2):
    return f"{float(v):.{d}f}".replace(".", ",") if v is not None and math.isfinite(float(v)) else "—"


def pfmt(p):
    return "p < 0,001" if p < 1e-3 else "p = " + f2(p, 3)


def COM(i):
    return CLUSTER_COLORS[int(i) % len(CLUSTER_COLORS)]


def tbl(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tblwrap"><table class="tbl"><tr>{h}</tr>{b}</table></div>'


def dot(col):
    return f'<i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{col}"></i>'


# ================================================================ EXPLORATION (TP Introduction)
EX = AN["exploration"]
VK = list(EX["vars"])


def _lg(v):
    return math.log10(v) if v and v > 0 else None


RAWF = dict(year=lambda m: m["year"], runtime=lambda m: m["runtime"] if m.get("runtime") and 40 <= m["runtime"] <= 300 else None,
            vote_average=lambda m: m["vote_average"], log_votes=lambda m: _lg(m["vote_count"]),
            log_popularity=lambda m: math.log10(max(m["popularity"], 1)) if m.get("popularity") else None,
            log_budget=lambda m: _lg(m["budget"]) if (m.get("budget") or 0) >= 1000 else None,
            log_revenue=lambda m: _lg(m["revenue"]) if (m.get("revenue") or 0) >= 1000 else None,
            log_roi=lambda m: _lg(m["revenue"] / m["budget"]) if (m.get("budget") or 0) >= 1000 and (m.get("revenue") or 0) >= 1000 else None)
VOPTS = [(k, EX["vars"][k]) for k in VK]


def _ex_kpis(cx):
    return [[nf(len(ALL)), "films"], [len(VK), "variables étudiées"],
            [f"{sum(1 for v in VK if all(s['p'] < 0.05 for s in EX['shapiro'][v].values()))}/{len(VK)}", "non normales (Shapiro)", 1]]


def _ex_clean(cx, c, P):
    return tbl(["Variable", "Type", "Manquants bruts", "Après nettoyage", "% manquants"],
               [[r["Variable"], r["Type"], nf(r["Manquants bruts"]), nf(r["Manquants après nettoyage"]), f2(r["% manquants"], 1) + " %"] for r in EX["cleaning"]]) + \
        '<p class="sub">Durées &lt; 40 ou &gt; 300 min et montants &lt; 1 000 $ remplacés par NaN (erreurs de saisie Wikidata) ; montants et compteurs passés en log10 car très asymétriques.</p>', ""


def _ex_normal(cx, c, P):
    v = c.get("v") or "log_revenue"
    nb = int(c.get("b") or 40)
    x = [z for z in (RAWF[v](m) for m in ALL) if z is not None and math.isfinite(z)]
    F = fig([dict(type="histogram", x=x, nbinsx=nb, histnorm="probability density", name="Données", marker=dict(color=PAL["yellow"]), opacity=.75),
             dict(type="histogram", x=EX["normal"][v], nbinsx=nb, histnorm="probability density", name="Loi normale simulée", marker=dict(color=PAL["cyan"]), opacity=.45)],
            dict(barmode="overlay", xaxis=dict(title=dict(text=EX["vars"][v])), legend=dict(orientation="h", y=1.12)))
    s, d = EX["shapiro"][v]["Tous"], EX["describe"][v]
    return F, (f"Moyenne {f2(d['mean'])}, médiane {f2(d['50%'])}, écart-type {f2(d['std'])}, min {f2(d['min'])}, max {f2(d['max'])}. "
               f"Shapiro-Wilk : W = {f2(s['W'], 3)}, {pfmt(s['p'])} (n = {nf(s['n'])}) → "
               f"{'normalité rejetée au seuil de 5 %' if s['p'] < 0.05 else 'normalité non rejetée'}.")


def _ex_shapiro(cx, c, P):
    G = list(EX["shapiro"][VK[0]])

    def cell(v, g):
        s = EX["shapiro"][v].get(g)
        if not s:
            return "—"
        return f'<span style="color:{PAL["orange"] if s["p"] < 0.05 else PAL["cyan"]}">{"&lt; 0,001" if s["p"] < 1e-3 else f2(s["p"], 3)}</span>'
    return tbl(["Variable"] + G, [[EX["vars"][v]] + [cell(v, g) for g in G] for v in VK]), \
        ("Même après passage en log, aucune variable n'est normale. Attention : sur plusieurs milliers de valeurs, le test rejette pour des écarts minimes. "
         "On privilégie donc Spearman et les tests non paramétriques.")


def _ex_corr(cx, c, P):
    m = c.get("m") or "spearman"
    Z, PV, NN = EX["corr"][m], EX["corr_p"][m], EX["corr_n"]
    L = [EX["vars"][v] for v in VK]
    txt = [["1" if i == j else f2(v) + ("<br>ns" if PV[i][j] >= 0.05 else "") for j, v in enumerate(r)] for i, r in enumerate(Z)]
    cd = [[["—" if i == j else pfmt(PV[i][j]), nf(NN[i][j])] for j in range(len(r))] for i, r in enumerate(Z)]
    F = fig([dict(type="heatmap", z=Z, x=L, y=L, zmin=-1, zmax=1, zmid=0, colorscale=[[0, "#4f9dff"], [0.5, "#2a1519"], [1, "#ff8a3d"]], text=txt, customdata=cd,
                  texttemplate="%{text}", textfont=dict(family=MONO, size=10), showscale=False,
                  hovertemplate="%{y} × %{x}<br>coefficient %{z:.2f}<br>%{customdata[0]} · n = %{customdata[1]}<extra></extra>")],
            dict(yaxis=dict(autorange="reversed"), margin=dict(l=190, r=10, t=10, b=120)))
    Pp, Ss = EX["corr"]["pearson"], EX["corr"]["spearman"]
    best = None
    ns = []
    for i in range(len(VK)):
        for j in range(i + 1, len(VK)):
            d = abs(Pp[i][j] - Ss[i][j])
            if best is None or d > best[0]:
                best = (d, i, j)
            if PV[i][j] >= 0.05:
                ns.append(f"{L[i]} × {L[j]}")
    nst = " ; ".join(ns[:4]) + ("…" if len(ns) > 4 else "") if ns else "aucune paire"
    return F, (f"« ns » = non significatif (p ≥ 0,05) : {nst}. Toutes les autres corrélations sont significatives, mais <b>significatif ne veut pas dire fort</b> : "
               f"avec des milliers de films, une corrélation de 0,05 peut avoir p &lt; 0,05. Plus grand écart Pearson / Spearman : <b>{L[best[1]]} × {L[best[2]]}</b> "
               f"({f2(Pp[best[1]][best[2]])} contre {f2(Ss[best[1]][best[2]])}) : relation monotone mais non linéaire, ou présence de valeurs extrêmes.")


PVALUE_HTML = """<div class="prose"><h3>La p-value</h3><p>Un test part d'une hypothèse « nulle » (H0) : par exemple « il n'y a aucune association entre budget et note ». La <b>p-value</b> est la probabilité d'observer un résultat au moins aussi marqué que le nôtre <i>si H0 était vraie</i>. Si p &lt; 0,05, on rejette H0 au seuil de 5 % : le résultat est dit <b>significatif</b>.</p>
<ul><li>Une p-value ne mesure pas la <b>force</b> d'un effet : avec 5 879 films, même une corrélation très faible devient significative. On regarde donc toujours le coefficient (ρ, r) en plus de p.</li>
<li>Une p-value élevée ne prouve pas l'absence d'effet : elle dit seulement que les données ne permettent pas de conclure.</li>
<li>Exemples sur nos données : budget × note, ρ = −0,04 et p = 0,14 (non significatif) ; budget × recettes, ρ = 0,79 et p &lt; 0,001 (forte et significative).</li></ul>
<h3>Corrélation ≠ causalité</h3><p>Une corrélation dit que deux variables varient ensemble, pas que l'une provoque l'autre. Trois pièges :</p>
<ul><li><b>Facteur de confusion</b> : un gros budget s'accompagne souvent d'un gros budget marketing et d'une sortie mondiale. Ce sont peut-être eux qui font les recettes.</li>
<li><b>Causalité inverse</b> : un film qui marche attire des vues Wikipédia, autant que les vues l'aident à marcher.</li>
<li><b>Biais de sélection</b> : nous n'avons que des films avec au moins 20 000 votes IMDb, et des budgets connus surtout pour les grosses productions.</li></ul>
<p>Établir une causalité demanderait une expérience contrôlée ou une méthode causale dédiée, hors du cadre de ce projet. Toutes nos conclusions sont donc des <b>associations</b>.</p></div>"""


def _ex_checks(cx, c, P):
    return tbl(["Score", "Notre fonction", "pandas / numpy"], [[r[0], f2(r[1], 6), f2(r[2], 6)] for r in EX["checks"]]), \
        "Résultats identiques : nos fonctions sont correctes."


def _ex_describe(cx, c, P):
    stt = ["count", "mean", "std", "min", "5%", "25%", "50%", "75%", "95%", "max"]
    return tbl(["Variable"] + stt, [[EX["vars"][v]] + [nf(EX["describe"][v][s]) if s == "count" else f2(EX["describe"][v][s]) for s in stt] for v in VK]), ""


D.append(dict(key="exploration", kpis=_ex_kpis, charts=[
    dict(render=_ex_clean),
    dict(ctrls=[("v", VOPTS), ("b", [("40", "40 classes"), ("15", "15 classes"), ("100", "100 classes")])], render=_ex_normal),
    dict(render=_ex_shapiro),
    dict(ctrls=[("m", [("spearman", "Spearman (rangs)"), ("pearson", "Pearson (linéaire)")])], render=_ex_corr),
    dict(render=lambda cx, c, P: (PVALUE_HTML, "")),
    dict(render=_ex_checks), dict(render=_ex_describe)]))


# ================================================================ RÉSEAU (TP Networks : Gephi + networkx)
NW = AN["network"]
ST = NW["stats"]


def comm_top(res, n=6):
    part = NW["louvain"][res]["part"]
    groups: dict = {}
    for i, nd in enumerate(NW["nodes"]):
        groups.setdefault(part[i], []).append(nd)
    return [(c, len(a), [x["id"] for x in sorted(a, key=lambda x: -x["deg"])[:n]]) for c, a in sorted(groups.items(), key=lambda kv: -len(kv[1]))]


def _nw_kpis(cx):
    return [[nf(ST["Nœuds"]), "acteurs"], [nf(ST["Liens"]), "liens"], [f2(ST["Distance moyenne (LCC)"], 1), "distance moyenne", 1],
            [f2(ST["Transitivité (clustering)"], 3), "transitivité"], [NW["louvain"]["1.0"]["n"], "communautés (Louvain)"]]


MET = dict(deg="le nombre de partenaires d'affiche", btw="la part des plus courts chemins qui passent par l'acteur (rôle de pont)",
           clo="la proximité moyenne avec tous les autres acteurs (position au cœur du réseau)", pr="l'importance de l'acteur, pondérée par celle de ses partenaires",
           cc="la part des partenaires d'un acteur qui ont aussi joué ensemble")


def _nw_graph(cx, c, P):
    col = c.get("col") or "1.0"
    N = NW["nodes"]
    ex, ey = [], []
    for e in NW["edges"]:
        a, b = e[0], e[1]
        ex += [N[a]["x"], N[b]["x"], None]
        ey += [N[a]["y"], N[b]["y"], None]
    isC = "." in col
    color = [COM(p) for p in NW["louvain"][col]["part"]] if isC else [n[col] for n in N]
    marker = dict(size=[3 + math.sqrt(n["deg"]) * 1.3 for n in N], color=color, line=dict(width=0))
    if not isC:
        marker.update(colorscale=[[0, "#3a1d22"], [0.5, "#b8862e"], [1, "#f5d78e"]], showscale=True, colorbar=dict(thickness=8, outlinewidth=0))
    text = [f"<b>{esc(n['id'])}</b><br>{n['films']} films · degré {n['deg']}" + (f" · communauté {NW['louvain'][col]['part'][i]}" if isC else "") for i, n in enumerate(N)]
    F = fig([dict(type="scattergl", x=ex, y=ey, mode="lines", line=dict(color="rgba(160,120,120,.18)", width=.5), hoverinfo="skip"),
             dict(type="scattergl", x=[n["x"] for n in N], y=[n["y"] for n in N], mode="markers", text=text, hoverinfo="text", marker=marker)],
            dict(showlegend=False, xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"), margin=dict(l=0, r=0, t=0, b=0)))
    if isC:
        L = NW["louvain"][col]
        return F, (f'Louvain (résolution {col.replace(".", ",")}) : <b class="ac">{L["n"]}</b> communautés, modularité {f2(L["modularity"], 3)}. '
                   "Une résolution plus élevée découpe le réseau en communautés plus petites.")
    top = ", ".join(esc(n["id"]) for n in sorted(N, key=lambda n: -n[col])[:3])
    return F, f"Couleur claire = valeur élevée. Cette métrique mesure {MET[col]}. En tête : <b>{top}</b>."


def _nw_props(cx, c, P):
    rows = [[k, f2(v, 4) if isinstance(v, float) and not float(v).is_integer() else nf(v)] for k, v in ST.items()]
    ratio = ST["Transitivité (clustering)"] / ST["Transitivité graphe aléatoire"]
    return tbl(["Mesure", "Valeur"], rows), (
        f'La transitivité est <b class="ac">{f2(ratio, 1)} fois</b> celle d\'un graphe aléatoire, pour une distance moyenne comparable '
        f"({f2(ST['Distance moyenne (LCC)'], 2)} contre {f2(ST['Distance moyenne graphe aléatoire'], 2)}) : c'est la signature d'un <b>petit monde</b>. "
        "La distance moyenne et le diamètre sont calculés sur la plus grande composante, car ils ne sont pas définis sur un graphe non connexe.")


def _nw_deg(cx, c, P):
    cnt: dict = {}
    for n in NW["nodes"]:
        cnt[n["deg"]] = cnt.get(n["deg"], 0) + 1
    xs = sorted(cnt)
    F = fig([dict(x=xs, y=[cnt[x] for x in xs], mode="markers", marker=dict(color=PAL["yellow"], size=6), hovertemplate="degré %{x} : %{y} acteurs<extra></extra>")],
            dict(xaxis=dict(type="log", title=dict(text="Degré")), yaxis=dict(type="log", title=dict(text="Nombre d'acteurs"))))
    mean = sum(n["deg"] for n in NW["nodes"]) / len(NW["nodes"])
    return F, f"Degré moyen {f2(mean, 1)}. Distribution très hétérogène : beaucoup d'acteurs ont peu de partenaires, quelques « hubs » en ont plus de 60."


def _nw_central(cx, c, P):
    m = c.get("m") or "deg"
    s = sorted(NW["nodes"], key=lambda n: -n[m])
    H = ["Acteur", "Films", "Degré", "Intermédiarité", "Proximité", "PageRank", "Clustering"]
    row = lambda n: [esc(n["id"]), nf(n["films"]), n["deg"], f2(n["btw"], 4), f2(n["clo"], 3), f2(n["pr"], 4), f2(n["cc"], 2)]
    degs = sorted(n["deg"] for n in NW["nodes"])
    med_deg = degs[len(degs) // 2]
    bridge = max([n for n in NW["nodes"] if n["deg"] <= med_deg], key=lambda n: n["btw"])
    return (f"<h4>Les plus élevés</h4>{tbl(H, [row(n) for n in s[:20]])}<h4>Les plus faibles</h4>{tbl(H, [row(n) for n in s[-20:][::-1]])}"), (
        f"Les métriques ne disent pas la même chose. Exemple : <b>{esc(bridge['id'])}</b> n'a que {bridge['deg']} partenaires (degré inférieur ou égal à la médiane) "
        f"mais une intermédiarité élevée ({f2(bridge['btw'], 4)}) : il fait le <b>pont</b> entre des groupes qui, sinon, seraient éloignés. À l'inverse, un clustering "
        "local élevé signale un acteur dont les partenaires jouent tous ensemble (un « clan »).")


def _nw_comm(cx, c, P):
    r = c.get("r") or "1.0"
    return tbl(["", "Taille", "Acteurs principaux"], [[dot(COM(k)), n, ", ".join(esc(x) for x in a)] for k, n, a in comm_top(r)[:12]]), \
        f"Modularité {f2(NW['louvain'][r]['modularity'], 3)}. Voir la carte suivante pour le profil de chaque communauté (langue, genre, note)."


def _nw_nulls(cx, c, P):
    Nl = NW["nulls"]
    row = lambda lab, k: [lab, f2(Nl["T"], 4), f"{f2(Nl[k]['T'], 4)} ± {f2(Nl[k]['T_sd'], 4)}", f"z = {f2(Nl[k]['zT'], 0)}", f2(Nl["Q"], 3),
                          f"{f2(Nl[k]['Q'], 3)} ± {f2(Nl[k]['Q_sd'], 3)}", f"z = {f2(Nl[k]['zQ'], 0)}"]
    return tbl(["Modèle nul", "Transitivité réelle", "Transitivité du modèle", "Écart", "Modularité réelle", "Modularité du modèle", "Écart"],
               [row(f"Graphe aléatoire ({Nl['er']['n']} tirages)", "er"), row(f"Degrés conservés ({Nl['deg']['n']} tirages)", "deg")]), (
        "Le z (écart en nombre d'écarts-types) dépasse largement 3 : ni le petit monde ni les communautés ne sont dus au hasard. Même quand on garde exactement "
        f"le nombre de partenaires de chaque acteur, la transitivité reste {f2(Nl['T'] / Nl['deg']['T'], 1)} fois plus faible que dans le vrai réseau : les acteurs "
        "tournent réellement en <b>cercles</b>, ce n'est pas seulement un effet des stars très connectées. La modularité, elle, reste modeste "
        f"({f2(Nl['Q'], 2)}) : les communautés existent, mais se recouvrent beaucoup.")


def _nw_success(cx, c, P):
    y = c.get("y") or "rev"
    S2, N = NW["success"], NW["nodes"]
    vals = S2["rev"] if y == "rev" else S2["note"]
    idx = [i for i in range(len(N)) if vals[i] is not None]
    F = fig([dict(type="scattergl", mode="markers", x=[N[i]["deg"] for i in idx], y=[vals[i] for i in idx], text=[f"<b>{esc(N[i]['id'])}</b><br>degré {N[i]['deg']}" for i in idx],
                  hoverinfo="text+y", marker=dict(size=5, color=PAL["yellow"], opacity=.55))],
            dict(xaxis=dict(title=dict(text="Degré (nombre de partenaires)")),
                 yaxis=dict(type="log", title=dict(text="Recettes médianes (M$)")) if y == "rev" else dict(title=dict(text="Note médiane"))))
    if y == "rev":
        return F, (f'ρ de Spearman = <b class="ac">{f2(S2["rho_rev"], 2)}</b> ({pfmt(S2["p_rev"])}, {nf(S2["n_rev"])} acteurs) : '
                   "les acteurs les plus connectés jouent dans des films qui rapportent davantage.")
    return F, (f'ρ de Spearman = <b class="ac">{f2(S2["rho_note"], 2)}</b> ({pfmt(S2["p_note"])}) : <b>non significatif</b>. '
               "Être très connecté ne va pas avec des films mieux notés.")


def _nw_who(cx, c, P):
    LG = dict(en="anglais", hi="hindi", tr="turc", fr="français")
    rows = [[dot(COM(cc["c"])), cc["acteurs"], ", ".join(esc(x) for x in cc["top"]), f"{LG.get(cc['langue'], cc['langue'])} ({pct(cc['part_langue'])})",
             f"{esc(cc['genre'])} ({pct(cc['part_genre'])})", f2(cc["note"], 1), (nf(cc["recettes"]) + " M$") if cc.get("recettes") is not None else "—"]
            for cc in NW["communities"]]
    hi = next(cc for cc in NW["communities"] if cc["langue"] == "hi")
    return tbl(["", "Acteurs", "Acteurs les plus connectés", "Langue principale", "Genre principal", "Note méd.", "Recettes méd."], rows), (
        f"<b>Interprétation.</b> Une seule communauté se distingue nettement par la culture : le <b>cinéma indien</b> ({pct(hi['part_langue'])} de films en hindi, "
        f"note médiane {f2(hi['note'], 1)}). Toutes les autres sont anglophones à plus de 80 % et mélangent action et comédie : ce ne sont pas des « genres », mais des "
        "<b>cercles d'acteurs qui tournent souvent ensemble</b> (même génération, mêmes studios, mêmes franchises). La note médiane diffère entre communautés "
        f"(test de Kruskal-Wallis, {pfmt(NW['kruskal_note']['p'])}), surtout à cause de la communauté indienne.")


D.append(dict(key="reseau", kpis=_nw_kpis, charts=[
    dict(ctrls=[("col", [("1.0", "Communautés (résolution 1)"), ("0.5", "Communautés (résolution 0,5)"), ("2.0", "Communautés (résolution 2)"), ("deg", "Degré"),
                         ("btw", "Intermédiarité (betweenness)"), ("clo", "Proximité (closeness)"), ("pr", "PageRank"), ("cc", "Clustering local")])], render=_nw_graph),
    dict(render=_nw_props), dict(render=_nw_deg),
    dict(ctrls=[("m", [("deg", "Degré"), ("btw", "Intermédiarité"), ("clo", "Proximité"), ("pr", "PageRank"), ("cc", "Clustering local")])], render=_nw_central),
    dict(ctrls=[("r", [("1.0", "Résolution 1"), ("0.5", "Résolution 0,5"), ("2.0", "Résolution 2")])], render=_nw_comm),
    dict(render=_nw_nulls),
    dict(ctrls=[("y", [("rev", "Recettes médianes de ses films"), ("note", "Note médiane de ses films")])], render=_nw_success),
    dict(render=_nw_who)]))


# ================================================================ TRANSFORMATIONS (TP Other data types)
TR = AN["transfo"]


def _tr_kpis(cx):
    v = TR["check"]["variance expliquée (sklearn)"]
    return [[nf(TR["shape"][0]), "films"], [TR["shape"][1], "attributs"], [pct(v[0] + v[1], 1), "variance (ACP, 2 axes)", 1]]


def _tr_map(cx, c, P):
    m = c.get("m") or "tsne30"
    X, Y = TR["maps"][m]
    films = [BY_ID.get(i) for i in TR["films"]]
    fams = list(dict.fromkeys(f["fam"] for f in films if f))
    tr = []
    for fk in fams:
        idx = [i for i, f in enumerate(films) if f and f["fam"] == fk]
        tr.append(dict(type="scattergl", mode="markers", name=FAM[fk]["label"] if fk in FAM else fk, x=[X[i] for i in idx], y=[Y[i] for i in idx],
                       text=[f"<b>{esc(films[i]['title'])}</b> ({films[i]['year']})<br>{esc(films[i].get('director') or '')}" for i in idx], hoverinfo="text",
                       marker=dict(size=5, opacity=.8, color=FAM[fk]["color"] if fk in FAM else PAL["muted"])))
    F = fig(tr, dict(xaxis=dict(visible=False), yaxis=dict(visible=False), margin=dict(l=0, r=0, t=10, b=0)))
    if m == "pca":
        return F, "L'ACP est linéaire et garde la variance globale : les films se superposent, car 2 axes n'expliquent qu'une faible part de l'information."
    return F, ("t-SNE préserve les voisinages locaux : les films qui partagent genres et casting forment des îlots. Les distances entre îlots ne sont pas "
               "interprétables. Une perplexité plus forte tient compte de plus de voisins.")


def _tr_interp(cx, c, P):
    T2 = TR["pca_top"]
    li = lambda a: ", ".join(f"{esc(n)} ({f2(v, 2)})" for n, v in a)
    ex = " · ".join(", ".join(esc(x) for x in t[:3]) for t in TR["simgraph"]["top"][:3])
    return (f'<div class="prose"><ul><li><b>Axe 1 de l\'ACP : spectacle contre drame.</b> Côté positif : {li(T2[0]["pos"])} ; côté négatif : {li(T2[0]["neg"])}.</li>'
            f'<li><b>Axe 2 : léger contre sombre.</b> Côté positif : {li(T2[1]["pos"])} ; côté négatif : {li(T2[1]["neg"])}.</li>'
            "<li>Les deux axes ne sont portés que par des <b>genres</b> : les acteurs et réalisateurs, trop nombreux et rares chacun, n'y pèsent presque rien. "
            "L'ACP résume donc les films par leur genre, et perd l'information du casting.</li>"
            "<li><b>t-SNE</b>, qui préserve les voisinages, garde cette information : ses îlots réunissent des films qui partagent un réalisateur, des acteurs ou "
            f"une saga. Exemples de groupes du graphe de similarité : {ex}.</li></ul></div>"), \
        "À retenir : pour représenter des données binaires et creuses comme celles-ci, une méthode non linéaire et locale (t-SNE) est plus adaptée qu'une projection linéaire (ACP)."


def _tr_pca(cx, c, P):
    k = TR["check"]
    return tbl(["", "Axe 1", "Axe 2"], [["Notre ACP (numpy)", pct(k["variance expliquée (nous)"][0], 2), pct(k["variance expliquée (nous)"][1], 2)],
                                       ["ACP scikit-learn", pct(k["variance expliquée (sklearn)"][0], 2), pct(k["variance expliquée (sklearn)"][1], 2)]]), \
        f"Écart maximal entre les deux projections : {str(k['écart max']).replace('.', ',')} (identiques au signe des axes près)."


def _tr_sim(cx, c, P):
    return tbl(["Seuil", "Films", "Liens", "Composantes", "Communautés", "Modularité"],
               [[f2(s["seuil"], 1), nf(s["films"]), nf(s["liens"]), s["composantes"], s["communautés"], f2(s["modularité"], 3)] for s in TR["similarity"]]), \
        "Plus le seuil est élevé, plus le graphe est clairsemé : il se fragmente en petites composantes très homogènes."


def _tr_graph(cx, c, P):
    G = TR["simgraph"]
    N = G["nodes"]
    ex, ey = [], []
    for e in G["edges"]:
        a, b = e[0], e[1]
        ex += [N[a]["x"], N[b]["x"], None]
        ey += [N[a]["y"], N[b]["y"], None]
    F = fig([dict(type="scattergl", x=ex, y=ey, mode="lines", line=dict(color="rgba(160,120,120,.12)", width=.4), hoverinfo="skip"),
             dict(type="scattergl", x=[n["x"] for n in N], y=[n["y"] for n in N], mode="markers", text=[f"<b>{esc(n['t'])}</b><br>{esc(n['g'])} · communauté {n['c']}" for n in N],
                  hoverinfo="text", marker=dict(size=4, color=[COM(n["c"]) for n in N]))],
            dict(showlegend=False, xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"), margin=dict(l=0, r=0, t=0, b=0)))
    return F, "Exemples de communautés : " + " · ".join(", ".join(esc(x) for x in t[:3]) for t in G["top"][:4]) + "."


D.append(dict(key="transfo", kpis=_tr_kpis, charts=[
    dict(ctrls=[("m", [("tsne30", "t-SNE (perplexité 30)"), ("tsne10", "t-SNE (perplexité 10)"), ("tsne50", "t-SNE (perplexité 50)"),
                       ("pca50_tsne30", "ACP 50D puis t-SNE"), ("pca", "ACP (2 axes)")])], render=_tr_map),
    dict(render=_tr_interp), dict(render=_tr_pca), dict(render=_tr_sim), dict(render=_tr_graph)]))


# ================================================================ LE PROJET
ANSW = [
    ("boxoffice", "Un gros budget garantit-il le succès ?", "Non. Budget et recettes vont ensemble (ρ = 0,79), mais la rentabilité médiane est presque la même quel que soit le budget, et la note n'en dépend pas (ρ = −0,04, non significatif)."),
    ("genres", "Quels genres réussissent, et auprès de qui ?", "Les mieux notés (Documentaire, Histoire, Biographie) ne sont pas les plus rentables (Aventure, Animation, Science-Fiction)."),
    ("popularity", "Un film populaire est-il forcément apprécié ?", "Faiblement : votes × note ρ = 0,27 ; vues Wikipédia × note ρ = 0,21."),
    ("franchises", "Les franchises dominent-elles le cinéma ?", "Elles rapportent beaucoup plus (354 M$ contre 72 M$ de recettes médianes) pour une note presque égale ; leur part reste stable (14 à 15 % des films)."),
    ("talents", "Les stars font-elles le succès ?", "Elles vont avec des recettes plus élevées, mais aussi avec des budgets deux fois plus gros, et pas avec de meilleures notes. Dans le réseau, les acteurs connectés vont avec des films qui rapportent plus (ρ = 0,32), pas mieux notés."),
    ("gaming", "Les adaptations de jeux vidéo réussissent-elles ?", "Moins bien notées (6,0 contre 6,6), mais en net progrès depuis 2016 (5,5 → 6,3)."),
    ("social", "Le buzz en ligne va-t-il avec le succès ?", "Les vues Wikipédia oui (ρ = 0,53 avec les recettes), les tweets beaucoup moins (ρ = 0,16) ; le sentiment des tweets suit la note."),
    ("streaming", "Les plateformes de streaming font-elles concurrence au cinéma ?", "Elles produisent une part croissante des films vus (12 % des films populaires de 2019, 26 % en 2020), mais le box-office des grands films avait progressé jusqu'en 2019 et 45 % des heures Netflix vont à des films de salle : plutôt une coexistence et une seconde vie qu'un remplacement. Seul le Covid a vidé les salles."),
    ("profiles", "Peut-on dégager des profils types de films ?", "Pas de familles nettes : un continuum (silhouette maximale 0,32). K-means en tire quatre profils descriptifs."),
]
OBJECTIF_HTML = """<div class="prose"><p>Entre 2000 et 2025, le cinéma a changé : les franchises et les univers partagés se sont multipliés, les adaptations de jeux vidéo sont devenues des succès, et le public parle des films sur Wikipédia et les réseaux sociaux avant de les regarder en streaming. Notre objectif est de vérifier, chiffres à l'appui, <b>ce qui est associé au succès d'un film</b>, et de voir si l'ère du numérique raconte un autre succès que le box-office.</p>
<p>Le point de départ est aussi personnel : <b>nous-mêmes allons peu au cinéma</b>, et regardons surtout des films en streaming. D'où une question qui traverse tout le projet : <b>les plateformes de streaming font-elles concurrence aux salles ?</b></p>
<p>Le succès n'a pas une seule définition. Nous en mesurons trois, séparément :</p><ul>
<li><b>Le succès commercial</b> : les recettes mondiales et la rentabilité (recettes ÷ budget).</li>
<li><b>Le succès critique</b> : la note moyenne IMDb.</li>
<li><b>L'attention</b> : les vues Wikipédia, les tweets et les heures vues sur Netflix.</li></ul></div>"""


def _pj_questions(names):
    def render(cx, c, P):
        rows = "".join(f'<tr><td>{i + 1}</td><td><b>{q}</b></td><td>{a}</td><td><a class="ghost" href="{BASE}d/{k}">{esc(names.get(k, k))} →</a></td></tr>'
                       for i, (k, q, a) in enumerate(ANSW))
        return (f'<div class="tblwrap"><table class="tbl"><tr><th>#</th><th>Question de départ</th><th>Réponse en bref</th><th>Dossier</th></tr>{rows}</table></div>'), \
            "Chiffres sur l'ensemble de la base, calculés en Python. Ce sont des <b>associations</b>, pas des causalités."
    return render


def _pj_data(cx, c, P):
    S3 = [("IMDb", "fichiers officiels title.basics et title.ratings", f"Base centrale : les longs métrages de 2000 à 2025 avec au moins 20 000 votes, pour que les notes soient fiables ({nf(len(ALL))} films)."),
          ("Wikidata", "requêtes SPARQL par lots de 150 films", "La seule source ouverte de budgets et de recettes (en dollars uniquement). Aussi : date de sortie précise au jour, réalisateur, trois têtes d'affiche, franchise, adaptation de jeu vidéo."),
          ("Wikipédia", "API Wikimedia Pageviews, 5 requêtes/s max.", "Les vues de l'article mesurent l'attention du public : moyenne mensuelle, et courbe semaine par semaine autour de la sortie."),
          ("TweetAMovie", "jeu de données Mendeley, indexé par IMDb", "368 726 tweets avec leur sentiment, pour mesurer le buzz (collectés fin 2019)."),
          ("Netflix", "rapports Excel « What We Watched »", "La seule mesure publique du succès en streaming : heures vues par film et par semestre, rapprochées par titre et année."),
          ("BLS / FRED", "indice des prix CPI-U", "Pour comparer des recettes de 2000 et de 2025 en dollars constants.")]
    src = "".join(f"<div><b>{n}</b><span>{h}</span><i>{w}</i></div>" for n, h, w in S3)
    return ('<div class="prose"><p>Nos trois règles : des données <b>réelles</b>, <b>publiques et gratuites</b>, accessibles <b>sans clé d\'API</b>, pour que le projet '
            "soit reproductible par tous. C'est pourquoi nous n'utilisons pas TMDB, qui exige une clé.</p></div>"
            f'<div class="p-src" style="margin-top:6px">{src}</div>'
            '<div class="prose"><p><b>La chaîne de traitement.</b> Collecte (<code>scripts/build_real_data.py</code>) → fusion par l\'identifiant IMDb → nettoyage '
            "(types, valeurs aberrantes, log10) → analyses des TPs en Python (<code>scripts/compute_analyses.py</code> : pandas, SciPy, scikit-learn, networkx) → "
            "restitution dans ce site, dans le rapport Dash et dans le rapport PDF. Les téléchargements sont mis en cache, et une requête en échec arrête le script "
            "plutôt que de produire des données fausses.</p></div>"), "Le détail des sources, de la couverture et des précautions est dans le dossier « Sources & qualité »."


def projet(names):
    return dict(key="projet", kpis=lambda cx: [[nf(len(ALL)), "films réels"], ["2000 – 2025", "période"], ["6", "sources publiques"], ["9", "questions de départ", 1]],
                charts=[dict(render=lambda cx, c, P: (OBJECTIF_HTML, "")), dict(render=_pj_questions(names)), dict(render=_pj_data)])


# ================================================================ STREAMING : la question « concurrence au cinéma ? »
SV = AN["streaming"]


def _sv_box(cx, c, P):
    y = [v for v in SV["years"] if v <= 2025]
    col = [PAL["orange"] if 2020 <= v <= 2021 else "#5a3a3f" if v >= 2023 else PAL["yellow"] for v in y]
    F = fig([dict(type="bar", x=y, y=[SV["top20"][str(v)] for v in y], marker=dict(color=col), name="Top 20 (Md$ constants)", hovertemplate="%{x} : %{y:.1f} Md$<extra></extra>"),
             dict(x=y, y=[SV["coverage"][str(v)] for v in y], yaxis="y2", mode="lines+markers", line=dict(color=PAL["cyan"], dash="dot"), name="Couverture des recettes",
                  hovertemplate="%{x} : %{y:.0%} des films<extra></extra>")],
            dict(yaxis=dict(title=dict(text="Md$ (dollars 2025)")), yaxis2=dict(overlaying="y", side="right", tickformat=".0%", range=[0, 0.6], title=dict(text="couverture")),
                 legend=dict(orientation="h", y=1.12), shapes=[dict(type="rect", x0=2014.5, x1=2019.5, y0=0, y1=1, yref="paper", fillcolor="rgba(79,195,217,.06)", line=dict(width=0))],
                 annotations=[dict(x=2017, y=1, yref="paper", text="essor des originaux Netflix", showarrow=False, font=dict(size=10, color=PAL["muted"])),
                              dict(x=2020.5, y=.62, yref="paper", text="Covid", showarrow=False, font=dict(size=10, color=PAL["orange"]))]))
    Pp = SV["top20_periods"]
    return F, (f"Moyenne annuelle : <b>{f2(Pp['2000-2012'], 1)} Md$</b> en 2000-2012, <b class=\"ac\">{f2(Pp['2013-2019'], 1)} Md$</b> en 2013-2019, puis "
               f"<b>{f2(Pp['2020-2021'], 1)} Md$</b> en 2020-2021 (salles fermées). <b>Avant le Covid, l'essor du streaming n'a pas fait baisser le box-office des grands films : "
               "il a même progressé.</b> Attention : après 2022, Wikidata ne donne les recettes que de 9 à 15 % des films (ligne pointillée) ; les barres sombres de 2023 à 2025 "
               "reflètent ce manque de données, pas une chute réelle.")


def _sv_orig(cx, c, P):
    y = [int(v) for v in SV["orig_share"] if int(v) >= 2013]
    F = fig([dict(type="bar", x=y, y=[SV["orig_share"][str(v)] for v in y], marker=dict(color=[PAL["orange"] if v == 2020 else PAL["cyan"] for v in y]),
                  text=[SV["orig_count"].get(str(v), 0) for v in y], hovertemplate="%{x} : %{y:.0%} des films (%{text} films)<extra></extra>")],
            dict(yaxis=dict(tickformat=".0%", title=dict(text="part des films de l'année"))))
    s = SV["orig_share"]
    return F, (f'De 1 % en 2015 à <b class="ac">{pct(s["2019"], 0)}</b> en 2019 et <b>{pct(s["2020"], 0)}</b> en 2020, quand les salles étaient fermées ; encore '
               f"{pct(s['2024'], 0)} en 2024. Au total, {nf(SV['n_orig'])} films populaires de la base sont nés sur Netflix. Les plateformes produisent désormais une part "
               "importante des films que le public regarde, sans passer par la salle.")


def _sv_hours(cx, c, P):
    H = SV["hours"]
    order = ["Originaux streaming", "Films de salle récents", "Films de salle plus anciens", "Hors base"]
    lab = {"Originaux streaming": "Originaux streaming", "Films de salle récents": "Films de salle sortis depuis 2021",
           "Films de salle plus anciens": "Films de salle plus anciens", "Hors base": "Films hors de notre base"}
    F = fig([dict(type="bar", orientation="h", y=[lab[k] for k in order], x=[H[k] for k in order], marker=dict(color=[PAL["cyan"], PAL["yellow"], PAL["yellow"], "#5a3a3f"]),
                  hovertemplate="%{y} : %{x:.0%} des heures<extra></extra>")],
            dict(xaxis=dict(tickformat=".0%"), yaxis=dict(autorange="reversed"), margin=dict(l=210, r=20, t=10, b=40)))
    salle = H["Films de salle récents"] + H["Films de salle plus anciens"]
    return F, (f'<b class="ac">{pct(salle, 0)}</b> des heures de films vont à des films <b>sortis d\'abord en salle</b>, souvent anciens (âge médian : '
               f"{f2(SV['age_median'], 0)} ans), contre {pct(H['Originaux streaming'], 0)} aux originaux de notre base. Et plus un film a rapporté en salle, plus il est "
               f"regardé ensuite (ρ = {f2(SV['rho_hours_rev'], 2)}, {pfmt(SV['p_hours_rev'])}). Le streaming sert de <b>seconde vie</b> aux films de cinéma.")


def _sv_note(cx, c, P):
    return tbl(["", "Films", "Note médiane"], [["Originaux streaming", nf(SV["n_orig"]), f2(SV["note_orig"], 1)], ["Films de salle", nf(SV["n_salle"]), f2(SV["note_salle"], 1)]]), \
        f"Les originaux sont moins bien notés (test de Mann-Whitney, {pfmt(SV['p_note'])}) : beaucoup sont des films de catalogue, faits pour être vus chez soi."


STREAMING_NEW = [dict(render=_sv_box), dict(render=_sv_orig), dict(render=_sv_hours), dict(render=_sv_note)]


# ================================================================ interprétations (profils, régression)
REG = AN["regression"]


def _profiles_interp(cx, c, P):
    L, lab, ex = CL["pca"]["loadings"], CL["labels"], CL["pca"]["explained"]
    ax = lambda k: ", ".join(f"{n} ({f2(v, 2)})" for n, v in sorted(zip(lab, L[k]), key=lambda x: -abs(x[1]))[:3])
    km = lambda k: CL["kmeans"][str(k)]["silhouette"]
    gm = lambda k: CL["gmm"][str(k)]["silhouette"]
    db = CL["dbscan"]["runs"]["0.5"]
    return (f'<div class="prose"><h3>L\'ACP : deux grandes oppositions</h3><ul>'
            f"<li><b>Axe 1 ({pct(ex[0], 0)} de la variance) : l'ampleur du succès.</b> Toutes les variables y sont positives ; les plus liées : {ax(0)}. À droite, les films "
            "très vus et très rentables ; à gauche, les films confidentiels.</li>"
            f"<li><b>Axe 2 ({pct(ex[1], 0)}) : blockbuster contre film apprécié.</b> Le budget ({f2(L[1][0], 2)}) s'oppose à la note ({f2(L[1][3], 2)}) : à niveau de succès "
            "comparable, les films les plus chers sont les moins bien notés.</li>"
            f"<li>Deux valeurs propres dépassent 1 (critère de Kaiser) : deux axes suffisent, et ils résument {pct(ex[0] + ex[1], 0)} de l'information.</li></ul>"
            "<h3>Le clustering : un continuum plutôt que des familles</h3><ul>"
            f"<li><b>K-means</b> obtient sa meilleure silhouette pour k = 2 ({f2(km(2), 2)}), puis {f2(km(4), 2)} pour k = 4. Avec 4 groupes, on lit quatre profils : "
            "<b>grosses productions mal notées</b>, <b>gros succès</b> (toutes les variables au-dessus de la moyenne), <b>petits films peu vus</b>, et <b>petits budgets "
            "rentables</b> (budget bas mais rentabilité élevée).</li>"
            f"<li><b>Gaussian Mixture</b> fait moins bien à k égal (silhouette {f2(gm(4), 2)} pour k = 4) : ses ellipses se chevauchent davantage.</li>"
            f"<li><b>DBSCAN</b> ne trouve presque aucune zone dense séparée : avec eps = 0,5, {nf(db['noise'])} films sur {nf(len(CL['ids']))} sont classés comme bruit ; "
            "au-delà, tout fusionne.</li><li><b>Conclusion :</b> les films ne forment pas de familles naturelles, mais un nuage continu. Les profils de K-means sont utiles "
            "pour décrire, pas pour classer.</li></ul></div>"), ""


def _reg_reference(cx, c, P):
    def eff(r):
        if r["var"].startswith("Budget"):
            return "×10 de budget → ×" + f2(10 ** r["coef"], 2)
        suf = " par point" if r["var"].startswith("Note") else " par minute" if r["var"].startswith("Durée") else " par an" if r["var"].startswith("Année") else ""
        return "×" + f2(r["mult"], 2) + suf
    rows = [[r["var"], f2(r["coef"], 3), eff(r), pfmt(r["p"]), "<b>significatif</b>" if r["p"] < 0.05 else "ns"] for r in REG["rows"]]
    g = lambda k: next(r for r in REG["rows"] if r["var"].startswith(k))
    return tbl(["Variable", "Coefficient", "Effet sur les recettes", "p-value", ""], rows), (
        f"<b>Interprétation.</b> À autres variables égales : multiplier le budget par 10 multiplie les recettes par environ <b>{f2(10 ** g('Budget')['coef'], 1)}</b> "
        f"(élasticité {f2(g('Budget')['coef'], 2)} : +1 % de budget, +{f2(g('Budget')['coef'], 2)} % de recettes) ; chaque point de note IMDb en plus va avec des recettes "
        f"<b>×{f2(g('Note')['mult'], 2)}</b> ; une franchise <b>×{f2(g('Franchise')['mult'], 2)}</b> ; un drame ×{f2(g('Genre Drame')['mult'], 2)}. Durée, année, horreur, "
        f"animation et adaptation de jeu vidéo ne sont pas significatives. Le modèle explique {pct(REG['r2'], 0)} de la variance : le reste dépend de facteurs absents "
        "(marketing, concurrence, bouche-à-oreille).")
