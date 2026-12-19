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
    nx.write_graphml(G, ROOT / "data" / "costars.graphml")
    return out


# ------------------------------------------------------------------ TP Transformations
def transformations():
    df, M = A.feature_matrix()
    out = {"shape": list(M.shape), "check": A.pca_check(), "films": df["id"].astype(int).tolist(), "maps": {}}
    out["check"]["écart max"] = float(f"{out['check']['écart max']:.2e}")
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
                     ("transfo", transformations), ("similar", similar_films)):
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
