"""
Figures du rapport LaTeX (matplotlib). Usage : python rapport/figures.py   ->  rapport/figures/*.pdf
Les résultats viennent des mêmes fonctions que le site et le dashboard (dashboard/analysis.py, data/analyses.js).
"""
import json
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dashboard"))
import analysis as A  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)
AN = json.loads((ROOT / "data" / "analyses.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))

# thème « salle de cinéma », version imprimable
BORD, GOLD, INK, MUTED = "#8a1a2c", "#c8952f", "#2a1218", "#8a7672"
PAL = ["#c8952f", "#2b8fa6", "#e0702a", "#7d5bc4", "#5c9e3a", "#3d6fd1", "#c8384d", "#a8865a", "#6b5a5c", "#d4a017"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#b9aaa6", "axes.labelcolor": INK,
    "axes.titleweight": "bold", "axes.titlesize": 10.5, "axes.titlecolor": INK, "axes.spines.top": False,
    "axes.spines.right": False, "xtick.color": "#5a4a48", "ytick.color": "#5a4a48", "axes.grid": True,
    "grid.color": "#ece4e1", "grid.linewidth": .6, "legend.frameon": False, "figure.dpi": 150, "savefig.bbox": "tight",
})
df = A.load_clean()


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("  ", name)


def fam(genres):
    g = str(genres).split("|")
    for key, lab in (("Animation", "Animation / Famille"), ("Familial", "Animation / Famille"), ("Horreur", "Horreur"),
                     ("Science-Fiction", "SF / Fantastique"), ("Fantastique", "SF / Fantastique"),
                     ("Action", "Action / Aventure"), ("Aventure", "Action / Aventure"), ("Thriller", "Thriller / Crime"),
                     ("Crime", "Thriller / Crime"), ("Comédie", "Comédie"), ("Drame", "Drame / Romance"),
                     ("Romance", "Drame / Romance")):
        if key in g:
            return lab
    return "Autres"


# 1. distributions ---------------------------------------------------------------------------------
def fig_distributions():
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.1), gridspec_kw={"wspace": .35})
    r = df["revenue"].dropna() / 1e6
    ax[0].hist(r, bins=60, color=BORD, alpha=.85)
    ax[0].set(title="Recettes brutes", xlabel="millions de $", ylabel="films")
    for a, v, lab in ((ax[1], "log_revenue", "log10(recettes $)"), (ax[2], "vote_average", "Note IMDb")):
        x = df[v].dropna()
        a.hist(x, bins=40, density=True, color=GOLD, alpha=.8, label="données")
        a.hist(A.normal_bootstrap(v), bins=40, density=True, histtype="step", color="#2b8fa6", lw=1.6, label="loi normale simulée")
        sw = A.shapiro(v)
        a.set_title(f"{lab}\nShapiro-Wilk : W = {sw['W']:.3f}, p < 0,001".replace(".", ","), fontsize=9)
        a.set_xlabel(lab)
    ax[1].legend(loc="upper left", fontsize=8)
    save(fig, "distributions")


# 2. corrélations ----------------------------------------------------------------------------------
def fig_corr():
    lab = list(A.NUM_VARS.values())
    C = np.array(AN["exploration"]["corr"]["spearman"]); P = np.array(AN["exploration"]["corr_p"]["spearman"])
    fig, ax = plt.subplots(figsize=(6.8, 5.4))
    im = ax.imshow(C, cmap="RdBu_r", vmin=-1, vmax=1)
    for i in range(len(lab)):
        for j in range(len(lab)):
            t = "1" if i == j else f"{C[i, j]:.2f}".replace(".", ",") + ("\nns" if P[i, j] >= .05 else "")
            ax.text(j, i, t, ha="center", va="center", fontsize=7.5, color="white" if abs(C[i, j]) > .55 else INK)
    ax.set_xticks(range(len(lab)), lab, rotation=40, ha="right"); ax.set_yticks(range(len(lab)), lab); ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=.75, label="ρ de Spearman")
    ax.set_title("Corrélations de Spearman (ns = non significatif, p ≥ 0,05)")
    save(fig, "correlations")


def fig_budget():
    m = df.dropna(subset=["log_budget", "log_revenue"])
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for fr, col, lab in ((False, "#2b8fa6", "Films originaux"), (True, GOLD, "Franchises")):
        d = m[m["franchise"] == fr]
        ax.scatter(d["log_budget"], d["log_revenue"], s=7, alpha=.55, color=col, label=lab, lw=0)
    x = np.linspace(4.5, 8.7, 2); ax.plot(x, x, ls="--", color=MUTED, lw=1, label="recettes = budget")
    rho, p = stats.spearmanr(m["log_budget"], m["log_revenue"])
    ax.text(.03, .95, f"ρ = {rho:.2f} (p < 0,001), n = {len(m)}".replace(".", ","), transform=ax.transAxes, va="top",
            fontweight="bold", color=BORD)
    ax.set(xlabel="log10(budget $)", ylabel="log10(recettes $)", title="Budget et recettes")
    ax.legend(loc="lower right", fontsize=8)
    save(fig, "budget_recettes")


# 3. clustering ------------------------------------------------------------------------------------
def fig_elbow():
    K = AN["clustering"]["kmeans"]; G = AN["clustering"]["gmm"]
    ks = sorted(int(k) for k in K)
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    ax.bar(ks, [K[str(k)]["inertia"] for k in ks], color="#e9d9d5", edgecolor=BORD, label="inertie (K-means)")
    ax.set(xlabel="nombre de clusters k", ylabel="inertie intra-cluster", title="Méthode du coude et silhouette")
    a2 = ax.twinx(); a2.grid(False)
    a2.plot(ks[1:], [K[str(k)]["silhouette"] for k in ks[1:]], "-o", color=BORD, label="silhouette K-means")
    a2.plot(sorted(int(k) for k in G), [G[k]["silhouette"] for k in sorted(G, key=int)], "--s", color=GOLD, label="silhouette GMM")
    a2.set_ylabel("silhouette"); a2.set_ylim(0, .4); a2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8)
    save(fig, "coude_silhouette")


def fig_pca_clusters():
    C = AN["clustering"]; S = np.array(C["pca"]["scores"]); ex = C["pca"]["explained"]
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.4), sharex=True, sharey=True)
    runs = (("K-means, k = 4", C["kmeans"]["4"]["labels"], C["kmeans"]["4"]["silhouette"]),
            ("Gaussian Mixture, k = 4", C["gmm"]["4"]["labels"], C["gmm"]["4"]["silhouette"]),
            ("DBSCAN, eps = 0,5", C["dbscan"]["runs"]["0.5"]["labels"], C["dbscan"]["runs"]["0.5"]["silhouette"]))
    for a, (t, lab, sil) in zip(ax, runs):
        lab = np.array(lab)
        cols = [("#c9bdba" if l < 0 else PAL[l % len(PAL)]) for l in lab]
        a.scatter(S[:, 0], S[:, 1], c=cols, s=5, alpha=.75, lw=0)
        a.set_title(f"{t}\nsilhouette = {sil:.2f}".replace(".", ","))
        a.set_xlabel(f"axe 1 ({ex[0] * 100:.0f} %)")
    ax[0].set_ylabel(f"axe 2 ({ex[1] * 100:.0f} %)")
    ax[2].text(.02, .02, "gris = bruit", transform=ax[2].transAxes, fontsize=8, color=MUTED)
    save(fig, "clusters_acp")


def fig_centroids():
    C = AN["clustering"]; Z = np.array(C["kmeans"]["4"]["centroids"])
    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    im = ax.imshow(Z, cmap="RdBu_r", vmin=-2, vmax=2, aspect="auto")
    for i in range(Z.shape[0]):
        for j in range(Z.shape[1]):
            ax.text(j, i, f"{Z[i, j]:+.1f}".replace(".", ","), ha="center", va="center", fontsize=8,
                    color="white" if abs(Z[i, j]) > 1.2 else INK)
    sizes = np.bincount(C["kmeans"]["4"]["labels"])
    ax.set_xticks(range(len(C["labels"])), C["labels"], rotation=20, ha="right")
    ax.set_yticks(range(len(Z)), [f"C{i} ({n} films)" for i, n in enumerate(sizes)]); ax.grid(False)
    fig.colorbar(im, ax=ax, label="écarts-types")
    ax.set_title("Centroïdes K-means (k = 4), variables centrées-réduites")
    save(fig, "centroides")


def fig_kdist():
    kd = AN["clustering"]["dbscan"]["kdist"]
    fig, ax = plt.subplots(figsize=(4.6, 2.8))
    ax.plot(kd, color=BORD, lw=1.8)
    ax.set(xlabel="films (triés)", ylabel="distance au 12e voisin", title="DBSCAN : choix de eps")
    ax.set_xticks([])
    save(fig, "dbscan_kdist")


# 4. réseau ----------------------------------------------------------------------------------------
def fig_network():
    """Disposition par communauté : chaque communauté Louvain occupe sa zone (graphe quotient), les acteurs y sont
    placés par spring layout. Même graphe et mêmes communautés que le site (networkx, résolution 1)."""
    import networkx as nx
    G = A.costar_graph(4)
    part, Q, comms = A.louvain(G, 1.0)
    # communautés disposées en cercle, de la plus grande à la plus petite
    ang = np.linspace(0, 2 * np.pi, len(comms), endpoint=False) + np.pi / 2
    cpos = {i: (np.cos(a) * 1.25, np.sin(a) * 1.0) for i, a in enumerate(ang)}
    pos = {}
    for i, c in enumerate(comms):
        sub = G.subgraph(c)
        lp = nx.spring_layout(sub, seed=1, iterations=60)
        r = 0.028 * np.sqrt(len(c))
        for n, (x, y) in lp.items():
            pos[n] = (cpos[i][0] + x * r, cpos[i][1] + y * r)
    deg = dict(G.degree())
    fig, ax = plt.subplots(figsize=(7.4, 6.4))
    for u, v in G.edges():
        same = part[u] == part[v]
        ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color=PAL[part[u] % len(PAL)] if same else "#e4dad7",
                lw=.25 if same else .12, alpha=.35 if same else .25, zorder=1)
    nodes = list(G)
    ax.scatter([pos[n][0] for n in nodes], [pos[n][1] for n in nodes], s=[3 + np.sqrt(deg[n]) * 2.4 for n in nodes],
               c=[PAL[part[n] % len(PAL)] for n in nodes], lw=.2, edgecolor="white", zorder=2)
    for i, c in enumerate(comms[:12]):
        hubs = sorted(c, key=lambda n: -deg[n])[:2]
        ax.annotate(f"{', '.join(hubs)}\n({len(c)} acteurs)", (cpos[i][0] * 1.32, cpos[i][1] * 1.32 - .05),
                    fontsize=6.6, ha="center", va="bottom", color=INK, zorder=4,
                    bbox=dict(boxstyle="round,pad=.25", fc="white", ec=PAL[i % len(PAL)], lw=1, alpha=.92))
    ax.set_axis_off()
    ax.set_title(f"Réseau des co-vedettes : {G.number_of_nodes()} acteurs, {G.number_of_edges()} liens, "
                 f"{len(comms)} communautés Louvain (modularité {Q:.2f})".replace(".", ","))
    save(fig, "reseau")


def fig_degree():
    deg = np.array([n["deg"] for n in AN["network"]["nodes"]])
    v, c = np.unique(deg, return_counts=True)
    st = AN["network"]["stats"]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3), gridspec_kw={"width_ratios": [1.2, 1]})
    ax[0].loglog(v, c, "o", color=BORD, ms=3.5)
    ax[0].set(xlabel="degré", ylabel="nombre d'acteurs", title="Distribution des degrés (log-log)")
    lab = ["Transitivité", "Distance moyenne"]
    real = [st["Transitivité (clustering)"], st["Distance moyenne (LCC)"]]
    rnd = [st["Transitivité graphe aléatoire"], st["Distance moyenne graphe aléatoire"]]
    x = np.arange(2)
    a2 = ax[1]
    a2.bar(x - .18, [real[0] / rnd[0], real[1] / rnd[1]], .36, color=BORD, label="réseau réel")
    a2.bar(x + .18, [1, 1], .36, color="#e9d9d5", edgecolor=BORD, label="graphe aléatoire (référence = 1)")
    for i, (r, q) in enumerate(zip(real, rnd)):
        a2.text(i - .18, r / q + .1, f"{r:.3f}".replace(".", ",") if i == 0 else f"{r:.2f}".replace(".", ","), ha="center", fontsize=8)
    a2.set_xticks(x, lab); a2.set_ylabel("rapport au graphe aléatoire"); a2.set_title("Signature d'un petit monde")
    a2.legend(fontsize=7.5, loc="upper right")
    save(fig, "degres_petit_monde")


def fig_central_success():
    N = AN["network"]["nodes"]; S = AN["network"]["success"]
    fig, ax = plt.subplots(1, 2, figsize=(9.4, 3.2))
    idx = [i for i, v in enumerate(S["rev"]) if v is not None]
    ax[0].scatter([N[i]["deg"] for i in idx], [S["rev"][i] for i in idx], s=6, alpha=.45, color=BORD, lw=0)
    ax[0].set_yscale("log"); ax[0].set(xlabel="degré (partenaires)", ylabel="recettes médianes (M$)",
                                       title=f"Recettes : ρ = {S['rho_rev']:.2f}, p < 0,001".replace(".", ","))
    ax[1].scatter([n["deg"] for n in N], S["note"], s=6, alpha=.45, color=GOLD, lw=0)
    ax[1].set(xlabel="degré (partenaires)", ylabel="note médiane",
              title=f"Note : ρ = {S['rho_note']:.2f}, non significatif".replace(".", ","))
    save(fig, "centralite_succes")


# 5. transformations -------------------------------------------------------------------------------
def fig_maps():
    T = AN["transfo"]; ids = T["films"]
    g = df.set_index("id").loc[ids, "genres"].map(fam).to_numpy()
    fams = sorted(set(g)); col = {f: PAL[i % len(PAL)] for i, f in enumerate(fams)}
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
    for a, key, t in ((ax[0], "pca", f"ACP (2 axes : {100 * sum(T['check']['variance expliquée (sklearn)']):.1f} % de variance)"),
                      (ax[1], "tsne30", "t-SNE (perplexité 30)")):
        X, Y = T["maps"][key]
        a.scatter(X, Y, s=5, c=[col[f] for f in g], alpha=.8, lw=0)
        a.set_title(t.replace(".", ",")); a.set_xticks([]); a.set_yticks([])
    ax[1].legend(handles=[Line2D([], [], marker="o", ls="", color=col[f], label=f) for f in fams], fontsize=7.5,
                 loc="center left", bbox_to_anchor=(1, .5))
    save(fig, "acp_tsne")


def fig_streaming():
    S = AN["streaming"]; y = [v for v in S["years"] if v <= 2025]
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.5), gridspec_kw={"wspace": .75, "width_ratios": [1.5, 1, 1.05]})
    cols = ["#e0702a" if 2020 <= v <= 2021 else "#d9cfcc" if v >= 2023 else GOLD for v in y]
    ax[0].bar(y, [S["top20"][str(v)] for v in y], color=cols)
    ax[0].axvspan(2014.5, 2019.5, color="#2b8fa6", alpha=.08)
    ax[0].text(2017, 26.3, "essor des originaux Netflix", ha="center", fontsize=7, color="#2b8fa6")
    ax[0].set(title="Box-office des 20 plus gros films\n(Md$ constants 2025)", ylim=(0, 28))
    a2 = ax[0].twinx(); a2.grid(False); a2.plot(y, [S["coverage"][str(v)] for v in y], ":", color="#2b8fa6", lw=1.4)
    a2.set_ylim(0, .6); a2.set_ylabel("couverture des recettes", fontsize=8, color="#2b8fa6"); a2.spines["right"].set_visible(True)
    a2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    yo = [v for v in map(int, S["orig_share"]) if v >= 2013]
    ax[1].bar(yo, [S["orig_share"][str(v)] for v in yo], color=["#e0702a" if v == 2020 else "#2b8fa6" for v in yo])
    ax[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax[1].set(title="Part des films populaires\nnés sur Netflix")
    H = S["hours"]; lab = ["Originaux", "Salle, depuis 2021", "Salle, plus anciens", "Hors base"]
    k = ["Originaux streaming", "Films de salle récents", "Films de salle plus anciens", "Hors base"]
    ax[2].barh(lab[::-1], [H[x] for x in k][::-1], color=["#c9bdba", GOLD, GOLD, "#2b8fa6"])
    ax[2].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax[2].set(title="Heures de films vues\nsur Netflix (2023-2025)")
    save(fig, "streaming")


# 6. résultats thématiques -------------------------------------------------------------------------
def fig_themes():
    raw = A.load_raw(); m = raw[(raw.budget >= 1e4) & (raw.revenue >= 1e3)]
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.2), gridspec_kw={"wspace": .55})
    fr = m.collection.notna()
    ax[0].bar(["Originaux", "Franchises"], [m[~fr].revenue.median() / 1e6, m[fr].revenue.median() / 1e6], color=["#2b8fa6", GOLD])
    ax[0].set(title="Recettes médianes\n(Mann-Whitney, p < 0,001)", ylabel="millions de $")
    g = raw.assign(g=raw.genres.str.split("|")).explode("g")
    gn = g.groupby("g").agg(n=("id", "size"), note=("vote_average", "median")).query("n >= 100").sort_values("note")
    sel = pd.concat([gn.head(3), gn.tail(3)])
    ax[1].barh(sel.index, sel.note, color=[BORD] * 3 + [GOLD] * 3); ax[1].set_xlim(5.5, 8)
    ax[1].set(title="Note médiane\n(genres extrêmes)", xlabel="note IMDb")
    vg = raw.is_vg == True  # noqa: E712
    vals = [raw[~vg].vote_average.median(), raw[vg & (raw.year < 2016)].vote_average.median(), raw[vg & (raw.year >= 2016)].vote_average.median()]
    ax[2].bar(["Autres\nfilms", "JV avant\n2016", "JV depuis\n2016"], vals, color=["#c9bdba", BORD, GOLD])
    ax[2].set_ylim(5, 7); ax[2].set(title="Jeux vidéo : note médiane")
    for a in ax:
        for p in a.patches:
            w, h = p.get_width(), p.get_height()
            if a is ax[1]:
                a.text(w + .03, p.get_y() + h / 2, f"{w:.2f}".replace(".", ","), va="center", fontsize=7.5)
            else:
                a.text(p.get_x() + w / 2, h, f"{h:.0f}" if a is ax[0] else f"{h:.1f}".replace(".", ","), ha="center", va="bottom", fontsize=8)
    save(fig, "themes")


if __name__ == "__main__":
    for f in (fig_distributions, fig_corr, fig_budget, fig_elbow, fig_pca_clusters, fig_centroids, fig_kdist,
              fig_network, fig_degree, fig_central_success, fig_maps, fig_streaming, fig_themes):
        f()
