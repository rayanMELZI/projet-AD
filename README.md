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

Par défaut, le site charge des **données de démonstration fictives**, générées par `python scripts/generate_demo_data.py`.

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
