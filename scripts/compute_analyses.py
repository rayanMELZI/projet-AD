"""
CINÉMA 360 — Calcul de TOUTES les analyses du cours en Python (pandas, scipy, scikit-learn, networkx).

Le site web (D3 / Plotly.js) ne fait qu'AFFICHER les résultats écrits ici dans data/analyses.js :
  - TP Introduction    : nettoyage, describe, Pearson / Spearman, loi normale simulée, Shapiro-Wilk
  - TP Clustering      : K-means (k = 2..8), Gaussian Mixture, DBSCAN, silhouette, coude, ACP (sklearn)
  - TP Réseaux         : graphe des co-vedettes (networkx) : densité, transitivité, chemins, petit monde,
                         degrés, intermédiarité, PageRank, Louvain (3 résolutions), export GraphML pour Gephi
  - TP Transformations : matrice films × attributs, ACP recodée (numpy) vs sklearn, t-SNE (plusieurs perplexités),
                         ACP 50D -> t-SNE, similarité cosinus -> graphe

Usage :  python scripts/compute_analyses.py        (≈ 1 min, lit data/movies.csv)
"""
import json
import warnings
warnings.filterwarnings("ignore", message="All-NaN slice")
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dashboard"))
import analysis as A  # noqa: E402  (fonctions partagées avec le dashboard Dash)

SEED = A.SEED
R = lambda v, d=4: None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), d)  # noqa: E731


def rl(a, d=4):
    return [R(v, d) for v in np.asarray(a, float).ravel()]


def rm(a, d=4):
    return [rl(r, d) for r in np.asarray(a, float)]


# ------------------------------------------------------------------ TP Introduction
def exploration():
    df = A.load_clean()
    out = {"vars": A.NUM_VARS, "cleaning": A.cleaning_report().to_dict("records"), "describe": {}, "shapiro": {},
           "normal": {}, "corr": {}}
    genres = ["Tous"] + df["genre_main"].value_counts().head(6).index.tolist()
    for v in A.NUM_VARS:
        out["describe"][v] = {k: R(x, 3) for k, x in df[v].describe(percentiles=[.05, .25, .5, .75, .95]).items()}
        out["shapiro"][v] = {}
        for g in genres:
            s = A.shapiro(v, g)
            if s:
                out["shapiro"][v][g] = {"n": s["n"], "W": R(s["W"]), "p": float(f"{s['p']:.3e}")}
        out["normal"][v] = rl(A.normal_bootstrap(v), 3)      # 1 000 tirages N(moyenne, écart-type)
    for m in ("pearson", "spearman"):
        c = df[list(A.NUM_VARS)].corr(method=m)
        out["corr"][m] = rm(c.values, 3)
        P, N = A.corr_pvalues(m)
        out.setdefault("corr_p", {})[m] = [[float(f"{v:.2e}") for v in r] for r in P]
        out["corr_n"] = N.tolist()
    # vérification des fonctions « maison » contre pandas / numpy (TP1, partie 5)
    x = df.dropna(subset=["vote_average", "log_votes"])
    a, b = x["vote_average"], x["log_votes"]
    out["checks"] = [
        ["Variance", R(A.my_variance(a), 6), R(a.var(), 6)],
        ["Covariance", R(A.my_covariance(a, b), 6), R(np.cov(a, b)[0, 1], 6)],
        ["Pearson", R(A.my_pearson(a, b), 6), R(a.corr(b), 6)],
        ["Spearman", R(A.my_spearman(a, b), 6), R(a.corr(b, method="spearman"), 6)],
    ]
    return out


# ------------------------------------------------------------------ TP Clustering (mêmes variables que le site)
CL_VARS = [("lb", "Budget (log)"), ("lr", "Recettes (log)"), ("roi", "Rentabilité (log)"), ("note", "Note"),
           ("lv", "Votes (log)"), ("lp", "Vues Wiki (log)")]


def clustering():
    df = A.load_raw().copy()
    base = df[(df["budget"] >= 1e4) & (df["revenue"] >= 1e3) & df["runtime"].notna() & (df["vote_count"] > 0)
              & (df["popularity"] > 0)].copy()
    X = pd.DataFrame({"lb": np.log10(base["budget"]), "lr": np.log10(base["revenue"]),
                      "roi": np.log10(base["revenue"] / base["budget"]), "note": base["vote_average"],
                      "lv": np.log10(base["vote_count"] + 1), "lp": np.log10(base["popularity"])})
    Z = StandardScaler().fit_transform(X)          # centrage-réduction (sans elle, le budget domine les distances)
    out = {"vars": [k for k, _ in CL_VARS], "labels": [l for _, l in CL_VARS], "ids": base["id"].astype(int).tolist(),
           "X": rm(X.values, 3), "kmeans": {}, "gmm": {}}

    pca = PCA(random_state=SEED).fit(Z)
    out["pca"] = {"values": rl(pca.explained_variance_), "explained": rl(pca.explained_variance_ratio_),
                  "loadings": rm((pca.components_.T * np.sqrt(pca.explained_variance_)).T),   # corrélations var/axe
                  "scores": rm(pca.transform(Z)[:, :3], 3)}

    for k in range(1, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(Z)
        lab, cen = relabel(km.labels_, km.cluster_centers_)
        out["kmeans"][k] = {"labels": lab, "centroids": rm(cen, 3), "inertia": R(km.inertia_, 1),
                            "silhouette": R(silhouette_score(Z, km.labels_, random_state=SEED)) if k > 1 else None}
    for k in range(2, 9):
        g = GaussianMixture(n_components=k, covariance_type="full", random_state=SEED).fit(Z)
        raw = g.predict(Z)
        lab, cen = relabel(raw, g.means_)
        out["gmm"][k] = {"labels": lab, "centroids": rm(cen, 3), "bic": R(g.bic(Z), 1),
                         "silhouette": R(silhouette_score(Z, raw, random_state=SEED)) if len(set(raw)) > 1 else None}

    # DBSCAN : eps choisi au « coude » de la courbe des distances au k-ième voisin (heuristique classique)
    from sklearn.neighbors import NearestNeighbors
    ms = 12
    dk = np.sort(NearestNeighbors(n_neighbors=ms).fit(Z).kneighbors(Z)[0][:, -1])
    out["dbscan"] = {"kdist": rl(dk[::max(1, len(dk) // 300)], 3), "min_samples": ms, "runs": {}}
    for eps in (0.3, 0.4, 0.5, 0.6, 0.8, 1.0):
        raw = DBSCAN(eps=eps, min_samples=ms).fit_predict(Z)
        ok = raw >= 0
        ncl = len(set(raw[ok]))
        cen = np.array([Z[raw == c].mean(axis=0) for c in sorted(set(raw[ok]))]) if ncl else np.zeros((0, Z.shape[1]))
        lab, cen = relabel(np.where(ok, raw, 0), cen, mask=ok) if ncl else ([-1] * len(raw), cen)
        out["dbscan"]["runs"][str(eps)] = {
            "labels": [l if o else -1 for l, o in zip(lab, ok)], "centroids": rm(cen, 3), "n_clusters": ncl,
            "noise": int((~ok).sum()),
            "silhouette": R(silhouette_score(Z[ok], raw[ok], random_state=SEED)) if ncl > 1 else None}
    return out


def relabel(labels, centroids, mask=None):
    """Numérote les clusters par taille décroissante (couleurs stables d'un k à l'autre)."""
    labels = np.asarray(labels)
    m = np.ones(len(labels), bool) if mask is None else mask
    ks = sorted(set(labels[m]), key=lambda c: -(labels[m] == c).sum())
    remap = {c: i for i, c in enumerate(ks)}
    return [int(remap.get(l, -1)) for l in labels], np.asarray(centroids)[ks]


# ------------------------------------------------------------------ TP Réseaux
def network():
    G = A.costar_graph(4)
    st = A.network_stats(G)
    nodes = list(G)
    idx = {n: i for i, n in enumerate(nodes)}
    pos = A.layout(G)
    cent = A.centralities(G).set_index("acteur")
    out = {"stats": {k: R(v) if isinstance(v, float) else v for k, v in st.items()},
           "nodes": [{"id": n, "films": G.nodes[n]["films"], "x": R(pos[n][0], 3), "y": R(pos[n][1], 3),
                      "deg": int(cent.at[n, "degré"]), "btw": R(cent.at[n, "intermédiarité"], 5),
                      "clo": R(cent.at[n, "proximité"], 4), "pr": R(cent.at[n, "pagerank"], 5),
                      "cc": R(cent.at[n, "clustering local"], 3)} for n in nodes],
           "edges": [[idx[a], idx[b], d["weight"]] for a, b, d in G.edges(data=True)], "louvain": {}}
    for res in (0.5, 1.0, 2.0):
        part, Q, comms = A.louvain(G, res)
        out["louvain"][str(res)] = {"part": [part[n] for n in nodes], "modularity": R(Q), "n": len(comms),
                                    "sizes": [len(c) for c in comms]}
    # le petit monde et les communautés sont-ils dus au hasard ? comparaison à deux modèles nuls
    T = nx.transitivity(G)
    _, Q, _ = A.louvain(G, 1.0)
    er_t, er_q, dg_t, dg_q = [], [], [], []
    for s in range(20):
        Rg = nx.gnm_random_graph(G.number_of_nodes(), G.number_of_edges(), seed=s)
        er_t.append(nx.transitivity(Rg)); er_q.append(nx.community.modularity(Rg, nx.community.louvain_communities(Rg, seed=0)))
    for s in range(10):
        Dg = nx.double_edge_swap(G.copy(), nswap=4 * G.number_of_edges(), max_tries=40 * G.number_of_edges(), seed=s)
        dg_t.append(nx.transitivity(Dg)); dg_q.append(nx.community.modularity(Dg, nx.community.louvain_communities(Dg, seed=0)))
    z = lambda x, a: R((x - np.mean(a)) / np.std(a), 1)  # noqa: E731
    out["nulls"] = {"T": R(T), "Q": R(Q),
                    "er": {"n": 20, "T": R(np.mean(er_t)), "T_sd": R(np.std(er_t), 5), "Q": R(np.mean(er_q)), "Q_sd": R(np.std(er_q), 4),
                           "zT": z(T, er_t), "zQ": z(Q, er_q)},
                    "deg": {"n": 10, "T": R(np.mean(dg_t)), "T_sd": R(np.std(dg_t), 5), "Q": R(np.mean(dg_q)), "Q_sd": R(np.std(dg_q), 4),
                            "zT": z(T, dg_t), "zQ": z(Q, dg_q)}}
    # centralité et succès : recettes et note médianes des films de chaque acteur
    df = A.load_clean().dropna(subset=["cast"])
    films_of = {}
    for cast, rev, note in zip(df["cast"].str.split("|"), df["revenue"], df["vote_average"]):
        for a in cast:
            if a in G:
                films_of.setdefault(a, []).append((rev, note))
    med_rev = [float(np.nanmedian([r for r, _ in films_of.get(n, [])] or [np.nan])) for n in nodes]
    med_note = [float(np.nanmedian([t for _, t in films_of.get(n, [])] or [np.nan])) for n in nodes]
    deg = [G.degree(n) for n in nodes]
    ok = [i for i, v in enumerate(med_rev) if np.isfinite(v)]
    rr = stats.spearmanr([deg[i] for i in ok], [med_rev[i] for i in ok])
    rn = stats.spearmanr(deg, med_note)
    out["success"] = {"rev": [R(v / 1e6, 1) if np.isfinite(v) else None for v in med_rev], "note": [R(v, 2) for v in med_note],
                      "rho_rev": R(rr[0], 3), "p_rev": float(f"{rr[1]:.2e}"), "n_rev": len(ok),
                      "rho_note": R(rn[0], 3), "p_note": float(f"{rn[1]:.2e}"), "n_note": len(nodes)}
    # qui sont les communautés ? langue et genre dominants de leurs films, note et recettes médianes
    part = out["louvain"]["1.0"]["part"]
    prof = []
    for c in sorted(set(part), key=lambda c: -part.count(c)):
        members = {nodes[i] for i, p_ in enumerate(part) if p_ == c}
        f = df[df["cast"].str.split("|").apply(lambda l: any(a in members for a in l))]
        lang = f["original_language"].value_counts(normalize=True)
        gen = f["genre_main"].value_counts(normalize=True)
        prof.append({"c": c, "acteurs": len(members), "films": len(f),
                     "top": sorted(members, key=lambda a: -G.degree(a))[:4],
                     "langue": lang.index[0] if len(lang) else None, "part_langue": R(lang.iloc[0], 2) if len(lang) else None,
                     "genre": gen.index[0] if len(gen) else None, "part_genre": R(gen.iloc[0], 2) if len(gen) else None,
                     "note": R(f["vote_average"].median(), 2), "recettes": R(f["revenue"].median() / 1e6, 0) if f["revenue"].notna().any() else None})
    out["communities"] = prof
    groups = [[med_note[i] for i, p_ in enumerate(part) if p_ == c and np.isfinite(med_note[i])] for c in set(part)]
    kw = stats.kruskal(*[g for g in groups if len(g) >= 10])
    out["kruskal_note"] = {"H": R(kw[0], 1), "p": float(f"{kw[1]:.2e}")}
    nx.write_graphml(G, ROOT / "data" / "costars.graphml")
    return out


# ------------------------------------------------------------------ TP Transformations
def transformations():
    df, M = A.feature_matrix()
    out = {"shape": list(M.shape), "check": A.pca_check(), "films": df["id"].astype(int).tolist(), "maps": {}}
    out["check"]["écart max"] = float(f"{out['check']['écart max']:.2e}")
    pc = PCA(n_components=2).fit(M.to_numpy(float))
    out["pca_top"] = []
    for k in range(2):
        c = pd.Series(pc.components_[k], index=M.columns).sort_values()
        out["pca_top"].append({"neg": [[i[2:], R(v, 3)] for i, v in c.head(4).items()], "pos": [[i[2:], R(v, 3)] for i, v in c.tail(4)[::-1].items()]})
    for key, (method, perp) in {"pca": ("pca", 30), "tsne10": ("tsne", 10), "tsne30": ("tsne", 30),
                                "tsne50": ("tsne", 50), "pca50_tsne30": ("pca_tsne", 30)}.items():
        e = A.embedding(method, perp)
        out["maps"][key] = [rl(e["x"], 2), rl(e["y"], 2)]
    out["similarity"] = []
    for th in (0.5, 0.6, 0.7, 0.8):
        S = A.similarity_graph(th)
        part, Q, comms = A.louvain(S) if len(S) else ({}, 0, [])
        out["similarity"].append({"seuil": th, "films": S.number_of_nodes(), "liens": S.number_of_edges(),
                                  "composantes": nx.number_connected_components(S) if len(S) else 0,
                                  "communautés": len(comms), "modularité": R(Q, 3)})
    S = A.similarity_graph(0.6)
    part, _, comms = A.louvain(S)
    nodes = list(S)
    pos = A.layout(S)
    ix = {n: i for i, n in enumerate(nodes)}
    out["simgraph"] = {"nodes": [{"t": n, "g": S.nodes[n]["genre"], "c": part[n], "x": R(pos[n][0], 3),
                                  "y": R(pos[n][1], 3)} for n in nodes],
                       "edges": [[ix[a], ix[b]] for a, b in S.edges()],
                       "top": [sorted(c, key=lambda n: -S.degree(n))[:5] for c in comms[:8]]}
    return out


def regression():
    """Modèle de référence : log10(recettes) expliqué par des variables connues avant la sortie (et la note). MCO, numpy."""
    raw = A.load_raw()
    m = raw[(raw["budget"] >= 1e4) & (raw["revenue"] >= 1e3)].copy()
    m["lr"] = np.log10(m["revenue"]); m["lb"] = np.log10(m["budget"])
    m["fr"] = m["collection"].notna().astype(int); m["vg"] = (m["is_vg"] == True).astype(int)  # noqa: E712
    for g in ("Horreur", "Animation", "Drame"):
        m["g_" + g] = m["genres"].str.contains(g).astype(int)
    names = {"lb": "Budget (log10)", "runtime": "Durée (min)", "year": "Année", "vote_average": "Note IMDb", "fr": "Franchise",
             "vg": "Adaptation de jeu vidéo", "g_Horreur": "Genre Horreur", "g_Animation": "Genre Animation", "g_Drame": "Genre Drame"}
    cols = list(names)
    m = m.dropna(subset=cols + ["lr"])
    X = np.c_[np.ones(len(m)), m[cols].to_numpy(float)]; y = m["lr"].to_numpy()
    b = np.linalg.lstsq(X, y, rcond=None)[0]; r = y - X @ b
    dof = len(y) - X.shape[1]; s2 = r @ r / dof
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X))); t = b / se; p = 2 * stats.t.sf(np.abs(t), dof)
    rows = [{"var": names[c], "coef": R(b[i + 1], 4), "mult": R(10 ** b[i + 1], 3), "p": float(f"{p[i + 1]:.2e}")} for i, c in enumerate(cols)]
    return {"n": len(y), "r2": R(1 - r.var() / y.var(), 3), "rows": rows}


def streaming_vs_cinema():
    """Le streaming fait-il concurrence au cinéma ? Indicateurs calculés sur nos données.
    - box-office des 20 plus gros films de chaque année, en dollars constants 2025 (CPI-U), et couverture des recettes ;
    - films « originaux streaming » : sortis sur Netflix à moins de 60 jours de leur sortie IMDb ;
    - répartition des heures Netflix entre originaux, films de salle récents et films de salle plus anciens ;
    - note des originaux et des films de salle (Mann-Whitney)."""
    def js(name):
        t = (ROOT / "data" / name).read_text(encoding="utf-8")
        return json.loads(t[t.index("=") + 1:].rstrip().rstrip(";"))
    df = A.load_raw().copy()
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    cpi = {int(k): float(v) for k, v in js("cpi.js").items() if str(k).isdigit()}
    ref = cpi[max(y for y in cpi if y <= 2025)]
    df["rev_c"] = df["revenue"] * df["year"].map(lambda y: ref / cpi.get(int(y), ref))
    years = sorted(df["year"].dropna().astype(int).unique())
    m = df[df["revenue"] >= 1e3]
    top20 = {int(y): R(m[m["year"] == y]["rev_c"].nlargest(20).sum() / 1e9, 2) for y in years}
    cover = {int(y): R((df[df["year"] == y]["revenue"] >= 1e3).mean(), 3) for y in years}
    # originaux streaming
    N = pd.DataFrame(js("netflix.js")["rows"])
    N["nr"] = pd.to_datetime(N["netflix_release"], errors="coerce")
    nb = N[N["in_base"] == True].groupby("movie_id").agg(hours=("hours", "sum"), nr=("nr", "min"))  # noqa: E712
    nb = nb.join(df.set_index("id")[["year", "release_date", "revenue", "vote_average", "vote_count"]], how="inner")
    gap = (nb["nr"] - nb["release_date"]).dt.days
    nb["original"] = (gap.abs() <= 60) | (gap.isna() & (nb["nr"].dt.year == nb["year"]))
    orig_ids = set(nb.index[nb["original"]].astype(int))
    per_year = df.groupby("year").size()
    o_year = nb[nb["original"]].groupby("year").size()
    share = {int(y): R(o_year.get(y, 0) / per_year[y], 3) for y in years if y >= 2012}
    # heures Netflix
    N = N.merge(nb[["original", "year"]], left_on="movie_id", right_index=True, how="left")
    def cat(r):
        if not r["in_base"] or pd.isna(r["year"]):
            return "Hors base"
        if r["original"]:
            return "Originaux streaming"
        return "Films de salle récents" if r["year"] >= 2021 else "Films de salle plus anciens"
    N["cat"] = N.apply(cat, axis=1)
    H = N.groupby("cat")["hours"].sum()
    hours = {k: R(v / H.sum(), 3) for k, v in H.items()}
    th = nb[~nb["original"]]
    # notes
    o = df[df["id"].isin(orig_ids)]
    t = df[(~df["id"].isin(orig_ids)) & (df["year"] >= 2016)]
    mw = stats.mannwhitneyu(o["vote_average"], t["vote_average"])
    rr = stats.spearmanr(th.dropna(subset=["revenue"])["hours"], th.dropna(subset=["revenue"])["revenue"])
    def mean_top(a, b):
        v = [top20[y] for y in years if a <= y <= b]
        return R(float(np.mean(v)), 1)
    return {"years": [int(y) for y in years], "top20": top20, "coverage": cover, "orig_share": share,
            "orig_count": {int(k): int(v) for k, v in o_year.items()}, "n_orig": len(orig_ids),
            "top20_periods": {"2000-2012": mean_top(2000, 2012), "2013-2019": mean_top(2013, 2019), "2020-2021": mean_top(2020, 2021),
                              "2022": mean_top(2022, 2022)},
            "hours": hours, "age_median": R(float((2024 - th["year"]).median()), 0),
            "note_orig": R(o["vote_average"].median(), 2), "note_salle": R(t["vote_average"].median(), 2),
            "n_salle": len(t), "p_note": float(f"{mw.pvalue:.2e}"),
            "rho_hours_rev": R(rr[0], 3), "p_hours_rev": float(f"{rr[1]:.2e}"), "n_hours_rev": int(th["revenue"].notna().sum())}


def similar_films(k=5):
    """Films similaires (fiche film du site) : k plus proches voisins (sklearn NearestNeighbors) sur note, votes,
    vues Wikipédia, année, durée (centrées-réduites) + genres (one-hot)."""
    from sklearn.neighbors import NearestNeighbors
    df = A.load_raw()
    num = pd.DataFrame({"note": df["vote_average"], "votes": np.log10(df["vote_count"] + 1),
                        "pop": np.log10(df["popularity"].where(df["popularity"] > 0, 300)), "year": df["year"],
                        "rt": df["runtime"].fillna(110)})
    G = df["genres"].fillna("").str.get_dummies("|") * 0.8
    X = np.hstack([StandardScaler().fit_transform(num), G.to_numpy(float)])
    _, ind = NearestNeighbors(n_neighbors=k + 1).fit(X).kneighbors(X)
    ids = df["id"].astype(int).to_numpy()
    return {str(ids[i]): [int(ids[j]) for j in row if j != i][:k] for i, row in enumerate(ind)}


def main():
    res = {}
    for name, fn in (("exploration", exploration), ("clustering", clustering), ("network", network),
                     ("transfo", transformations), ("regression", regression), ("streaming", streaming_vs_cinema),
                     ("similar", similar_films)):
        print(f"  {name}…", flush=True)
        res[name] = fn()
    res["meta"] = {"generated_by": "scripts/compute_analyses.py",
                   "libs": {"pandas": pd.__version__, "numpy": np.__version__, "scipy": __import__("scipy").__version__,
                            "scikit-learn": __import__("sklearn").__version__, "networkx": nx.__version__}}
    p = ROOT / "data" / "analyses.js"
    p.write_text("window.ANALYSES = " + json.dumps(res, ensure_ascii=False, separators=(",", ":")) + ";\n",
                 encoding="utf-8")
    print(f"  -> data/analyses.js ({p.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
