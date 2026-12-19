"""
CINÉMA 360 — Rapport interactif Dash (Master TIW / Data Science — Analyse de données).

Lancer :  pip install -r requirements.txt   puis   python dashboard/app.py   ->  http://127.0.0.1:8050
"""
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

import analysis as A

NUM = A.NUM_VARS
# thème « salle de cinéma » (mêmes couleurs que le site)
import plotly.io as pio
CINE = ["#e8b64c", "#4fc3d9", "#ff8a3d", "#b58cff", "#9ad36a", "#4f9dff", "#ff5468", "#d8b98a", "#f5d78e", "#c76b7e"]
pio.templates["cinema"] = go.layout.Template(layout=go.Layout(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", colorway=CINE,
    font=dict(family="DM Sans, Helvetica, Arial, sans-serif", color="#d8cab3", size=12),
    xaxis=dict(gridcolor="#2e161b", zerolinecolor="#46232a", linecolor="#46232a"),
    yaxis=dict(gridcolor="#2e161b", zerolinecolor="#46232a", linecolor="#46232a"),
    legend=dict(bgcolor="rgba(0,0,0,0)"), hoverlabel=dict(bgcolor="#2a1218", bordercolor="#e8b64c", font_color="#f4ead5"),
    coloraxis=dict(colorscale=[[0, "#4f9dff"], [0.5, "#2a1519"], [1, "#ff8a3d"]])))
TEMPLATE = "cinema"
GENRES = ["Tous"] + A.load_clean()["genre_main"].value_counts().head(10).index.tolist()

app = Dash(__name__, title="CINÉMA 360 — Rapport", suppress_callback_exceptions=False)
server = app.server


# ---------------------------------------------------------------- petits utilitaires d'affichage
def card(title, *children, note=None):
    return html.Div([html.H3(title), *children] + ([html.P(note, className="note")] if note else []), className="card")


def table(df, page=10):
    return dash_table.DataTable(
        data=df.to_dict("records"), columns=[{"name": str(c), "id": str(c)} for c in df.columns], page_size=page,
        style_table={"overflowX": "auto"}, style_cell={"fontFamily": "DM Sans, sans-serif", "fontSize": 13, "padding": "4px 8px",
                                                       "maxWidth": 380, "whiteSpace": "normal", "textAlign": "left"},
        style_header={"fontWeight": 600, "backgroundColor": "#2a1218", "color": "#f5d78e", "border": "1px solid #46232a",
                      "fontFamily": "DM Mono, monospace", "fontSize": 11, "textTransform": "uppercase"},
        style_data={"backgroundColor": "#1f0d12", "color": "#f4ead5", "border": "1px solid #2e161b"})


def ctrl(label, comp):
    return html.Div([html.Label(label), comp], className="ctrl")


def dd(id_, options, value, multi=False):
    opts = [{"label": v, "value": k} for k, v in options.items()] if isinstance(options, dict) else options
    return dcc.Dropdown(id=id_, options=opts, value=value, multi=multi, clearable=False)


def graph_fig(G, pos, color, title="", hover=None, size=None):
    ex, ey = [], []
    for a, b in G.edges():
        ex += [pos[a][0], pos[b][0], None]; ey += [pos[a][1], pos[b][1], None]
    nodes = list(G)
    fig = go.Figure([go.Scattergl(x=ex, y=ey, mode="lines", line=dict(width=.4, color="rgba(160,120,120,.25)"), hoverinfo="skip"),
                     go.Scattergl(x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers",
                                  marker=dict(size=size or 6, color=color, colorscale=[[0, "#3a1d22"], [0.5, "#b8862e"], [1, "#f5d78e"]], line=dict(width=0)),
                                  text=hover or nodes, hoverinfo="text")])
    fig.update_layout(template=TEMPLATE, title=title, showlegend=False, height=560, margin=dict(l=0, r=0, t=40, b=0),
                      xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"))
    return fig


# ================================================================ onglets
def tab_intro():
    df = A.load_clean()
    return html.Div([
        card("Question de recherche",
             html.P("Qu'est-ce qui distingue les films à succès entre 2000 et 2025 ? On croise 5 879 films réels "
                    "(IMDb, Wikidata, Wikipédia) pour étudier les liens entre budget, recettes, note, popularité, "
                    "genres et casting."),
             html.Ul([html.Li(f"{len(df):,} films · {df['budget'].notna().sum():,} avec budget · "
                              f"{df['revenue'].notna().sum():,} avec recettes".replace(",", " ")),
                      html.Li("Sources : IMDb Non-Commercial Datasets, Wikidata (SPARQL), API Wikimedia Pageviews — "
                              "collecte et fusion par scripts/build_real_data.py"),
                      html.Li("Chaque section applique un TP du cours : Exploration (TP Introduction), Clustering, "
                              "Réseaux (TP Gephi + Networkx), Transformations de données.")])),
        card("Aperçu des données (df.head)", table(df[["title", "year", "genres", "runtime", "vote_average",
                                                       "vote_count", "budget", "revenue", "director", "cast"]].head(8), 8)),
        card("Nettoyage effectué", table(A.cleaning_report()),
             note="Durées < 40 min ou > 300 min et montants < 1 000 $ remplacés par NaN (erreurs de saisie Wikidata). "
                  "Les montants et compteurs, très asymétriques, sont passés en log10. Les lignes manquantes sont "
                  "retirées analyse par analyse (dropna sur les seules colonnes utilisées)."),
    ])


def tab_explore():
    return html.Div([
        card("Distribution d'une variable",
             html.Div([ctrl("Variable", dd("ex-var", NUM, "log_revenue")),
                       ctrl("Nombre de classes (bins)", dcc.Slider(id="ex-bins", min=10, max=120, step=10, value=40,
                                                                    marks=None, tooltip={"placement": "bottom"})),
                       ctrl("Genre (Shapiro-Wilk)", dd("ex-genre", [{"label": g, "value": g} for g in GENRES], "Tous"))],
                      className="row"),
             html.Div([html.Div(dcc.Graph(id="ex-hist"), className="col2"), html.Div(id="ex-desc", className="col1")],
                      className="row"),
             html.Div(id="ex-shapiro", className="result"),
             note="En gris : 1 000 valeurs tirées d'une loi normale de même moyenne et même écart-type (np.random.normal). "
                  "L'écart entre les deux montre que la moyenne et l'écart-type ne suffisent pas à décrire la variable."),
        card("Matrice de corrélation",
             html.Div([ctrl("Méthode", dd("ex-method", {"pearson": "Pearson (linéaire)", "spearman": "Spearman (rangs)"},
                                           "spearman"))], className="row"),
             dcc.Graph(id="ex-corr"),
             note="Pearson mesure une relation linéaire et est sensible aux valeurs extrêmes ; Spearman mesure une "
                  "relation monotone. Un écart important entre les deux signale une relation non linéaire ou des outliers."),
        card("Nuage de points interactif",
             html.Div([ctrl("Axe x", dd("ex-x", NUM, "log_budget")), ctrl("Axe y", dd("ex-y", NUM, "log_revenue")),
                       ctrl("Couleur", dd("ex-c", {"genre_main": "Genre principal", "franchise": "Franchise"}, "franchise"))],
                      className="row"),
             dcc.Graph(id="ex-scatter"), html.Div(id="ex-scatter-txt", className="result")),
    ])


def tab_cluster():
    return html.Div([
        card("Paramètres",
             html.Div([ctrl("Variables", dd("cl-vars", NUM, ["log_budget", "log_revenue", "vote_average", "log_votes"], multi=True)),
                       ctrl("Algorithme", dd("cl-algo", {"kmeans": "K-means", "gmm": "Gaussian Mixture",
                                                          "dbscan": "DBSCAN"}, "kmeans")),
                       ctrl("Normalisation", dd("cl-scale", {"yes": "StandardScaler (centrer-réduire)",
                                                              "no": "Aucune"}, "yes"))], className="row"),
             html.Div([ctrl("k (K-means / GMM)", dcc.Slider(id="cl-k", min=2, max=9, step=1, value=4)),
                       ctrl("Covariance (GMM)", dd("cl-cov", {"full": "full", "tied": "tied", "diag": "diag",
                                                              "spherical": "spherical"}, "full")),
                       ctrl("eps (DBSCAN)", dcc.Slider(id="cl-eps", min=.1, max=1.5, step=.05, value=.4, marks=None,
                                                       tooltip={"placement": "bottom"})),
                       ctrl("min_samples (DBSCAN)", dcc.Slider(id="cl-ms", min=3, max=30, step=1, value=8, marks=None,
                                                               tooltip={"placement": "bottom"}))], className="row")),
        html.Div(id="cl-summary", className="result"),
        html.Div([html.Div(card("Projection ACP colorée par cluster", dcc.Graph(id="cl-pca")), className="col1"),
                  html.Div(card("Choix de k : méthode du coude et silhouette (K-means)", dcc.Graph(id="cl-elbow")),
                           className="col1")], className="row"),
        card("Interprétation : centroïdes et taille des clusters (groupby)", html.Div(id="cl-table"),
             note="Les centroïdes sont calculés sur les valeurs d'origine (non normalisées) pour rester lisibles. "
                  "K-means suppose des clusters sphériques de taille comparable ; GMM autorise des formes elliptiques ; "
                  "DBSCAN repère des zones denses et isole le bruit, mais il est sensible à eps."),
    ])


def tab_network():
    return html.Div([
        card("Graphe des co-vedettes",
             html.P("Nœud = acteur (parmi les 3 têtes d'affiche Wikidata), lien = au moins un film en commun, "
                    "poids = nombre de films partagés."),
             html.Div([ctrl("Films minimum par acteur", dcc.Slider(id="nw-min", min=3, max=8, step=1, value=4)),
                       ctrl("Résolution Louvain", dcc.Slider(id="nw-res", min=.3, max=3, step=.1, value=1, marks=None,
                                                             tooltip={"placement": "bottom"})),
                       ctrl("Couleur des nœuds", dd("nw-color", {"comm": "Communauté Louvain", "deg": "Degré",
                                                                  "btw": "Intermédiarité (betweenness)", "clo": "Proximité (closeness)",
                                                                  "pr": "PageRank", "cc": "Clustering local"}, "comm"))], className="row")),
        html.Div([html.Div(card("Propriétés du réseau", html.Div(id="nw-stats")), className="col1"),
                  html.Div(card("Visualisation (spring layout)", dcc.Graph(id="nw-graph")), className="col2")],
                 className="row"),
        html.Div([html.Div(card("Distribution des degrés", dcc.Graph(id="nw-deg")), className="col1"),
                  html.Div(card("Centralités : 20 acteurs les plus et les moins connectés", html.Div(id="nw-cent")),
                           className="col1")], className="row"),
        card("Communautés détectées", html.Div(id="nw-comm"),
             note="Louvain maximise la modularité. Une résolution plus élevée produit des communautés plus nombreuses et "
                  "plus petites. Le graphe est exporté au format GraphML (data/costars.graphml) pour Gephi."),
    ])


def tab_transfo():
    return html.Div([
        card("Matrice films × attributs",
             html.P("Les 1 500 films les plus votés sont décrits par un vecteur binaire : genres, 300 acteurs et 100 "
                    "réalisateurs les plus fréquents. C'est l'analogue de la matrice films × utilisateurs du TP : deux "
                    "films sont proches s'ils partagent des attributs."),
             html.Div(id="tr-check", className="result")),
        card("Carte des films : réduction de dimension",
             html.Div([ctrl("Méthode", dd("tr-method", {"pca": "ACP (2D)", "tsne": "t-SNE (2D)",
                                                         "pca_tsne": "ACP 50D puis t-SNE 2D"}, "tsne")),
                       ctrl("Perplexité (t-SNE)", dcc.Slider(id="tr-perp", min=5, max=50, step=5, value=30))],
                      className="row"),
             dcc.Loading(dcc.Graph(id="tr-map")),
             note="L'ACP est linéaire et préserve la variance globale ; t-SNE préserve les voisinages locaux et forme des "
                  "groupes plus nets, mais les distances entre groupes ne sont pas interprétables. La perplexité règle "
                  "le nombre de voisins pris en compte."),
        card("De la similarité au réseau",
             html.Div([ctrl("Seuil de similarité cosinus", dcc.Slider(id="tr-th", min=.4, max=.9, step=.05, value=.6,
                                                                       marks=None, tooltip={"placement": "bottom"}))],
                      className="row"),
             html.Div(id="tr-gstats", className="result"), dcc.Loading(dcc.Graph(id="tr-graph"))),
    ])


def tab_method():
    rows = [("Exploration (TP Introduction)", "describe, histogrammes, comparaison à une loi normale simulée, Shapiro-Wilk, "
             "Pearson vs Spearman, nettoyage (types, valeurs aberrantes -> NaN, dropna), variance / covariance / "
             "corrélations recodées à la main"),
            ("Clustering", "K-means, Gaussian Mixture (types de covariance), DBSCAN ; avec et sans normalisation ; "
             "centroïdes par groupby, étiquetage, coude et silhouette"),
            ("Réseaux (Gephi + Networkx)", "densité, transitivité, composantes, distance moyenne et diamètre sur la plus "
             "grande composante, comparaison avec gnm_random_graph (petit monde), degrés, intermédiarité, PageRank, "
             "Louvain avec résolution variable, export GraphML"),
            ("Transformations de données", "matrice films × attributs, ACP sklearn et ACP recodée (numpy), t-SNE avec "
             "perplexité variable, ACP 50D -> t-SNE, similarité cosinus -> graphe networkx"),
            ("Dashboard (TP Dash)", "application Dash à onglets avec callbacks interactifs")]
    return html.Div([card("TPs appliqués", table(pd.DataFrame(rows, columns=["TP", "Techniques utilisées"]), 10)),
                     card("Lire une p-value", html.Ul([
                         html.Li("Un test part d'une hypothèse nulle H0 (par exemple « aucune association entre budget et "
                                 "note »). La p-value est la probabilité d'observer un résultat au moins aussi marqué si H0 "
                                 "était vraie ; si p < 0,05, on rejette H0 au seuil de 5 %."),
                         html.Li("La p-value ne mesure pas la force d'un effet : avec 5 879 films, une corrélation très faible "
                                 "devient significative. On lit toujours le coefficient (ρ, r) en plus de p."),
                         html.Li("Exemples : budget × note, ρ = −0,04 et p = 0,14 (non significatif) ; budget × recettes, "
                                 "ρ = 0,79 et p < 0,001.")])),
                     card("Corrélation ≠ causalité", html.Ul([
                         html.Li("Facteur de confusion : un gros budget va avec un gros marketing et une sortie mondiale, "
                                 "qui expliquent peut-être les recettes."),
                         html.Li("Causalité inverse : un succès attire des vues Wikipédia et des votes autant que l'inverse."),
                         html.Li("Biais de sélection : seuls les films avec au moins 20 000 votes IMDb sont inclus, et les "
                                 "budgets sont surtout connus pour les grosses productions."),
                         html.Li("Toutes nos conclusions sont donc des associations ; établir une causalité demanderait une "
                                 "expérience contrôlée ou une méthode causale dédiée.")])),
                     card("Limites", html.Ul([
                         html.Li("Budget et recettes ne sont connus que pour environ un tiers des films : l'échantillon "
                                 "financier est biaisé vers les grosses productions."),
                         html.Li("Wikidata est collaboratif : valeurs parfois manquantes, arrondies ou sur un seul marché."),
                         html.Li("Les corrélations mesurent des associations, pas des effets causaux.")]))])


def section(num, sid, title, lead, body, conclusion=None):
    return html.Section([html.H2(f"{num}. {title}"), html.P(lead, className="lead"), body] +
                        ([html.Div([html.B("À retenir : "), conclusion], className="takeaway")] if conclusion else []),
                        id=sid, className="section")


SECTIONS = [("intro", "Données et nettoyage"), ("explore", "Exploration (TP Introduction)"),
            ("cluster", "Clustering (TP Clustering)"), ("network", "Réseau des acteurs (TP Réseaux)"),
            ("transfo", "Transformations de données (TP Transformations)"), ("method", "Méthodologie et limites")]

app.layout = html.Div([
    html.Header([html.H1("CINÉMA 360 — Rapport d'analyse"),
                 html.P("Le succès des films à l'ère du numérique · Katia Bellahsene, Rayane Melzi, Anis Belaggoun · "
                        "UE Analyse de données, M2 TIW / Data Science, Université Lyon 1")]),
    html.Main([
        html.Section([html.H2("Résumé"), html.P(
            "Nous étudions 5 879 films réels sortis entre 2000 et 2025 (IMDb, Wikidata, Wikipédia) pour comprendre ce qui "
            "distingue les films à succès. Budget et recettes sont fortement liés (ρ = 0,79), mais la note IMDb ne dépend pas "
            "du budget (ρ = −0,04). Aucune variable n'est normale, d'où l'usage de Spearman. Le clustering montre un nuage "
            "continu plutôt que des groupes nets. Le réseau des co-vedettes est un petit monde structuré en « familles » de "
            "cinéma. Chaque section applique un TP du cours ; tous les graphiques sont interactifs."),
            html.Nav([html.B("Sommaire")] + [html.A(f"{i + 1}. {t}", href=f"#{k}") for i, (k, t) in enumerate(SECTIONS)],
                     className="toc")], className="section"),
        section(1, "intro", "Données et nettoyage",
                "Les données viennent de sources publiques, fusionnées par l'identifiant IMDb. Avant toute analyse, on "
                "corrige les types et les valeurs aberrantes.", tab_intro()),
        section(2, "explore", "Exploration (TP Introduction)",
                "Avant de modéliser, on regarde la forme des distributions et les relations entre variables.", tab_explore(),
                "les montants sont très asymétriques (d'où le log10), aucune variable n'est normale selon Shapiro-Wilk, et "
                "Spearman est plus adapté que Pearson à ces données."),
        section(3, "cluster", "Clustering (TP Clustering)",
                "Peut-on regrouper les films en profils types ? On compare trois algorithmes, avec et sans normalisation.",
                tab_cluster(),
                "sans normalisation, la variable de plus grande amplitude domine les distances. K-means obtient la meilleure "
                "silhouette avec k = 2 ; GMM et DBSCAN font moins bien, car les films forment un nuage continu."),
        section(4, "network", "Réseau des acteurs (TP Réseaux)",
                "On relie deux acteurs lorsqu'ils partagent l'affiche d'un film, puis on étudie la structure du réseau.",
                tab_network(),
                "transitivité environ 6 fois plus élevée qu'un graphe aléatoire de même taille, pour une distance moyenne "
                "comparable : c'est un petit monde. Louvain fait ressortir des communautés proches de « familles » de cinéma."),
        section(5, "transfo", "Transformations de données (TP Transformations)",
                "On décrit chaque film par ses genres et son casting, puis on projette ces vecteurs en 2D.", tab_transfo(),
                "l'ACP n'explique qu'environ 18 % de la variance sur 2 axes ; t-SNE forme des groupes locaux plus nets, "
                "mais ses distances globales ne sont pas interprétables."),
        section(6, "method", "Méthodologie et limites", "Synthèse des techniques utilisées et précautions de lecture.",
                tab_method()),
    ]),
])


# ================================================================ callbacks — exploration
@app.callback(Output("ex-hist", "figure"), Output("ex-desc", "children"), Output("ex-shapiro", "children"),
              Input("ex-var", "value"), Input("ex-bins", "value"), Input("ex-genre", "value"))
def explore_dist(var, bins, genre):
    x = A.load_clean()[var].dropna()
    fig = go.Figure([go.Histogram(x=x, nbinsx=bins, name="données", histnorm="probability density", opacity=.75),
                     go.Histogram(x=A.normal_bootstrap(var), nbinsx=bins, name="loi normale simulée",
                                  histnorm="probability density", opacity=.45, marker_color="#4fc3d9")])
    fig.update_layout(template=TEMPLATE, barmode="overlay", xaxis_title=NUM[var], height=380, margin=dict(t=20))
    sw = A.shapiro(var, genre)
    verdict = "on rejette la normalité" if sw["p"] < 0.05 else "on ne peut pas rejeter la normalité"
    txt = (f"Shapiro-Wilk sur « {NUM[var]} » ({genre}, n = {sw['n']}) : W = {sw['W']:.3f}, p = {sw['p']:.2e} → au seuil "
           f"de 5 %, {verdict}. Attention : sur de grands échantillons, le test rejette pour des écarts minimes.")
    return fig, table(A.describe(var), 12), txt


@app.callback(Output("ex-corr", "figure"), Input("ex-method", "value"))
def explore_corr(method):
    c = A.correlations(method)
    P, N = A.corr_pvalues(method)
    fig = px.imshow(c, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    fig.update_traces(customdata=np.dstack([P, N]),
                      hovertemplate="%{y} × %{x}<br>coefficient %{z:.2f}<br>p = %{customdata[0]:.1e} · n = %{customdata[1]}<extra></extra>")
    fig.update_layout(template=TEMPLATE, height=520, margin=dict(t=20))
    return fig


@app.callback(Output("ex-scatter", "figure"), Output("ex-scatter-txt", "children"),
              Input("ex-x", "value"), Input("ex-y", "value"), Input("ex-c", "value"))
def explore_scatter(x, y, c):
    d = A.load_clean().dropna(subset=[x, y])
    fig = px.scatter(d, x=x, y=y, color=c, hover_name="title", opacity=.6, labels=NUM, template=TEMPLATE,
                     hover_data=["year", "director"])
    fig.update_layout(height=480, margin=dict(t=20))
    from scipy import stats as st
    (p, pp), (s, ps) = st.pearsonr(d[x], d[y]), st.spearmanr(d[x], d[y])
    fp = lambda v: "p < 0,001" if v < 1e-3 else f"p = {v:.3f}"
    sig = "significative" if ps < 0.05 else "non significative"
    return fig, (f"n = {len(d)} · Pearson r = {p:.2f} ({fp(pp)}) · Spearman ρ = {s:.2f} ({fp(ps)}) → association {sig} au seuil "
                 f"de 5 %. Rappel : une corrélation, même significative, ne prouve pas qu'une variable cause l'autre.")


# ================================================================ callbacks — clustering
@app.callback(Output("cl-pca", "figure"), Output("cl-table", "children"), Output("cl-summary", "children"),
              Input("cl-vars", "value"), Input("cl-algo", "value"), Input("cl-scale", "value"), Input("cl-k", "value"),
              Input("cl-cov", "value"), Input("cl-eps", "value"), Input("cl-ms", "value"))
def clustering(cols, algo, scale, k, cov, eps, ms):
    if not cols or len(cols) < 2:
        return go.Figure(), "", "Choisissez au moins 2 variables."
    out, sil, n_cl, noise = A.run_clustering(cols, algo, k, scale == "yes", cov, eps, ms)
    fig = px.scatter(out, x="pc1", y="pc2", color="cluster", hover_name="title", opacity=.65, template=TEMPLATE,
                     category_orders={"cluster": sorted(out["cluster"].unique())})
    fig.update_layout(height=460, margin=dict(t=20), xaxis_title="Axe 1 (ACP)", yaxis_title="Axe 2 (ACP)")
    s = f"silhouette = {sil:.3f}" if sil is not None else "silhouette non calculable (moins de 2 clusters)"
    summary = f"{len(out)} films · {n_cl} clusters · {noise} points de bruit · {s}"
    return fig, table(A.centroid_table(out, cols)), summary


@app.callback(Output("cl-elbow", "figure"), Input("cl-vars", "value"), Input("cl-scale", "value"))
def clustering_elbow(cols, scale):
    if not cols or len(cols) < 2:
        return go.Figure()
    e = A.elbow(cols, scale == "yes")
    fig = go.Figure([go.Bar(x=e["k"], y=e["inertie"], name="inertie", marker_color="#5e0f1e"),
                     go.Scatter(x=e["k"], y=e["silhouette"], name="silhouette", yaxis="y2", mode="lines+markers",
                                line_color="#e8b64c")])
    fig.update_layout(template=TEMPLATE, height=460, margin=dict(t=20), xaxis_title="k",
                      yaxis=dict(title="inertie intra-cluster"),
                      yaxis2=dict(title="silhouette", overlaying="y", side="right"), legend=dict(orientation="h"))
    return fig


# ================================================================ callbacks — réseau
@app.callback(Output("nw-stats", "children"), Output("nw-graph", "figure"), Output("nw-deg", "figure"),
              Output("nw-cent", "children"), Output("nw-comm", "children"),
              Input("nw-min", "value"), Input("nw-res", "value"), Input("nw-color", "value"))
def network(min_films, res, color_by):
    G = A.costar_graph(min_films)
    st = A.network_stats(G)
    part, Q, comms = A.louvain(G, res)
    cent = A.centralities(G)
    small_world = st["Transitivité (clustering)"] > 3 * st["Transitivité graphe aléatoire"] and \
        st["Distance moyenne (LCC)"] < 1.5 * st["Distance moyenne graphe aléatoire"]
    st_tbl = pd.DataFrame({"mesure": list(st) + ["Communautés (Louvain)", "Modularité"],
                           "valeur": [round(v, 4) if isinstance(v, float) else v for v in st.values()] +
                                     [len(comms), round(Q, 3)]})
    sw_txt = ("Transitivité nettement supérieure à celle d'un graphe aléatoire de même taille et distance moyenne "
              "comparable : le réseau a les propriétés d'un petit monde." if small_world else
              "Le réseau ne présente pas clairement les propriétés d'un petit monde.")
    pos = A.layout(G)
    deg = dict(G.degree())
    COLS = {"deg": "degré", "btw": "intermédiarité", "clo": "proximité", "pr": "pagerank", "cc": "clustering local"}
    metric = dict(zip(cent["acteur"], cent[COLS.get(color_by, "degré")]))
    color = [CINE[part[n] % len(CINE)] for n in G] if color_by == "comm" else [metric[n] for n in G]
    hover = [f"{n}<br>{G.nodes[n]['films']} films · degré {deg[n]} · communauté {part[n]}" for n in G]
    fig = graph_fig(G, pos, color, hover=hover, size=[4 + np.sqrt(deg[n]) * 1.5 for n in G])
    dfig = px.histogram(x=list(deg.values()), nbins=40, template=TEMPLATE, labels={"x": "degré"}, log_y=True)
    dfig.update_layout(height=360, margin=dict(t=20), yaxis_title="nombre d'acteurs (échelle log)")
    c = cent.round(4)[["acteur", "films", "degré", "intermédiarité", "proximité", "pagerank", "clustering local"]]
    cent_div = html.Div([html.H4("Plus connectés"), table(c.head(20), 10),
                         html.H4("Moins connectés"), table(c.tail(20).iloc[::-1], 10)])
    comm_rows = [{"communauté": i, "taille": len(cm),
                  "acteurs principaux": ", ".join(sorted(cm, key=lambda a: -deg[a])[:6])} for i, cm in enumerate(comms[:12])]
    try:
        nx.write_graphml(G, A.DATA.parent / "costars.graphml")
    except OSError:
        pass
    return html.Div([table(st_tbl, 15), html.P(sw_txt, className="note")]), fig, dfig, cent_div, table(pd.DataFrame(comm_rows), 12)


# ================================================================ callbacks — transformations
@app.callback(Output("tr-check", "children"), Input("tr-method", "value"))
def transfo_check(_):
    _, M = A.feature_matrix()
    c = A.pca_check()
    return (f"Matrice {M.shape[0]} films × {M.shape[1]} attributs. ACP recodée à la main (numpy) vs sklearn : variance "
            f"expliquée {c['variance expliquée (nous)']} vs {c['variance expliquée (sklearn)']}, écart maximal entre "
            f"projections {c['écart max']:.1e} (identiques au signe des axes près).")


@app.callback(Output("tr-map", "figure"), Input("tr-method", "value"), Input("tr-perp", "value"))
def transfo_map(method, perp):
    d = A.embedding(method, perp)
    fig = px.scatter(d, x="x", y="y", color="genre_main", hover_name="title", hover_data=["year", "director"],
                     opacity=.7, template=TEMPLATE)
    fig.update_layout(height=560, margin=dict(t=20), xaxis_title="", yaxis_title="")
    return fig


@app.callback(Output("tr-graph", "figure"), Output("tr-gstats", "children"), Input("tr-th", "value"))
def transfo_graph(th):
    G = A.similarity_graph(round(th, 2))
    if G.number_of_nodes() == 0:
        return go.Figure(), "Aucun lien à ce seuil."
    part, Q, comms = A.louvain(G)
    pos = A.layout(G)
    fig = graph_fig(G, pos, [CINE[part[n] % len(CINE)] for n in G], hover=[f"{n} ({G.nodes[n]['genre']})" for n in G])
    txt = (f"{G.number_of_nodes()} films reliés, {G.number_of_edges()} liens, "
           f"{nx.number_connected_components(G)} composantes, {len(comms)} communautés Louvain (modularité {Q:.2f}).")
    return fig, txt


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
