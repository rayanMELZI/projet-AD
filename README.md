# CINÉMA 360 — le succès des films à l'ère du numérique

Site d'analyse interactif : ouvrez **`index.html`** dans un navigateur (double-clic). Aucun serveur n'est nécessaire ; une connexion Internet suffit pour charger D3 et Plotly.

## Ce que contient le site

- **La carte** (au centre) : chaque point est un film. La couleur indique le genre, le type ou le cluster ; la forme, le type (rond = original, anneau = franchise, losange = jeu vidéo). Six vues animées, accessibles aussi avec les touches 1 à 6 :
  - Réseau
  - Clusters
  - Orbite
  - Box-office
  - Timeline
  - ACP

  Zoom à la molette, clic sur un film pour ouvrir sa fiche, `/` pour lancer la recherche.
- **12 dossiers** (à gauche), qui regroupent plus de 70 graphiques, chacun avec une lecture chiffrée calculée automatiquement :
  1. Box-office
  2. Genres
  3. Popularité
  4. Franchises
  5. Talents
  6. Jeux vidéo
  7. Réseaux sociaux
  8. Streaming
  9. Profils (K-means + ACP)
  10. Laboratoire de régression (avec simulateur)
  11. Explorateur et comparateur
  12. Qualité des données et méthodologie
- **Filtres globaux** : période, type de film, familles de genres, nombre minimum de votes, langue, dollars constants. On peut aussi exporter la sélection en CSV.
- **Mode présentation** : un diaporama de 17 diapositives pour la soutenance. On avance avec les flèches du clavier.

## Données

### ⚠️ État actuel : données fictives

Les données présentes dans `data/` **ne viennent d'aucune source réelle**. Le script `scripts/generate_demo_data.py` les a générées aléatoirement (graine fixe, 42) :

- 3 198 films de 2000 à 2025, avec des titres, franchises, réalisateurs et acteurs inventés ;
- des indicateurs sociaux pour 700 films ;
- 1 066 lignes d'engagement de type Netflix.

Les distributions (budgets, recettes, notes, évolution des genres, effet COVID…) ont été réglées à la main pour paraître plausibles. Elles ne sont calibrées sur aucune base. Ces données servent uniquement à construire et tester l'interface : **aucun chiffre affiché ne peut être cité comme résultat**. Le site affiche un bandeau « Données de démonstration » tant qu'elles sont chargées.

La seule donnée réelle du projet est l'indice des prix CPI-U utilisé pour la correction de l'inflation. Il est saisi à la main (valeurs approximatives) dans `site/js/core.js` et dans `scripts/generate_demo_data.py`, à vérifier avec le fichier officiel du BLS (voir ci-dessous).

### Sources réelles à utiliser

| Dimension | Source | Contenu | Limites |
|---|---|---|---|
| Cinéma (base centrale) | [API TMDB](https://developer.themoviedb.org/docs/getting-started) — gratuite, clé requise | Titres, dates, budget, recettes, genres, casting, notes, votes, popularité, collections (franchises), mots-clés (dont « based on video game », id 41645), identifiants IMDb | Budget/recettes souvent manquants pour les petits films ; notes = utilisateurs TMDB uniquement |
| Jeux vidéo | TMDB (mot-clé 41645) + vérification manuelle | Variable `is_vg` | Le mot-clé oublie certains films et en inclut à tort : liste à contrôler |
| Réseaux sociaux | [TweetAMovie Dataset — Mendeley Data](https://data.mendeley.com/datasets/n46hbnzhpy) (DOI 10.17632/n46hbnzhpy.1) | ~6 000 films, ~368 700 tweets, popularité IMDb hebdomadaire (fichiers MovieReg.csv, MovieTPop.csv, Tweets.csv) | Popularité temporelle limitée à déc. 2019 – janv. 2020 : pas de courbe de buzz avant/après sortie pour la plupart des films |
| Réseaux sociaux (alternative) | [Movie Metadata and Performance Dataset — Mendeley Data](https://data.mendeley.com/datasets/tdrn326z96) | Métadonnées et indicateurs de performance des films | À évaluer selon les colonnes disponibles |
| Streaming | [Netflix — What We Watched (Engagement Reports)](https://about.netflix.com/en/news/what-we-watched-a-netflix-engagement-report) ; éditions suivantes : [S2 2023](https://about.netflix.com/en/news/what-we-watched-the-second-half-of-2023), [S1 2024](https://about.netflix.com/news/what-we-watched-the-first-half-of-2024), [S2 2024](https://about.netflix.com/news/what-we-watched-the-second-half-of-2024), [S1 2025](https://about.netflix.com/news/what-we-watched-the-first-half-of-2025) | Heures vues, vues, durée, date de sortie, par titre et par semestre (> 18 000 titres) | Seulement depuis 2023 ; rapprochement avec TMDB par titre + année |
| Inflation | [BLS — CPI-U historique, moyenne annuelle](https://www.bls.gov/cpi/tables/supplemental-files/) (série CUUR0000SA0) | Indice des prix US 1913 → aujourd'hui | Indice américain, appliqué à des recettes mondiales |

Pour TMDB, la mention suivante est obligatoire : *This product uses the TMDB API but is not endorsed or certified by TMDB.*

Pour passer aux vraies données :

```powershell
$env:TMDB_API_KEY = "votre_cle"           # themoviedb.org > Paramètres > API
python scripts/fetch_tmdb.py --start 2000 --end 2025 --per-year 150
pip install pandas openpyxl
python scripts/import_sources.py netflix rapport.xlsx --period 2024-S1
python scripts/import_sources.py social tweets.csv --map tweets=nb_tweets trailer_views=views
```

Les scripts produisent `data/movies.js`, `data/social.js` et `data/netflix.js` (lus par le site), ainsi que `data/movies.csv` pour Pandas.

## Structure

```
index.html                 page unique
site/css/style.css         thème
site/js/stats.js           corrélations, OLS, Mann-Whitney, K-means, ACP, k-NN
site/js/core.js            état, filtres, formats, thème Plotly
site/js/map.js             carte D3 / canvas
site/js/dossiers.js        les 12 dossiers et leurs graphiques
site/js/ui.js              panneaux, recherche, fiche film, présentation
scripts/                   collecte et préparation des données (Python)
```
