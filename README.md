# CINÉMA 360 — le succès des films à l'ère du numérique

Site d'analyse interactif sur **5 879 films réels** sortis entre 2000 et 2025. Ouvrez **`index.html`** dans un navigateur (double-clic) : aucun serveur ni connexion n'est nécessaire (D3 et Plotly sont inclus dans `site/vendor/`).

> La version de démonstration, avec des données fictives, reste disponible sur la branche [`demo`](https://github.com/rayanMELZI/projet-AD/tree/demo).

## Ce que contient le site

- **La carte** (au centre) : chaque point est un film. La couleur indique la famille de genre, le type ou le cluster ; la forme indique le type (rond = original, anneau = franchise, losange = adaptation de jeu vidéo) ; la taille, le nombre de votes IMDb. Six vues animées, accessibles aussi avec les touches 1 à 6 :
  - Réseau
  - Clusters
  - Orbite
  - Box-office
  - Timeline
  - ACP

  Clic sur un film : fiche détaillée avec liens IMDb et Wikipédia, courbe d'attention et films similaires. `/` lance la recherche.
- **12 dossiers d'analyse** (à gauche), avec plus de 70 graphiques, chacun accompagné d'une lecture chiffrée calculée automatiquement :
  1. Box-office
  2. Genres
  3. Popularité
  4. Franchises
  5. Talents
  6. Jeux vidéo
  7. Réseaux sociaux
  8. Streaming
  9. Profils (K-means + ACP)
  10. Laboratoire de régression
  11. Explorateur
  12. Sources & qualité
- **Filtres globaux** (période, type, genres, votes, langue, dollars constants) et export CSV.
- **Mode présentation** : 17 diapositives pour la soutenance.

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
site/js/map.js                carte D3 / canvas
site/js/dossiers.js           les 12 dossiers et leurs graphiques
site/js/ui.js                 panneaux, recherche, fiche film, présentation
site/vendor/                  D3 7.9.0 et Plotly 2.35.2 (licences BSD / MIT)
scripts/build_real_data.py    collecte et assemblage des données réelles
data/                         données générées
```
