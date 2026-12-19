/* CINÉMA 360 — question → verdict de chaque dossier, et aide « Comment lire » sous les graphiques.
 * Les chiffres des verdicts portent sur l'ENSEMBLE de la base (sans filtre) et ont été calculés en Python
 * (scipy.stats.spearmanr, mannwhitneyu ; numpy pour le R²). Les graphiques, eux, suivent les filtres. */
(function () {
  const DOS = window.C360Dossiers, AN = window.ANALYSES;
  if (!DOS) return;
  const f = (v, d = 2) => (+v).toFixed(d).replace('.', ',');
  const NW = AN && AN.network, TR = AN && AN.transfo;

  const V = {
    boxoffice: {
      verdict: 'Un gros budget va avec de grosses recettes, mais il ne garantit ni la rentabilité ni la qualité. Budget et recettes sont fortement liés (<b>ρ = 0,79</b>, p &lt; 0,001, 1 505 films). Pourtant, la rentabilité médiane est presque la même quel que soit le budget (×2,5 à ×2,9 selon le quart de budget), et la note IMDb ne dépend pas du budget (<b>ρ = −0,04, p = 0,14 : non significatif</b>).',
      caution: 'Les recettes incluent l\'effet du marketing et de la distribution, absents des données : le budget en est sans doute en partie le reflet (facteur de confusion).'
    },
    genres: {
      verdict: 'Les genres les mieux notés ne sont pas les plus rentables. Le Documentaire (note médiane 7,75), l\'Histoire (7,2) et la Biographie (7,1) sont les mieux notés ; l\'Horreur est la moins bien notée (6,0). Côté recettes, l\'Aventure, l\'Animation et la Science-Fiction dominent (médianes de 240 à 300 M$), environ quatre fois plus que le Drame, la Romance ou le Crime (près de 65 M$).',
      caution: 'Un film compte dans chacun de ses genres (genres d\'au moins 100 films). Les genres « à recettes » sont aussi ceux qui ont les plus gros budgets : la différence vient peut-être du budget, pas du genre lui-même.'
    },
    popularity: {
      verdict: 'Populaire et apprécié vont un peu ensemble, sans plus. Nombre de votes × note : <b>ρ = 0,27</b> ; vues Wikipédia × note : <b>ρ = 0,21</b>. Les deux associations sont significatives (p &lt; 0,001) mais faibles : beaucoup de films très vus ne sont que moyennement notés.',
      caution: 'Causalité inverse possible : un film bien noté attire peut-être des spectateurs, donc des votes et des vues, plutôt que l\'inverse.'
    },
    franchises: {
      verdict: 'Les franchises rapportent beaucoup plus que les films originaux : recettes médianes de <b>354 M$ contre 72 M$</b> (test de Mann-Whitney, p &lt; 0,001). Leur note est pourtant presque la même (6,5 contre 6,6). Dans notre base, leur part ne progresse pas : environ 14 à 15 % des films à chaque décennie.',
      caution: 'Les franchises ont aussi des budgets et un marketing bien supérieurs : on ne peut pas attribuer la différence de recettes au seul fait d\'être une franchise.'
    },
    talents: {
      verdict: 'Les « stars » (acteurs présents dans au moins 15 films de la base, soit les 5 % les plus fréquents) vont avec des recettes plus élevées : médiane de <b>194 M$ avec deux stars ou plus, contre 85 M$ sans star</b> (ρ = 0,26, p &lt; 0,001). Mais ces films ont aussi un budget médian deux fois plus élevé (65 M$ contre 30 M$), et leur note n\'est pas meilleure (ρ = −0,04).',
      caution: 'Les studios engagent des stars sur les projets les plus coûteux : le budget est un facteur de confusion évident.'
    },
    gaming: {
      verdict: 'Les adaptations de jeux vidéo (51 films) sont moins bien notées que les autres films : note médiane <b>6,0 contre 6,6</b> (Mann-Whitney, p &lt; 0,001). Mais elles progressent : 5,5 avant 2016, 6,3 depuis. Leurs recettes médianes sont élevées (240 M$ contre 118 M$, sur les 27 films aux recettes connues) : un genre commercial plus que critique.',
      caution: 'Petits effectifs (25 films avant 2016, 26 après) : les médianes par période sont fragiles.'
    },
    social: {
      verdict: 'L\'attention en ligne va avec le succès, avec une intensité très variable selon la mesure. Vues Wikipédia × recettes : <b>ρ = 0,53</b> ; nombre de tweets × recettes : <b>ρ = 0,16</b> seulement. Le sentiment des tweets est davantage lié à la note (ρ = 0,31) que le volume de tweets. Toutes ces associations sont significatives (p &lt; 0,001).',
      caution: 'Les tweets datent de fin 2019, pas de la sortie des films. Et la causalité peut être inverse : un succès en salle fait parler de lui.'
    },
    streaming: {
      verdict: 'Plutôt une coexistence qu\'un remplacement. Les plateformes produisent une part croissante des films vus : 12 % des films populaires de 2019 et <b>26 % en 2020</b> sont nés sur Netflix. Pourtant, jusqu\'en 2019, le box-office des 20 plus gros films de chaque année <b>a progressé</b> (15,5 Md$ par an en 2000-2012, 20,3 Md$ en 2013-2019, en dollars constants) ; seul le Covid l\'a effondré. Et sur Netflix, <b>45 % des heures</b> de films vont à des films sortis en salle, d\'autant plus vus qu\'ils y ont réussi (ρ = 0,46) : le streaming leur offre une seconde vie.',
      caution: 'Nous n\'avons ni le nombre d\'entrées en salle (les recettes augmentent aussi avec le prix des billets), ni les recettes de la plupart des films sortis après 2022. La fermeture des salles en 2020 et l\'essor du streaming se produisent en même temps : on ne peut pas séparer leurs effets.'
    },
    profiles: {
      verdict: 'Il n\'y a pas de familles nettement séparées : les films forment un nuage continu. L\'ACP le résume en deux axes : l\'<b>ampleur du succès</b> (52 %) et l\'opposition <b>blockbuster / film apprécié</b> (21 %). K-means atteint sa meilleure silhouette pour <b>k = 2 (0,32)</b>, faible ; avec k = 4, on lit quatre profils (grosses productions mal notées, gros succès, petits films peu vus, petits budgets rentables). GMM fait moins bien, et DBSCAN ne trouve presque qu\'un seul groupe dense. Les profils servent donc à <i>décrire</i> les films, pas à révéler des catégories naturelles.',
      caution: 'Un algorithme de clustering trouve toujours des groupes, même quand il n\'y en a pas : c\'est la silhouette qui dit s\'ils sont réels.'
    },
    regression: {
      verdict: 'Sur les 1 505 films aux budget et recettes connus, le modèle de référence explique <b>63 %</b> de la variance du log des recettes. À autres variables égales, multiplier le budget par 10 multiplie les recettes par <b>7,5</b> ; un point de note IMDb en plus va avec des recettes <b>×1,45</b> ; une franchise <b>×2</b>. La durée, l\'année, l\'horreur, l\'animation et les jeux vidéo ne sont pas significatives. Le reste dépend de facteurs absents des données (marketing, concurrence, bouche-à-oreille).',
      caution: '« Toutes choses égales par ailleurs » ne vaut que pour les variables présentes dans le modèle. Et les votes sont en partie une conséquence du succès (causalité inverse) : ce modèle décrit, il ne prouve pas.'
    },
    exploration: {
      verdict: 'Les montants (budget, recettes) sont très asymétriques, d\'où le passage en log10. Aucune variable ne suit une loi normale (Shapiro-Wilk, p &lt; 0,001 partout), ce qui justifie Spearman et les tests non paramétriques (Mann-Whitney). La relation la plus forte est budget × recettes (<b>ρ = 0,79</b>).',
      caution: 'La matrice de corrélation montre des associations deux à deux, pas des causes : voir l\'encadré « Lire une p-value » plus bas.'
    },
    reseau: {
      verdict: NW ? `Oui, et ce n'est pas un hasard. C'est un <b>petit monde</b> : deux acteurs sont séparés en moyenne par ${f(NW.stats['Distance moyenne (LCC)'], 1)} liens, et leurs partenaires ont joué ensemble bien plus souvent que dans des réseaux aléatoires (transitivité ${f(NW.nulls.T, 4)} contre ${f(NW.nulls.er.T, 4)} ; z = ${f(NW.nulls.er.zT, 0)}). Louvain trouve <b>${NW.louvain['1.0'].n} communautés</b>, significatives mais qui se recouvrent (modularité ${f(NW.nulls.Q, 2)}). Une seule se distingue par la culture, le <b>cinéma indien</b> ; les autres sont des cercles d'acteurs qui tournent ensemble. Enfin, les acteurs les plus connectés jouent dans des films qui <b>rapportent plus</b> (ρ = ${f(NW.success.rho_rev, 2)}), mais <b>pas mieux notés</b> (ρ = ${f(NW.success.rho_note, 2)}, non significatif).` : '',
      caution: 'Les acteurs centraux sont d\'abord ceux qui tournent dans de grosses productions, avec beaucoup de têtes d\'affiche : le budget est un facteur de confusion. Être central ne « cause » pas le succès.'
    },
    transfo: {
      verdict: TR ? `Oui, avec t-SNE : les films qui partagent genres et casting forment des îlots lisibles. L'ACP n'y parvient pas ici : ses deux axes ne gardent que <b>${f(100 * (TR.check['variance expliquée (sklearn)'][0] + TR.check['variance expliquée (sklearn)'][1]), 1)} %</b> de l'information, car les ${TR.shape[1]} attributs binaires sont peu corrélés entre eux. Le graphe de similarité cosinus (seuil 0,6) regroupe ${TR.similarity[1]['films'].toLocaleString('fr-FR')} films en communautés très homogènes (modularité ${f(TR.similarity[1]['modularité'], 2)}).` : '',
      caution: 'La carte montre des ressemblances de genres et de casting, pas de succès. Les distances entre îlots de t-SNE ne sont pas interprétables.'
    },
  };

  const READ = {
    exploration: {
      'Nettoyage des données': 'chaque ligne est une variable ; comparez les colonnes avant et après nettoyage pour voir combien de valeurs ont été écartées.',
      'Distribution et loi normale simulée': 'si les données (en or) suivaient une loi normale, elles épouseraient la cloche bleue. Un pic décalé, une longue queue ou des valeurs au-delà des extrêmes de la cloche signalent une distribution non normale.',
      'Test de Shapiro-Wilk par genre': 'chaque case est une p-value. En dessous de 0,05 (orange), on rejette l\'hypothèse que la variable est normale pour ce genre.',
      'Matrice de corrélation': 'chaque case croise deux variables. Orange = elles augmentent ensemble ; bleu = l\'une baisse quand l\'autre monte ; sombre = pas de lien. « ns » = non significatif. Survolez une case pour voir la p-value et le nombre de films.',
      'Scores recodés à la main': 'si nos fonctions sont justes, les deux colonnes sont identiques.',
      'Statistiques descriptives': 'comparez la moyenne (mean) et la médiane (50 %) : un écart important signale une distribution asymétrique.',
    },
    reseau: {
      'Le réseau des co-vedettes': 'chaque point est un acteur, chaque trait un film partagé ; plus le point est gros, plus l\'acteur a de partenaires. Changez la couleur pour comparer les communautés et les différentes centralités.',
      'Propriétés du réseau et petit monde': 'comparez chaque mesure à celle du graphe aléatoire : une transitivité bien plus forte, avec une distance moyenne proche, est la signature d\'un petit monde.',
      'Distribution des degrés': 'axes logarithmiques. La pente descendante montre que beaucoup d\'acteurs ont peu de partenaires, et que quelques « hubs » en ont énormément.',
      'Centralités': 'choisissez une métrique dans le menu, le tableau se trie selon elle. Degré = nombre de partenaires ; intermédiarité = rôle de pont ; proximité = distance moyenne aux autres ; PageRank = importance des partenaires ; clustering = partenaires qui ont aussi joué ensemble.',
      'Communautés détectées (Louvain)': 'chaque ligne est une communauté, avec ses acteurs les plus connectés : regardez si elle correspond à un type de cinéma.',
    },
    transfo: {
      'Carte des films': 'deux films proches sur la carte partagent des genres, des acteurs ou un réalisateur. La position absolue et la taille des îlots n\'ont pas de sens : seul le voisinage compte.',
      'ACP recodée à la main': 'si les deux lignes sont identiques, notre ACP est correcte.',
      'De la similarité au graphe': 'plus le seuil monte, plus on ne garde que les paires de films très semblables : moins de liens, et davantage de petites composantes.',
      'Graphe de similarité (seuil 0,6)': 'chaque point est un film, relié aux films dont la similarité cosinus dépasse 0,6 ; une couleur = une communauté de films semblables.',
    },
    streaming: {
      'Le box-office des grands films, année par année': 'chaque barre additionne les recettes des 20 plus gros films sortis cette année-là, corrigées de l\'inflation. Comparez les années avant et après l\'essor des originaux Netflix (zone bleutée), et regardez la ligne pointillée : quand elle descend, les données de recettes manquent.',
      'La part des films nés sur une plateforme': 'chaque barre est la part des films populaires de l\'année qui sont sortis directement sur Netflix ; le nombre de films s\'affiche au survol.',
      'Que regarde-t-on sur Netflix ?': 'chaque barre est la part des heures de visionnage de films. Les barres dorées sont des films sortis d\'abord en salle.',
      'Originaux streaming et films de salle : la note': 'comparez les deux notes médianes ; la p-value dit si l\'écart peut être dû au hasard.',
    },
    profiles: {
      'Paramètres': 'choisissez un algorithme et un nombre de clusters : tous les graphiques du dossier se mettent à jour.',
      'Projection ACP (axes 1 & 2)': 'chaque point est un film, placé selon les deux axes qui résument le mieux les six variables ; sa couleur est son cluster. Des couleurs bien séparées = des clusters nets.',
      'Choix de k : coude et silhouette': 'le bon k est là où l\'inertie cesse de chuter fortement (le « coude ») et où la silhouette est la plus haute. Silhouette proche de 1 = clusters bien séparés ; proche de 0 = clusters qui se chevauchent.',
      'DBSCAN : choix de eps': 'on choisit eps au « coude » de la courbe. En dessous, trop de films sont classés comme bruit ; au-dessus, tout fusionne en un seul groupe.',
      'Valeurs propres': 'chaque barre est la part d\'information gardée par un axe de l\'ACP ; la ligne donne le cumul.',
      'Cercle des corrélations': 'une flèche longue = variable bien représentée par les deux axes ; deux flèches dans la même direction = variables corrélées.',
      'Profil des clusters': 'chaque ligne est un cluster : orange = au-dessus de la moyenne des films, bleu = en dessous (en écarts-types).',
      'Coordonnées parallèles': 'chaque ligne est un film ; faites glisser la souris sur un axe pour ne garder qu\'une plage de valeurs.',
      'Fiche des clusters': 'les valeurs médianes de chaque cluster, dans les unités d\'origine, servent à lui donner un nom.',
    },
  };

  DOS.D.forEach(d => {
    const v = V[d.key];
    if (v && v.verdict) { d.verdict = v.verdict; d.caution = v.caution; }
    const r = READ[d.key];
    if (r) d.charts.forEach(ch => { if (r[ch.t]) ch.read = r[ch.t]; });
  });
})();
