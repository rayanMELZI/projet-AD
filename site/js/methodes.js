/* CINÉMA 360 — dossiers « méthodes du cours » : Exploration (TP Introduction), Réseau (TP Networks), Transformations.
 * AUCUN calcul statistique ici : tout est calculé en Python (pandas, scipy, scikit-learn, networkx) par
 * scripts/compute_analyses.py et lu dans data/analyses.js (window.ANALYSES). Ce fichier ne fait qu'afficher. */
(function () {
  const C = window.C360, AN = window.ANALYSES, DOS = window.C360Dossiers;
  if (!AN || !DOS) { console.error('data/analyses.js manquant : lancez python scripts/compute_analyses.py'); return; }
  const { state, PAL, CLUSTER_COLORS, FAM, nf, pct, esc, range, plot } = C;
  const f2 = (v, d = 2) => v != null && isFinite(v) ? (+v).toFixed(d).replace('.', ',') : '—';
  const pfmt = p => p < 1e-3 ? 'p < 0,001' : 'p = ' + f2(p, 3);
  const byId = () => new Map(state.all.map(m => [m.id, m]));
  const COM = i => CLUSTER_COLORS[i % CLUSTER_COLORS.length];
  const tbl = (head, rows) => `<div class="tblwrap"><table class="tbl"><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></div>`;
  const D = DOS.D;

  // ================================================================ EXPLORATION (TP Introduction)
  const EX = AN.exploration, VK = Object.keys(EX.vars);
  const lg = v => v > 0 ? Math.log10(v) : null;
  const RAW = { year: m => m.year, runtime: m => m.runtime >= 40 && m.runtime <= 300 ? m.runtime : null, vote_average: m => m.vote_average,
    log_votes: m => lg(m.vote_count), log_popularity: m => m.popularity ? Math.log10(Math.max(m.popularity, 1)) : null,
    log_budget: m => m.budget >= 1000 ? lg(m.budget) : null, log_revenue: m => m.revenue >= 1000 ? lg(m.revenue) : null,
    log_roi: m => m.budget >= 1000 && m.revenue >= 1000 ? lg(m.revenue / m.budget) : null };
  const VOPTS = VK.map(k => [k, EX.vars[k]]);

  D.push({
    key: 'exploration', name: 'Exploration & nettoyage', title: 'Explorer avant d\'analyser.',
    q: 'À quoi ressemblent les variables ? Sont-elles normales ? Comment sont-elles liées ?',
    intro: 'TP « Introduction ». Nettoyage avec pandas (types, valeurs aberrantes remplacées par <code>NaN</code>, <code>dropna</code> par analyse), <code>describe</code>, comparaison à une loi normale simulée (<code>np.random.normal</code>), test de Shapiro-Wilk (<code>scipy.stats.shapiro</code>) et corrélations de Pearson et de Spearman (<code>DataFrame.corr</code>). Calculs : <code>scripts/compute_analyses.py</code>.',
    kpis: () => [[nf(state.all.length), 'films'], [VK.length, 'variables étudiées'], [VK.filter(v => Object.values(EX.shapiro[v]).every(s => s.p < 0.05)).length + '/' + VK.length, 'non normales (Shapiro)', 1]],
    charts: [
      { t: 'Nettoyage des données', sub: 'Valeurs manquantes avant et après nettoyage (pandas).', w: 2, html: true,
        render(el) {
          el.innerHTML = tbl(['Variable', 'Type', 'Manquants bruts', 'Après nettoyage', '% manquants'],
            EX.cleaning.map(r => [r['Variable'], r['Type'], nf(r['Manquants bruts']), nf(r['Manquants après nettoyage']), f2(r['% manquants'], 1) + ' %'])) +
            '<p class="sub">Durées &lt; 40 ou &gt; 300 min et montants &lt; 1 000 $ remplacés par NaN (erreurs de saisie Wikidata) ; montants et compteurs passés en log10 car très asymétriques.</p>';
          return '';
        } },
      { t: 'Distribution et loi normale simulée', sub: 'Histogramme des données et de 1 000 tirages d\'une loi normale de même moyenne et même écart-type.',
        ctrls: [{ k: 'v', opts: VOPTS }, { k: 'b', opts: [['40', '40 classes'], ['15', '15 classes'], ['100', '100 classes']] }],
        render(el, c) {
          const v = c.v || 'log_revenue', x = state.all.map(RAW[v]).filter(z => z != null && isFinite(z));
          plot(el, [{ type: 'histogram', x, nbinsx: +c.b || 40, histnorm: 'probability density', name: 'Données', marker: { color: PAL.yellow }, opacity: .75 },
            { type: 'histogram', x: EX.normal[v], nbinsx: +c.b || 40, histnorm: 'probability density', name: 'Loi normale simulée', marker: { color: PAL.cyan }, opacity: .45 }],
            { barmode: 'overlay', xaxis: { title: { text: EX.vars[v] } }, legend: { orientation: 'h', y: 1.12 } });
          const s = EX.shapiro[v]['Tous'], d = EX.describe[v];
          return `Moyenne ${f2(d.mean)}, médiane ${f2(d['50%'])}, écart-type ${f2(d.std)}, min ${f2(d.min)}, max ${f2(d.max)}. Shapiro-Wilk : W = ${f2(s.W, 3)}, ${pfmt(s.p)} (n = ${nf(s.n)}) → ${s.p < 0.05 ? 'normalité rejetée au seuil de 5 %' : 'normalité non rejetée'}.`;
        } },
      { t: 'Test de Shapiro-Wilk par genre', sub: 'p-value (H0 : la variable suit une loi normale). En orange : normalité rejetée au seuil de 5 %.', html: true,
        render(el) {
          const G = Object.keys(EX.shapiro[VK[0]]);
          el.innerHTML = tbl(['Variable', ...G], VK.map(v => [EX.vars[v], ...G.map(g => { const s = EX.shapiro[v][g]; return s ? `<span style="color:${s.p < 0.05 ? PAL.orange : PAL.cyan}">${s.p < 1e-3 ? '&lt; 0,001' : f2(s.p, 3)}</span>` : '—'; })]));
          return 'Même après passage en log, aucune variable n\'est normale. Attention : sur plusieurs milliers de valeurs, le test rejette pour des écarts minimes. On privilégie donc Spearman et les tests non paramétriques.';
        } },
      { t: 'Matrice de corrélation', sub: 'Calculée avec pandas DataFrame.corr.', w: 2,
        ctrls: [{ k: 'm', opts: [['spearman', 'Spearman (rangs)'], ['pearson', 'Pearson (linéaire)']] }],
        render(el, c) {
          const m = c.m || 'spearman', Z = EX.corr[m], PV = EX.corr_p[m], NN = EX.corr_n, L = VK.map(v => EX.vars[v]);
          const txt = Z.map((r, i) => r.map((v, j) => i === j ? '1' : f2(v) + (PV[i][j] >= 0.05 ? '<br>ns' : '')));
          const cd = Z.map((r, i) => r.map((_, j) => [i === j ? '—' : pfmt(PV[i][j]), nf(NN[i][j])]));
          plot(el, [{ type: 'heatmap', z: Z, x: L, y: L, zmin: -1, zmax: 1, zmid: 0, colorscale: [[0, '#4f9dff'], [0.5, '#2a1519'], [1, '#ff8a3d']], text: txt, customdata: cd, texttemplate: '%{text}', textfont: { family: C.MONO, size: 10 }, showscale: false, hovertemplate: '%{y} × %{x}<br>coefficient %{z:.2f}<br>%{customdata[0]} · n = %{customdata[1]}<extra></extra>' }],
            { yaxis: { autorange: 'reversed' }, margin: { l: 190, r: 10, t: 10, b: 120 } });
          const P = EX.corr.pearson, S = EX.corr.spearman; let best = null;
          VK.forEach((_, i) => VK.forEach((_, j) => { if (j > i) { const d = Math.abs(P[i][j] - S[i][j]); if (!best || d > best[0]) best = [d, i, j]; } }));
          const ns = []; VK.forEach((_, i) => VK.forEach((_, j) => { if (j > i && PV[i][j] >= 0.05) ns.push(`${L[i]} × ${L[j]}`); }));
          return `« ns » = non significatif (p ≥ 0,05) : ${ns.length ? ns.slice(0, 4).join(' ; ') + (ns.length > 4 ? '…' : '') : 'aucune paire'}. Toutes les autres corrélations sont significatives, mais <b>significatif ne veut pas dire fort</b> : avec des milliers de films, une corrélation de 0,05 peut avoir p &lt; 0,05. Plus grand écart Pearson / Spearman : <b>${L[best[1]]} × ${L[best[2]]}</b> (${f2(P[best[1]][best[2]])} contre ${f2(S[best[1]][best[2]])}) : relation monotone mais non linéaire, ou présence de valeurs extrêmes.`;
        } },
      { t: 'Lire une p-value, et pourquoi corrélation ≠ causalité', sub: 'Les deux précautions à garder en tête pour tout le site.', w: 2, html: true,
        render(el) {
          el.innerHTML = `<div class="prose"><h3>La p-value</h3><p>Un test part d'une hypothèse « nulle » (H0) : par exemple « il n'y a aucune association entre budget et note ». La <b>p-value</b> est la probabilité d'observer un résultat au moins aussi marqué que le nôtre <i>si H0 était vraie</i>. Si p &lt; 0,05, on rejette H0 au seuil de 5 % : le résultat est dit <b>significatif</b>.</p>
            <ul><li>Une p-value ne mesure pas la <b>force</b> d'un effet : avec 5 879 films, même une corrélation très faible devient significative. On regarde donc toujours le coefficient (ρ, r) en plus de p.</li>
            <li>Une p-value élevée ne prouve pas l'absence d'effet : elle dit seulement que les données ne permettent pas de conclure.</li>
            <li>Exemples sur nos données : budget × note, ρ = −0,04 et p = 0,14 (non significatif) ; budget × recettes, ρ = 0,79 et p &lt; 0,001 (forte et significative).</li></ul>
            <h3>Corrélation ≠ causalité</h3><p>Une corrélation dit que deux variables varient ensemble, pas que l'une provoque l'autre. Trois pièges :</p>
            <ul><li><b>Facteur de confusion</b> : un gros budget s'accompagne souvent d'un gros budget marketing et d'une sortie mondiale. Ce sont peut-être eux qui font les recettes.</li>
            <li><b>Causalité inverse</b> : un film qui marche attire des vues Wikipédia, autant que les vues l'aident à marcher.</li>
            <li><b>Biais de sélection</b> : nous n'avons que des films avec au moins 20 000 votes IMDb, et des budgets connus surtout pour les grosses productions.</li></ul>
            <p>Établir une causalité demanderait une expérience contrôlée ou une méthode causale dédiée, hors du cadre de ce projet. Toutes nos conclusions sont donc des <b>associations</b>.</p></div>`;
          return '';
        } },
      { t: 'Scores recodés à la main', sub: 'Variance, covariance, Pearson et Spearman écrits en Python, comparés à pandas / numpy (note × log votes).', html: true,
        render(el) {
          el.innerHTML = tbl(['Score', 'Notre fonction', 'pandas / numpy'], EX.checks.map(r => [r[0], f2(r[1], 6), f2(r[2], 6)]));
          return 'Résultats identiques : nos fonctions sont correctes.';
        } },
      { t: 'Statistiques descriptives', sub: 'Équivalent de DataFrame.describe().', w: 2, html: true,
        render(el) {
          const st = ['count', 'mean', 'std', 'min', '5%', '25%', '50%', '75%', '95%', 'max'];
          el.innerHTML = tbl(['Variable', ...st], VK.map(v => [EX.vars[v], ...st.map(s => s === 'count' ? nf(EX.describe[v][s]) : f2(EX.describe[v][s]))]));
          return '';
        } },
    ]
  });

  // ================================================================ RÉSEAU (TP Networks : Gephi + Networkx)
  const NW = AN.network, ST = NW.stats;
  const net = { res: '1.0' };
  const commTop = (res, n = 6) => {
    const part = NW.louvain[res].part, groups = new Map();
    NW.nodes.forEach((nd, i) => { const c = part[i]; if (!groups.has(c)) groups.set(c, []); groups.get(c).push(nd); });
    return [...groups].sort((a, b) => b[1].length - a[1].length).map(([c, a]) => [c, a.length, a.sort((x, y) => y.deg - x.deg).slice(0, n).map(x => x.id)]);
  };
  D.push({
    key: 'reseau', name: 'Réseau des acteurs', title: 'Le petit monde des têtes d\'affiche.',
    q: 'Comment les acteurs sont-ils connectés ? Le réseau forme-t-il des communautés ?',
    intro: `TP « Network data analysis » (Gephi + networkx). Nœud = acteur présent dans au moins 4 films (parmi les 3 têtes d'affiche Wikidata), lien = au moins un film en commun. Toutes les mesures sont calculées avec <b>networkx</b> ; les communautés avec Louvain (même algorithme que <code>cdlib.algorithms.louvain</code>). Le graphe est exporté en <code>data/costars.graphml</code> pour Gephi.`,
    kpis: () => [[nf(ST['Nœuds']), 'acteurs'], [nf(ST['Liens']), 'liens'], [f2(ST['Distance moyenne (LCC)'], 1), 'distance moyenne', 1], [f2(ST['Transitivité (clustering)'], 3), 'transitivité'], [NW.louvain['1.0'].n, 'communautés (Louvain)']],
    charts: [
      { t: 'Le réseau des co-vedettes', sub: 'Disposition spring layout (networkx). Taille = degré.', w: 2, h: 'tall',
        ctrls: [{ k: 'col', opts: [['1.0', 'Communautés (résolution 1)'], ['0.5', 'Communautés (résolution 0,5)'], ['2.0', 'Communautés (résolution 2)'], ['deg', 'Degré'], ['btw', 'Intermédiarité (betweenness)'], ['clo', 'Proximité (closeness)'], ['pr', 'PageRank'], ['cc', 'Clustering local']] }],
        render(el, c) {
          const col = c.col || '1.0', N = NW.nodes, ex = [], ey = [];
          NW.edges.forEach(([a, b]) => { ex.push(N[a].x, N[b].x, null); ey.push(N[a].y, N[b].y, null); });
          const isC = col.includes('.');
          const color = isC ? NW.louvain[col].part.map(COM) : N.map(n => n[col]);
          plot(el, [{ type: 'scattergl', x: ex, y: ey, mode: 'lines', line: { color: 'rgba(160,120,120,.18)', width: .5 }, hoverinfo: 'skip' },
            { type: 'scattergl', x: N.map(n => n.x), y: N.map(n => n.y), mode: 'markers', text: N.map((n, i) => `<b>${esc(n.id)}</b><br>${n.films} films · degré ${n.deg}` + (isC ? ` · communauté ${NW.louvain[col].part[i]}` : '')), hoverinfo: 'text',
              marker: Object.assign({ size: N.map(n => 3 + Math.sqrt(n.deg) * 1.3), color, line: { width: 0 } }, isC ? {} : { colorscale: [[0, '#3a1d22'], [0.5, '#b8862e'], [1, '#f5d78e']], showscale: true, colorbar: { thickness: 8, outlinewidth: 0 } }) }],
            { showlegend: false, xaxis: { visible: false }, yaxis: { visible: false, scaleanchor: 'x' }, margin: { l: 0, r: 0, t: 0, b: 0 } });
          const MET = { deg: 'le nombre de partenaires d\'affiche', btw: 'la part des plus courts chemins qui passent par l\'acteur (rôle de pont)', clo: 'la proximité moyenne avec tous les autres acteurs (position au cœur du réseau)', pr: 'l\'importance de l\'acteur, pondérée par celle de ses partenaires', cc: 'la part des partenaires d\'un acteur qui ont aussi joué ensemble' };
          if (isC) return `Louvain (résolution ${col.replace('.', ',')}) : <b class="ac">${NW.louvain[col].n}</b> communautés, modularité ${f2(NW.louvain[col].modularity, 3)}. Une résolution plus élevée découpe le réseau en communautés plus petites.`;
          const top = [...N].sort((a, b) => b[col] - a[col]).slice(0, 3).map(n => esc(n.id)).join(', ');
          return `Couleur claire = valeur élevée. Cette métrique mesure ${MET[col]}. En tête : <b>${top}</b>.`;
        } },
      { t: 'Propriétés du réseau et petit monde', sub: 'Comparaison avec un graphe aléatoire de même taille (nx.gnm_random_graph).', html: true,
        render(el) {
          const rows = Object.entries(ST).map(([k, v]) => [k, typeof v === 'number' && !Number.isInteger(v) ? f2(v, 4) : nf(v)]);
          el.innerHTML = tbl(['Mesure', 'Valeur'], rows);
          const ratio = ST['Transitivité (clustering)'] / ST['Transitivité graphe aléatoire'];
          return `La transitivité est <b class="ac">${f2(ratio, 1)} fois</b> celle d'un graphe aléatoire, pour une distance moyenne comparable (${f2(ST['Distance moyenne (LCC)'], 2)} contre ${f2(ST['Distance moyenne graphe aléatoire'], 2)}) : c'est la signature d'un <b>petit monde</b>. La distance moyenne et le diamètre sont calculés sur la plus grande composante, car ils ne sont pas définis sur un graphe non connexe.`;
        } },
      { t: 'Distribution des degrés', sub: 'Nombre d\'acteurs par degré (axes logarithmiques).',
        render(el) {
          const cnt = new Map(); NW.nodes.forEach(n => cnt.set(n.deg, (cnt.get(n.deg) || 0) + 1));
          const xs = [...cnt.keys()].sort((a, b) => a - b);
          plot(el, [{ x: xs, y: xs.map(x => cnt.get(x)), mode: 'markers', marker: { color: PAL.yellow, size: 6 }, hovertemplate: 'degré %{x} : %{y} acteurs<extra></extra>' }],
            { xaxis: { type: 'log', title: { text: 'Degré' } }, yaxis: { type: 'log', title: { text: 'Nombre d\'acteurs' } } });
          const mean = NW.nodes.reduce((s, n) => s + n.deg, 0) / NW.nodes.length;
          return `Degré moyen ${f2(mean, 1)}. Distribution très hétérogène : beaucoup d'acteurs ont peu de partenaires, quelques « hubs » en ont plus de 60.`;
        } },
      { t: 'Centralités', sub: 'Les 20 acteurs les plus et les moins centraux.', html: true,
        ctrls: [{ k: 'm', opts: [['deg', 'Degré'], ['btw', 'Intermédiarité'], ['clo', 'Proximité'], ['pr', 'PageRank'], ['cc', 'Clustering local']] }],
        render(el, c) {
          const m = c.m || 'deg', s = [...NW.nodes].sort((a, b) => b[m] - a[m]);
          const H = ['Acteur', 'Films', 'Degré', 'Intermédiarité', 'Proximité', 'PageRank', 'Clustering'];
          const row = n => [esc(n.id), nf(n.films), n.deg, f2(n.btw, 4), f2(n.clo, 3), f2(n.pr, 4), f2(n.cc, 2)];
          el.innerHTML = `<h4>Les plus élevés</h4>${tbl(H, s.slice(0, 20).map(row))}<h4>Les plus faibles</h4>${tbl(H, s.slice(-20).reverse().map(row))}`;
          // pont : forte intermédiarité malgré un degré modeste (question du TP Gephi)
          const medDeg = [...NW.nodes].map(n => n.deg).sort((a, b) => a - b)[Math.floor(NW.nodes.length / 2)];
          const bridge = [...NW.nodes].filter(n => n.deg <= medDeg).sort((a, b) => b.btw - a.btw)[0];
          return `Les métriques ne disent pas la même chose. Exemple : <b>${esc(bridge.id)}</b> n'a que ${bridge.deg} partenaires (degré inférieur ou égal à la médiane) mais une intermédiarité élevée (${f2(bridge.btw, 4)}) : il fait le <b>pont</b> entre des groupes qui, sinon, seraient éloignés. À l'inverse, un clustering local élevé signale un acteur dont les partenaires jouent tous ensemble (un « clan »).`;
        } },
      { t: 'Communautés détectées (Louvain)', sub: 'Taille et acteurs les plus connectés de chaque communauté.', w: 2, html: true,
        ctrls: [{ k: 'r', opts: [['1.0', 'Résolution 1'], ['0.5', 'Résolution 0,5'], ['2.0', 'Résolution 2']] }],
        render(el, c) {
          const r = c.r || '1.0';
          el.innerHTML = tbl(['', 'Taille', 'Acteurs principaux'], commTop(r).slice(0, 12).map(([k, n, a]) => [`<i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${COM(k)}"></i>`, n, a.map(esc).join(', ')]));
          return `Modularité ${f2(NW.louvain[r].modularity, 3)}. Voir la carte suivante pour le profil de chaque communauté (langue, genre, note).`;
        } },
      { t: 'Ces structures sont-elles dues au hasard ?', sub: 'Le vrai réseau comparé à deux modèles nuls : graphes aléatoires de même taille, et graphes qui gardent le degré de chaque acteur.', w: 2, html: true,
        render(el) {
          const Nl = NW.nulls, row = (lab, k) => [lab, f2(Nl.T, 4), `${f2(Nl[k].T, 4)} ± ${f2(Nl[k].T_sd, 4)}`, `z = ${f2(Nl[k].zT, 0)}`, f2(Nl.Q, 3), `${f2(Nl[k].Q, 3)} ± ${f2(Nl[k].Q_sd, 3)}`, `z = ${f2(Nl[k].zQ, 0)}`];
          el.innerHTML = tbl(['Modèle nul', 'Transitivité réelle', 'Transitivité du modèle', 'Écart', 'Modularité réelle', 'Modularité du modèle', 'Écart'],
            [row(`Graphe aléatoire (${Nl.er.n} tirages)`, 'er'), row(`Degrés conservés (${Nl.deg.n} tirages)`, 'deg')]);
          return `Le z (écart en nombre d'écarts-types) dépasse largement 3 : ni le petit monde ni les communautés ne sont dus au hasard. Même quand on garde exactement le nombre de partenaires de chaque acteur, la transitivité reste ${f2(Nl.T / Nl.deg.T, 1)} fois plus faible que dans le vrai réseau : les acteurs tournent réellement en <b>cercles</b>, ce n'est pas seulement un effet des stars très connectées. La modularité, elle, reste modeste (${f2(Nl.Q, 2)}) : les communautés existent, mais se recouvrent beaucoup.`;
        } },
      { t: 'Centralité et succès', sub: 'Chaque point est un acteur : son degré, et la valeur médiane des films où il tient l\'affiche.',
        ctrls: [{ k: 'y', opts: [['rev', 'Recettes médianes de ses films'], ['note', 'Note médiane de ses films']] }],
        render(el, c) {
          const y = c.y || 'rev', S2 = NW.success, N = NW.nodes, vals = y === 'rev' ? S2.rev : S2.note;
          const idx = N.map((_, i) => i).filter(i => vals[i] != null);
          plot(el, [{ type: 'scattergl', mode: 'markers', x: idx.map(i => N[i].deg), y: idx.map(i => vals[i]), text: idx.map(i => `<b>${esc(N[i].id)}</b><br>degré ${N[i].deg}`), hoverinfo: 'text+y', marker: { size: 5, color: PAL.yellow, opacity: .55 } }],
            { xaxis: { title: { text: 'Degré (nombre de partenaires)' } }, yaxis: y === 'rev' ? { type: 'log', title: { text: 'Recettes médianes (M$)' } } : { title: { text: 'Note médiane' } } });
          return y === 'rev' ? `ρ de Spearman = <b class="ac">${f2(S2.rho_rev, 2)}</b> (${pfmt(S2.p_rev)}, ${nf(S2.n_rev)} acteurs) : les acteurs les plus connectés jouent dans des films qui rapportent davantage.`
            : `ρ de Spearman = <b class="ac">${f2(S2.rho_note, 2)}</b> (${pfmt(S2.p_note)}) : <b>non significatif</b>. Être très connecté ne va pas avec des films mieux notés.`;
        } },
      { t: 'Qui sont les communautés ?', sub: 'Langue et genre principaux des films de chaque communauté, note et recettes médianes.', w: 2, html: true,
        render(el) {
          const LG = { en: 'anglais', hi: 'hindi', tr: 'turc', fr: 'français' };
          el.innerHTML = tbl(['', 'Acteurs', 'Acteurs les plus connectés', 'Langue principale', 'Genre principal', 'Note méd.', 'Recettes méd.'],
            NW.communities.map(c => [`<i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${COM(c.c)}"></i>`, c.acteurs, c.top.map(esc).join(', '),
              `${LG[c.langue] || c.langue} (${pct(c.part_langue)})`, `${esc(c.genre)} (${pct(c.part_genre)})`, f2(c.note, 1), c.recettes != null ? nf(c.recettes) + ' M$' : '—']));
          return `<b>Interprétation.</b> Une seule communauté se distingue nettement par la culture : le <b>cinéma indien</b> (${pct(NW.communities.find(c => c.langue === 'hi').part_langue)} de films en hindi, note médiane ${f2(NW.communities.find(c => c.langue === 'hi').note, 1)}). Toutes les autres sont anglophones à plus de 80 % et mélangent action et comédie : ce ne sont pas des « genres », mais des <b>cercles d'acteurs qui tournent souvent ensemble</b> (même génération, mêmes studios, mêmes franchises). La note médiane diffère entre communautés (test de Kruskal-Wallis, ${pfmt(NW.kruskal_note.p)}), surtout à cause de la communauté indienne.`;
        } },
    ]
  });

  // ================================================================ TRANSFORMATIONS (TP Other data types)
  const TR = AN.transfo;
  D.push({
    key: 'transfo', name: 'Carte des films', title: 'Transformer les données pour voir les films.',
    q: 'Peut-on représenter 1 500 films en 2D selon leurs genres et leur casting ?',
    intro: `TP « Other data types / data transformation ». Les ${nf(TR.shape[0])} films les plus votés sont décrits par un vecteur binaire de ${TR.shape[1]} attributs (genres, acteurs et réalisateurs fréquents), l'équivalent de la matrice films × utilisateurs du TP. Réduction de dimension avec l'<b>ACP</b> et <b>t-SNE</b> (scikit-learn), ACP recodée avec numpy, puis passage de la <b>similarité cosinus</b> à un graphe networkx.`,
    kpis: () => [[nf(TR.shape[0]), 'films'], [TR.shape[1], 'attributs'], [pct(TR.check['variance expliquée (sklearn)'][0] + TR.check['variance expliquée (sklearn)'][1], 1), 'variance (ACP, 2 axes)', 1]],
    charts: [
      { t: 'Carte des films', sub: 'Chaque point est un film, coloré par famille de genre.', w: 2, h: 'tall',
        ctrls: [{ k: 'm', opts: [['tsne30', 't-SNE (perplexité 30)'], ['tsne10', 't-SNE (perplexité 10)'], ['tsne50', 't-SNE (perplexité 50)'], ['pca50_tsne30', 'ACP 50D puis t-SNE'], ['pca', 'ACP (2 axes)']] }],
        render(el, c) {
          const m = c.m || 'tsne30', [X, Y] = TR.maps[m], B = byId(), films = TR.films.map(id => B.get(id));
          const fams = [...new Set(films.filter(Boolean).map(f => f.fam))];
          plot(el, fams.map(fk => {
            const idx = films.map((f, i) => f && f.fam === fk ? i : -1).filter(i => i >= 0);
            return { type: 'scattergl', mode: 'markers', name: FAM[fk] ? FAM[fk].label : fk, x: idx.map(i => X[i]), y: idx.map(i => Y[i]), text: idx.map(i => `<b>${esc(films[i].title)}</b> (${films[i].year})<br>${esc(films[i].director || '')}`), hoverinfo: 'text', marker: { size: 5, opacity: .8, color: FAM[fk] ? FAM[fk].color : PAL.muted } };
          }), { xaxis: { visible: false }, yaxis: { visible: false }, margin: { l: 0, r: 0, t: 10, b: 0 } });
          return m === 'pca' ? 'L\'ACP est linéaire et garde la variance globale : les films se superposent, car 2 axes n\'expliquent qu\'une faible part de l\'information.' : 't-SNE préserve les voisinages locaux : les films qui partagent genres et casting forment des îlots. Les distances entre îlots ne sont pas interprétables. Une perplexité plus forte tient compte de plus de voisins.';
        } },
      { t: 'Interprétation : que montrent l\'ACP et t-SNE ?', sub: 'Les attributs qui portent les deux axes de l\'ACP, et ce que forment les îlots de t-SNE.', w: 2, html: true,
        render(el) {
          const T2 = TR.pca_top, li = a => a.map(([n, v]) => `${esc(n)} (${f2(v, 2)})`).join(', ');
          el.innerHTML = `<div class="prose"><ul>
            <li><b>Axe 1 de l'ACP : spectacle contre drame.</b> Côté positif : ${li(T2[0].pos)} ; côté négatif : ${li(T2[0].neg)}.</li>
            <li><b>Axe 2 : léger contre sombre.</b> Côté positif : ${li(T2[1].pos)} ; côté négatif : ${li(T2[1].neg)}.</li>
            <li>Les deux axes ne sont portés que par des <b>genres</b> : les acteurs et réalisateurs, trop nombreux et rares chacun, n'y pèsent presque rien. L'ACP résume donc les films par leur genre, et perd l'information du casting.</li>
            <li><b>t-SNE</b>, qui préserve les voisinages, garde cette information : ses îlots réunissent des films qui partagent un réalisateur, des acteurs ou une saga. Exemples de groupes du graphe de similarité : ${TR.simgraph.top.slice(0, 3).map(t => t.slice(0, 3).map(esc).join(', ')).join(' · ')}.</li></ul></div>`;
          return 'À retenir : pour représenter des données binaires et creuses comme celles-ci, une méthode non linéaire et locale (t-SNE) est plus adaptée qu\'une projection linéaire (ACP).';
        } },
      { t: 'ACP recodée à la main', sub: 'Centrage, matrice de covariance, vecteurs propres (numpy), comparés à sklearn.decomposition.PCA.', html: true,
        render(el) {
          const k = TR.check;
          el.innerHTML = tbl(['', 'Axe 1', 'Axe 2'], [['Notre ACP (numpy)', pct(k['variance expliquée (nous)'][0], 2), pct(k['variance expliquée (nous)'][1], 2)], ['ACP scikit-learn', pct(k['variance expliquée (sklearn)'][0], 2), pct(k['variance expliquée (sklearn)'][1], 2)]]);
          return `Écart maximal entre les deux projections : ${String(k['écart max']).replace('.', ',')} (identiques au signe des axes près).`;
        } },
      { t: 'De la similarité au graphe', sub: 'Similarité cosinus entre films, seuillée, puis graphe networkx (sans boucles ni nœuds isolés).', html: true,
        render(el) {
          el.innerHTML = tbl(['Seuil', 'Films', 'Liens', 'Composantes', 'Communautés', 'Modularité'], TR.similarity.map(s => [f2(s['seuil'], 1), nf(s['films']), nf(s['liens']), s['composantes'], s['communautés'], f2(s['modularité'], 3)]));
          return 'Plus le seuil est élevé, plus le graphe est clairsemé : il se fragmente en petites composantes très homogènes.';
        } },
      { t: 'Graphe de similarité (seuil 0,6)', sub: 'Couleur = communauté Louvain. Survolez un point pour voir le film.', w: 2, h: 'tall',
        render(el) {
          const G = TR.simgraph, N = G.nodes, ex = [], ey = [];
          G.edges.forEach(([a, b]) => { ex.push(N[a].x, N[b].x, null); ey.push(N[a].y, N[b].y, null); });
          plot(el, [{ type: 'scattergl', x: ex, y: ey, mode: 'lines', line: { color: 'rgba(160,120,120,.12)', width: .4 }, hoverinfo: 'skip' },
            { type: 'scattergl', x: N.map(n => n.x), y: N.map(n => n.y), mode: 'markers', text: N.map(n => `<b>${esc(n.t)}</b><br>${esc(n.g)} · communauté ${n.c}`), hoverinfo: 'text', marker: { size: 4, color: N.map(n => COM(n.c)) } }],
            { showlegend: false, xaxis: { visible: false }, yaxis: { visible: false, scaleanchor: 'x' }, margin: { l: 0, r: 0, t: 0, b: 0 } });
          return 'Exemples de communautés : ' + G.top.slice(0, 4).map(t => t.slice(0, 3).map(esc).join(', ')).join(' · ') + '.';
        } },
    ]
  });

  // ================================================================ LE PROJET : objectif, questions de départ et réponses, données
  const ANSW = [
    ['boxoffice', 'Un gros budget garantit-il le succès ?', 'Non. Budget et recettes vont ensemble (ρ = 0,79), mais la rentabilité médiane est presque la même quel que soit le budget, et la note n\'en dépend pas (ρ = −0,04, non significatif).'],
    ['genres', 'Quels genres réussissent, et auprès de qui ?', 'Les mieux notés (Documentaire, Histoire, Biographie) ne sont pas les plus rentables (Aventure, Animation, Science-Fiction).'],
    ['popularity', 'Un film populaire est-il forcément apprécié ?', 'Faiblement : votes × note ρ = 0,27 ; vues Wikipédia × note ρ = 0,21.'],
    ['franchises', 'Les franchises dominent-elles le cinéma ?', 'Elles rapportent beaucoup plus (354 M$ contre 72 M$ de recettes médianes) pour une note presque égale ; leur part reste stable (14 à 15 % des films).'],
    ['talents', 'Les stars font-elles le succès ?', 'Elles vont avec des recettes plus élevées, mais aussi avec des budgets deux fois plus gros, et pas avec de meilleures notes. Dans le réseau, les acteurs connectés vont avec des films qui rapportent plus (ρ = 0,32), pas mieux notés.'],
    ['gaming', 'Les adaptations de jeux vidéo réussissent-elles ?', 'Moins bien notées (6,0 contre 6,6), mais en net progrès depuis 2016 (5,5 → 6,3).'],
    ['social', 'Le buzz en ligne va-t-il avec le succès ?', 'Les vues Wikipédia oui (ρ = 0,53 avec les recettes), les tweets beaucoup moins (ρ = 0,16) ; le sentiment des tweets suit la note.'],
    ['streaming', 'Les plateformes de streaming font-elles concurrence au cinéma ?', 'Elles produisent une part croissante des films vus (12 % des films populaires de 2019, 26 % en 2020), mais le box-office des grands films avait progressé jusqu\'en 2019 et 45 % des heures Netflix vont à des films de salle : plutôt une coexistence et une seconde vie qu\'un remplacement. Seul le Covid a vidé les salles.'],
    ['profiles', 'Peut-on dégager des profils types de films ?', 'Pas de familles nettes : un continuum (silhouette maximale 0,32). K-means en tire quatre profils descriptifs.'],
  ];
  D.push({
    key: 'projet', name: 'Le projet', title: 'Le projet : d\'où l\'on part.',
    q: 'Quel est l\'objectif, quelles questions nous sommes-nous posées, et d\'où viennent les données ?',
    intro: 'Ce dossier présente le projet avant les analyses : son objectif, les 9 questions posées au départ (avec leur réponse et le dossier qui la détaille), et la façon dont nous avons constitué la base de données.',
    caution: false,
    kpis: () => [[nf(state.all.length), 'films réels'], ['2000 – 2025', 'période'], ['6', 'sources publiques'], ['9', 'questions de départ', 1]],
    charts: [
      { t: 'L\'objectif premier', sub: 'Pourquoi ce sujet, et comment nous mesurons le succès.', w: 2, html: true,
        render(el) {
          el.innerHTML = `<div class="prose"><p>Entre 2000 et 2025, le cinéma a changé : les franchises et les univers partagés se sont multipliés, les adaptations de jeux vidéo sont devenues des succès, et le public parle des films sur Wikipédia et les réseaux sociaux avant de les regarder en streaming. Notre objectif est de vérifier, chiffres à l'appui, <b>ce qui est associé au succès d'un film</b>, et de voir si l'ère du numérique raconte un autre succès que le box-office.</p>
            <p>Le point de départ est aussi personnel : <b>nous-mêmes allons peu au cinéma</b>, et regardons surtout des films en streaming. D'où une question qui traverse tout le projet : <b>les plateformes de streaming font-elles concurrence aux salles ?</b></p>
            <p>Le succès n'a pas une seule définition. Nous en mesurons trois, séparément :</p><ul>
            <li><b>Le succès commercial</b> : les recettes mondiales et la rentabilité (recettes ÷ budget).</li>
            <li><b>Le succès critique</b> : la note moyenne IMDb.</li>
            <li><b>L'attention</b> : les vues Wikipédia, les tweets et les heures vues sur Netflix.</li></ul></div>`;
          return '';
        } },
      { t: 'Les 9 questions de départ, et leurs réponses', sub: 'Listées avant toute collecte de données. Le bouton de la dernière colonne ouvre le dossier qui détaille la réponse.', w: 2, html: true,
        render(el) {
          el.innerHTML = `<div class="tblwrap"><table class="tbl"><tr><th>#</th><th>Question de départ</th><th>Réponse en bref</th><th>Dossier</th></tr>${ANSW.map(([k, q, a], i) =>
            `<tr><td>${i + 1}</td><td><b>${q}</b></td><td>${a}</td><td><a class="ghost" href="#/d/${k}">${esc(D.find(d => d.key === k).name)} →</a></td></tr>`).join('')}</table></div>`;
          return 'Chiffres sur l\'ensemble de la base, calculés en Python. Ce sont des <b>associations</b>, pas des causalités.';
        } },
      { t: 'Comment et pourquoi nous avons récupéré les données', sub: 'Six sources publiques, gratuites et sans clé d\'API, assemblées par scripts/build_real_data.py.', w: 2, html: true,
        render(el) {
          const S3 = [['IMDb', 'fichiers officiels title.basics et title.ratings', `Base centrale : les longs métrages de 2000 à 2025 avec au moins 20 000 votes, pour que les notes soient fiables (${nf(state.all.length)} films).`],
            ['Wikidata', 'requêtes SPARQL par lots de 150 films', 'La seule source ouverte de budgets et de recettes (en dollars uniquement). Aussi : date de sortie précise au jour, réalisateur, trois têtes d\'affiche, franchise, adaptation de jeu vidéo.'],
            ['Wikipédia', 'API Wikimedia Pageviews, 5 requêtes/s max.', 'Les vues de l\'article mesurent l\'attention du public : moyenne mensuelle, et courbe semaine par semaine autour de la sortie.'],
            ['TweetAMovie', 'jeu de données Mendeley, indexé par IMDb', '368 726 tweets avec leur sentiment, pour mesurer le buzz (collectés fin 2019).'],
            ['Netflix', 'rapports Excel « What We Watched »', 'La seule mesure publique du succès en streaming : heures vues par film et par semestre, rapprochées par titre et année.'],
            ['BLS / FRED', 'indice des prix CPI-U', 'Pour comparer des recettes de 2000 et de 2025 en dollars constants.']];
          el.innerHTML = `<div class="prose"><p>Nos trois règles : des données <b>réelles</b>, <b>publiques et gratuites</b>, accessibles <b>sans clé d'API</b>, pour que le projet soit reproductible par tous. C'est pourquoi nous n'utilisons pas TMDB, qui exige une clé.</p></div>
            <div class="p-src" style="margin-top:6px">${S3.map(([n, h, w]) => `<div><b>${n}</b><span>${h}</span><i>${w}</i></div>`).join('')}</div>
            <div class="prose"><p><b>La chaîne de traitement.</b> Collecte (<code>scripts/build_real_data.py</code>) → fusion par l'identifiant IMDb → nettoyage (types, valeurs aberrantes, log10) → analyses des TPs en Python (<code>scripts/compute_analyses.py</code> : pandas, SciPy, scikit-learn, networkx) → restitution dans ce site, dans le rapport Dash et dans le rapport PDF. Les téléchargements sont mis en cache, et une requête en échec arrête le script plutôt que de produire des données fausses.</p></div>`;
          return 'Le détail des sources, de la couverture et des précautions est dans le dossier « Sources & qualité ».';
        } },
    ]
  });

  // ================================================================ LE STREAMING FAIT-IL CONCURRENCE AU CINÉMA ? (dossier Streaming)
  const SV = AN.streaming, strm = D.find(d => d.key === 'streaming');
  if (strm && SV) {
    strm.title = 'Le streaming fait-il concurrence au cinéma ?';
    strm.q = 'Nous-mêmes allons peu au cinéma : les plateformes de streaming remplacent-elles les salles ? Et succès en salle et succès sur Netflix vont-ils de pair ?';
    const yrs = SV.years.filter(y => y <= 2025);
    strm.charts.unshift(
      { t: 'Le box-office des grands films, année par année', sub: 'Recettes cumulées des 20 plus gros films de chaque année, en dollars constants 2025 (indice des prix CPI-U). La ligne pointillée : part des films de l\'année dont Wikidata donne les recettes.', w: 2,
        render(el) {
          const y = yrs, col = y.map(v => v >= 2020 && v <= 2021 ? PAL.orange : v >= 2023 ? '#5a3a3f' : PAL.yellow);
          plot(el, [{ type: 'bar', x: y, y: y.map(v => SV.top20[v]), marker: { color: col }, name: 'Top 20 (Md$ constants)', hovertemplate: '%{x} : %{y:.1f} Md$<extra></extra>' },
            { x: y, y: y.map(v => SV.coverage[v]), yaxis: 'y2', mode: 'lines+markers', line: { color: PAL.cyan, dash: 'dot' }, name: 'Couverture des recettes', hovertemplate: '%{x} : %{y:.0%} des films<extra></extra>' }],
            { yaxis: { title: { text: 'Md$ (dollars 2025)' } }, yaxis2: { overlaying: 'y', side: 'right', tickformat: '.0%', range: [0, 0.6], title: { text: 'couverture' } }, legend: { orientation: 'h', y: 1.12 },
              shapes: [{ type: 'rect', x0: 2014.5, x1: 2019.5, y0: 0, y1: 1, yref: 'paper', fillcolor: 'rgba(79,195,217,.06)', line: { width: 0 } }],
              annotations: [{ x: 2017, y: 1, yref: 'paper', text: 'essor des originaux Netflix', showarrow: false, font: { size: 10, color: PAL.muted } }, { x: 2020.5, y: .62, yref: 'paper', text: 'Covid', showarrow: false, font: { size: 10, color: PAL.orange } }] });
          const P = SV.top20_periods;
          return `Moyenne annuelle : <b>${f2(P['2000-2012'], 1)} Md$</b> en 2000-2012, <b class="ac">${f2(P['2013-2019'], 1)} Md$</b> en 2013-2019, puis <b>${f2(P['2020-2021'], 1)} Md$</b> en 2020-2021 (salles fermées). <b>Avant le Covid, l'essor du streaming n'a pas fait baisser le box-office des grands films : il a même progressé.</b> Attention : après 2022, Wikidata ne donne les recettes que de 9 à 15 % des films (ligne pointillée) ; les barres sombres de 2023 à 2025 reflètent ce manque de données, pas une chute réelle.`;
        } },
      { t: 'La part des films nés sur une plateforme', sub: 'Parmi les films de notre base (au moins 20 000 votes IMDb), part des « originaux streaming » : sortis sur Netflix moins de 60 jours après leur sortie.',
        render(el) {
          const y = Object.keys(SV.orig_share).map(Number).filter(v => v >= 2013);
          plot(el, [{ type: 'bar', x: y, y: y.map(v => SV.orig_share[v]), marker: { color: y.map(v => v === 2020 ? PAL.orange : PAL.cyan) }, text: y.map(v => SV.orig_count[v] || 0), hovertemplate: '%{x} : %{y:.0%} des films (%{text} films)<extra></extra>' }],
            { yaxis: { tickformat: '.0%', title: { text: 'part des films de l\'année' } } });
          return `De 1 % en 2015 à <b class="ac">${pct(SV.orig_share[2019], 0)}</b> en 2019 et <b>${pct(SV.orig_share[2020], 0)}</b> en 2020, quand les salles étaient fermées ; encore ${pct(SV.orig_share[2024], 0)} en 2024. Au total, ${nf(SV.n_orig)} films populaires de la base sont nés sur Netflix. Les plateformes produisent désormais une part importante des films que le public regarde, sans passer par la salle.`;
        } },
      { t: 'Que regarde-t-on sur Netflix ?', sub: 'Répartition des heures de visionnage de films (mi-2023 à fin 2025).',
        render(el) {
          const H = SV.hours, order = ['Originaux streaming', 'Films de salle récents', 'Films de salle plus anciens', 'Hors base'];
          const lab = { 'Originaux streaming': 'Originaux streaming', 'Films de salle récents': 'Films de salle sortis depuis 2021', 'Films de salle plus anciens': 'Films de salle plus anciens', 'Hors base': 'Films hors de notre base' };
          plot(el, [{ type: 'bar', orientation: 'h', y: order.map(k => lab[k]), x: order.map(k => H[k]), marker: { color: [PAL.cyan, PAL.yellow, PAL.yellow, '#5a3a3f'] }, hovertemplate: '%{y} : %{x:.0%} des heures<extra></extra>' }],
            { xaxis: { tickformat: '.0%' }, yaxis: { autorange: 'reversed' }, margin: { l: 210, r: 20, t: 10, b: 40 } });
          const salle = H['Films de salle récents'] + H['Films de salle plus anciens'];
          return `<b class="ac">${pct(salle, 0)}</b> des heures de films vont à des films <b>sortis d'abord en salle</b>, souvent anciens (âge médian : ${f2(SV.age_median, 0)} ans), contre ${pct(H['Originaux streaming'], 0)} aux originaux de notre base. Et plus un film a rapporté en salle, plus il est regardé ensuite (ρ = ${f2(SV.rho_hours_rev, 2)}, ${pfmt(SV.p_hours_rev)}). Le streaming sert de <b>seconde vie</b> aux films de cinéma.`;
        } },
      { t: 'Originaux streaming et films de salle : la note', sub: 'Note IMDb médiane des films sortis depuis 2016.', html: true,
        render(el) {
          el.innerHTML = tbl(['', 'Films', 'Note médiane'], [['Originaux streaming', nf(SV.n_orig), f2(SV.note_orig, 1)], ['Films de salle', nf(SV.n_salle), f2(SV.note_salle, 1)]]);
          return `Les originaux sont moins bien notés (test de Mann-Whitney, ${pfmt(SV.p_note)}) : beaucoup sont des films de catalogue, faits pour être vus chez soi.`;
        } });
  }

  // ================================================================ INTERPRÉTATIONS ajoutées aux dossiers Profils et Régression
  const CL = AN.clustering, REG = AN.regression;
  const prof = D.find(d => d.key === 'profiles');
  if (prof) prof.charts.splice(1, 0, { t: 'Interprétation des résultats', sub: 'Ce que disent l\'ACP et le clustering, avec les résultats de scikit-learn.', w: 2, html: true,
    render(el) {
      const L = CL.pca.loadings, lab = CL.labels, ex = CL.pca.explained;
      const ax = k => lab.map((n, j) => [n, L[k][j]]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 3).map(([n, v]) => `${n} (${f2(v, 2)})`).join(', ');
      const km = k => CL.kmeans[k].silhouette, gm = k => CL.gmm[k].silhouette, db = CL.dbscan.runs['0.5'];
      el.innerHTML = `<div class="prose"><h3>L'ACP : deux grandes oppositions</h3><ul>
        <li><b>Axe 1 (${pct(ex[0], 0)} de la variance) : l'ampleur du succès.</b> Toutes les variables y sont positives ; les plus liées : ${ax(0)}. À droite, les films très vus et très rentables ; à gauche, les films confidentiels.</li>
        <li><b>Axe 2 (${pct(ex[1], 0)}) : blockbuster contre film apprécié.</b> Le budget (${f2(L[1][0], 2)}) s'oppose à la note (${f2(L[1][3], 2)}) : à niveau de succès comparable, les films les plus chers sont les moins bien notés.</li>
        <li>Deux valeurs propres dépassent 1 (critère de Kaiser) : deux axes suffisent, et ils résument ${pct(ex[0] + ex[1], 0)} de l'information.</li></ul>
        <h3>Le clustering : un continuum plutôt que des familles</h3><ul>
        <li><b>K-means</b> obtient sa meilleure silhouette pour k = 2 (${f2(km(2), 2)}), puis ${f2(km(4), 2)} pour k = 4. Avec 4 groupes, on lit quatre profils : <b>grosses productions mal notées</b>, <b>gros succès</b> (toutes les variables au-dessus de la moyenne), <b>petits films peu vus</b>, et <b>petits budgets rentables</b> (budget bas mais rentabilité élevée).</li>
        <li><b>Gaussian Mixture</b> fait moins bien à k égal (silhouette ${f2(gm(4), 2)} pour k = 4) : ses ellipses se chevauchent davantage.</li>
        <li><b>DBSCAN</b> ne trouve presque aucune zone dense séparée : avec eps = 0,5, ${nf(db.noise)} films sur ${nf(CL.ids.length)} sont classés comme bruit ; au-delà, tout fusionne.</li>
        <li><b>Conclusion :</b> les films ne forment pas de familles naturelles, mais un nuage continu. Les profils de K-means sont utiles pour décrire, pas pour classer.</li></ul></div>`;
      return '';
    } });
  const reg = D.find(d => d.key === 'regression');
  if (reg && REG) reg.charts.splice(1, 0, { t: 'Modèle de référence (calculé en Python)', sub: `Régression linéaire (MCO, numpy) du log10 des recettes, ${nf(REG.n)} films. R² = ${f2(REG.r2, 2)}.`, w: 2, html: true,
    render(el) {
      el.innerHTML = tbl(['Variable', 'Coefficient', 'Effet sur les recettes', 'p-value', ''], REG.rows.map(r => [r.var, f2(r.coef, 3), (r.var.startsWith('Budget') ? '×10 de budget → ×' : '×') + f2(r.var.startsWith('Budget') ? 10 ** (r.coef) * 1 : r.mult, 2) + (r.var.startsWith('Budget') ? '' : r.var.startsWith('Note') ? ' par point' : r.var.startsWith('Durée') ? ' par minute' : r.var.startsWith('Année') ? ' par an' : ''), pfmt(r.p), r.p < 0.05 ? '<b>significatif</b>' : 'ns']));
      const g = k => REG.rows.find(r => r.var.startsWith(k));
      return `<b>Interprétation.</b> À autres variables égales : multiplier le budget par 10 multiplie les recettes par environ <b>${f2(10 ** g('Budget').coef, 1)}</b> (élasticité ${f2(g('Budget').coef, 2)} : +1 % de budget, +${f2(g('Budget').coef, 2)} % de recettes) ; chaque point de note IMDb en plus va avec des recettes <b>×${f2(g('Note').mult, 2)}</b> ; une franchise <b>×${f2(g('Franchise').mult, 2)}</b> ; un drame ×${f2(g('Genre Drame').mult, 2)}. Durée, année, horreur, animation et adaptation de jeu vidéo ne sont pas significatives. Le modèle explique ${pct(REG.r2, 0)} de la variance : le reste dépend de facteurs absents (marketing, concurrence, bouche-à-oreille).`;
    } });
})();
