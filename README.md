# CINÉMA 360 — le succès des films à l'ère du numérique

**Groupe :** Katia Bellahsene, Rayane Melzi, Anis Belaggoun — UE Analyse de données (M2 TIW / Data Science, Université Lyon 1)

Nous analysons **5 879 films réels** sortis entre 2000 et 2025 (IMDb, Wikidata, Wikipédia, TweetAMovie, Netflix) pour comprendre ce qui est associé au succès d'un film. Toutes les analyses sont calculées en **Python** (pandas, SciPy, scikit-learn, networkx), puis restituées dans un **rapport interactif Dash** et sur un **site web** mis en scène comme une salle de cinéma.

## Objectif et questions de départ

**Qu'est-ce qui est associé au succès d'un film entre 2000 et 2025 ?** Et l'ère du numérique (Wikipédia, réseaux sociaux, streaming) raconte-t-elle un autre succès que le box-office ?

Le point de départ est aussi personnel : **nous allons peu au cinéma** et regardons surtout des films en streaming. D'où une question qui traverse tout le projet : **les plateformes de streaming font-elles concurrence aux salles ?** Nous mesurons le succès de trois façons : **commercial** (recettes, rentabilité), **critique** (note IMDb) et **attention** (vues Wikipédia, tweets, heures Netflix).

Avant de collecter les données, nous nous sommes posé 9 questions. Chacune est devenue un dossier du site, avec son verdict :
1. Un gros budget garantit-il le succès ?
2. Quels genres réussissent, et auprès de qui ?
3. Un film populaire est-il forcément apprécié ?
4. Les franchises dominent-elles le cinéma ?
5. Les stars font-elles le succès ?
6. Les adaptations de jeux vidéo réussissent-elles ?
7. Le buzz en ligne va-t-il avec le succès ?
8. Les plateformes de streaming font-elles concurrence au cinéma ?
9. Peut-on dégager des profils types de films ?

Les réponses sont dans la section « Principaux résultats et leur interprétation » plus bas.

## Les livrables

**Par où commencer ?** Nous recommandons le **site CINÉMA 360** (https://projetad.rayanemelzi.dev/, ou `index.html` en local) : c'est la restitution que nous préférons, la plus complète, et elle s'ouvre sans rien installer. Les applications Dash la complètent.

| Livrable | Où | Pour quoi faire |
|---|---|---|
| **Rapport Dash** | `dashboard/app.py` → http://127.0.0.1:8050 | La méthode et les résultats, TP par TP, avec des graphiques interactifs et des captures cliquables du site |
| **Site CINÉMA 360** | `index.html` (en ligne : https://projetad.rayanemelzi.dev/) | La restitution complète : hall, salle, 16 dossiers (dont « Le projet » : objectif, questions de départ et réponses, données ; puis question → verdict → graphiques), studio, jeux |
| **Rapport PDF** | `rapport/rapport.pdf` (source `rapport/rapport.tex`) | Le rapport écrit : méthodologie, figures commentées, verdicts, limites |
| **Calculs** | `scripts/compute_analyses.py`, `dashboard/analysis.py` | Toutes les analyses des TPs, partagées par le site et le rapport Dash |
| **Collecte** | `scripts/build_real_data.py` | Téléchargement et fusion des sources publiques |

## Démarrage rapide

> **Le plus simple : le site.** Il s'ouvre sans rien installer : https://projetad.rayanemelzi.dev/, ou un double-clic sur `index.html`. Les étapes ci-dessous ne servent qu'aux deux applications Dash.

### 0. À installer une fois

- [git](https://git-scm.com/downloads) (déjà présent sur macOS et la plupart des Linux) ;
- puis **[uv](https://docs.astral.sh/uv/getting-started/installation/) (recommandé)**, qui installe lui-même Python et les bibliothèques ; ou bien [Python 3.10+](https://www.python.org/downloads/) (sous Windows, cocher « Add python.exe to PATH »).

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh                 # uv sur macOS / Linux
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"      # uv sur Windows
```

### 1. Préparer le projet (une seule fois)

**Version 1, recommandée : avec uv**, rien à activer.

```bash
git clone https://github.com/rayanMELZI/projet-AD.git     # branche principale main : la version rendue
cd projet-AD
uv sync
```

Version 2 : avec pip, si vous n'utilisez pas uv.

```bash
git clone https://github.com/rayanMELZI/projet-AD.git
cd projet-AD
python3 -m venv .venv          # ou « python -m venv .venv » si python3 n'existe pas
# activer l'environnement (tableau ci-dessous)
pip install -r requirements.txt
```

| Système / terminal | Activer l'environnement (pip seulement) |
|---|---|
| macOS, Linux | `source .venv/bin/activate` |
| Windows, PowerShell (et terminal de VS Code) | `.venv\Scripts\Activate.ps1` |
| Windows, invite de commandes (cmd) | `.venv\Scripts\activate.bat` |
| Windows, Git Bash | `source .venv/Scripts/activate` |

Si PowerShell refuse : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, une fois. Selon l'installation, la commande s'appelle `python3` (macOS, Linux) ou `python` (Windows, Anaconda) : si l'une est introuvable, utilisez l'autre.

### 2. Lancer chaque partie : un terminal par application Dash

```
Le site          index.html (double-clic)                   → aucun terminal
Terminal 1       uv run python dashboard/app.py             → rapport Dash,        http://127.0.0.1:8050
Terminal 2       uv run python dashboard/site_dash/app.py   → le site en Dash,     http://127.0.0.1:8051
```

#### Le site · aucun terminal

Double-cliquez sur `index.html`, ou ouvrez https://projetad.rayanemelzi.dev/. Depuis un terminal placé dans le dossier du projet :

```bash
open index.html        # macOS
start index.html       # Windows (PowerShell, VS Code, cmd)
xdg-open index.html    # Linux
```

#### Terminal 1 · le rapport Dash → http://127.0.0.1:8050

**Avec uv (recommandé) :**

```bash
cd projet-AD
uv run python dashboard/app.py
```

Avec pip : `cd projet-AD`, activer l'environnement (tableau ci-dessus), puis `python dashboard/app.py`.

#### Terminal 2 · le site en version Dash → http://127.0.0.1:8051

**Ouvrez un nouveau terminal** (dans VS Code : le bouton « + »), puis **avec uv :**

```bash
cd projet-AD
uv run python dashboard/site_dash/app.py
```

Avec pip : `cd projet-AD`, activer l'environnement, puis `python dashboard/site_dash/app.py`.

- **Chaque terminal doit rester ouvert** : tant que l'application ne tourne pas, sa page reste vide, et les boutons « Le rapport » / « Version Dash » du site ne mènent nulle part. Les graphiques et les captures du rapport sont servis par l'application.
- **Premier lancement du rapport : environ 30 secondes** avant que tout apparaisse (distances du réseau, t-SNE), ensuite immédiat. Les pages de la version Dash du site mettent quelques secondes à se remplir.
- **Chaque nouveau terminal démarre ailleurs** : commencez toujours par `cd chemin/vers/projet-AD` (ex. `cd ~/Desktop/projet-AD`, ou `cd C:\Users\nom\projet-AD`). Dans VS Code, ouvrir le dossier `projet-AD` suffit : le bouton « + » du terminal en ouvre un nouveau au bon endroit.
- Sur le serveur : `uv sync --extra serveur` installe aussi gunicorn (voir « Déploiement »).

Toutes les données nécessaires sont déjà dans le dépôt : aucune clé ni connexion n'est requise.

> **Pourquoi un environnement virtuel ?** Dans une installation Anaconda existante, `pip` peut installer NumPy 2 alors que pandas a été compilé pour NumPy 1, et l'import de pandas échoue (« numpy.core.multiarray failed to import »). Le `.venv` (ou uv) évite ce conflit.

### Le site et le rapport Dash sont reliés

- Sur le site, le bouton **« Le rapport ↗ »** (barre du haut) et l'encadré **« Lire le rapport interactif »** (page d'accueil) ouvrent le rapport Dash. En local, ils pointent vers `http://127.0.0.1:8050/` ; en ligne, vers `/rapport/` sur le même domaine.
- Le rapport Dash s'ouvre sur une **galerie de captures de toutes les pages du site** (`dashboard/assets/captures/`). Chaque section des TPs se termine par la capture de la page correspondante. Un clic sur une capture ouvre la page d'origine, à l'adresse définie par la variable `SITE_URL` (par défaut https://projetad.rayanemelzi.dev/).

## Le site complet en version Dash (`dashboard/site_dash/`)

Une seconde application Dash reproduit **tout le site, page par page** : le hall, la salle (un fauteuil par film, cliquable, avec le billet du film), le programme et ses 16 dossiers (mêmes 97 graphiques, mêmes menus, mêmes légendes calculées, mêmes verdicts et « Comment lire »), les filtres de la billetterie, le studio, le quiz, le duel, la projection et la fiche de chaque film. Elle réutilise la feuille de style du site (`site/css/style.css`), donc l'apparence est identique.

La différence : **ici, tout est calculé en Python côté serveur** (pandas, numpy, SciPy, scikit-learn, networkx), y compris ce qui suit les filtres (corrélations, tests de Mann-Whitney, régressions du laboratoire et du studio, quiz). Le navigateur ne fait qu'afficher.

- Sur le site, le bouton **« Version Dash ↗ »** et l'encadré **« Ouvrir la version Dash »** du hall y mènent (local : `http://127.0.0.1:8051/` ; en ligne : `/app/`).
- Dans l'application, **« Le site ↗ »** ramène au site d'origine et **« Le rapport ↗ »** ouvre le rapport Dash.
- Les textes des dossiers sont extraits du site par `node scripts/extract_site_texts.js . dashboard/site_dash/site_texts.json` : les deux versions restent identiques.

| Fichier | Rôle |
|---|---|
| `core.py` | chargement des données, filtres, formats, thème Plotly, statistiques |
| `dossiers_a.py` … `dossiers_e.py` | les 16 dossiers (calculs + graphiques) |
| `registry.py` | assemble les dossiers dans l'ordre du programme |
| `salle.py` | plan de la salle et billet du film |
| `attractions.py` | studio, quiz, duel |
| `app.py` | pages, navigation et callbacks Dash |

## Le rapport Dash

Une seule page, en forme de rapport : résumé, sommaire, puis une section par TP, chacune avec son texte d'analyse, ses graphiques interactifs, un encadré « À retenir » et la capture du site.

1. **Objectif, questions et données** : l'objectif premier, les 9 questions posées au départ, et comment et pourquoi chaque source a été récupérée ;
2. **Le site en images** : galerie cliquable des 20 pages du site ;
3. **Données et nettoyage** ;
4. **Exploration** (TP Introduction) ;
5. **Clustering** (TP Clustering) ;
6. **Réseau des acteurs** (TP Gephi et Networkx) ;
7. **Transformations de données** (TP Other data types) ;
8. **Le streaming fait-il concurrence au cinéma ?** : box-office en dollars constants, originaux Netflix, heures vues ;
9. **Modéliser les recettes** : régression de référence et interprétation des coefficients ;
10. **Réponses aux questions de départ** : les 9 verdicts chiffrés ;
11. **Méthodologie et limites**, avec la lecture des p-values et « corrélation ≠ causalité ».

Chaque section des méthodes contient une carte **« Interprétation »** : axes de l'ACP, profils K-means, tests du réseau contre le hasard, lien entre centralité et succès, profil des communautés, axes de la carte des films.

## Le site : l'affichage en D3, les calculs en Python

Le site ne recode aucune méthode du cours en JavaScript. Toutes les analyses des TPs sont calculées en Python par :

```bash
python scripts/compute_analyses.py     # ≈ 40 s, écrit data/analyses.js et data/costars.graphml (déjà fournis)
```

Le site affiche `data/analyses.js` avec D3 et Plotly.js : dossiers « Exploration & nettoyage », « Profils de films » (K-means, GMM, DBSCAN), « Réseau des acteurs » (networkx) et « Carte des films » (ACP, t-SNE, graphe de similarité), ainsi que les films similaires de la fiche film (k plus proches voisins de scikit-learn). Dans le navigateur ne restent que les statistiques légères qui doivent suivre les filtres en direct : corrélations des légendes, test de Mann-Whitney et régression du « Laboratoire ». Elles ne font pas partie des TPs.

## Le rapport PDF (LaTeX)

`rapport/rapport.pdf` (22 pages) est fourni. Pour le régénérer :

```bash
cd rapport
python figures.py                  # figures matplotlib -> rapport/figures/*.pdf
python annoter.py                  # repères numérotés sur les captures -> rapport/captures/annot_*.png
latexmk -pdf rapport.tex           # nécessite une distribution LaTeX avec babel-french
```

Il contient : l'objectif et les questions de départ, la collecte des données (comment et pourquoi, avec le schéma de la chaîne de traitement), le nettoyage, exploration et tests, clustering, réseau, transformations, verdicts thématiques, corrélation et causalité, visite guidée annotée du site et du rapport Dash, limites, conclusion et reproduction.

### Méthodologie : quels TPs sont appliqués, et où

| Section | TP du cours | Techniques (code dans `dashboard/analysis.py`) |
|---|---|---|
| Données et nettoyage | Introduction | `head`, bilan des valeurs manquantes, nettoyage : conversion des types, valeurs aberrantes (durées < 40 ou > 300 min, montants < 1 000 $) remplacées par `NaN`, `dropna` sur les colonnes utilisées, passage en log10 des variables très asymétriques |
| Exploration | Introduction | `describe`, histogramme à nombre de classes variable, comparaison avec une loi normale simulée (`np.random.normal`), test de Shapiro-Wilk (par genre), matrices de Pearson et de Spearman, nuage de points Plotly interactif ; variance, covariance, Pearson et Spearman recodés à la main (`my_*`) |
| Clustering | Clustering beyond K-means | K-means, Gaussian Mixture (4 types de covariance), DBSCAN (eps, min_samples), avec ou sans `StandardScaler` ; projection ACP colorée par cluster ; centroïdes et tailles par `groupby`, genre dominant et exemples pour nommer les clusters ; méthode du coude et silhouette |
| Réseau | Networks (Gephi + Networkx) | graphe des co-vedettes ; nœuds, liens, densité, transitivité, composantes connexes, distance moyenne et diamètre sur la plus grande composante ; comparaison avec `gnm_random_graph` (petit monde) ; distribution des degrés, 20 nœuds les plus et les moins connectés, intermédiarité, proximité, PageRank, clustering local ; communautés de Louvain avec résolution réglable et modularité ; export `data/costars.graphml` pour Gephi |
| Transformations | Other data types / transformations | matrice films × attributs (genres, acteurs, réalisateurs) ; ACP sklearn et ACP recodée avec numpy (vérification de l'égalité) ; t-SNE à perplexité réglable ; ACP 50D puis t-SNE 2D ; similarité cosinus → seuil → graphe networkx → communautés |
| Méthodologie | — | synthèse des TPs appliqués et des limites |

### Lecture des résultats : questions, verdicts, p-values, causalité

- Chaque dossier du site pose une **question**, puis donne un **verdict** chiffré, calculé en Python sur l'ensemble de la base, avec les p-values des tests (`scipy.stats.spearmanr`, `mannwhitneyu`).
- Chaque verdict est suivi d'une mise en garde **« corrélation ≠ causalité »** propre au dossier : facteur de confusion, causalité inverse ou biais de sélection.
- Les graphiques des TPs ont une ligne **« Comment lire »**.
- La matrice de corrélation donne la p-value et l'effectif de chaque paire, et marque « ns » les corrélations non significatives.
- Le dossier Exploration explique comment lire une p-value (significatif ne veut pas dire fort).
- Le réseau propose les centralités du TP Gephi : degré, intermédiarité, proximité, PageRank et coefficient de clustering local.

### Principaux résultats et leur interprétation

**Les 9 questions de départ**

| Question | Verdict (sur toute la base, calculs Python) |
|---|---|
| Un gros budget garantit-il le succès ? | Budget et recettes vont ensemble (ρ = 0,79), mais la rentabilité médiane est presque la même quel que soit le budget (×2,5 à ×2,9) et la note n'en dépend pas (ρ = −0,04, p = 0,14, non significatif). |
| Quels genres réussissent ? | Les mieux notés (Documentaire 7,75 ; Histoire 7,2) ne sont pas les plus rentables (Aventure, Animation, SF : 240 à 300 M$ de recettes médianes, contre environ 65 M$ pour le Drame). |
| Populaire = apprécié ? | Faiblement : votes × note ρ = 0,27 ; vues Wikipédia × note ρ = 0,21 (p < 0,001). |
| Les franchises dominent-elles ? | Recettes médianes de 354 M$ contre 72 M$ (Mann-Whitney, p < 0,001), pour une note presque égale (6,5 contre 6,6). Part stable : environ 14 à 15 % des films. |
| Les stars font-elles le succès ? | Avec deux stars ou plus, 194 M$ de recettes médianes contre 85 M$, mais avec un budget deux fois plus élevé et une note qui n'est pas meilleure. |
| Les jeux vidéo au cinéma ? | Moins bien notés (6,0 contre 6,6, p < 0,001) mais en progrès (5,5 avant 2016, 6,3 depuis). |
| Le buzz fait-il le succès ? | Vues Wikipédia × recettes ρ = 0,53, mais tweets × recettes ρ = 0,16 seulement ; le sentiment des tweets suit la note (ρ = 0,31). |
| Le streaming concurrence-t-il les salles ? | Plutôt une coexistence. Les originaux Netflix représentent 12 % des films populaires de 2019 et 26 % de ceux de 2020. Pourtant, le box-office des 20 plus gros films est passé de 15,5 à 20,3 Md$ par an (dollars constants, 2000-2012 puis 2013-2019), avant de s'effondrer avec le Covid (5,8 Md$ en 2020-2021). Sur Netflix, 45 % des heures de films vont à des films sortis en salle, d'autant plus vus qu'ils y ont réussi (ρ = 0,46). |
| Des profils types ? | Non : un nuage continu (voir le clustering). |

**Ce que disent les méthodes du cours**

- **Exploration.** Aucune variable n'est normale (Shapiro-Wilk, p < 0,001 partout, même en log10) : on utilise Spearman et des tests non paramétriques. Le plus grand écart entre Pearson et Spearman (vues Wikipédia × recettes, 0,49 contre 0,56) signale une relation monotone mais non linéaire.
- **ACP des profils (6 variables).** L'axe 1 (52 %) mesure l'**ampleur du succès** : toutes les variables y sont positives, surtout les votes, les recettes et les vues. L'axe 2 (21 %) oppose **blockbuster et film apprécié** : le budget (+0,73) contre la note (−0,68). À niveau de succès comparable, les films les plus chers sont les moins bien notés. Deux valeurs propres dépassent 1 (critère de Kaiser). La rentabilité, exactement recettes − budget en log, est redondante : le dernier axe vaut 0 %.
- **Clustering.** La meilleure silhouette de K-means est obtenue pour k = 2 (0,32), une valeur faible. Avec k = 4, on lit quatre profils : grosses productions mal notées, gros succès, petits films peu vus, petits budgets rentables. GMM fait moins bien (0,15 pour k = 4) ; DBSCAN classe presque tout en bruit, ou fusionne tout. **Interprétation :** les films forment un continuum, pas des familles naturelles.
- **Réseau des acteurs.** C'est un petit monde : une distance moyenne de 3,0 et une transitivité de 0,0888.
  - Face au hasard, l'écart est énorme : z ≈ 127 contre 20 graphes aléatoires, et z ≈ 95 contre 10 graphes qui gardent le degré de chaque acteur. Les acteurs tournent réellement en **cercles**.
  - Les 13 communautés de Louvain sont significatives (modularité 0,29 contre 0,21 dans les modèles nuls), mais se recouvrent.
  - Une seule se distingue par la culture, le **cinéma indien** (73 % de films en hindi, note médiane 7,2). Les autres mélangent action et comédie : ce sont des cercles d'acteurs, pas des genres.
  - Les acteurs les plus connectés jouent dans des films qui **rapportent plus** (ρ = 0,32, p < 0,001) mais **pas mieux notés** (ρ = 0,03, non significatif).
  - Priyanka Chopra, avec seulement 23 partenaires mais la plus forte intermédiarité, fait le pont entre Bollywood et Hollywood.
- **Transformations.** Sur la matrice films × attributs, l'axe 1 de l'ACP oppose spectacle (Action, Aventure, SF) et drame (Drame, Romance). L'axe 2 oppose léger (Comédie) et sombre (Thriller, Horreur, Crime). Ces deux axes ne gardent que 17,7 % de l'information et ignorent le casting. t-SNE, qui préserve les voisinages, forme des îlots de films qui partagent réalisateur, acteurs ou saga.
- **Streaming et cinéma.** Il y a trois mesures.
  1. Le box-office des 20 plus gros films de chaque année, en dollars constants : il progresse jusqu'en 2019 et s'effondre en 2020-2021. Après 2022, Wikidata ne renseigne que 9 à 15 % des recettes : on ne peut pas mesurer la reprise.
  2. La part des « originaux streaming », c'est-à-dire des films sortis sur Netflix moins de 60 jours après leur sortie : 1 % des films populaires en 2015, 26 % en 2020, 12 % en 2024. Ils sont moins bien notés (6,2 contre 6,6, p < 0,001).
  3. Ce que l'on regarde sur Netflix : 45 % des heures vont à des films de salle, d'un âge médian de 10 ans.

  **Interprétation :** coexistence et seconde vie, plutôt que remplacement. **Limite :** sans données d'entrées, une baisse de fréquentation compensée par la hausse du prix des billets serait invisible.
- **Régression** (MCO, 1 505 films, R² = 0,63). À autres variables égales, ×10 de budget va avec ×7,5 de recettes (élasticité 0,88), +1 point de note avec ×1,45, une franchise avec ×2,0, un drame avec ×0,78. Durée, année, horreur, animation et jeux vidéo ne sont pas significatifs.
- **Corrélation ≠ causalité.** Toutes ces relations sont des associations. Les pièges sont un facteur de confusion (marketing, budget), la causalité inverse (le succès attire l'attention) et le biais de sélection (au moins 20 000 votes ; budgets surtout connus pour les grosses productions).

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
- **Le hall** propose aussi deux entrées : **« Le projet »** (objectif, les 9 questions de départ avec leurs réponses, provenance des données) et **« Lire le rapport interactif »** (le rapport Dash).
- **Le programme** : les 16 dossiers (plus de 80 graphiques, chacun avec une lecture chiffrée calculée automatiquement), rangés en 4 actes qui suivent la vie d'un film :
  - Acte I, *Le projet* : Genres, Franchises, Talents, Jeux vidéo ;
  - Acte II, *La sortie* : Box-office, Popularité ;
  - Acte III, *La seconde vie* : Réseaux sociaux, Streaming ;
  - Acte IV, *Le verdict* : Profils (K-means, GMM, DBSCAN + ACP), Réseau des acteurs (networkx), Carte des films (ACP, t-SNE, similarité), Laboratoire de régression ;
  - Coulisses : Le projet, Exploration & nettoyage (Shapiro-Wilk, Pearson / Spearman), Explorateur, Sources & qualité.
- **Le studio** : « Produisez votre film ». On choisit le genre, le budget, la durée, la date de sortie, franchise ou jeu vidéo. Une régression (MCO sur log des recettes, uniquement des variables connues avant la sortie) prédit les recettes, avec une fourchette, un verdict et des films réels comparables.
- **Les jeux** : « Devine le box-office » (quiz en 6 questions) et « Le duel » (deux films comparés indicateur par indicateur).
- **La billetterie** (filtres globaux : période, type, genres, votes, langue, dollars constants) et l'export CSV.
- **La projection** : le diaporama de soutenance. Il s'ouvre sur trois diapositives d'avant-propos (objectif et questions de départ, provenance des données, méthode), puis suit les actes, avec des rideaux entre eux et des diapositives pour les dossiers des TPs.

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
dashboard/assets/             thème du rapport Dash et captures du site (captures/*.jpg)
rapport/                      rapport LaTeX : rapport.tex, figures.py, figures/, captures/, rapport.pdf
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

## Déploiement sur le serveur (pour Rayane)

Le site est statique : il suffit de servir le dossier du dépôt (`index.html`, `site/`, `data/`). Le rapport Dash est un programme Python qui doit tourner en continu. Nous proposons de le servir sous `/rapport/`, sur le même domaine que le site : le bouton « Le rapport » du site pointe déjà vers cette adresse.

```bash
pip install -r requirements.txt gunicorn
cd dashboard
DASH_BASE_PATH=/rapport/ SITE_URL=https://projetad.rayanemelzi.dev/ \
  gunicorn -w 2 -b 127.0.0.1:8050 --timeout 120 app:server
```

La version Dash du site se sert de la même façon, sous `/app/` :

```bash
cd dashboard
DASH_SITE_BASE=/app/ SITE_URL=/ REPORT_URL=/rapport/ \
  gunicorn -w 2 -b 127.0.0.1:8051 --timeout 120 "site_dash.app:server"
```

Puis, côté nginx, sans retirer le préfixe :

```nginx
location /rapport/ {
    proxy_pass http://127.0.0.1:8050;
    proxy_set_header Host $host;
}
location /app/ {
    proxy_pass http://127.0.0.1:8051;
    proxy_set_header Host $host;
}
```

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `DASH_BASE_PATH` | préfixe d'URL du rapport Dash | `/` |
| `SITE_URL` | adresse du site, utilisée par les captures cliquables | `https://projetad.rayanemelzi.dev/` |
| `DASH_SITE_BASE` | préfixe d'URL de la version Dash du site | `/` |
| `REPORT_URL` | adresse du rapport, pour le lien de la version Dash | `http://127.0.0.1:8050/` en local, `/rapport/` en ligne |

Si le rapport est servi ailleurs (sous-domaine, autre port), il suffit de définir `window.DASH_URL` avant le petit script en bas de `index.html`.

## Branches

- **`main` : la branche principale, avec la version rendue.** Elle contient tout : le site, les calculs Python, le rapport Dash, la version Dash du site, le rapport LaTeX et ce README (fusion de la *pull request* n° 1).
- `refonte-salle` et `analyses-python` : les branches de travail, fusionnées dans main (pull request n° 1) puis supprimées. main est désormais la seule branche.

Pour récupérer la dernière version : `git checkout main && git pull`.
