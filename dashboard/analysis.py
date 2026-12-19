"""
CINÉMA 360 — fonctions d'analyse (Python) utilisées par le dashboard Dash.

Chaque bloc correspond à un TP du cours d'analyse de données :
  TP1  Introduction       : exploration, nettoyage, corrélations Pearson/Spearman, normalité (Shapiro-Wilk)
  TP2  Clustering         : K-means, Gaussian Mixture, DBSCAN, normalisation, centroïdes, silhouette / coude
  TP3  Réseaux (Networkx) : graphe des co-vedettes, densité, transitivité, chemins, petit monde, Louvain
  TP4  Transformations    : matrice films × attributs, ACP (sklearn + ACP « maison »), t-SNE, similarité cosinus -> graphe
"""
from functools import lru_cache
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

DATA = Path(__file__).resolve().parent.parent / "data" / "movies.csv"
SEED = 42

# variables numériques analysées (nom de colonne -> libellé)
NUM_VARS = {
    "year": "Année",
    "runtime": "Durée (min)",
    "vote_average": "Note IMDb",
    "log_votes": "log10(votes IMDb)",
    "log_popularity": "log10(vues Wikipédia / mois)",
    "log_budget": "log10(budget $)",
    "log_revenue": "log10(recettes $)",
    "log_roi": "log10(recettes / budget)",
}
RAW_VARS = {"runtime": "Durée (min)", "vote_average": "Note IMDb", "vote_count": "Votes IMDb",
            "popularity": "Vues Wikipédia / mois", "budget": "Budget ($)", "revenue": "Recettes ($)"}


# ============================================================ chargement + nettoyage (TP1)
@lru_cache(maxsize=1)
def load_raw() -> pd.DataFrame:
    return pd.read_csv(DATA)


@lru_cache(maxsize=1)
def load_clean() -> pd.DataFrame:
    """Nettoyage : types, valeurs aberrantes -> NaN, variables log10 pour les montants très asymétriques."""
    df = load_raw().copy()
    for c in ("runtime", "vote_average", "vote_count", "budget", "revenue", "popularity", "year"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # valeurs aberrantes / impossibles : durées absurdes, budgets ou recettes < 1 000 $ (erreurs d'unité Wikidata)
    df.loc[(df["runtime"] < 40) | (df["runtime"] > 300), "runtime"] = np.nan
    df.loc[df["budget"] < 1_000, "budget"] = np.nan
    df.loc[df["revenue"] < 1_000, "revenue"] = np.nan
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["genre_main"] = df["genres"].fillna("Inconnu").str.split("|").str[0]
    df["franchise"] = df["collection"].notna()
    df["log_votes"] = np.log10(df["vote_count"])
    df["log_popularity"] = np.log10(df["popularity"].clip(lower=1))
    df["log_budget"] = np.log10(df["budget"])
    df["log_revenue"] = np.log10(df["revenue"])
    df["log_roi"] = df["log_revenue"] - df["log_budget"]
    return df


def cleaning_report() -> pd.DataFrame:
    raw, clean = load_raw(), load_clean()
    rows = []
    for c in ("runtime", "vote_average", "vote_count", "popularity", "budget", "revenue", "director", "cast"):
        rows.append({"Variable": c, "Type": str(raw[c].dtype),
                     "Manquants bruts": int(raw[c].isna().sum()),
                     "Manquants après nettoyage": int(clean[c].isna().sum()),
                     "% manquants": round(100 * clean[c].isna().mean(), 1)})
    return pd.DataFrame(rows)


def describe(col: str) -> pd.DataFrame:
    d = load_clean()[col].describe(percentiles=[.05, .25, .5, .75, .95]).to_frame("valeur")
    d["valeur"] = d["valeur"].round(2)
    return d.reset_index().rename(columns={"index": "statistique"})


def normal_bootstrap(col: str, n=1000):
    """Échantillon normal de même moyenne / écart-type que la variable (TP1, question 2d)."""
    x = load_clean()[col].dropna()
    rng = np.random.default_rng(SEED)
    return rng.normal(x.mean(), x.std(), n)


def shapiro(col: str, group: str | None = None, n_max=5000):
    """Test de Shapiro-Wilk (H0 : la variable suit une loi normale). Au-delà de 5 000 valeurs, on échantillonne."""
    df = load_clean()
    if group and group != "Tous":
        df = df[df["genre_main"] == group]
    x = df[col].dropna()
    if len(x) < 3:
        return None
    if len(x) > n_max:
        x = x.sample(n_max, random_state=SEED)
    w, p = stats.shapiro(x)
    return {"n": len(x), "W": w, "p": p}


def corr_pvalues(method: str, cols=None):
    """p-value de chaque corrélation (H0 : pas d'association) et nombre de films utilisés, paire par paire."""
    cols = cols or list(NUM_VARS)
    df, f = load_clean(), (stats.spearmanr if method == "spearman" else stats.pearsonr)
    P = np.ones((len(cols), len(cols))); N = np.zeros((len(cols), len(cols)), int)
    for i, a in enumerate(cols):
        for j, b in enumerate(cols):
            d = df[[a, b]].dropna()
            N[i, j] = len(d)
            if i != j and len(d) > 3:
                P[i, j] = f(d[a], d[b])[1]
    return P, N


def correlations(method: str, cols=None) -> pd.DataFrame:
    cols = cols or list(NUM_VARS)
    return load_clean()[cols].corr(method=method).rename(index=NUM_VARS, columns=NUM_VARS)


# fonctions « maison » (TP1, partie 5) — vérifiées contre numpy/pandas dans tests
def my_variance(x):
    x = np.asarray(x, float); m = x.mean()
    return ((x - m) ** 2).sum() / (len(x) - 1)


def my_covariance(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return ((x - x.mean()) * (y - y.mean())).sum() / (len(x) - 1)


def my_pearson(x, y):
    return my_covariance(x, y) / np.sqrt(my_variance(x) * my_variance(y))


def my_spearman(x, y):
    return my_pearson(stats.rankdata(x), stats.rankdata(y))


# ============================================================ clustering (TP2)
def cluster_matrix(cols, scale=True):
    df = load_clean().dropna(subset=cols)
    X = df[cols].to_numpy(float)
    if scale:
        X = StandardScaler().fit_transform(X)
    return df, X


def run_clustering(cols, algo="kmeans", k=4, scale=True, cov="full", eps=0.6, min_samples=10):
    df, X = cluster_matrix(cols, scale)
    if algo == "kmeans":
        labels = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(X)
    elif algo == "gmm":
        labels = GaussianMixture(n_components=k, covariance_type=cov, random_state=SEED).fit_predict(X)
    else:
        labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(X)
    labels = np.asarray(labels)
    valid = labels >= 0
    n_cl = len(set(labels[valid]))
    sil = silhouette_score(X[valid], labels[valid], sample_size=min(3000, valid.sum()), random_state=SEED) \
        if n_cl >= 2 else None
    proj = PCA(n_components=2, random_state=SEED).fit_transform(X)
    out = df.assign(cluster=np.where(labels < 0, "bruit", "C" + labels.astype(str)), pc1=proj[:, 0], pc2=proj[:, 1])
    return out, sil, n_cl, int((~valid).sum())


def centroid_table(out, cols):
    g = out.groupby("cluster")
    t = g[cols].mean().round(2)
    t.insert(0, "taille", g.size())
    t["genre dominant"] = g["genre_main"].agg(lambda s: s.value_counts().idxmax())
    t["exemples"] = g.apply(lambda d: ", ".join(d.nlargest(3, "vote_count")["title"]), include_groups=False)
    return t.rename(columns=NUM_VARS).reset_index()


def elbow(cols, scale=True, kmax=9):
    _, X = cluster_matrix(cols, scale)
    rows = []
    for k in range(2, kmax + 1):
        km = KMeans(n_clusters=k, n_init=5, random_state=SEED).fit(X)
        rows.append({"k": k, "inertie": km.inertia_,
                     "silhouette": silhouette_score(X, km.labels_, sample_size=min(3000, len(X)), random_state=SEED)})
    return pd.DataFrame(rows)


# ============================================================ réseau (TP3)
@lru_cache(maxsize=8)
def costar_graph(min_films=4) -> nx.Graph:
    """Nœud = acteur (≥ min_films films), lien = au moins un film en commun, poids = nb de films communs."""
    df = load_clean().dropna(subset=["cast"])
    casts = df["cast"].str.split("|")
    counts = casts.explode().value_counts()
    keep = set(counts[counts >= min_films].index)
    G = nx.Graph()
    for actor in sorted(keep):   # ordre fixe : résultats de Louvain reproductibles d'une exécution à l'autre
        G.add_node(actor, films=int(counts[actor]))
    for cs, note in zip(casts, df["vote_average"]):
        cs = [a for a in cs if a in keep]
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                w = G[cs[i]][cs[j]]["weight"] + 1 if G.has_edge(cs[i], cs[j]) else 1
                G.add_edge(cs[i], cs[j], weight=w)
    G.remove_nodes_from(list(nx.isolates(G)))
    return G


def network_stats(G: nx.Graph):
    lcc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    R = nx.gnm_random_graph(G.number_of_nodes(), G.number_of_edges(), seed=SEED)
    R_lcc = R.subgraph(max(nx.connected_components(R), key=len))
    return {
        "Nœuds": G.number_of_nodes(), "Liens": G.number_of_edges(),
        "Densité": nx.density(G), "Transitivité (clustering)": nx.transitivity(G),
        "Composantes connexes": nx.number_connected_components(G),
        "Taille plus grande composante": lcc.number_of_nodes(),
        "Distance moyenne (LCC)": nx.average_shortest_path_length(lcc),
        "Diamètre (LCC)": nx.diameter(lcc),
        "Transitivité graphe aléatoire": nx.transitivity(R),
        "Distance moyenne graphe aléatoire": nx.average_shortest_path_length(R_lcc),
    }


def centralities(G: nx.Graph, top=20):
    deg = dict(G.degree())
    btw = nx.betweenness_centrality(G, k=min(300, len(G)), seed=SEED)
    pr = nx.pagerank(G)
    clo = nx.closeness_centrality(G)
    cc = nx.clustering(G)
    t = pd.DataFrame({"acteur": list(deg), "degré": list(deg.values()),
                      "intermédiarité": [btw[a] for a in deg], "proximité": [clo[a] for a in deg],
                      "pagerank": [pr[a] for a in deg], "clustering local": [cc[a] for a in deg],
                      "films": [G.nodes[a]["films"] for a in deg]})
    return t.sort_values("degré", ascending=False)


def louvain(G: nx.Graph, resolution=1.0):
    """Détection de communautés par Louvain (même algorithme que cdlib.algorithms.louvain)."""
    comms = nx.community.louvain_communities(G, resolution=resolution, seed=SEED)
    comms = sorted(comms, key=len, reverse=True)
    part = {n: i for i, c in enumerate(comms) for n in c}
    return part, nx.community.modularity(G, comms, resolution=resolution), comms


def layout(G: nx.Graph):
    return nx.spring_layout(G, seed=SEED, k=1.2 / np.sqrt(max(len(G), 1)), iterations=80)


# ============================================================ transformations (TP4)
@lru_cache(maxsize=4)
def feature_matrix(n_films=1500, top_people=300):
    """Matrice films × attributs binaires (genres, réalisateurs et acteurs fréquents) — analogue de la matrice
    films × utilisateurs du TP : deux films sont proches s'ils partagent des attributs."""
    df = load_clean().dropna(subset=["cast"]).nlargest(n_films, "vote_count").reset_index(drop=True)
    genres = df["genres"].str.get_dummies("|").add_prefix("g:")
    cast = df["cast"].str.get_dummies("|")
    cast = cast.loc[:, cast.sum().sort_values(ascending=False).index[:top_people]].add_prefix("a:")
    dirs = df["director"].fillna("").str.get_dummies(", ")
    dirs = dirs.loc[:, dirs.sum().sort_values(ascending=False).index[:top_people // 3]].add_prefix("r:")
    M = pd.concat([genres, cast, dirs], axis=1)
    return df, M


def my_pca(X, n=2):
    """ACP « maison » (TP4, partie 3) : centrage, matrice de covariance, vecteurs propres numpy."""
    Xc = X - X.mean(axis=0)
    C = np.cov(Xc, rowvar=False)
    vals, vecs = np.linalg.eigh(C)
    order = np.argsort(vals)[::-1][:n]
    return Xc @ vecs[:, order], vals[order] / vals.sum()


def pca_check():
    """Compare notre ACP à celle de sklearn (au signe près des axes)."""
    _, M = feature_matrix()
    X = M.to_numpy(float)
    mine, ratio_mine = my_pca(X)
    sk = PCA(n_components=2).fit(X)
    ref = sk.transform(X)
    err = max(min(np.abs(mine[:, i] - ref[:, i]).max(), np.abs(mine[:, i] + ref[:, i]).max()) for i in range(2))
    return {"variance expliquée (nous)": ratio_mine.round(4).tolist(),
            "variance expliquée (sklearn)": sk.explained_variance_ratio_.round(4).tolist(), "écart max": err}


@lru_cache(maxsize=16)
def embedding(method="pca", perplexity=30):
    df, M = feature_matrix()
    X = M.to_numpy(float)
    if method == "pca":
        Y = PCA(n_components=2, random_state=SEED).fit_transform(X)
    elif method == "tsne":
        Y = TSNE(n_components=2, perplexity=perplexity, init="pca", random_state=SEED).fit_transform(X)
    else:  # ACP à 50 dimensions puis t-SNE en 2D
        Z = PCA(n_components=50, random_state=SEED).fit_transform(X)
        Y = TSNE(n_components=2, perplexity=perplexity, init="pca", random_state=SEED).fit_transform(Z)
    return df.assign(x=Y[:, 0], y=Y[:, 1])


@lru_cache(maxsize=8)
def similarity_graph(threshold=0.6):
    """Similarité cosinus entre films -> seuil -> graphe networkx (sans boucles ni nœuds isolés)."""
    df, M = feature_matrix()
    S = cosine_similarity(M.to_numpy(float))
    np.fill_diagonal(S, 0)
    i, j = np.where(np.triu(S) >= threshold)
    G = nx.Graph()
    G.add_weighted_edges_from((df.at[a, "title"], df.at[b, "title"], float(S[a, b])) for a, b in zip(i, j))
    G.remove_edges_from(nx.selfloop_edges(G))
    G.remove_nodes_from(list(nx.isolates(G)))
    genre = dict(zip(df["title"], df["genre_main"]))
    nx.set_node_attributes(G, {n: genre.get(n, "?") for n in G}, "genre")
    return G
