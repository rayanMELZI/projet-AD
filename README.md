# CINÉMA 360 — le succès des films à l'ère du numérique

Site d'analyse interactif sur **5 879 films réels** sortis entre 2000 et 2025. Ouvrez **`index.html`** dans un navigateur (double-clic) : aucun serveur ni connexion n'est nécessaire (D3 et Plotly sont inclus dans `site/vendor/`).

> La version de démonstration, avec des données fictives, reste disponible sur la branche [`demo`](https://github.com/rayanMELZI/projet-AD/tree/demo).

## Ce que contient le site

Le site est mis en scène comme une salle de cinéma.

- **Le hall** (accueil) : l'enseigne, les chiffres clés, le programme « À l'affiche ce soir » et les attractions.
- **La salle** : chaque fauteuil est un film, coloré par famille de genre, type ou profil K-means. Le dossier doré indique une franchise, le losange une adaptation de jeu vidéo. Dans chaque rangée, les films les plus votés occupent les places du centre. Cinq placements animés, accessibles aussi avec les touches 1 à 5 :
  - par année (2025 au premier rang) ;
  - par genre ;
  - par box-office ;
  - par note IMDb ;
  - par profil (K-means).

  Un clic sur un fauteuil ouvre le **billet** du film : rang et fauteuil, chiffres, percentiles, courbe d'attention Wikipédia, Netflix, films similaires, liens IMDb et Wikipédia. `/` lance la recherche.
- **Le programme** : les 12 dossiers d'analyse (plus de 70 graphiques, chacun avec une lecture chiffrée calculée automatiquement), rangés en 4 actes qui suivent la vie d'un film :
  - Acte I, *Le projet* : Genres, Franchises, Talents, Jeux vidéo ;
  - Acte II, *La sortie* : Box-office, Popularité ;
  - Acte III, *La seconde vie* : Réseaux sociaux, Streaming ;
  - Acte IV, *Le verdict* : Profils (K-means + ACP), Laboratoire de régression ;
  - Coulisses : Explorateur, Sources & qualité.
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

Mention IMDb : *Information courtesy of IMDb (https://www.imdb.com). Used with permission.* Les jeux de données IMDb sont réservés à un usage personnel et non commercial, ce qui convient à ce projet universitaire.

## Structure

```
index.html                    page unique
site/css/style.css            thème
site/js/stats.js              corrélations, OLS, Mann-Whitney, K-means, ACP, k-NN
site/js/core.js               état, filtres, formats, thème Plotly
site/js/salle.js              la salle : plan de fauteuils D3 / canvas, placements
site/js/dossiers.js           les 12 dossiers et leurs graphiques
site/js/attractions.js        le studio (simulateur), le quiz et le duel
site/js/ui.js                 navigation (hall, actes), filtres, billet, recherche, projection
site/vendor/                  D3 7.9.0 et Plotly 2.35.2 (licences BSD / MIT)
scripts/build_real_data.py    collecte et assemblage des données réelles
data/                         données générées
```
