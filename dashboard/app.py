"""
CINÉMA 360 — Rapport interactif Dash (Master TIW / Data Science — Analyse de données).

Lancer :  pip install -r requirements.txt   puis   python dashboard/app.py   ->  http://127.0.0.1:8050
"""
import os

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

import analysis as A

import json
NUM = A.NUM_VARS
_AN_FILE = A.DATA.parent / "analyses.js"
AN = json.loads(_AN_FILE.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";")) if _AN_FILE.exists() else None


def fr(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def fp(p):
    return "p < 0,001" if p < 1e-3 else f"p = {fr(p, 3)}"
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

# DASH_BASE_PATH : préfixe d'URL quand le rapport est servi sous un sous-chemin (ex. « /rapport/ » sur le serveur)
_BASE = os.environ.get("DASH_BASE_PATH", "/")
app = Dash(__name__, title="CINÉMA 360 — Rapport", suppress_callback_exceptions=False, url_base_pathname=_BASE)
server = app.server


# ---------------------------------------------------------------- le site CINÉMA 360 (captures cliquables)
SITE_URL = os.environ.get("SITE_URL", "https://projetad.rayanemelzi.dev/").rstrip("/") + "/"
SITE_PAGES = [  # (capture, chemin dans le site, nom, question)
    ("hall", "#/hall", "Le hall", "L'accueil : chiffres clés, programme en 4 actes et lien vers ce rapport."),
    ("projet", "#/d/projet", "Avant-propos · Le projet", "L'objectif, les 9 questions de départ et leurs réponses, la provenance des données."),
    ("salle", "#/salle", "La salle", "Chaque fauteuil est un film ; la salle se réorganise par année, genre, recettes, note ou profil."),
    ("genres", "#/d/genres", "Acte I · Genres", "Quels genres obtiennent les meilleures notes, les meilleures recettes ?"),
    ("franchises", "#/d/franchises", "Acte I · Franchises", "Les franchises dominent-elles toujours le cinéma ?"),
    ("talents", "#/d/talents", "Acte I · Talents", "Les acteurs et réalisateurs sont-ils associés au succès d'un film ?"),
    ("gaming", "#/d/gaming", "Acte I · Jeux vidéo", "Les adaptations de jeux vidéo réussissent-elles au cinéma ?"),
    ("boxoffice", "#/d/boxoffice", "Acte II · Box-office", "Un gros budget garantit-il le succès ?"),
    ("popularity", "#/d/popularity", "Acte II · Popularité", "Un film très populaire est-il nécessairement bien noté ?"),
    ("social", "#/d/social", "Acte III · Réseaux sociaux", "L'attention en ligne est-elle associée au succès ?"),
    ("streaming", "#/d/streaming", "Acte III · Streaming", "Succès en salle et succès sur Netflix vont-ils de pair ?"),
    ("profiles", "#/d/profiles", "Acte IV · Profils de films", "Peut-on dégager des profils types ? (K-means, GMM, DBSCAN)"),
    ("reseau", "#/d/reseau", "Acte IV · Réseau des acteurs", "Le réseau des co-vedettes forme-t-il des communautés ?"),
    ("transfo", "#/d/transfo", "Acte IV · Carte des films", "Peut-on représenter les films en 2D ? (ACP, t-SNE)"),
    ("regression", "#/d/regression", "Acte IV · Régression", "Quels facteurs sont associés aux recettes, toutes choses égales par ailleurs ?"),
    ("exploration", "#/d/exploration", "Coulisses · Exploration", "Les variables sont-elles normales ? Comment sont-elles liées ?"),
    ("explorer", "#/d/explorer", "Coulisses · Explorateur", "Toute la base, film par film."),
    ("quality", "#/d/quality", "Coulisses · Sources & qualité", "D'où viennent les données, avec quelles précautions ?"),
    ("studio", "#/studio", "Le studio", "« Produisez votre film » : la régression prédit son box-office."),
    ("jeux", "#/jeux", "Les jeux", "Quiz du box-office et duel entre deux films."),
]
PAGE = {p[0]: p for p in SITE_PAGES}


def shot(key, big=False):
    """Capture d'une page du site ; un clic ouvre la page d'origine dans un nouvel onglet."""
    k, path, name, q = PAGE[key]
    return html.A([html.Div(html.Img(src=app.get_asset_url(f"captures/{k}.jpg"), alt=f"Capture : {name}"), className="shot-img"),
                   html.Div([html.Span(name, className="shot-k"), html.P(q), html.Span("Ouvrir dans le site →", className="shot-go")],
                            className="shot-txt")],
                  href=SITE_URL + path, target="_blank", rel="noopener", className="shot big" if big else "shot")


def site_link(key):
    return html.Div([html.H4("Dans le site"), shot(key, big=True)], className="site-link")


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
def tab_objectif():
    questions = [
        ("Un gros budget garantit-il le succès ?", "box-office"), ("Quels genres réussissent, et auprès de qui ?", "genres"),
        ("Un film populaire est-il forcément apprécié ?", "popularité"), ("Les franchises dominent-elles le cinéma ?", "franchises"),
        ("Les stars font-elles le succès ?", "talents, réseau"), ("Les adaptations de jeux vidéo réussissent-elles ?", "jeux vidéo"),
        ("Le buzz en ligne va-t-il avec le succès ?", "réseaux sociaux"), ("Les plateformes de streaming font-elles concurrence au cinéma ?", "streaming"),
        ("Peut-on dégager des profils types de films ?", "profils, carte des films")]
    sources = [
        ("IMDb", "fichiers officiels title.basics et title.ratings", "Base centrale : longs métrages de 2000 à 2025 avec au moins 20 000 votes, pour des notes fiables (5 879 films)."),
        ("Wikidata", "requêtes SPARQL par lots de 150 films", "Budget et recettes en dollars, date de sortie précise au jour, réalisateur, trois têtes d'affiche, franchise, adaptation de jeu vidéo."),
        ("Wikipédia", "API Wikimedia Pageviews (5 requêtes/s max.)", "Vues de l'article : moyenne mensuelle et courbe autour de la sortie. Mesure l'attention du public."),
        ("TweetAMovie", "jeu de données Mendeley, indexé par IMDb", "368 726 tweets et leur sentiment, pour mesurer le buzz."),
        ("Netflix", "rapports Excel « What We Watched »", "Heures vues par film et par semestre, rapprochées par titre et année : le succès en streaming."),
        ("BLS / FRED", "indice des prix CPI-U", "Pour comparer les recettes en dollars constants.")]
    return html.Div([
        card("L'objectif premier",
             html.P("Qu'est-ce qui fait le succès d'un film aujourd'hui ? Entre 2000 et 2025, les franchises se sont multipliées, "
                    "les adaptations de jeux vidéo sont devenues des succès, et le public parle des films sur Wikipédia et les "
                    "réseaux sociaux avant de les regarder en streaming. Nous voulons vérifier, chiffres à l'appui, ce que l'on "
                    "croit savoir sur le succès d'un film, et voir si l'ère du numérique raconte un autre succès que le box-office. "
                    "Le point de départ est aussi personnel : nous allons peu au cinéma et regardons surtout des films en streaming. "
                    "D'où une question qui traverse le projet : les plateformes de streaming font-elles concurrence aux salles ?"),
             html.Div([html.Div([html.B(t), html.Span(d)], className="dim") for t, d in (
                 ("Succès commercial", "recettes mondiales et rentabilité"), ("Succès critique", "note moyenne IMDb"),
                 ("Attention", "vues Wikipédia, tweets, heures Netflix"))], className="dims")),
        card("Les questions posées au départ",
             html.P("Listées avant toute collecte, elles ont guidé le choix des sources. Sur le site, chacune est devenue un "
                    "dossier qui se termine par un verdict chiffré.", className="note"),
             html.Ol([html.Li([q, html.Span(f" — dossier {d}", className="qdos")]) for q, d in questions], className="qlist")),
        card("Comment et pourquoi nous avons récupéré les données",
             html.P("Trois règles : des données réelles, publiques et gratuites, accessibles sans clé d'API (d'où l'abandon de TMDB). "
                    "Tout est automatisé dans scripts/build_real_data.py ; les sources sont rattachées par l'identifiant IMDb, les "
                    "téléchargements mis en cache, et une requête en échec arrête le script plutôt que de produire des données fausses."),
             html.Div([html.Div([html.B(n), html.Span(h, className="how"), html.P(w)], className="src") for n, h, w in sources],
                      className="srcs")),
    ])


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
        interp_clustering(),
        card("Interprétation : centroïdes et taille des clusters (groupby)", html.Div(id="cl-table"),
             note="Les centroïdes sont calculés sur les valeurs d'origine (non normalisées) pour rester lisibles. "
                  "K-means suppose des clusters sphériques de taille comparable ; GMM autorise des formes elliptiques ; "
                  "DBSCAN repère des zones denses et isole le bruit, mais il est sensible à eps."),
    ])


def interp_clustering():
    if not AN:
        return html.Div()
    C = AN["clustering"]; L = C["pca"]["loadings"]; ex = C["pca"]["explained"]; lab = C["labels"]
    top = sorted(zip(lab, L[0]), key=lambda t: -abs(t[1]))[:3]
    return card("Interprétation des résultats (six variables du site, scikit-learn)", html.Ul([
        html.Li([html.B(f"Axe 1 de l'ACP ({fr(100 * ex[0], 0)} %) : l'ampleur du succès. "),
                 "Toutes les variables y sont positives ; les plus liées : " + ", ".join(f"{n} ({fr(v)})" for n, v in top) +
                 ". À droite les films très vus et très rentables, à gauche les films confidentiels."]),
        html.Li([html.B(f"Axe 2 ({fr(100 * ex[1], 0)} %) : blockbuster contre film apprécié. "),
                 f"Le budget ({fr(L[1][0])}) s'oppose à la note ({fr(L[1][3])}) : à niveau de succès comparable, les films les plus chers "
                 "sont les moins bien notés. Deux valeurs propres dépassent 1 (critère de Kaiser)."]),
        html.Li([html.B("K-means : "), f"meilleure silhouette pour k = 2 ({fr(C['kmeans']['2']['silhouette'])}), puis "
                 f"{fr(C['kmeans']['4']['silhouette'])} pour k = 4. Avec 4 groupes, on lit quatre profils : grosses productions mal "
                 "notées, gros succès, petits films peu vus, petits budgets rentables."]),
        html.Li([html.B("Gaussian Mixture : "), f"moins bien à k égal (silhouette {fr(C['gmm']['4']['silhouette'])} pour k = 4) : ses "
                 "ellipses se chevauchent davantage."]),
        html.Li([html.B("DBSCAN : "), f"avec eps = 0,5, {C['dbscan']['runs']['0.5']['noise']} films sur {len(C['ids'])} sont du bruit ; "
                 "au-delà, tout fusionne. Il n'y a pas de zones denses bien séparées."]),
        html.Li([html.B("Conclusion : "), "les films forment un nuage continu, pas des familles naturelles. Les profils servent à "
                 "décrire, pas à classer."])]))


def interp_network():
    if not AN:
        return html.Div()
    N = AN["network"]; Nl = N["nulls"]; S = N["success"]
    rows = [[f"Graphe aléatoire ({Nl['er']['n']} tirages)", fr(Nl["T"], 4), f"{fr(Nl['er']['T'], 4)} ± {fr(Nl['er']['T_sd'], 4)}",
             f"z = {fr(Nl['er']['zT'], 0)}", fr(Nl["Q"], 3), f"{fr(Nl['er']['Q'], 3)} ± {fr(Nl['er']['Q_sd'], 3)}", f"z = {fr(Nl['er']['zQ'], 0)}"],
            [f"Degrés conservés ({Nl['deg']['n']} tirages)", fr(Nl["T"], 4), f"{fr(Nl['deg']['T'], 4)} ± {fr(Nl['deg']['T_sd'], 4)}",
             f"z = {fr(Nl['deg']['zT'], 0)}", fr(Nl["Q"], 3), f"{fr(Nl['deg']['Q'], 3)} ± {fr(Nl['deg']['Q_sd'], 3)}", f"z = {fr(Nl['deg']['zQ'], 0)}"]]
    nulls = pd.DataFrame(rows, columns=["Modèle nul", "Transitivité réelle", "Transitivité du modèle", "Écart",
                                        "Modularité réelle", "Modularité du modèle", "Écart "])
    LG = {"en": "anglais", "hi": "hindi", "tr": "turc"}
    comm = pd.DataFrame([{"acteurs": c["acteurs"], "acteurs les plus connectés": ", ".join(c["top"]),
                          "langue principale": f"{LG.get(c['langue'], c['langue'])} ({round(100 * c['part_langue'])} %)",
                          "genre principal": f"{c['genre']} ({round(100 * c['part_genre'])} %)", "note médiane": c["note"],
                          "recettes médianes (M$)": c["recettes"]} for c in N["communities"]])
    nodes = N["nodes"]
    idx = [i for i, v in enumerate(S["rev"]) if v is not None]
    fig = go.Figure(go.Scattergl(x=[nodes[i]["deg"] for i in idx], y=[S["rev"][i] for i in idx], mode="markers",
                                 text=[nodes[i]["id"] for i in idx], marker=dict(size=5, color="#e8b64c", opacity=.55)))
    fig.update_layout(template=TEMPLATE, height=380, margin=dict(t=20), xaxis_title="degré (nombre de partenaires)",
                      yaxis=dict(type="log", title="recettes médianes de ses films (M$)"))
    return html.Div([
        card("Ces structures sont-elles dues au hasard ?", table(nulls, 5),
             note=f"Le z (écart en nombre d'écarts-types) dépasse largement 3 : ni le petit monde ni les communautés ne sont dus au "
                  f"hasard. Même en gardant le nombre de partenaires de chaque acteur, la transitivité du modèle reste "
                  f"{fr(Nl['T'] / Nl['deg']['T'], 1)} fois plus faible : les acteurs tournent réellement en cercles. La modularité reste "
                  f"modeste ({fr(Nl['Q'])}) : les communautés existent mais se recouvrent."),
        html.Div([html.Div(card("Centralité et succès", dcc.Graph(figure=fig),
                                note=f"Degré × recettes médianes : ρ = {fr(S['rho_rev'])} ({fp(S['p_rev'])}). Degré × note médiane : "
                                     f"ρ = {fr(S['rho_note'])} ({fp(S['p_note'])}, non significatif). Les acteurs connectés jouent dans des "
                                     "films qui rapportent plus, pas dans des films mieux notés : comme pour le budget, l'argent va avec "
                                     "l'argent. Le budget est ici un facteur de confusion (les grosses productions réunissent plus de stars)."),
                           className="col1"),
                  html.Div(card("Qui sont les communautés ?", table(comm, 13),
                                note="Une seule communauté se distingue par la culture : le cinéma indien (73 % de films en hindi, note "
                                     "médiane 7,2). Les autres sont anglophones et mélangent action et comédie : ce sont des cercles "
                                     "d'acteurs qui tournent souvent ensemble (génération, studios, franchises), pas des genres. "
                                     f"La note diffère entre communautés (Kruskal-Wallis, {fp(N['kruskal_note']['p'])}), surtout à cause du "
                                     "cinéma indien."), className="col1")], className="row")])


def interp_transfo():
    if not AN:
        return html.Div()
    T = AN["transfo"]["pca_top"]
    li = lambda a: ", ".join(f"{n} ({fr(v)})" for n, v in a)  # noqa: E731
    return card("Interprétation : que montrent l'ACP et t-SNE ?", html.Ul([
        html.Li([html.B("Axe 1 de l'ACP : spectacle contre drame. "), f"Positif : {li(T[0]['pos'])} ; négatif : {li(T[0]['neg'])}."]),
        html.Li([html.B("Axe 2 : léger contre sombre. "), f"Positif : {li(T[1]['pos'])} ; négatif : {li(T[1]['neg'])}."]),
        html.Li("Les axes ne sont portés que par des genres : les acteurs et réalisateurs, trop nombreux et rares chacun, n'y pèsent "
                "presque rien. L'ACP résume les films par leur genre et perd le casting."),
        html.Li("t-SNE préserve les voisinages et garde cette information : ses îlots réunissent des films qui partagent un réalisateur, "
                "des acteurs ou une saga. Pour des données binaires et creuses, une méthode non linéaire et locale est plus adaptée.")]))


def tab_streaming():
    if not AN or "streaming" not in AN:
        return html.Div()
    S = AN["streaming"]; y = [v for v in S["years"] if v <= 2025]
    col = ["#e0702a" if 2020 <= v <= 2021 else "#5a3a3f" if v >= 2023 else "#e8b64c" for v in y]
    f1 = go.Figure([go.Bar(x=y, y=[S["top20"][str(v)] for v in y], marker_color=col, name="Top 20 (Md$ constants)"),
                    go.Scatter(x=y, y=[S["coverage"][str(v)] for v in y], yaxis="y2", mode="lines+markers", name="Couverture des recettes",
                               line=dict(color="#4fc3d9", dash="dot"))])
    f1.update_layout(template=TEMPLATE, height=380, margin=dict(t=30), legend=dict(orientation="h", y=1.12),
                     yaxis=dict(title="Md$ (dollars 2025)"), yaxis2=dict(overlaying="y", side="right", tickformat=".0%", range=[0, .6]))
    yo = [v for v in map(int, S["orig_share"]) if v >= 2013]
    f2 = go.Figure(go.Bar(x=yo, y=[S["orig_share"][str(v)] for v in yo], marker_color=["#e0702a" if v == 2020 else "#4fc3d9" for v in yo],
                          text=[S["orig_count"].get(str(v), 0) for v in yo], textposition="outside"))
    f2.update_layout(template=TEMPLATE, height=340, margin=dict(t=20), yaxis=dict(tickformat=".0%", title="part des films de l'année"))
    H = S["hours"]; order = ["Originaux streaming", "Films de salle récents", "Films de salle plus anciens", "Hors base"]
    f3 = go.Figure(go.Bar(orientation="h", y=["Originaux streaming", "Films de salle sortis depuis 2021", "Films de salle plus anciens", "Hors de notre base"],
                          x=[H[k] for k in order], marker_color=["#4fc3d9", "#e8b64c", "#e8b64c", "#5a3a3f"]))
    f3.update_layout(template=TEMPLATE, height=340, margin=dict(t=20, l=220), xaxis=dict(tickformat=".0%"), yaxis=dict(autorange="reversed"))
    P = S["top20_periods"]; salle = H["Films de salle récents"] + H["Films de salle plus anciens"]
    return html.Div([
        card("Le box-office des grands films, année par année", dcc.Graph(figure=f1),
             note=f"Recettes cumulées des 20 plus gros films de chaque année, en dollars constants 2025. Moyenne annuelle : {fr(P['2000-2012'], 1)} Md$ "
                  f"en 2000-2012, {fr(P['2013-2019'], 1)} Md$ en 2013-2019 (essor des originaux Netflix), {fr(P['2020-2021'], 1)} Md$ en 2020-2021 "
                  "(salles fermées). Après 2022, Wikidata ne donne les recettes que de 9 à 15 % des films (pointillés) : la baisse de 2023-2025 "
                  "est un manque de données, pas une chute réelle."),
        html.Div([html.Div(card("La part des films nés sur une plateforme", dcc.Graph(figure=f2),
                                note=f"Films de la base sortis sur Netflix moins de 60 jours après leur sortie : 1 % en 2015, "
                                     f"{round(100 * S['orig_share']['2019'])} % en 2019, {round(100 * S['orig_share']['2020'])} % en 2020, "
                                     f"{round(100 * S['orig_share']['2024'])} % en 2024 ({S['n_orig']} films au total)."), className="col1"),
                  html.Div(card("Que regarde-t-on sur Netflix ?", dcc.Graph(figure=f3),
                                note=f"{round(100 * salle)} % des heures de films vont à des films sortis d'abord en salle (âge médian "
                                     f"{int(S['age_median'])} ans) ; plus un film a rapporté en salle, plus il est regardé ensuite "
                                     f"(ρ = {fr(S['rho_hours_rev'])}, {fp(S['p_hours_rev'])}). Les originaux sont moins bien notés "
                                     f"({fr(S['note_orig'], 1)} contre {fr(S['note_salle'], 1)}, {fp(S['p_note'])})."), className="col1")],
                 className="row"),
        html.Div([html.B("Interprétation. "),
                  "Les plateformes produisent une part croissante des films que le public regarde, sans passer par la salle. Mais nos données "
                  "montrent plutôt une coexistence qu'un remplacement : le box-office des grands films a progressé jusqu'en 2019, malgré l'essor "
                  "du streaming, et c'est le Covid qui l'a effondré. Sur Netflix, près de la moitié des heures de films reviennent à des films de "
                  "salle, surtout à ceux qui y ont réussi : le streaming leur offre une seconde vie. Limites : nous n'avons ni le nombre "
                  "d'entrées (les recettes suivent aussi le prix des billets) ni les recettes de la plupart des films récents, et la fermeture "
                  "des salles coïncide avec l'essor du streaming."], className="result")])


def tab_regression():
    if not AN:
        return html.Div()
    R = AN["regression"]
    rows = pd.DataFrame([{"variable": r["var"], "coefficient": fr(r["coef"], 3),
                          "effet sur les recettes": ("×10 de budget → ×" if r["var"].startswith("Budget") else "×") + fr(r["mult"], 2),
                          "p-value": fp(r["p"]), "": "significatif" if r["p"] < .05 else "ns"} for r in R["rows"]])
    g = {r["var"]: r for r in R["rows"]}
    return html.Div([card(f"Régression linéaire du log10 des recettes ({R['n']} films, R² = {fr(R['r2'])})", table(rows, 10),
                          note="Moindres carrés ordinaires (numpy). Les coefficients se lisent en log10 : un coefficient b multiplie "
                               "les recettes par 10^b pour une unité de la variable."),
                     html.Div([html.B("Interprétation. "),
                               f"À autres variables égales, multiplier le budget par 10 multiplie les recettes par environ "
                               f"{fr(g['Budget (log10)']['mult'], 1)} (élasticité {fr(g['Budget (log10)']['coef'])}) ; chaque point de "
                               f"note IMDb en plus va avec des recettes ×{fr(g['Note IMDb']['mult'])} ; une franchise ×{fr(g['Franchise']['mult'])} ; "
                               f"un drame ×{fr(g['Genre Drame']['mult'])}. Durée, année, horreur, animation et jeux vidéo ne sont pas "
                               f"significatifs. Le modèle explique {round(100 * R['r2'])} % de la variance : le reste dépend de facteurs "
                               "absents (marketing, concurrence, bouche-à-oreille)."], className="result")])


def tab_answers():
    V = [("Un gros budget garantit-il le succès ?", "Budget et recettes : ρ = 0,79. Mais la rentabilité médiane est presque la même quel que soit le budget (×2,5 à ×2,9), et la note n'en dépend pas (ρ = −0,04, p = 0,14)."),
         ("Quels genres réussissent ?", "Les mieux notés (Documentaire 7,75 ; Histoire 7,2) ne sont pas les plus rentables (Aventure, Animation, SF : 240 à 300 M$ de recettes médianes, contre environ 65 M$ pour le Drame)."),
         ("Populaire = apprécié ?", "Faiblement : votes × note ρ = 0,27 ; vues Wikipédia × note ρ = 0,21 (p < 0,001)."),
         ("Les franchises dominent-elles ?", "Recettes médianes de 354 M$ contre 72 M$ (Mann-Whitney, p < 0,001), pour une note presque égale (6,5 contre 6,6). Leur part reste stable, environ 14 à 15 % des films."),
         ("Les stars font-elles le succès ?", "Avec deux stars ou plus, 194 M$ de recettes médianes contre 85 M$, mais un budget deux fois plus élevé et une note qui n'est pas meilleure. Dans le réseau, les acteurs connectés jouent dans des films qui rapportent plus (ρ = 0,32), pas mieux notés."),
         ("Les jeux vidéo au cinéma ?", "Moins bien notés (6,0 contre 6,6, p < 0,001) mais en progrès (5,5 avant 2016, 6,3 depuis)."),
         ("Le buzz fait-il le succès ?", "Vues Wikipédia × recettes ρ = 0,53, mais tweets × recettes ρ = 0,16 seulement ; le sentiment des tweets suit la note (ρ = 0,31)."),
         ("Le streaming fait-il concurrence au cinéma ?", "Plutôt une coexistence : les originaux Netflix font 12 % des films populaires de 2019 et 26 % de ceux de 2020, mais le box-office des 20 plus gros films est passé de 15,5 à 20,3 Md$ par an (2000-2012 puis 2013-2019) avant l'effondrement du Covid ; 45 % des heures Netflix vont à des films de salle."),
         ("Des profils types ?", "Non : un nuage continu (silhouette maximale 0,32). Quatre profils descriptifs avec K-means.")]
    return html.Div([card("Les 9 questions de départ et leurs réponses", table(pd.DataFrame(V, columns=["Question", "Verdict"]), 10),
                          note="Chiffres sur l'ensemble de la base, calculés en Python (scipy.stats). Ce sont des associations, pas des "
                               "causalités : voir la section suivante.")])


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
        interp_network(),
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
        interp_transfo(),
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


SECTIONS = [("objectif", "Objectif, questions et données"), ("site", "Le site CINÉMA 360 en images"), ("intro", "Données et nettoyage"), ("explore", "Exploration (TP Introduction)"),
            ("cluster", "Clustering (TP Clustering)"), ("network", "Réseau des acteurs (TP Réseaux)"),
            ("transfo", "Transformations de données (TP Transformations)"), ("streaming", "Le streaming fait-il concurrence au cinéma ?"), ("regression", "Modéliser les recettes (régression)"),
            ("answers", "Réponses aux questions de départ"), ("method", "Méthodologie et limites")]

app.layout = html.Div([
    html.Header([html.A("← Retour au site", href=SITE_URL, target="_blank", rel="noopener", className="back"),
                 html.A("Le site en version Dash →", href=os.environ.get("DASH_SITE_URL", "http://127.0.0.1:8051/" if _BASE == "/" else "/app/"),
                        target="_blank", rel="noopener", className="back", style=dict(marginLeft="14px")),
                 html.H1("CINÉMA 360 — Rapport d'analyse"),
                 html.P("Le succès des films à l'ère du numérique · Katia Bellahsene, Rayane Melzi, Anis Belaggoun · "
                        "UE Analyse de données, M2 TIW / Data Science, Université Lyon 1")]),
    html.Main([
        html.Section([html.H2("Résumé"), html.P(
            "Nous étudions 5 879 films réels sortis entre 2000 et 2025 (IMDb, Wikidata, Wikipédia) pour comprendre ce qui "
            "distingue les films à succès. Budget et recettes sont fortement liés (ρ = 0,79), mais la note IMDb ne dépend pas "
            "du budget (ρ = −0,04). Aucune variable n'est normale, d'où l'usage de Spearman. Le clustering montre un nuage "
            "continu plutôt que des groupes nets. Le réseau des co-vedettes est un petit monde fait de cercles d'acteurs, très "
            "significatif face au hasard ; les acteurs les plus connectés jouent dans des films qui rapportent plus, sans être "
            "mieux notés. Chaque section applique un TP du cours ; tous les graphiques sont interactifs."),
            html.Nav([html.B("Sommaire")] + [html.A(f"{i + 1}. {t}", href=f"#{k}") for i, (k, t) in enumerate(SECTIONS)],
                     className="toc")], className="section"),
        section(1, "objectif", "Objectif, questions et données",
                "D'où part le projet, quelles questions nous nous sommes posées, et comment nous avons constitué la base.",
                tab_objectif()),
        section(2, "site", "Le site CINÉMA 360 en images",
                "Le site restitue toute l'analyse sous forme d'une « salle de cinéma ». Chaque capture ci-dessous ouvre la page "
                "correspondante du site ; chaque dossier y pose une question, donne un verdict chiffré et le détaille en graphiques.",
                html.Div([html.Div([html.A("Ouvrir le site CINÉMA 360 →", href=SITE_URL, target="_blank", rel="noopener",
                                           className="btn-gold")], className="site-cta"),
                          html.Div([shot(p[0]) for p in SITE_PAGES], className="gallery")])),
        section(3, "intro", "Données et nettoyage",
                "Les données viennent de sources publiques, fusionnées par l'identifiant IMDb. Avant toute analyse, on "
                "corrige les types et les valeurs aberrantes.", tab_intro()),
        section(4, "explore", "Exploration (TP Introduction)",
                "Avant de modéliser, on regarde la forme des distributions et les relations entre variables.",
                html.Div([tab_explore(), site_link("exploration")]),
                "les montants sont très asymétriques (d'où le log10), aucune variable n'est normale selon Shapiro-Wilk, et "
                "Spearman est plus adapté que Pearson à ces données."),
        section(5, "cluster", "Clustering (TP Clustering)",
                "Peut-on regrouper les films en profils types ? On compare trois algorithmes, avec et sans normalisation.",
                html.Div([tab_cluster(), site_link("profiles")]),
                "sans normalisation, la variable de plus grande amplitude domine les distances. K-means obtient la meilleure "
                "silhouette avec k = 2 ; GMM et DBSCAN font moins bien, car les films forment un nuage continu."),
        section(6, "network", "Réseau des acteurs (TP Réseaux)",
                "On relie deux acteurs lorsqu'ils partagent l'affiche d'un film, puis on étudie la structure du réseau.",
                html.Div([tab_network(), site_link("reseau")]),
                "transitivité environ 6 fois plus élevée qu'un graphe aléatoire de même taille, pour une distance moyenne "
                "comparable : c'est un petit monde. ces structures sont très significatives face à des réseaux aléatoires. Une seule communauté se distingue par la culture (le cinéma indien) ; les autres sont des cercles d'acteurs. Les acteurs connectés jouent dans des films qui rapportent plus, pas mieux notés."),
        section(7, "transfo", "Transformations de données (TP Transformations)",
                "On décrit chaque film par ses genres et son casting, puis on projette ces vecteurs en 2D.",
                html.Div([tab_transfo(), site_link("transfo")]),
                "l'ACP n'explique qu'environ 18 % de la variance sur 2 axes ; t-SNE forme des groupes locaux plus nets, "
                "mais ses distances globales ne sont pas interprétables."),
        section(8, "streaming", "Le streaming fait-il concurrence au cinéma ?",
                "Nous allons peu au cinéma et regardons surtout des films en streaming : les plateformes remplacent-elles les salles ?",
                tab_streaming(),
                "plutôt une coexistence qu'un remplacement : le box-office des grands films a progressé jusqu'en 2019, le Covid l'a "
                "effondré, et le streaming sert aussi de seconde vie aux films de salle."),
        section(9, "regression", "Modéliser les recettes (régression)",
                "Quels facteurs sont associés aux recettes, toutes choses égales par ailleurs ?", tab_regression(),
                "le budget est de loin le premier facteur, mais la note et le fait d'être une franchise comptent aussi."),
        section(10, "answers", "Réponses aux questions de départ",
                "Chaque question posée au début du projet, avec son verdict chiffré.", tab_answers()),
        section(11, "method", "Méthodologie et limites", "Synthèse des techniques utilisées et précautions de lecture.",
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
