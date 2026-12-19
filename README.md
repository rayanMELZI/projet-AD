# CINÉMA 360 — le succès des films à l'ère du numérique

**Groupe :** Katia Bellahsene, Rayane Melzi, Anis Belaggoun — UE Analyse de données (M2 TIW / Data Science, Lyon 1)

Analyse de **5 879 films réels** sortis entre 2000 et 2025 (IMDb, Wikidata, Wikipédia), restituée sous forme d'un **dashboard Dash**.

## Lancer le rapport Dash (livrable principal)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python dashboard/app.py
# puis ouvrir http://127.0.0.1:8050
```

Nous conseillons un environnement virtuel : dans une installation Anaconda existante, `pip` peut installer NumPy 2 alors que pandas a été compilé pour NumPy 1, et l'import de pandas échoue alors (« numpy.core.multiarray failed to import »).

L'application Dash prend la forme d'un **rapport interactif** sur une seule page : résumé, sommaire, une section par TP (texte d'analyse, graphiques interactifs, encadré « À retenir »), puis méthodologie et limites. Aucune clé ni connexion n'est nécessaire : elle lit `data/movies.csv`, déjà présent dans le dépôt. Le premier affichage prend environ 30 secondes (calcul des distances du réseau et de t-SNE), ensuite les résultats sont en cache.

## Site web interactif : l'affichage D3, les calculs en Python

Le site (`index.html`, en ligne sur https://projetadrefonte.rayanemelzi.dev/) ne recode plus les méthodes du cours en JavaScript. Toutes les analyses des TPs sont calculées en Python par :

```bash
python scripts/compute_analyses.py     # ≈ 40 s, écrit data/analyses.js (déjà fourni dans le dépôt)
```

Le site se contente d'afficher `data/analyses.js` avec D3 et Plotly.js : dossiers « Exploration & nettoyage », « Profils de films » (K-means, GMM, DBSCAN), « Réseau des acteurs » (networkx) et « Carte des films » (ACP, t-SNE, graphe de similarité), ainsi que les films similaires de la fiche film (k plus proches voisins de scikit-learn). Dans le navigateur ne restent que les statistiques légères qui doivent suivre les filtres en direct : corrélations affichées dans les légendes, test de Mann-Whitney et régression du « Laboratoire ». Ils ne font pas partie des TPs.

Le rapport Dash et le site partagent le même code d'analyse : `dashboard/analysis.py`.

### Méthodologie : quels TPs sont appliqués, et où

| Section | TP du cours | Techniques (code dans `dashboard/analysis.py`) |
|---|---|---|
| Données | Introduction | `head`, bilan des valeurs manquantes, nettoyage : conversion des types, valeurs aberrantes (durées < 40 ou > 300 min, montants < 1 000 $) remplacées par `NaN`, `dropna` sur les colonnes utilisées, passage en log10 des variables très asymétriques |
| 1 · Exploration | Introduction | `describe`, histogramme à nombre de classes variable, comparaison avec une loi normale simulée (`np.random.normal`), test de Shapiro-Wilk (par genre), matrices de Pearson et de Spearman, nuage de points Plotly interactif ; variance, covariance, Pearson et Spearman recodés à la main (`my_*`) |
| 2 · Clustering | Clustering beyond K-means | K-means, Gaussian Mixture (4 types de covariance), DBSCAN (eps, min_samples), avec ou sans `StandardScaler` ; projection ACP colorée par cluster ; centroïdes et tailles par `groupby`, genre dominant et exemples pour nommer les clusters ; méthode du coude et silhouette |
| 3 · Réseau | Networks (Gephi + Networkx) | graphe des co-vedettes ; nœuds, liens, densité, transitivité, composantes connexes, distance moyenne et diamètre sur la plus grande composante ; comparaison avec `gnm_random_graph` (petit monde) ; distribution des degrés, 20 nœuds les plus et les moins connectés, intermédiarité, PageRank ; communautés de Louvain avec résolution réglable et modularité ; export `data/costars.graphml` pour Gephi |
| 4 · Transformations | Other data types / transformations | matrice films × attributs (genres, acteurs, réalisateurs) ; ACP sklearn et ACP recodée avec numpy (vérification de l'égalité) ; t-SNE à perplexité réglable ; ACP 50D puis t-SNE 2D ; similarité cosinus → seuil → graphe networkx → communautés |
| Méthodologie | — | synthèse des TPs appliqués et des limites |

### Lecture des résultats : questions, verdicts, p-values, causalité

- Chaque dossier du site pose une **question**, puis donne un **verdict** chiffré, calculé en Python sur l'ensemble de la base, avec les p-values des tests (`scipy.stats.spearmanr`, `mannwhitneyu`).
- Chaque verdict est suivi d'une mise en garde **« corrélation ≠ causalité »** propre au dossier : facteur de confusion, causalité inverse ou biais de sélection.
- Les graphiques des TPs ont une ligne **« Comment lire »**.
- La matrice de corrélation donne la p-value et l'effectif de chaque paire, et marque « ns » les corrélations non significatives.
- Le dossier Exploration explique comment lire une p-value (significatif ne veut pas dire fort).
- Le réseau propose les centralités du TP Gephi : degré, intermédiarité, proximité, PageRank et coefficient de clustering local.

### Principaux résultats

- Budget et recettes sont fortement associés (ρ de Spearman = 0,79), alors que la note IMDb est indépendante du budget (ρ = −0,04) : dépenser plus n'améliore pas la note. En revanche, la note est liée à la rentabilité (recettes / budget, ρ = 0,30).
- Aucune variable ne suit une loi normale (Shapiro-Wilk, p < 0,001), même après passage en log : on privilégie donc Spearman.
- Avec les variables normalisées, K-means obtient sa meilleure silhouette pour k = 2 (0,34), et elle baisse quand k augmente. GMM et DBSCAN font moins bien : les films forment un nuage continu plutôt que des groupes bien séparés.
- Le réseau des co-vedettes est un petit monde : sa transitivité est environ 6 fois celle d'un graphe aléatoire de même taille (0,089 contre 0,014), pour une distance moyenne comparable (3,0 contre 2,8). Louvain y fait ressortir des communautés proches de « familles » de cinéma : drames de prestige (Kidman, Blanchett, Streep), comédie américaine (Reynolds, Sandler, Bateman), action (Jackson, Statham, Johnson).
- Sur la matrice films × attributs, l'ACP n'explique qu'environ 18 % de la variance avec 2 axes. t-SNE forme des groupes locaux plus nets, mais les distances entre ces groupes ne sont pas interprétables.

## Ce que contient le site

Le site est mis en scène comme une salle de cinéma.

- **Le hall** (accueil) : l'enseigne, les chiffres clés, le programme « À l'affiche ce soir » et les attractions.
- **La salle** : chaque fauteuil est un film, coloré par famille de genre, type ou profil K-means (scikit-learn). Le dossier doré indique une franchise, le losange une adaptation de jeu vidéo. Dans chaque rangée, les films les plus votés occupent les places du centre. Cinq placements animés, accessibles aussi avec les touches 1 à 5 :
  - par année (2025 au premier rang) ;
  - par genre ;
  - par box-office ;
  - par note IMDb ;
  - par profil (K-means calculé en Python).

  Un clic sur un fauteuil ouvre le **billet** du film : rang et fauteuil, chiffres, percentiles, courbe d'attention Wikipédia, Netflix, films similaires (k plus proches voisins, scikit-learn), liens IMDb et Wikipédia. `/` lance la recherche.
- **Le programme** : les 15 dossiers d'analyse (plus de 80 graphiques, chacun avec une lecture chiffrée calculée automatiquement), rangés en 4 actes qui suivent la vie d'un film :
  - Acte I, *Le projet* : Genres, Franchises, Talents, Jeux vidéo ;
  - Acte II, *La sortie* : Box-office, Popularité ;
  - Acte III, *La seconde vie* : Réseaux sociaux, Streaming ;
  - Acte IV, *Le verdict* : Profils (K-means, GMM, DBSCAN + ACP), Réseau des acteurs (networkx), Carte des films (ACP, t-SNE, similarité), Laboratoire de régression ;
  - Coulisses : Exploration & nettoyage (Shapiro-Wilk, Pearson / Spearman), Explorateur, Sources & qualité.
- **Le studio** : « Produisez votre film ». On choisit le genre, le budget, la durée, la date de sortie, franchise ou jeu vidéo. Une régression (MCO sur log des recettes, uniquement des variables connues avant la sortie) prédit les recettes, avec une fourchette, un verdict et des films réels comparables.
- **Les jeux** : « Devine le box-office » (quiz en 6 questions) et « Le duel » (deux films comparés indicateur par indicateur).
- **La billetterie** (filtres globaux : période, type, genres, votes, langue, dollars constants) et l'export CSV.
- **La projection** : le diaporama de soutenance, découpé en actes, avec des rideaux entre les actes.

## Données — sources réelles et publiques

Toutes les données sont produites par `scripts/build_real_data.py`, à partir de sources publiques qui ne demandent aucune clé :

| Source | Données utilisées | Rattachement | Couverture (5 879 films) |
|---|---|---|---|
| [IMDb Non-Commercial Datasets](https://datasets.imdbws.com/) (`title.basics`, `title.ratings`) | Titre, année, durée, genres, note moyenne, nombre de votes | Base centrale : films de 2000 à 2025 avec au moins 20 000 votes | 100 % |
| [Wikidata](https://query.wikidata.org/) (CC0) | Budget (P2130) et recettes (P2142) en USD, date de sortie au jour près (P577), réalisateur (P57), acteurs (P161), franchise (P8345) ou série (P179), adaptation d'un jeu vidéo (P144), langue originale (P364) | Identifiant IMDb (P345) | Budget et recettes : 1 505 films (26 %) · franchise : 841 · date précise : 87 % |
| [Wikimedia Pageviews API](https://wikimedia.org/api/rest_v1/) | Vues de l'article Wikipédia anglophone : moyenne mensuelle sur 12 mois (attention en ligne), et vues hebdomadaires de 8 semaines avant à 12 semaines après la sortie | Article lié dans Wikidata | 5 847 films avec article · 2 023 courbes autour de la sortie (films sortis après août 2015) |
| [TweetAMovie — Mendeley Data](https://data.mendeley.com/datasets/n46hbnzhpy) (DOI 10.17632/n46hbnzhpy.1) | 368 726 tweets en anglais (25 nov. 2019 → 12 janv. 2020) : nombre, favoris, retweets, sentiment | Identifiant IMDb | 3 438 films |
| [Netflix — What We Watched](https://about.netflix.com/en/news/what-we-watched-a-netflix-engagement-report) (rapports [S2 2023](https://about.netflix.com/en/news/what-we-watched-the-second-half-of-2023), [S1 2024](https://about.netflix.com/news/what-we-watched-the-first-half-of-2024), [S2 2024](https://about.netflix.com/news/what-we-watched-the-second-half-of-2024), [S1 2025](https://about.netflix.com/news/what-we-watched-the-first-half-of-2025), S2 2025) | Heures vues par film et par semestre (films ≥ 1 M d'heures) | Titre normalisé + année | Environ 1 600 films de la base par semestre |
| [BLS CPI-U via FRED](https://fred.stlouisfed.org/series/CPIAUCNS) (série CPIAUCNS) | Indice des prix américain, moyennes annuelles | — | Option « dollars constants » |

L'API TMDB n'est pas utilisée : elle demande une clé, alors que toutes les sources ci-dessus sont accessibles librement.

### Choix et limites

- **Budget et recettes** : médiane des budgets en USD, et valeur maximale des recettes (en général les recettes mondiales). Wikidata est collaboratif, donc ces valeurs peuvent manquer, être arrondies ou ne couvrir qu'un marché. Les analyses financières portent sur les 1 505 films complets, ce qui biaise l'échantillon vers les grosses productions.
- **Acteurs** : Wikidata ne classe pas le casting. On retient les 3 acteurs les plus présents dans Wikipédia (nombre d'articles dans toutes les langues), une approximation des têtes d'affiche.
- **Franchises** : les « séries » Wikidata qui sont en réalité des listes (« BBC's 100 Greatest Films », catalogues de studios) sont exclues.
- **Jeux vidéo** : Wikidata (P144), complété par une liste vérifiée à la main dans le script (`MANUAL_VG`), avec une exclusion (*Battleship*, adapté d'un jeu de société). Total : 51 films.
- **Netflix** : le premier rapport (2023-S1) ne sépare pas films et séries, il est donc écarté. Restent 5 semestres. Un titre Netflix dont la date de mise en ligne est éloignée de plus d'un an de l'année IMDb est traité comme un homonyme.
- **Tweets** : collectés fin 2019, et non à la sortie de chaque film. Ils mesurent la conversation à ce moment-là.
- **Inflation** : l'indice d'octobre 2025 n'a pas été publié (shutdown fédéral), donc la moyenne 2025 porte sur 11 mois.
- Toutes les relations présentées sont des **associations**, pas des effets causaux.

### Régénérer les données

```bash
pip install pandas requests openpyxl
python scripts/build_real_data.py          # ~45 min la première fois, quelques secondes ensuite (cache)
```

Les téléchargements bruts sont mis en cache dans `data/raw/` (non versionné). Le script respecte les limites de débit de Wikidata et de Wikimedia. Si une requête échoue, il le signale et ne produit pas de données silencieusement fausses : il suffit de le relancer.

Fichiers produits, lus par le site :
- `data/movies.js` ;
- `data/social.js` ;
- `data/netflix.js` ;
- `data/cpi.js` ;
- `data/movies.csv`, pour Pandas.

Puis `python scripts/compute_analyses.py` recalcule les analyses (`data/analyses.js`, `data/costars.graphml`).

Mention IMDb : *Information courtesy of IMDb (https://www.imdb.com). Used with permission.* Les jeux de données IMDb sont réservés à un usage personnel et non commercial, ce qui convient à ce projet universitaire.

## Structure

```
index.html                    page unique
site/css/style.css            thème
site/js/stats.js              statistiques légères liées aux filtres (corrélations, Mann-Whitney, MCO)
site/js/core.js               état, filtres, formats, thème Plotly
site/js/salle.js              la salle : plan de fauteuils D3 / canvas, placements
site/js/dossiers.js           les dossiers thématiques et leurs graphiques
site/js/methodes.js           dossiers Exploration, Réseau, Carte des films (affichage de data/analyses.js)
site/js/verdicts.js           question → verdict de chaque dossier, aide « Comment lire »
site/js/attractions.js        le studio (simulateur), le quiz et le duel
site/js/ui.js                 navigation (hall, actes), filtres, billet, recherche, projection
site/vendor/                  D3 7.9.0 et Plotly 2.35.2 (licences BSD / MIT)
scripts/build_real_data.py    collecte et assemblage des données réelles
scripts/compute_analyses.py   calcul des analyses des TPs (pandas, scipy, scikit-learn, networkx)
dashboard/app.py              rapport interactif Dash
dashboard/analysis.py         fonctions d'analyse partagées par le rapport Dash et le site
requirements.txt              dépendances Python
data/                         données générées (movies.csv, analyses.js, costars.graphml…)
```
