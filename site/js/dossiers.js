/* CINÉMA 360 — les dossiers d'analyse (graphiques Plotly, tests, modèles) */
(function () {
  const C = window.C360;
  const { S, state, PAL, FAMILIES, FAM, TYPES, TYP, CLUSTER_COLORS, budget, revenue, nf, money, big, pct, esc, groupBy, range, plot } = C;

  // ---------------- utilitaires ----------------
  const fin = v => v != null && isFinite(v);
  const lg = Math.log10;
  const f2 = (v, d = 2) => fin(v) ? v.toFixed(d).replace('.', ',') : '—';
  const hexA = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };
  const med = a => S.median(a.filter(fin));
  const SEQ = [[0, '#1b0c10'], [0.35, '#4a2a12'], [0.7, '#b8862e'], [1, '#f5d78e']];
  const DIV = [[0, '#4f9dff'], [0.5, '#2a1519'], [1, '#ff8a3d']];
  const money$ = m => m.hasMoney;
  const ROI_TICKS = { tickvals: [-1, lg(0.5), 0, lg(2.5), 1, lg(50), 2], ticktext: ['×0,1', '×0,5', '×1', '×2,5', '×10', '×50', '×100'] };
  const MONEY_AX = (t) => ({ type: 'log', title: { text: t }, tickvals: [1e4, 1e5, 1e6, 1e7, 1e8, 1e9], ticktext: ['10K', '100K', '1M', '10M', '100M', '1B'], tickprefix: '$' });

  function corrText(x, y, a, b) {
    const n = x.length; if (n < 8) return 'Pas assez de films pour estimer la corrélation.';
    const rs = S.spearman(x, y), rp = S.pearson(x, y), p = S.corrP(rs, n);
    return `${a} et ${b} : ρ de Spearman = <b class="ac">${f2(rs)}</b> (association ${S.strength(rs)}${rs > 0 ? ' positive' : rs < 0 ? ' négative' : ''}, ${S.fmtP(p)}), r de Pearson = ${f2(rp)}, n = ${nf(n)}.`;
  }
  const boxes = (groups, opts = {}) => groups.filter(g => g.values.length).map(g => ({
    type: 'box', name: g.name, y: g.values, marker: { color: g.color, size: 3, opacity: .5 }, line: { color: g.color, width: 1.5 },
    fillcolor: hexA(g.color, .14), boxpoints: opts.points ? 'outliers' : false, boxmean: true, hoverinfo: 'y+name'
  }));
  const hoverFilm = m => `<b>${esc(m.title)}</b> (${m.year})<br>Budget ${money(budget(m))} · Recettes ${money(revenue(m))}<br>Note ${f2(m.vote_average, 1)} · ${nf(m.vote_count)} votes`;
  const byType = (M, fn) => TYPES.map(t => ({ t, M: M.filter(m => m.type === t.key && fn(m)) }));
  const yearsOf = M => range(Math.min(...M.map(m => m.year)), Math.max(...M.map(m => m.year)));
  const decile = (arr, q) => S.quantile(arr, q);
  const pctMeta = () => '';

  // =====================================================================
  const D = [];

  // ---------------------------------------------------------------- 01
  D.push({
    key: 'boxoffice', name: 'Box-office', title: 'Le box-office, à la loupe.',
    q: 'Quels facteurs sont associés aux recettes d\'un film ? Un gros budget garantit-il le succès ?',
    intro: 'Relation budget–recettes, rentabilité (recettes ÷ budget de production), évolution annuelle et calendrier de sortie. Les recettes ne sont pas des bénéfices : le budget n\'inclut ni le marketing ni la part des exploitants (d\'où le seuil indicatif de ×2,5).',
    kpis: M => {
      const mm = M.filter(money$), roi = mm.map(m => m.roi);
      return [[nf(mm.length), 'films avec budget & recettes'], [pct(mm.length / M.length), 'couverture financière'],
        [money(med(mm.map(revenue))), 'recettes médianes', 1], ['×' + f2(med(roi), 1), 'multiplicateur médian'],
        [pct(roi.filter(r => r >= 2.5).length / roi.length), 'films « rentables » (≥ ×2,5)']];
    },
    charts: [
      { t: 'Budget vs recettes', sub: 'Chaque point est un film. Diagonale : recettes = budget ; pointillés dorés : ×2,5.', w: 2, h: 'tall',
        ctrls: [{ k: 'scale', opts: [['log', 'Échelle log'], ['linear', 'Échelle linéaire']] }],
        render(el, c, M) {
          const mm = M.filter(money$), log = c.scale === 'log';
          const tr = byType(mm, () => true).map(({ t, M }) => ({
            type: 'scattergl', mode: 'markers', name: t.label, x: M.map(budget), y: M.map(revenue),
            text: M.map(hoverFilm), hoverinfo: 'text',
            marker: { color: t.color, size: 6, opacity: .7, symbol: t.shape === 'diamond' ? 'diamond' : t.shape === 'ring' ? 'circle-open-dot' : 'circle', line: { width: 1, color: t.color } }
          }));
          const lo = 1e5, hi = Math.max(...mm.map(budget), 1e8);
          tr.push({ x: [lo, hi], y: [lo, hi], mode: 'lines', name: 'Recettes = budget', line: { color: PAL.ink2, dash: 'dot', width: 1 }, hoverinfo: 'skip' });
          tr.push({ x: [lo, hi], y: [lo * 2.5, hi * 2.5], mode: 'lines', name: 'Seuil ×2,5', line: { color: PAL.yellow, dash: 'dash', width: 1 }, hoverinfo: 'skip' });
          plot(el, tr, { xaxis: log ? MONEY_AX('Budget') : { title: { text: 'Budget ($)' } }, yaxis: log ? MONEY_AX('Recettes mondiales') : { title: { text: 'Recettes ($)' } } });
          const x = mm.map(m => lg(budget(m))), y = mm.map(m => lg(revenue(m))), fit = S.linfit(x, y);
          return corrText(x, y, 'Log-budget', 'log-recettes') + ` Élasticité estimée : <b>+10 % de budget ↔ ${f2((Math.pow(1.1, fit.slope) - 1) * 100, 1)} % de recettes</b> en moyenne (pente log-log = ${f2(fit.slope)}). Association, pas causalité : les gros budgets ont aussi plus de promotion et de salles.`;
        } },
      { t: 'Distribution de la rentabilité', sub: 'Recettes ÷ budget, échelle logarithmique.',
        render(el, c, M) {
          const mm = M.filter(money$), x = mm.map(m => lg(m.roi));
          plot(el, [{ type: 'histogram', x, nbinsx: 60, marker: { color: PAL.cyan, line: { color: PAL.bg, width: 1 } }, hovertemplate: '%{y} films<extra></extra>' }],
            { xaxis: Object.assign({ title: { text: 'Multiplicateur (recettes / budget)' }, range: [-1.6, 2.3] }, ROI_TICKS), yaxis: { title: { text: 'Films' } }, bargap: 0.02,
              shapes: [0, lg(2.5)].map((v, i) => ({ type: 'line', x0: v, x1: v, yref: 'paper', y0: 0, y1: 1, line: { color: i ? PAL.yellow : PAL.ink2, dash: 'dot', width: 1 } })) });
          const below = mm.filter(m => m.roi < 1).length;
          return `Multiplicateur médian <b class="ac">×${f2(med(mm.map(m => m.roi)), 2)}</b>. <b>${pct(below / mm.length)}</b> des films ne remboursent même pas leur budget de production, et ${pct(mm.filter(m => m.roi >= 10).length / mm.length)} le multiplient par 10 ou plus : la distribution est très asymétrique (d'où l'usage du log et de la médiane).`;
        } },
      { t: 'Classement', sub: 'Top 15 selon l\'indicateur choisi.',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes'], ['profit', 'Recettes − budget'], ['roi', 'Rentabilité (budget ≥ 1 M$)'], ['votes', 'Nombre de votes']] }],
        render(el, c, M) {
          const f = { rev: m => revenue(m), profit: m => revenue(m) - budget(m), roi: m => m.budget >= 1e6 ? m.roi : null, votes: m => m.vote_count }[c.m];
          const top = M.filter(m => fin(f(m)) && (c.m === 'votes' || m.hasMoney)).sort((a, b) => f(b) - f(a)).slice(0, 15).reverse();
          plot(el, [{ type: 'bar', orientation: 'h', y: top.map(m => m.title + ' (' + m.year + ')'), x: top.map(f),
            marker: { color: top.map(m => TYP[m.type].color) }, text: top.map(m => c.m === 'roi' ? '×' + f2(f(m), 1) : c.m === 'votes' ? nf(f(m)) : money(f(m))),
            textposition: 'outside', textfont: { family: C.MONO, size: 10, color: PAL.ink2 }, hovertemplate: '%{y}<extra></extra>', cliponaxis: false }],
            { margin: { l: 10, r: 60, t: 10, b: 30 }, yaxis: { automargin: true, tickfont: { family: C.FONT, size: 11, color: PAL.ink2 } }, xaxis: { showticklabels: false } });
          const types = d3.rollup(top, v => v.length, m => m.type);
          return `Dans ce top 15 : <b>${types.get('Franchise') || 0}</b> films de franchise, <b>${types.get('Original') || 0}</b> originaux, <b>${types.get('Adaptation JV') || 0}</b> adaptation(s) de jeu vidéo. Couleur = type de film.`;
        } },
      { t: 'Évolution annuelle des recettes', sub: 'Médiane et intervalle interquartile (25–75 %) des recettes par année de sortie.',
        ctrls: [{ k: 'm', opts: [['med', 'Médiane + IQR'], ['sum', 'Total annuel']] }],
        render(el, c, M) {
          const mm = M.filter(money$), ys = yearsOf(mm), g = groupBy(mm, m => m.year);
          const v = y => (g.get(y) || []).map(revenue);
          let tr;
          if (c.m === 'sum') tr = [{ type: 'bar', x: ys, y: ys.map(y => S.sum(v(y))), marker: { color: PAL.yellow }, hovertemplate: '%{x} : %{y:$.3s}<extra></extra>' }];
          else tr = [
            { x: ys, y: ys.map(y => S.quantile(v(y), .75)), mode: 'lines', line: { width: 0 }, hoverinfo: 'skip', showlegend: false },
            { x: ys, y: ys.map(y => S.quantile(v(y), .25)), mode: 'lines', line: { width: 0 }, fill: 'tonexty', fillcolor: hexA(PAL.yellow, .12), name: 'IQR', hoverinfo: 'skip' },
            { x: ys, y: ys.map(y => S.median(v(y))), mode: 'lines+markers', name: 'Médiane', line: { color: PAL.yellow, width: 2 }, marker: { size: 5 }, hovertemplate: '%{x} : %{y:$.3s}<extra>médiane</extra>' }];
          plot(el, tr, { yaxis: { title: { text: state.infl ? 'Recettes ($ constants 2025)' : 'Recettes ($ courants)' }, tickprefix: '$' }, showlegend: false });
          const pre = S.median(mm.filter(m => m.year === 2019).map(revenue)), cov = S.median(mm.filter(m => m.year === 2020).map(revenue));
          return (fin(pre) && fin(cov) ? `Effet COVID : la médiane passe de <b>${money(pre)}</b> (2019) à <b>${money(cov)}</b> (2020), soit ${pct(cov / pre - 1)}. ` : '') +
            `Activez « dollars constants » dans les filtres pour neutraliser l'inflation.`;
        } },
      { t: 'Matrice de corrélation', sub: 'Variables quantitatives (log pour les montants et compteurs).',
        ctrls: [{ k: 'm', opts: [['spearman', 'Spearman'], ['pearson', 'Pearson']] }],
        render(el, c, M) {
          const V = [['Budget', m => lg(budget(m))], ['Recettes', m => lg(revenue(m))], ['Rentab.', m => lg(m.roi)], ['Note', m => m.vote_average],
            ['Votes', m => lg(m.vote_count + 1)], ['Vues Wiki', C.lgPop], ['Durée', m => m.runtime], ['Année', m => m.year]];
          const mm = M.filter(m => m.hasMoney && m.runtime && m.popularity);
          const cols = V.map(v => mm.map(v[1])), fn = c.m === 'spearman' ? S.spearman : S.pearson;
          const Z = cols.map(a => cols.map(b => fn(a, b)));
          plot(el, [{ type: 'heatmap', z: Z, x: V.map(v => v[0]), y: V.map(v => v[0]), zmin: -1, zmax: 1, colorscale: DIV,
            text: Z.map(r => r.map(v => f2(v))), texttemplate: '%{text}', textfont: { family: C.MONO, size: 10, color: PAL.ink },
            hovertemplate: '%{y} × %{x} : %{z:.2f}<extra></extra>', colorbar: { thickness: 8, tickfont: { family: C.MONO, size: 9, color: PAL.muted }, outlinewidth: 0 } }],
            { yaxis: { autorange: 'reversed' }, margin: { l: 70, r: 10, t: 10, b: 60 } });
          let best = [0, '', ''];
          V.forEach((a, i) => V.forEach((b, j) => { if (i < j && Math.abs(Z[i][j]) > Math.abs(best[0])) best = [Z[i][j], a[0], b[0]]; }));
          return `Association la plus forte : <b>${best[1]} × ${best[2]}</b> (${f2(best[0])}). Bleu = négatif, orange = positif. Spearman est robuste aux valeurs extrêmes, fréquentes au box-office.`;
        } },
      { t: 'Recettes par classe de budget', sub: 'Quintiles de budget — boîtes à moustaches, échelle log.',
        render(el, c, M) {
          const mm = M.filter(money$), b = mm.map(budget), q = [0.2, 0.4, 0.6, 0.8].map(p => S.quantile(b, p));
          const lab = i => ['Q1 (plus petits)', 'Q2', 'Q3', 'Q4', 'Q5 (plus gros)'][i];
          const cls = m => q.filter(v => budget(m) > v).length;
          const g = [0, 1, 2, 3, 4].map(i => ({ name: lab(i), color: i === 4 ? PAL.yellow : PAL.cyan, values: mm.filter(m => cls(m) === i).map(revenue) }));
          plot(el, boxes(g), { yaxis: MONEY_AX('Recettes'), showlegend: false });
          const r1 = med(g[0].values.map((v, i) => v)), roiQ = [0, 4].map(i => med(mm.filter(m => cls(m) === i).map(m => m.roi)));
          return `Les recettes augmentent avec le budget, mais la <b>rentabilité médiane</b> évolue à l'inverse : ×${f2(roiQ[0], 1)} pour le 1er quintile contre ×${f2(roiQ[1], 1)} pour le dernier. Les petits budgets sont plus risqués mais peuvent rapporter proportionnellement davantage.`;
        } },
      { t: 'Calendrier de sortie', sub: 'Selon le mois de sortie.',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes médianes'], ['n', 'Nombre de sorties'], ['roi', 'Taux de films ≥ ×2,5']] }],
        render(el, c, M) {
          const mois = ['Janv', 'Févr', 'Mars', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sept', 'Oct', 'Nov', 'Déc'];
          const g = groupBy(M, m => m.month);
          const f = mo => { const a = g.get(mo) || [], mm = a.filter(money$); return c.m === 'n' ? a.length : c.m === 'rev' ? med(mm.map(revenue)) : mm.filter(m => m.roi >= 2.5).length / (mm.length || 1); };
          const y = range(1, 12).map(f), mx = Math.max(...y);
          plot(el, [{ type: 'bar', x: mois, y, marker: { color: y.map(v => v === mx ? PAL.yellow : PAL.cyan) },
            hovertemplate: c.m === 'roi' ? '%{x} : %{y:.0%}<extra></extra>' : c.m === 'rev' ? '%{x} : %{y:$.3s}<extra></extra>' : '%{x} : %{y}<extra></extra>' }],
            { yaxis: c.m === 'roi' ? { tickformat: '.0%' } : c.m === 'rev' ? { tickprefix: '$' } : {} });
          return `Mois le plus élevé : <b>${mois[y.indexOf(mx)]}</b>. Les studios placent leurs blockbusters l'été et en fin d'année ; un mois « fort » reflète donc aussi le type de films qui y sortent.`;
        } },
      { t: 'Taux de rentabilité par famille de genre', sub: 'Part des films dont les recettes dépassent 2,5 × le budget.',
        render(el, c, M) {
          const mm = M.filter(money$);
          const rows = FAMILIES.map(f => { const a = mm.filter(m => m.fam === f.key); return { f, n: a.length, v: a.filter(m => m.roi >= 2.5).length / (a.length || 1) }; })
            .filter(r => r.n >= 5).sort((a, b) => a.v - b.v);
          plot(el, [{ type: 'bar', orientation: 'h', y: rows.map(r => r.f.label), x: rows.map(r => r.v), marker: { color: rows.map(r => r.f.color) },
            text: rows.map(r => pct(r.v) + '  · n=' + r.n), textposition: 'outside', textfont: { family: C.MONO, size: 10, color: PAL.ink2 }, cliponaxis: false,
            hovertemplate: '%{y} : %{x:.0%}<extra></extra>' }], { xaxis: { tickformat: '.0%', range: [0, Math.max(...rows.map(r => r.v)) * 1.35] }, margin: { l: 10, r: 20, t: 10, b: 30 } });
          const t = rows[rows.length - 1];
          return `<b>${t.f.label}</b> en tête avec ${pct(t.v)} de films rentables. L'horreur est historiquement le genre au meilleur rapport coût / recettes (petits budgets, public fidèle).`;
        } },
    ]
  });

  // ---------------------------------------------------------------- 02
  D.push({
    key: 'genres', name: 'Genres', title: 'Les genres, entre goût et marché.',
    q: 'Quels genres obtiennent les meilleures notes, les meilleures recettes, et comment leur poids évolue-t-il ?',
    intro: 'Genres IMDb (jusqu\'à 3 par film). Pour les graphiques par genre, un film compte dans chacun de ses genres ; pour les familles (couleurs des fauteuils de la salle), on retient un genre principal par ordre de priorité (Animation > Documentaire > Horreur > SF > Action… > Drame), car IMDb liste les genres par ordre alphabétique.',
    kpis: M => {
      const g = new Map(); M.forEach(m => m.genres.forEach(x => { if (!g.has(x)) g.set(x, []); g.get(x).push(m); }));
      const arr = [...g].filter(([, a]) => a.length >= 15);
      const top = arr.sort((a, b) => b[1].length - a[1].length)[0];
      const bestN = [...arr].sort((a, b) => med(b[1].map(m => m.vote_average)) - med(a[1].map(m => m.vote_average)))[0];
      const bestR = [...arr].sort((a, b) => med(b[1].filter(money$).map(m => m.roi)) - med(a[1].filter(money$).map(m => m.roi)))[0];
      return [[g.size, 'genres distincts'], [top ? top[0] : '—', 'genre le plus fréquent'], [bestN ? bestN[0] : '—', 'meilleure note médiane', 1], [bestR ? bestR[0] : '—', 'meilleure rentabilité médiane']];
    },
    charts: [
      { t: 'Notes par genre', sub: 'Distribution des notes IMDb (trié par médiane). Losange = moyenne.', w: 2,
        render(el, c, M) {
          const g = new Map(); M.forEach(m => m.genres.forEach(x => { if (!g.has(x)) g.set(x, []); g.get(x).push(m.vote_average); }));
          const rows = [...g].filter(([, a]) => a.length >= 10).sort((a, b) => S.median(b[1]) - S.median(a[1]));
          plot(el, rows.map(([k, a]) => ({ type: 'box', name: k, y: a, marker: { color: FAM[C.famOfGenre(k)].color }, line: { color: FAM[C.famOfGenre(k)].color, width: 1.2 },
            fillcolor: hexA(FAM[C.famOfGenre(k)].color, .14), boxpoints: false, boxmean: true })), { showlegend: false, yaxis: { title: { text: 'Note IMDb' } } });
          const a = rows[0], z = rows[rows.length - 1];
          const mw = S.mannWhitney(a[1], z[1]);
          return `<b>${a[0]}</b> obtient la meilleure médiane (${f2(S.median(a[1]), 1)}), <b>${z[0]}</b> la plus basse (${f2(S.median(z[1]), 1)}). Test de Mann-Whitney entre les deux : ${S.fmtP(mw.p)}. Attention : les notes IMDb reflètent les utilisateurs qui votent sur la plateforme.`;
        } },
      { t: 'Évolution du poids des familles de genres', sub: 'Films sortis chaque année, par famille (genre principal).', w: 2,
        ctrls: [{ k: 'm', opts: [['share', 'Part (%)'], ['n', 'Nombre de films']] }],
        render(el, c, M) {
          const ys = yearsOf(M), g = groupBy(M, m => m.year);
          const tot = y => (g.get(y) || []).length || 1;
          const tr = FAMILIES.map(f => ({ x: ys, y: ys.map(y => (g.get(y) || []).filter(m => m.fam === f.key).length / (c.m === 'share' ? tot(y) : 1)),
            name: f.label, stackgroup: 'one', mode: 'lines', line: { width: .5, color: f.color }, fillcolor: hexA(f.color, .75),
            hovertemplate: `${f.label} · %{x} : ${c.m === 'share' ? '%{y:.1%}' : '%{y}'}<extra></extra>` }));
          plot(el, tr, { yaxis: c.m === 'share' ? { tickformat: '.0%', range: [0, 1] } : { title: { text: 'Films' } }, legend: { orientation: 'h', y: 1.16 } });
          const sh = (k, a) => { const arr = M.filter(m => m.year <= a + 4 && m.year >= a); return arr.filter(m => m.fam === k).length / (arr.length || 1); };
          const y0 = ys[0], y1 = ys[ys.length - 1] - 4;
          const ch = FAMILIES.map(f => [f, sh(f.key, y1) - sh(f.key, y0)]).sort((a, b) => b[1] - a[1]);
          return `Plus forte progression entre ${y0}–${y0 + 4} et ${y1}–${y1 + 4} : <b>${ch[0][0].label}</b> (${ch[0][1] > 0 ? '+' : ''}${f2(ch[0][1] * 100, 1)} pts). Plus fort recul : <b>${ch[ch.length - 1][0].label}</b> (${f2(ch[ch.length - 1][1] * 100, 1)} pts).`;
        } },
      { t: 'Famille × période', sub: 'Carte de chaleur par tranche de 5 ans.',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes médianes'], ['note', 'Note moyenne'], ['roi', 'Rentabilité médiane'], ['n', 'Nombre de films']] }],
        render(el, c, M) {
          const per = y => Math.floor(y / 5) * 5, ps = [...new Set(M.map(m => per(m.year)))].sort();
          const f = a => c.m === 'n' ? a.length : c.m === 'note' ? S.mean(a.map(m => m.vote_average)) : c.m === 'roi' ? med(a.filter(money$).map(m => m.roi)) : med(a.filter(money$).map(revenue));
          const Z = FAMILIES.map(fm => ps.map(p => { const a = M.filter(m => m.fam === fm.key && per(m.year) === p); return a.length >= 3 ? f(a) : null; }));
          plot(el, [{ type: 'heatmap', z: Z, x: ps.map(p => p + '–' + (p + 4)), y: FAMILIES.map(f => f.label), colorscale: SEQ, hoverongaps: false,
            text: Z.map(r => r.map(v => v == null ? '' : c.m === 'rev' ? money(v) : c.m === 'n' ? nf(v) : c.m === 'roi' ? '×' + f2(v, 1) : f2(v, 1))), texttemplate: '%{text}',
            textfont: { family: C.MONO, size: 9.5 }, hovertemplate: '%{y} · %{x} : %{text}<extra></extra>', colorbar: { thickness: 8, outlinewidth: 0, tickfont: { family: C.MONO, size: 9, color: PAL.muted } } }],
            { margin: { l: 140, r: 10, t: 10, b: 40 } });
          return 'Plus la case est dorée, plus la valeur est élevée. Cases vides : moins de 3 films.';
        } },
      { t: 'Budget médian vs recettes médianes', sub: 'Un point par genre ; taille = nombre de films.',
        render(el, c, M) {
          const g = new Map(); M.filter(money$).forEach(m => m.genres.forEach(x => { if (!g.has(x)) g.set(x, []); g.get(x).push(m); }));
          const rows = [...g].filter(([, a]) => a.length >= 8);
          plot(el, [{ type: 'scatter', mode: 'markers+text', x: rows.map(r => med(r[1].map(budget))), y: rows.map(r => med(r[1].map(revenue))),
            text: rows.map(r => r[0]), textposition: 'top center', textfont: { size: 10.5, color: PAL.ink2 },
            marker: { size: rows.map(r => Math.sqrt(r[1].length) * 2.2), color: rows.map(r => FAM[C.famOfGenre(r[0])].color), opacity: .85, line: { color: PAL.bg, width: 2 } },
            hovertemplate: '<b>%{text}</b><br>Budget médian %{x:$.3s}<br>Recettes médianes %{y:$.3s}<extra></extra>' }],
            { xaxis: { type: 'log', title: { text: 'Budget médian' }, tickprefix: '$' }, yaxis: { type: 'log', title: { text: 'Recettes médianes' }, tickprefix: '$' } });
          return 'Les genres au-dessus de la tendance générale rapportent plus que leur budget ne le laisserait prévoir.';
        } },
      { t: 'Co-occurrence des genres', sub: 'Nombre de films partageant deux genres.',
        render(el, c, M) {
          const cnt = new Map(); M.forEach(m => m.genres.forEach(g => cnt.set(g, (cnt.get(g) || 0) + 1)));
          const top = [...cnt].sort((a, b) => b[1] - a[1]).slice(0, 12).map(x => x[0]);
          const Z = top.map(a => top.map(b => a === b ? null : M.filter(m => m.genres.includes(a) && m.genres.includes(b)).length));
          plot(el, [{ type: 'heatmap', z: Z, x: top, y: top, colorscale: SEQ, hoverongaps: false, hovertemplate: '%{y} + %{x} : %{z} films<extra></extra>',
            colorbar: { thickness: 8, outlinewidth: 0, tickfont: { family: C.MONO, size: 9, color: PAL.muted } } }],
            { yaxis: { autorange: 'reversed' }, margin: { l: 100, r: 10, t: 10, b: 80 } });
          let best = [0]; top.forEach((a, i) => top.forEach((b, j) => { if (i < j && Z[i][j] > best[0]) best = [Z[i][j], a, b]; }));
          return `Association la plus fréquente : <b>${best[1]} + ${best[2]}</b> (${best[0]} films).`;
        } },
      { t: 'Durée par famille de genre', sub: 'Densité des durées (violons).',
        render(el, c, M) {
          plot(el, FAMILIES.map(f => ({ type: 'violin', name: f.label.split(' ')[0], y: M.filter(m => m.fam === f.key && m.runtime).map(m => m.runtime),
            line: { color: f.color, width: 1 }, fillcolor: hexA(f.color, .25), meanline: { visible: true }, points: false, spanmode: 'hard' })),
            { showlegend: false, yaxis: { title: { text: 'Durée (min)' } } });
          const r = FAMILIES.map(f => [f.label, med(M.filter(m => m.fam === f.key).map(m => m.runtime))]).sort((a, b) => b[1] - a[1]);
          return `Films les plus longs : <b>${r[0][0]}</b> (médiane ${nf(r[0][1])} min). Les plus courts : <b>${r[r.length - 1][0]}</b> (${nf(r[r.length - 1][1])} min).`;
        } },
    ]
  });

  // ---------------------------------------------------------------- 03
  D.push({
    key: 'popularity', name: 'Popularité', title: 'Populaire ≠ apprécié ?',
    q: 'Un film très populaire sur Internet est-il nécessairement bien noté ?',
    intro: 'La « popularité » est ici le nombre moyen de vues mensuelles de l\'article Wikipédia anglophone du film sur les 12 derniers mois (utilisateurs humains, API Wikimedia) : une mesure de l\'attention en ligne actuelle, pas du nombre de spectateurs. La note est la note moyenne IMDb ; le nombre de votes IMDb mesure l\'audience cumulée.',
    kpis: M => {
      const a = M.filter(m => m.popularity), p = a.map(m => lg(m.popularity)), n = a.map(m => m.vote_average);
      const q9 = S.quantile(a.map(m => m.popularity), .9), mn = S.median(n);
      const top = a.filter(m => m.popularity >= q9);
      return [['ρ ' + f2(S.spearman(p, n)), 'vues Wikipédia × note', 1], ['ρ ' + f2(S.spearman(a.map(m => lg(m.vote_count)), n)), 'nb de votes × note'],
        [pct(top.filter(m => m.vote_average >= mn).length / top.length), 'top 10 % les plus consultés au-dessus de la note médiane'], [f2(mn, 1), 'note médiane IMDb']];
    },
    charts: [
      { t: 'Vues Wikipédia vs note IMDb', sub: 'Lignes = médianes : quatre quadrants (populaire & apprécié, populaire & mal noté…).', w: 2, h: 'tall',
        render(el, c, M) {
          const a = M.filter(m => m.popularity), mp = S.median(a.map(m => m.popularity)), mn = S.median(a.map(m => m.vote_average));
          const tr = byType(a, () => true).map(({ t, M }) => ({ type: 'scattergl', mode: 'markers', name: t.label, x: M.map(m => m.popularity), y: M.map(m => m.vote_average),
            text: M.map(hoverFilm), hoverinfo: 'text', marker: { color: t.color, size: 5.5, opacity: .65 } }));
          const q = (fx, fy) => a.filter(m => fx(m.popularity) && fy(m.vote_average)).length;
          const ann = [[.98, .98, 'CONSULTÉ & APPRÉCIÉ', q(v => v >= mp, v => v >= mn)], [.02, .98, 'PÉPITES DISCRÈTES', q(v => v < mp, v => v >= mn)],
            [.98, .02, 'CONSULTÉ MAIS MAL NOTÉ', q(v => v >= mp, v => v < mn)], [.02, .02, 'NI L\'UN NI L\'AUTRE', q(v => v < mp, v => v < mn)]].map(([x, y, t, n]) => ({
              xref: 'paper', yref: 'paper', x, y, xanchor: x > .5 ? 'right' : 'left', yanchor: y > .5 ? 'top' : 'bottom', showarrow: false,
              text: `${t} · ${n}`, font: { family: C.MONO, size: 10, color: PAL.muted } }));
          plot(el, tr, { xaxis: { type: 'log', title: { text: 'Vues Wikipédia / mois (12 derniers mois, log)' } }, yaxis: { title: { text: 'Note moyenne' } }, annotations: ann,
            shapes: [{ type: 'line', x0: mp, x1: mp, yref: 'paper', y0: 0, y1: 1, line: { color: PAL.dim, dash: 'dot', width: 1 } }, { type: 'line', y0: mn, y1: mn, xref: 'paper', x0: 0, x1: 1, line: { color: PAL.dim, dash: 'dot', width: 1 } }] });
          return corrText(a.map(m => m.popularity), a.map(m => m.vote_average), 'Vues Wikipédia', 'note IMDb') + ' Une corrélation faible signifie que la popularité <b>ne suffit pas</b> à prédire la note : de nombreux films très consultés sont moyennement notés.';
        } },
      { t: 'Densité : nombre de votes IMDb vs note', sub: 'Contours de densité (où se concentrent les films).',
        render(el, c, M) {
          const a = M.filter(m => m.vote_count >= 5);
          plot(el, [{ type: 'histogram2dcontour', x: a.map(m => lg(m.vote_count)), y: a.map(m => m.vote_average), colorscale: SEQ, ncontours: 14,
            contours: { coloring: 'fill', showlines: false }, showscale: false, hovertemplate: 'log votes %{x:.1f} · note %{y:.1f}<extra></extra>' }],
            { xaxis: { title: { text: 'Nombre de votes IMDb' }, tickvals: [4, 4.5, 5, 5.5, 6, 6.5], ticktext: ['10k', '30k', '100k', '300k', '1M', '3M'] }, yaxis: { title: { text: 'Note' } } });
          return corrText(a.map(m => m.vote_count), a.map(m => m.vote_average), 'Nombre de votes', 'note') + ' Les films qui recueillent beaucoup de votes ont des notes moins dispersées.';
        } },
      { t: 'Note moyenne par décile de vues Wikipédia', sub: 'Du décile le moins consulté (D1) au plus consulté (D10), ± écart-type.',
        render(el, c, M) {
          const a = M.filter(m => m.popularity), qs = range(1, 9).map(i => S.quantile(a.map(m => m.popularity), i / 10));
          const dec = m => qs.filter(q => m.popularity > q).length;
          const g = range(0, 9).map(d => a.filter(m => dec(m) === d).map(m => m.vote_average));
          plot(el, [{ x: g.map((_, i) => 'D' + (i + 1)), y: g.map(S.mean), error_y: { type: 'data', array: g.map(S.std), color: PAL.dim, thickness: 1, width: 3 },
            mode: 'lines+markers', line: { color: PAL.yellow, width: 2 }, marker: { size: 7 }, hovertemplate: '%{x} : %{y:.2f}<extra></extra>' }], { yaxis: { title: { text: 'Note moyenne' } } });
          return `Note moyenne du décile le moins populaire : <b>${f2(S.mean(g[0]))}</b> ; du plus populaire : <b>${f2(S.mean(g[9]))}</b>. Les barres montrent une forte dispersion à l'intérieur de chaque décile.`;
        } },
      { t: 'Distribution des notes par type', sub: 'Histogrammes superposés (densité).',
        render(el, c, M) {
          plot(el, TYPES.map(t => ({ type: 'histogram', name: t.label, x: M.filter(m => m.type === t.key && m.vote_count >= 10).map(m => m.vote_average),
            histnorm: 'probability density', opacity: .55, marker: { color: t.color }, xbins: { size: .2 } })), { barmode: 'overlay', xaxis: { title: { text: 'Note' } }, yaxis: { title: { text: 'Densité' } } });
          return TYPES.map(t => `${t.label} : médiane <b>${f2(med(M.filter(m => m.type === t.key).map(m => m.vote_average)), 1)}</b>`).join(' · ');
        } },
      { t: 'Les extrêmes', sub: 'Films très consultés sur Wikipédia mais mal notés / très bien notés mais peu consultés.', w: 2, html: true,
        render(el, c, M) {
          const a = M.filter(m => m.popularity), mn = S.median(a.map(m => m.vote_average));
          const r1 = a.filter(m => m.vote_average < mn - .4).sort((x, y) => y.popularity - x.popularity).slice(0, 10);
          const r2 = a.filter(m => m.vote_average >= 7).sort((x, y) => x.popularity - y.popularity).slice(0, 10);
          const tbl = (rows, t) => `<div><div class="lh" style="margin:6px 0">${t}</div><table class="tbl"><tr><th>Film</th><th class="num">Vues Wiki / mois</th><th class="num">Note</th></tr>${rows.map(m => `<tr class="click" data-film="${m.id}"><td>${esc(m.title)} <small style="color:var(--dim)">${m.year}</small></td><td class="num">${nf(m.popularity)}</td><td class="num">${f2(m.vote_average, 1)}</td></tr>`).join('')}</table></div>`;
          el.innerHTML = `<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">${tbl(r1, 'Très consultés mais mal notés')}${tbl(r2, 'Pépites peu consultées (note ≥ 7)')}</div>`;
          return 'Cliquez sur un film pour trouver son fauteuil dans la salle.';
        } },
    ]
  });

  // ---------------------------------------------------------------- 04
  D.push({
    key: 'franchises', name: 'Franchises', title: 'L\'ère des franchises.',
    q: 'Les franchises (sagas, suites, univers partagés) dominent-elles toujours le cinéma ?',
    intro: 'Un film est classé « franchise » s\'il fait partie d\'une série (Wikidata P179) ou d\'une franchise médiatique (P8345). Les adaptations de jeux vidéo forment une catégorie à part (dossier 06). La couverture de Wikidata est incomplète : certaines suites peuvent manquer.',
    kpis: M => {
      const fr = M.filter(m => m.collection), mm = M.filter(money$), frm = mm.filter(m => m.collection), or = mm.filter(m => !m.collection);
      return [[pct(fr.length / M.length), 'des films sont des franchises'], [pct(S.sum(frm.map(revenue)) / S.sum(mm.map(revenue))), 'des recettes', 1],
        ['×' + f2(med(frm.map(revenue)) / med(or.map(revenue)), 1), 'recettes médianes vs films hors franchise'], [new Set(fr.map(m => m.collection)).size, 'franchises distinctes']];
    },
    charts: [
      { t: 'Poids des franchises dans le temps', sub: 'Part des franchises (et adaptations JV en collection) parmi les sorties et parmi les recettes.', w: 2,
        render(el, c, M) {
          const ys = yearsOf(M), g = groupBy(M, m => m.year);
          const s1 = ys.map(y => { const a = g.get(y) || []; return a.filter(m => m.collection).length / (a.length || 1); });
          const s2 = ys.map(y => { const a = (g.get(y) || []).filter(money$); return S.sum(a.filter(m => m.collection).map(revenue)) / (S.sum(a.map(revenue)) || 1); });
          plot(el, [{ x: ys, y: s2, name: 'Part des recettes', mode: 'lines+markers', line: { color: PAL.yellow, width: 2 }, marker: { size: 5 }, hovertemplate: '%{x} : %{y:.0%}<extra>recettes</extra>' },
            { x: ys, y: s1, name: 'Part des sorties', mode: 'lines+markers', line: { color: PAL.cyan, width: 2 }, marker: { size: 5 }, hovertemplate: '%{x} : %{y:.0%}<extra>sorties</extra>' }],
            { yaxis: { tickformat: '.0%', rangemode: 'tozero' } });
          const fit = S.linfit(ys, s2);
          return `Les franchises captent une part des recettes bien supérieure à leur part des sorties. Tendance de la part des recettes : <b>${fit.slope > 0 ? '+' : ''}${f2(fit.slope * 1000, 1)} pts par décennie</b>.`;
        } },
      { t: 'Les franchises les plus lucratives', sub: 'Surface = recettes cumulées · couleur = note moyenne.', h: 'tall',
        render(el, c, M) {
          const g = [...groupBy(M.filter(m => m.collection && m.hasMoney), m => m.collection)].map(([k, a]) => ({ k, rev: S.sum(a.map(revenue)), note: S.mean(a.map(m => m.vote_average)), n: a.length }))
            .sort((a, b) => b.rev - a.rev).slice(0, 30);
          plot(el, [{ type: 'treemap', labels: g.map(r => r.k), parents: g.map(() => ''), values: g.map(r => r.rev), marker: { colors: g.map(r => r.note), colorscale: SEQ, line: { color: PAL.bg, width: 2 }, colorbar: { thickness: 8, outlinewidth: 0, tickfont: { family: C.MONO, size: 9, color: PAL.muted } } },
            text: g.map(r => `${r.n} films · ${money(r.rev)} · note ${f2(r.note, 1)}`), textinfo: 'label+text', hovertemplate: '<b>%{label}</b><br>%{text}<extra></extra>', textfont: { family: C.FONT, color: PAL.ink } }],
            { margin: { l: 0, r: 0, t: 0, b: 0 } });
          return g.length ? `<b>${esc(g[0].k)}</b> domine avec ${money(g[0].rev)} cumulés sur ${g[0].n} films.` : 'Aucune franchise avec données financières dans la sélection.';
        } },
      { t: 'Franchise vs original', sub: 'Comparaison des distributions.',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes'], ['roi', 'Rentabilité'], ['note', 'Note IMDb'], ['pop', 'Vues Wikipédia']] }],
        render(el, c, M) {
          const f = { rev: m => m.hasMoney ? revenue(m) : null, roi: m => m.roi, note: m => m.vote_average, pop: m => m.popularity }[c.m];
          const g = [{ name: 'Original', color: PAL.cyan, values: M.filter(m => m.type === 'Original').map(f).filter(fin) },
            { name: 'Franchise', color: PAL.yellow, values: M.filter(m => m.type === 'Franchise').map(f).filter(fin) },
            { name: 'Adaptation JV', color: PAL.orange, values: M.filter(m => m.type === 'Adaptation JV').map(f).filter(fin) }];
          plot(el, boxes(g), { showlegend: false, yaxis: c.m === 'rev' ? MONEY_AX('Recettes') : c.m === 'roi' ? Object.assign({ type: 'log' }) : c.m === 'pop' ? { type: 'log' } : { title: { text: 'Note' } } });
          const mw = S.mannWhitney(g[1].values, g[0].values);
          return `Médiane franchise <b>${c.m === 'rev' ? money(med(g[1].values)) : f2(med(g[1].values))}</b> vs original <b>${c.m === 'rev' ? money(med(g[0].values)) : f2(med(g[0].values))}</b>. Mann-Whitney : ${S.fmtP(mw.p)}, taille d'effet r = ${f2(mw.effect)}.`;
        } },
      { t: 'L\'effet « suite »', sub: 'Évolution selon le rang du film dans sa franchise (épisode 1 = 100 pour les recettes).',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes (indice)'], ['note', 'Note médiane']] }],
        render(el, c, M) {
          const g = groupBy(state.all.filter(m => m.collection), m => m.collection), pts = range(1, 6).map(() => []);
          g.forEach(a => {
            a.sort((x, y) => x.date - y.date);
            const base = a[0].hasMoney ? revenue(a[0]) : null;
            a.slice(0, 6).forEach((m, i) => {
              if (!M.includes(m)) return;
              if (c.m === 'note') pts[i].push(m.vote_average);
              else if (base && m.hasMoney) pts[i].push(revenue(m) / base * 100);
            });
          });
          plot(el, [{ x: range(1, 6).map(i => 'Ép. ' + i), y: pts.map(med), mode: 'lines+markers+text', text: pts.map(p => 'n=' + p.length), textposition: 'top center',
            textfont: { family: C.MONO, size: 9, color: PAL.dim }, line: { color: PAL.yellow, width: 2 }, marker: { size: 8 }, hovertemplate: '%{x} : %{y:.1f}<extra></extra>' }],
            { yaxis: { title: { text: c.m === 'note' ? 'Note médiane' : 'Recettes (épisode 1 = 100)' } } });
          return c.m === 'note' ? `Note médiane : ${f2(med(pts[0]), 1)} pour le premier épisode, ${f2(med(pts[2]), 1)} pour le troisième.` : `Indice médian du 2e épisode : <b>${nf(med(pts[1]))}</b>. Au-delà de 100, la suite rapporte plus que l'original.`;
        } },
      { t: 'Annuaire des franchises', sub: 'Trié par recettes cumulées. Cliquez sur une ligne pour retrouver la franchise dans la salle.', w: 2, html: true,
        render(el, c, M) {
          const rows = [...groupBy(M.filter(m => m.collection), m => m.collection)].map(([k, a]) => ({ k, n: a.length, rev: S.sum(a.filter(money$).map(revenue)),
            note: S.mean(a.map(m => m.vote_average)), y0: Math.min(...a.map(m => m.year)), y1: Math.max(...a.map(m => m.year)), vg: a.some(m => m.is_vg) }))
            .sort((a, b) => b.rev - a.rev);
          el.innerHTML = `<div class="tblwrap"><table class="tbl"><tr><th>Franchise</th><th class="num">Films</th><th class="num">Recettes cumulées</th><th class="num">Note moy.</th><th>Période</th><th>Origine</th></tr>${rows.map(r => `<tr class="click" data-search="${esc(r.k)}"><td>${esc(r.k)}</td><td class="num">${r.n}</td><td class="num">${money(r.rev)}</td><td class="num">${f2(r.note, 1)}</td><td>${r.y0}–${r.y1}</td><td>${r.vg ? '<span class="sig y">JEU VIDÉO</span>' : ''}</td></tr>`).join('')}</table></div>`;
          return `${rows.length} franchises dans la sélection.`;
        } },
    ]
  });

  // ---------------------------------------------------------------- 05
  const topPeople = (M, key, metric, min) => {
    const g = new Map();
    M.forEach(m => [].concat(key === 'director' ? m.director : (m.cast || [])).forEach(p => { if (!p) return; if (!g.has(p)) g.set(p, []); g.get(p).push(m); }));
    const f = { rev: a => S.sum(a.filter(money$).map(revenue)), note: a => S.mean(a.map(m => m.vote_average)), n: a => a.length, roi: a => med(a.filter(money$).map(m => m.roi)) }[metric];
    return [...g].filter(([, a]) => a.length >= (metric === 'n' || metric === 'rev' ? 1 : min)).map(([p, a]) => ({ p, a, v: f(a) })).filter(r => fin(r.v)).sort((a, b) => b.v - a.v);
  };
  const peopleChart = (key) => ({
    t: key === 'director' ? 'Top réalisateurs' : 'Top acteurs (3 premiers rôles)', sub: 'Note et rentabilité : au moins 3 films.',
    ctrls: [{ k: 'm', opts: [['rev', 'Recettes cumulées'], ['note', 'Note moyenne'], ['n', 'Nombre de films'], ['roi', 'Rentabilité médiane']] }],
    render(el, c, M) {
      const r = topPeople(M, key, c.m, 3).slice(0, 15).reverse();
      plot(el, [{ type: 'bar', orientation: 'h', y: r.map(x => x.p), x: r.map(x => x.v), marker: { color: key === 'director' ? PAL.violet : PAL.cyan },
        text: r.map(x => (c.m === 'rev' ? money(x.v) : c.m === 'roi' ? '×' + f2(x.v, 1) : c.m === 'note' ? f2(x.v, 1) : x.v) + ` · ${x.a.length} films`),
        textposition: 'outside', cliponaxis: false, textfont: { family: C.MONO, size: 9.5, color: PAL.ink2 }, hovertemplate: '%{y}<extra></extra>' }],
        { margin: { l: 10, r: 90, t: 10, b: 20 }, xaxis: { showticklabels: false }, yaxis: { automargin: true, tickfont: { family: C.FONT, size: 11.5, color: PAL.ink2 } } });
      const t = r[r.length - 1];
      return t ? `<b>${esc(t.p)}</b> arrive en tête (${t.a.length} films). Exemples : ${t.a.slice(0, 3).map(m => esc(m.title)).join(', ')}.` : '';
    }
  });
  D.push({
    key: 'talents', name: 'Talents', title: 'Les visages du succès.',
    q: 'Les acteurs et réalisateurs sont-ils associés au succès d\'un film ?',
    intro: 'Réalisateurs (Wikidata P57) et acteurs (P161). Wikidata ne classe pas le casting : on retient les 3 acteurs les plus « notoires » (nombre d\'articles Wikipédia les concernant, toutes langues), une approximation des têtes d\'affiche. Le réseau des co-vedettes (networkx) est analysé dans le dossier « Réseau des acteurs ». Il relie deux acteurs lorsqu\'ils ont partagé l\'affiche.',
    kpis: M => [[new Set(M.map(m => m.director)).size, 'réalisateurs'], [new Set(M.flatMap(m => m.cast || [])).size, 'acteurs (3 premiers rôles)'],
      [f2(S.mean([...groupBy(M, m => m.director).values()].map(a => a.length)), 1), 'films par réalisateur (moy.)']],
    charts: [
      peopleChart('director'), peopleChart('cast'),
      { t: 'L\'effet « star »', sub: 'Recettes selon le nombre de « stars » (acteurs du top 5 % le plus prolifique) au casting.',
        render(el, c, M) {
          const cnt = new Map(); state.all.forEach(m => (m.cast || []).forEach(p => cnt.set(p, (cnt.get(p) || 0) + 1)));
          const thr = S.quantile([...cnt.values()], .95), stars = m => (m.cast || []).filter(p => cnt.get(p) >= thr).length;
          const g = [0, 1, 2, 3].map(k => ({ name: k + ' star' + (k > 1 ? 's' : ''), color: k ? PAL.yellow : PAL.cyan, values: M.filter(m => m.hasMoney && Math.min(3, stars(m)) === k).map(revenue) }));
          plot(el, boxes(g), { showlegend: false, yaxis: MONEY_AX('Recettes') });
          return `Recettes médianes sans star : <b>${money(med(g[0].values))}</b> ; avec au moins une : <b>${money(med([...g[1].values, ...g[2].values, ...g[3].values]))}</b>. Les stars sont aussi recrutées sur les plus gros projets (biais de sélection).`;
        } },
      { t: 'Régularité des réalisateurs', sub: 'Nombre de films vs note moyenne (≥ 2 films). Taille = recettes cumulées.',
        render(el, c, M) {
          const r = topPeople(M, 'director', 'n', 2).filter(x => x.a.length >= 2);
          const rv = r.map(x => S.sum(x.a.filter(money$).map(revenue)));
          plot(el, [{ type: 'scatter', mode: 'markers', x: r.map(x => x.a.length + (Math.random() - .5) * .35), y: r.map(x => S.mean(x.a.map(m => m.vote_average))),
            text: r.map(x => x.p), marker: { size: rv.map(v => 4 + Math.sqrt(v / 1e7)), color: PAL.violet, opacity: .6, line: { color: PAL.bg, width: 1 } },
            hovertemplate: '<b>%{text}</b><br>note moy. %{y:.2f}<extra></extra>' }], { xaxis: { title: { text: 'Nombre de films' } }, yaxis: { title: { text: 'Note moyenne' } } });
          return corrText(r.map(x => x.a.length), r.map(x => S.mean(x.a.map(m => m.vote_average))), 'Nombre de films', 'note moyenne du réalisateur');
        } },
    ]
  });

  // ---------------------------------------------------------------- 06
  D.push({
    key: 'gaming', name: 'Jeux vidéo', title: 'Game over ou nouveau niveau ?',
    q: 'Les adaptations de jeux vidéo réussissent-elles au cinéma ? Font-elles mieux qu\'avant ?',
    intro: 'Variable is_vg : le film est « basé sur » (Wikidata P144) un jeu vidéo ou une série de jeux vidéo. Liste à vérifier manuellement (tableau en bas de page). Comparaison avec les films originaux et les autres franchises.',
    kpis: M => {
      const vg = M.filter(m => m.is_vg), ot = M.filter(m => !m.is_vg);
      const mw = S.mannWhitney(vg.map(m => m.vote_average), ot.map(m => m.vote_average));
      return [[vg.length, 'adaptations de jeux vidéo', 1], [money(med(vg.filter(money$).map(revenue))) + ' / ' + money(med(ot.filter(money$).map(revenue))), 'recettes médianes JV / autres'],
        [f2(med(vg.map(m => m.vote_average)), 1) + ' / ' + f2(med(ot.map(m => m.vote_average)), 1), 'note médiane JV / autres'], [S.fmtP(mw.p), 'test de Mann-Whitney (note)']];
    },
    charts: [
      { t: 'Adaptations vs le reste', sub: 'Trois groupes : originaux, franchises (hors JV), adaptations de jeux vidéo.',
        ctrls: [{ k: 'm', opts: [['note', 'Note IMDb'], ['rev', 'Recettes'], ['roi', 'Rentabilité'], ['pop', 'Vues Wikipédia']] }],
        render(el, c, M) {
          const f = { rev: m => m.hasMoney ? revenue(m) : null, roi: m => m.roi, note: m => m.vote_average, pop: m => m.popularity }[c.m];
          const g = TYPES.map(t => ({ name: t.key, color: t.color, values: M.filter(m => m.type === t.key).map(f).filter(fin) }));
          plot(el, boxes(g, { points: true }), { showlegend: false, yaxis: c.m === 'rev' ? MONEY_AX('Recettes') : c.m === 'note' ? { title: { text: 'Note' } } : { type: 'log' } });
          const vg = g[2].values, rest = [...g[0].values, ...g[1].values];
          if (vg.length < 3) return 'Pas assez d\'adaptations dans la sélection.';
          const mw = S.mannWhitney(vg, rest);
          return `Adaptations JV vs autres films : médianes <b>${c.m === 'rev' ? money(med(vg)) : f2(med(vg))}</b> vs <b>${c.m === 'rev' ? money(med(rest)) : f2(med(rest))}</b>. Mann-Whitney U = ${nf(mw.U)}, ${S.fmtP(mw.p)} → ${mw.p < .05 ? '<b class="ac">différence significative</b> au seuil de 5 %' : 'différence <b>non significative</b> au seuil de 5 %'} (taille d'effet r = ${f2(mw.effect)}).`;
        } },
      { t: 'Chronologie des adaptations', sub: 'Chaque losange est une adaptation (taille = recettes). Ligne = note moyenne annuelle de tous les films.', w: 2,
        render(el, c, M) {
          const vg = M.filter(m => m.is_vg), ys = yearsOf(M), g = groupBy(M, m => m.year);
          plot(el, [{ x: ys, y: ys.map(y => S.mean((g.get(y) || []).map(m => m.vote_average))), mode: 'lines', name: 'Note moyenne (tous films)', line: { color: PAL.dim, width: 2, dash: 'dot' }, hovertemplate: '%{x} : %{y:.2f}<extra>tous films</extra>' },
            { x: vg.map(m => m.year + (m.month - 0.5) / 12), y: vg.map(m => m.vote_average), mode: 'markers', name: 'Adaptations JV', text: vg.map(hoverFilm), hoverinfo: 'text',
              marker: { symbol: 'diamond', color: PAL.orange, size: vg.map(m => m.hasMoney ? Math.min(30, 7 + 16 * Math.sqrt(revenue(m) / 1e9)) : 7), opacity: .85, line: { color: PAL.bg, width: 1 } } }],
            { xaxis: { title: { text: 'Date de sortie' } }, yaxis: { title: { text: 'Note' } } });
          const a = vg.filter(m => m.year < 2016), b = vg.filter(m => m.year >= 2016);
          return `Note médiane des adaptations : <b>${f2(med(a.map(m => m.vote_average)), 1)}</b> avant 2016 (${a.length} films) contre <b>${f2(med(b.map(m => m.vote_average)), 1)}</b> depuis (${b.length} films).`;
        } },
      { t: 'Nombre d\'adaptations par an', sub: 'Et part dans les sorties de l\'année.',
        render(el, c, M) {
          const ys = yearsOf(M), g = groupBy(M, m => m.year);
          const n = ys.map(y => (g.get(y) || []).filter(m => m.is_vg).length);
          plot(el, [{ type: 'bar', x: ys, y: n, marker: { color: PAL.orange }, customdata: ys.map((y, i) => pct(n[i] / ((g.get(y) || []).length || 1), 1)), hovertemplate: '%{x} : %{y} adaptations (%{customdata} des sorties)<extra></extra>' }],
            { yaxis: { title: { text: 'Adaptations' } } });
          const half = Math.floor(ys.length / 2);
          return `${S.sum(n.slice(0, half))} adaptations sur ${ys[0]}–${ys[half - 1]} contre <b>${S.sum(n.slice(half))}</b> sur ${ys[half]}–${ys[ys.length - 1]}.`;
        } },
      { t: 'Avant / après 2016', sub: 'Les adaptations récentes rencontrent-elles plus de succès ?',
        ctrls: [{ k: 'm', opts: [['rev', 'Recettes médianes'], ['note', 'Note médiane'], ['roi', 'Rentabilité médiane']] }],
        render(el, c, M) {
          const f = { rev: a => med(a.filter(money$).map(revenue)), note: a => med(a.map(m => m.vote_average)), roi: a => med(a.filter(money$).map(m => m.roi)) }[c.m];
          const per = [['Avant 2016', m => m.year < 2016], ['Depuis 2016', m => m.year >= 2016]];
          plot(el, [['Adaptations JV', m => m.is_vg, PAL.orange], ['Autres films', m => !m.is_vg, PAL.cyan]].map(([n, fn, col]) => ({
            type: 'bar', name: n, x: per.map(p => p[0]), y: per.map(p => f(M.filter(m => fn(m) && p[1](m)))), marker: { color: col },
            hovertemplate: `${n} · %{x} : ${c.m === 'rev' ? '%{y:$.3s}' : '%{y:.2f}'}<extra></extra>` })), { barmode: 'group', yaxis: c.m === 'rev' ? { tickprefix: '$' } : {} });
          return 'Comparer l\'évolution des adaptations à celle des autres films permet de séparer l\'effet « jeu vidéo » de la tendance générale du marché.';
        } },
      { t: 'Profil comparé', sub: 'Percentile médian de chaque groupe sur 6 indicateurs (50 = film médian).',
        render(el, c, M) {
          const ind = [['Budget', m => m.hasMoney ? budget(m) : null], ['Recettes', m => m.hasMoney ? revenue(m) : null], ['Rentabilité', m => m.roi], ['Note', m => m.vote_average], ['Votes', m => m.vote_count], ['Vues Wiki', m => m.popularity]];
          const dist = ind.map(([, f]) => M.map(f).filter(fin).sort((a, b) => a - b));
          const pr = (arr, v) => { let lo = 0, hi = arr.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid] < v) lo = mid + 1; else hi = mid; } return lo / arr.length * 100; };
          plot(el, TYPES.map(t => {
            const a = M.filter(m => m.type === t.key), r = ind.map(([, f], i) => med(a.map(f).filter(fin).map(v => pr(dist[i], v))));
            return { type: 'scatterpolar', name: t.label, r: [...r, r[0]], theta: [...ind.map(x => x[0]), ind[0][0]], fill: 'toself', fillcolor: hexA(t.color, .12), line: { color: t.color, width: 2 } };
          }), { polar: { bgcolor: 'rgba(0,0,0,0)', radialaxis: { range: [0, 100], gridcolor: '#33191e', tickfont: { size: 8, color: PAL.dim }, linecolor: '#33191e' }, angularaxis: { gridcolor: '#33191e', tickfont: { size: 11, color: PAL.ink2 }, linecolor: '#3d2026' } } });
          return 'Lecture : un percentile de 70 en popularité signifie que le film médian du groupe est plus populaire que 70 % des films de la sélection.';
        } },
      { t: 'Liste des adaptations identifiées', sub: 'Source : Wikidata (P144 « basé sur »). À vérifier manuellement.', w: 2, html: true,
        render(el, c, M) {
          const vg = M.filter(m => m.is_vg).sort((a, b) => b.year - a.year || b.vote_count - a.vote_count);
          el.innerHTML = `<div class="tblwrap"><table class="tbl"><tr><th>Film</th><th class="num">Année</th><th>Franchise</th><th class="num">Budget</th><th class="num">Recettes</th><th class="num">×</th><th class="num">Note</th><th class="num">Votes</th><th>Jeu d'origine</th></tr>${vg.map(m => `<tr class="click" data-film="${m.id}"><td>${esc(m.title)}</td><td class="num">${m.year}</td><td>${esc(m.collection || '—')}</td><td class="num">${money(budget(m))}</td><td class="num">${money(revenue(m))}</td><td class="num">${m.roi ? f2(m.roi, 1) : '—'}</td><td class="num">${f2(m.vote_average, 1)}</td><td class="num">${nf(m.vote_count)}</td><td>${esc(m.vg_source || '')}</td></tr>`).join('')}</table></div>`;
          return `${vg.length} adaptations dans la sélection.${pctMeta()}`;
        } },
    ]
  });

  // ---------------------------------------------------------------- 07
  // Indicateurs réels : vues Wikipédia autour de la sortie (API Wikimedia) + tweets TweetAMovie (nov.–déc. 2019)
  const sum = (a, i0, i1) => S.sum(a.slice(i0, i1));
  const wpre = s => s && s.timeline ? sum(s.timeline, 0, 8) : null;      // 8 semaines avant la sortie
  const wrel = s => s && s.timeline ? sum(s.timeline, 8, 11) : null;     // semaines 0 à 2
  const wpost = s => s && s.timeline ? sum(s.timeline, 14, 21) : null;   // semaines 6 à 12
  const SOC_V = {
    wpre: ['Vues Wikipédia avant la sortie (8 sem.)', s => wpre(s)],
    wrel: ['Vues Wikipédia à la sortie (sem. 0–2)', s => wrel(s)],
    tweets: ['Tweets (nov.–déc. 2019)', s => s && s.tweets],
    fav: ['Favoris des tweets', s => s && s.favorites],
    rt: ['Retweets', s => s && s.retweets],
  };
  const SUC_V = { rev: ['Recettes', m => m.hasMoney ? revenue(m) : null, true], note: ['Note IMDb', m => m.vote_average, false],
    votes: ['Votes IMDb', m => m.vote_count, true], roi: ['Rentabilité', m => m.roi, true] };
  const withTL = M => M.filter(m => m.social && m.social.timeline && wrel(m.social) > 0);
  const withTw = M => M.filter(m => m.social && m.social.tweets);
  const pairSpearman = (a, b) => { const x = [], y = []; a.forEach((v, i) => { if (fin(v) && fin(b[i])) { x.push(v); y.push(b[i]); } }); return x.length >= 15 ? [S.spearman(x, y), x.length] : [null, x.length]; };
  D.push({
    key: 'social', name: 'Réseaux sociaux', title: 'Le buzz fait-il le succès ?',
    q: 'L\'attention en ligne autour d\'un film est-elle associée à son succès commercial ou critique ?',
    intro: 'Deux sources réelles. (1) Les vues quotidiennes de l\'article Wikipédia du film, de 8 semaines avant à 12 semaines après la sortie (API Wikimedia, disponible pour les films sortis après août 2015) : un indicateur d\'attente et de bouche-à-oreille. (2) TweetAMovie : ~368 000 tweets en anglais mentionnant des films, collectés fin 2019, avec un score de sentiment.',
    warn: '<b>Corrélation ≠ causalité</b>Un film très attendu génère simultanément beaucoup de consultations et beaucoup d\'entrées : buzz et recettes partagent des causes communes (budget marketing, franchise, stars). Les tweets TweetAMovie datent de fin 2019, et non de la sortie de chaque film : ils mesurent la conversation à ce moment-là, pas le buzz de lancement.',
    kpis: M => {
      const t = withTL(M), tm = t.filter(money$), w = withTw(M);
      return [[nf(t.length), 'films avec courbe Wikipédia'], ['ρ ' + f2(S.spearman(tm.map(m => wpre(m.social)), tm.map(revenue))), 'attente Wikipédia × recettes', 1],
        ['ρ ' + f2(S.spearman(t.map(m => wrel(m.social)), t.map(m => m.vote_average))), 'vues à la sortie × note'], [nf(w.length), 'films avec tweets (TweetAMovie)']];
    },
    charts: [
      { t: 'Explorateur du buzz', sub: 'Choisissez un indicateur d\'attention et un indicateur de succès. Droite = régression sur les logs.', w: 2, h: 'tall',
        ctrls: [{ k: 'x', opts: Object.entries(SOC_V).map(([k, v]) => [k, v[0]]) }, { k: 'y', opts: Object.entries(SUC_V).map(([k, v]) => [k, v[0]]) }],
        render(el, c, M) {
          const [xl, fx] = SOC_V[c.x], [yl, fy, ylog] = SUC_V[c.y];
          const a = M.filter(m => m.social && fx(m.social) > 0 && fin(fy(m)) && (!ylog || fy(m) > 0));
          const tr = byType(a, () => true).map(({ t, M }) => ({ type: 'scattergl', mode: 'markers', name: t.label, x: M.map(m => fx(m.social)), y: M.map(fy),
            text: M.map(m => hoverFilm(m) + `<br>${xl} : ${nf(fx(m.social))}`), hoverinfo: 'text', marker: { color: t.color, size: 6, opacity: .7 } }));
          const lx = a.map(m => lg(fx(m.social))), ly = a.map(m => ylog ? lg(fy(m)) : fy(m));
          if (a.length > 5) {
            const fit = S.linfit(lx, ly), x0 = Math.min(...lx), x1 = Math.max(...lx);
            tr.push({ x: [10 ** x0, 10 ** x1], y: [x0, x1].map(v => ylog ? 10 ** (fit.intercept + fit.slope * v) : fit.intercept + fit.slope * v), mode: 'lines', name: 'Régression', line: { color: PAL.ink, width: 1.5, dash: 'dash' }, hoverinfo: 'skip' });
          }
          plot(el, tr, { xaxis: { type: 'log', title: { text: xl } }, yaxis: ylog ? (c.y === 'rev' ? MONEY_AX(yl) : { type: 'log', title: { text: yl } }) : { title: { text: yl } } });
          return corrText(a.map(m => fx(m.social)), a.map(fy), xl, yl.toLowerCase());
        } },
      { t: 'Corrélations attention × succès', sub: 'Spearman, calculé sur les films disposant des deux variables (n variable par case).',
        render(el, c, M) {
          const a = M.filter(m => m.social);
          const V = [['Vues avant sortie', m => wpre(m.social)], ['Vues à la sortie', m => wrel(m.social)], ['Vues S6–S12', m => wpost(m.social)],
            ['Tweets', m => m.social.tweets], ['Sentiment tweets', m => m.social.sentiment],
            ['Recettes', m => m.hasMoney ? revenue(m) : null], ['Note IMDb', m => m.vote_average], ['Votes IMDb', m => m.vote_count], ['Rentabilité', m => m.roi]];
          const cols = V.map(v => a.map(m => { const x = v[1](m); return x == null || x === 0 && v[0].startsWith('Vues') ? null : x; }));
          const R = cols.map(x => cols.map(y => pairSpearman(x, y)));
          const Z = R.map(r => r.map(v => v[0]));
          plot(el, [{ type: 'heatmap', z: Z, x: V.map(v => v[0]), y: V.map(v => v[0]), zmin: -1, zmax: 1, colorscale: DIV, hoverongaps: false,
            text: Z.map(r => r.map(v => v == null ? '' : f2(v))), texttemplate: '%{text}', customdata: R.map(r => r.map(v => v[1])),
            textfont: { family: C.MONO, size: 9.5, color: PAL.ink }, hovertemplate: '%{y} × %{x} : %{z:.2f} (n = %{customdata})<extra></extra>', showscale: false }],
            { yaxis: { autorange: 'reversed' }, margin: { l: 120, r: 10, t: 10, b: 100 } });
          return 'Les vues Wikipédia avant la sortie mesurent l\'<b>attente</b> ; celles des semaines 6 à 12, la <b>persistance</b> (bouche-à-oreille). Cases vides : moins de 15 films en commun.';
        } },
      { t: 'Courbe d\'attention moyenne selon la note', sub: 'Vues Wikipédia hebdomadaires normalisées (pic = 1), semaine 0 = sortie. Les films bien notés s\'éteignent-ils moins vite ?',
        render(el, c, M) {
          const a = withTL(M);
          const grp = [['Note ≥ 7,5', m => m.vote_average >= 7.5, PAL.yellow], ['Note 6,5–7,5', m => m.vote_average >= 6.5 && m.vote_average < 7.5, PAL.cyan], ['Note < 6,5', m => m.vote_average < 6.5, PAL.orange]];
          const weeks = range(-8, 12);
          const curves = grp.map(([n, f, col]) => {
            const b = a.filter(f); if (!b.length) return null;
            const y = weeks.map((_, i) => S.median(b.map(m => { const t = m.social.timeline, mx = Math.max(...t) || 1; return t[i] / mx; })));
            return { n, col, y, k: b.length };
          }).filter(Boolean);
          plot(el, curves.map(cv => ({ x: weeks, y: cv.y, name: `${cv.n} (n=${cv.k})`, mode: 'lines', line: { color: cv.col, width: 2, shape: 'spline' }, hovertemplate: 'S%{x} : %{y:.2f}<extra>' + cv.n + '</extra>' })),
            { xaxis: { title: { text: 'Semaines relatives à la sortie' }, zeroline: true, zerolinecolor: PAL.dim }, yaxis: { title: { text: 'Vues (pic = 1), médiane' } } });
          const at = w => curves.map(cv => `${cv.n} : <b>${f2(cv.y[weeks.indexOf(w)])}</b>`).join(' · ');
          return `Niveau d'attention 8 semaines après la sortie (pic = 1) — ${at(8)}. Une décroissance plus lente traduit un bouche-à-oreille plus durable.`;
        } },
      { t: 'Chronologie d\'un film', sub: 'Vues hebdomadaires de l\'article Wikipédia, avant et après la sortie.',
        ctrls: [{ k: 'f', opts: () => withTL(state.M).sort((a, b) => Math.max(...b.social.timeline) - Math.max(...a.social.timeline)).slice(0, 100).map(m => [String(m.id), `${m.title} (${m.year})`]) }],
        render(el, c, M) {
          const m = state.byId.get(+c.f) || withTL(M)[0];
          if (!m || !m.social || !m.social.timeline) { el.innerHTML = '<p class="sub">Aucune chronologie disponible.</p>'; return ''; }
          const s = m.social, weeks = range(-8, 12);
          plot(el, [{ type: 'bar', x: weeks, y: s.timeline, marker: { color: weeks.map(w => w === 0 ? PAL.yellow : w < 0 ? PAL.violet : PAL.cyan) }, hovertemplate: 'Semaine %{x} : %{y:,} vues<extra></extra>' }],
            { xaxis: { title: { text: `Semaines (0 = sortie le ${m.release_date})` } }, yaxis: { title: { text: 'Vues Wikipédia' } } });
          const tot = S.sum(s.timeline);
          return `<b>${esc(m.title)}</b> : ${nf(tot)} vues sur 21 semaines, dont <b>${pct(wpre(s) / tot)}</b> avant la sortie (attente) · note ${f2(m.vote_average, 1)} · recettes ${money(revenue(m))}. Violet = avant, jaune = semaine de sortie, cyan = après.`;
        } },
      { t: 'Attente ou bouche-à-oreille ?', sub: 'Part des vues réalisée avant la sortie (x) vs note IMDb (y).',
        render(el, c, M) {
          const a = withTL(M), x = a.map(m => wpre(m.social) / S.sum(m.social.timeline));
          plot(el, [{ type: 'scattergl', mode: 'markers', x, y: a.map(m => m.vote_average), text: a.map(hoverFilm), hoverinfo: 'text', marker: { color: a.map(m => TYP[m.type].color), size: 5.5, opacity: .65 } }],
            { xaxis: { tickformat: '.0%', title: { text: 'Part des vues avant la sortie' } }, yaxis: { title: { text: 'Note IMDb' } } });
          return corrText(x, a.map(m => m.vote_average), 'Part d\'attention avant la sortie', 'note') + ' Une association négative suggère que les films très « attendus » déçoivent plus souvent, et que les films bien notés gagnent leur public après la sortie.';
        } },
      { t: 'Sentiment des tweets vs note', sub: 'TweetAMovie : score moyen de sentiment (−1 à +1) des tweets mentionnant le film (fin 2019).',
        render(el, c, M) {
          const a = withTw(M).filter(m => fin(m.social.sentiment) && m.social.tweets >= 5);
          plot(el, [{ type: 'scattergl', mode: 'markers', x: a.map(m => m.social.sentiment), y: a.map(m => m.vote_average), text: a.map(m => hoverFilm(m) + `<br>${nf(m.social.tweets)} tweets`), hoverinfo: 'text', marker: { color: PAL.green, size: 5.5, opacity: .65 } }],
            { xaxis: { title: { text: 'Sentiment moyen des tweets' } }, yaxis: { title: { text: 'Note IMDb' } } });
          return corrText(a.map(m => m.social.sentiment), a.map(m => m.vote_average), 'Sentiment', 'note') + ' (films avec ≥ 5 tweets)';
        } },
    ]
  });

  // ---------------------------------------------------------------- 08
  // Netflix Engagement Reports : titres « film » ≥ 1 M d'heures sur le semestre
  const NF = () => { const ids = new Set(state.M.map(m => m.id)); return state.netflix.rows.filter(r => r.movie_id ? ids.has(r.movie_id) : true); };
  const periods = () => state.netflix.meta.periods || [...new Set(state.netflix.rows.map(r => r.period))].sort();
  const pYear = p => +p.slice(0, 4) + (/S2|H2/.test(p) ? .75 : .25);
  const IN = ['Films de la base (IMDb ≥ 20 000 votes, 2000–2025)', true, PAL.cyan], OUT = ['Hors base (films moins connus ou antérieurs à 2000)', false, PAL.orange];
  D.push({
    key: 'streaming', name: 'Streaming', title: 'Ce que l\'on regarde chez soi.',
    q: 'Les habitudes ont-elles changé avec le streaming ? Succès en salle et succès sur Netflix vont-ils de pair ?',
    intro: 'Netflix Engagement Reports (« What We Watched », 5 semestres de mi-2023 à fin 2025 ; le rapport 2023-S1, qui ne sépare pas films et séries, est écarté) : heures de visionnage par film et par semestre, monde entier. On garde les films ayant cumulé au moins 1 million d\'heures dans le semestre. Les titres sont rapprochés de la base cinéma par le titre (et l\'année quand Netflix la donne) . La base inclut les films Netflix connus (≥ 20 000 votes IMDb) ; « hors base » regroupe les films moins connus, internationaux ou antérieurs à 2000. Les heures de visionnage et les recettes en salle sont deux mesures différentes.',
    kpis: () => {
      const r = NF(), h = S.sum(r.map(x => x.hours));
      return [[big(h) + ' h', 'heures de visionnage', 1], [new Set(r.map(x => x.title)).size, 'films'], [pct(S.sum(r.filter(x => x.in_base).map(x => x.hours)) / h), 'des heures : films de la base'], [periods().length, 'semestres']];
    },
    charts: [
      { t: 'Heures de visionnage par semestre', sub: 'Films de la base vs titres hors base.',
        render(el) {
          const r = NF(), ps = periods();
          plot(el, [IN, OUT].map(([n, o, col]) => ({ type: 'bar', name: n, x: ps, y: ps.map(p => S.sum(r.filter(x => x.period === p && x.in_base === o).map(x => x.hours))), marker: { color: col }, hovertemplate: '%{x} : %{y:.3s} h<extra>' + n + '</extra>' })),
            { barmode: 'stack', yaxis: { title: { text: 'Heures' } } });
          const st = state.netflix.meta.stats || {};
          return 'Part des heures réalisée par les films de la base vs le reste du catalogue. ' + Object.entries(st).map(([p, s]) => `${p} : ${s.rows} films, ${s.matched} rapprochés`).join(' · ');
        } },
      { t: 'Top 15 des films', sub: 'Heures de visionnage.',
        ctrls: [{ k: 'p', opts: () => [['all', 'Toutes périodes'], ...periods().map(p => [p, p])] }],
        render(el, c) {
          const r = NF().filter(x => c.p === 'all' || x.period === c.p);
          const g = [...groupBy(r, x => x.title)].map(([t, a]) => ({ t, h: S.sum(a.map(x => x.hours)), o: a[0].in_base, y: a[0].release_year })).sort((a, b) => b.h - a.h).slice(0, 15).reverse();
          plot(el, [{ type: 'bar', orientation: 'h', y: g.map(x => `${x.t}${x.y ? ' (' + x.y + ')' : ''}`), x: g.map(x => x.h), marker: { color: g.map(x => x.o ? PAL.cyan : PAL.orange) },
            text: g.map(x => big(x.h) + ' h'), textposition: 'outside', cliponaxis: false, textfont: { family: C.MONO, size: 9.5, color: PAL.ink2 }, hovertemplate: '%{y}<extra></extra>' }],
            { margin: { l: 10, r: 60, t: 10, b: 20 }, xaxis: { showticklabels: false }, yaxis: { automargin: true, tickfont: { family: C.FONT, size: 11, color: PAL.ink2 } } });
          return 'Cyan = film de la base, orange = hors base.';
        } },
      { t: 'Genres les plus regardés', sub: 'Heures par famille de genre (films de la base uniquement).',
        ctrls: [{ k: 'p', opts: () => [['all', 'Toutes périodes'], ...periods().map(p => [p, p])] }],
        render(el, c) {
          const r = NF().filter(x => x.in_base && (c.p === 'all' || x.period === c.p));
          const rows = FAMILIES.map(f => ({ f, h: S.sum(r.filter(x => { const m = state.byId.get(x.movie_id); return m && m.fam === f.key; }).map(x => x.hours)) })).sort((a, b) => a.h - b.h);
          const tot = S.sum(rows.map(x => x.h)) || 1;
          plot(el, [{ type: 'bar', orientation: 'h', y: rows.map(x => x.f.label), x: rows.map(x => x.h), marker: { color: rows.map(x => x.f.color) }, text: rows.map(x => pct(x.h / tot)), textposition: 'outside', cliponaxis: false,
            textfont: { family: C.MONO, size: 10, color: PAL.ink2 }, hovertemplate: '%{y} : %{x:.3s} h<extra></extra>' }], { margin: { l: 10, r: 40, t: 10, b: 20 }, xaxis: { showticklabels: false } });
          return `<b>${rows[rows.length - 1].f.label}</b> concentre ${pct(rows[rows.length - 1].h / tot)} des heures des films de la base.`;
        } },
      { t: 'Les films récents sont-ils les plus regardés ?', sub: 'Âge du film au moment du semestre vs heures (log).',
        render(el) {
          const r = NF().filter(x => x.release_year && x.hours > 0);
          const age = x => Math.max(0, pYear(x.period) - x.release_year);
          plot(el, [IN, OUT].map(([n, o, col]) => {
            const a = r.filter(x => x.in_base === o);
            return { type: 'scattergl', mode: 'markers', name: n, x: a.map(x => age(x) + (Math.random() - .5) * .4), y: a.map(x => x.hours), text: a.map(x => `${x.title} (${x.release_year}) · ${x.period}`), hovertemplate: '%{text}<br>%{y:.3s} h<extra></extra>', marker: { color: col, size: 5, opacity: .6 } };
          }), { xaxis: { title: { text: 'Âge du film (années)' } }, yaxis: { type: 'log', title: { text: 'Heures vues' } } });
          const old = r.filter(x => age(x) >= 5), rec = r.filter(x => age(x) < 2);
          return corrText(r.map(age), r.map(x => x.hours), 'Âge du film', 'heures vues') + ` Heures médianes : ${big(med(rec.map(x => x.hours)))} (< 2 ans) vs ${big(med(old.map(x => x.hours)))} (≥ 5 ans). Le seuil de 1 M h tronque la distribution.`;
        } },
      { t: 'Regain de popularité', sub: 'Films dont les heures ont le plus progressé d\'un semestre au suivant.',
        render(el) {
          const r = NF(), ps = periods(), g = groupBy(r, x => x.title), best = [];
          g.forEach((a, t) => { const by = new Map(a.map(x => [x.period, x.hours])); for (let i = 1; i < ps.length; i++) { const v0 = by.get(ps[i - 1]), v1 = by.get(ps[i]); if (v0 >= 2e6 && v1) best.push({ t, from: ps[i - 1], to: ps[i], v0, v1, g: v1 / v0, y: a[0].release_year }); } });
          const top = best.sort((a, b) => b.g - a.g).slice(0, 10);
          plot(el, top.map((b, i) => ({ x: [b.from, b.to], y: [b.v0, b.v1], mode: 'lines+markers', name: `${b.t} (${b.y || '?'})`, line: { color: i < 3 ? PAL.yellow : PAL.dim, width: i < 3 ? 2 : 1 }, marker: { size: 6 }, hovertemplate: `${esc(b.t)} : %{y:.3s} h<extra>×${f2(b.g, 1)}</extra>` })),
            { yaxis: { type: 'log', title: { text: 'Heures vues' } }, showlegend: false });
          return top.length ? `Plus forte progression : <b>${esc(top[0].t)}</b>${top[0].y ? ' (sorti en ' + top[0].y + ')' : ''}, heures ×${f2(top[0].g, 1)} entre ${top[0].from} et ${top[0].to}. Seuls les films présents (≥ 1 M h) dans deux semestres consécutifs sont comparables.` : '';
        } },
      { t: 'Succès en salle vs succès sur Netflix', sub: 'Films de la base : recettes mondiales vs heures Netflix cumulées (2023–2025).',
        render(el, c, M) {
          const a = M.filter(m => m.hasMoney && m.netflix.length).map(m => ({ m, v: S.sum(m.netflix.map(x => x.hours || 0)) })).filter(x => x.v > 0);
          plot(el, [{ type: 'scattergl', mode: 'markers', x: a.map(x => revenue(x.m)), y: a.map(x => x.v), text: a.map(x => hoverFilm(x.m) + `<br>Netflix : ${big(x.v)} h`), hoverinfo: 'text', marker: { color: a.map(x => TYP[x.m.type].color), size: 7, opacity: .75 } }],
            { xaxis: MONEY_AX('Recettes en salle'), yaxis: { type: 'log', title: { text: 'Heures Netflix cumulées' } } });
          return corrText(a.map(x => revenue(x.m)), a.map(x => x.v), 'Recettes en salle', 'heures Netflix') + ' Attention : le catalogue Netflix varie selon les pays et les droits ; un blockbuster absent du catalogue n\'apparaît pas.';
        } },
      { t: 'Carte de chaleur : top 20 × semestre', sub: 'Heures par semestre des 20 films les plus regardés.', w: 2,
        render(el) {
          const r = NF(), ps = periods();
          const top = [...groupBy(r, x => x.title)].map(([t, a]) => ({ t, a, v: S.sum(a.map(x => x.hours)) })).sort((a, b) => b.v - a.v).slice(0, 20);
          const Z = top.map(x => ps.map(p => { const e = x.a.find(y => y.period === p); return e ? e.hours : null; }));
          plot(el, [{ type: 'heatmap', z: Z, x: ps, y: top.map(x => x.t), colorscale: SEQ, hoverongaps: false, hovertemplate: '%{y} · %{x} : %{z:.3s} h<extra></extra>', colorbar: { thickness: 8, outlinewidth: 0, tickfont: { family: C.MONO, size: 9, color: PAL.muted } } }],
            { yaxis: { autorange: 'reversed' }, margin: { l: 200, r: 10, t: 10, b: 40 } });
          return 'Cases vides : moins de 1 M d\'heures sur le semestre (ou absent du catalogue).';
        } },
    ]
  });
  // ---------------------------------------------------------------- 09  PROFILS (résultats scikit-learn)
  // Tous les calculs (normalisation, K-means, Gaussian Mixture, DBSCAN, silhouette, ACP) sont faits en Python
  // par scripts/compute_analyses.py ; ce dossier ne fait qu'afficher data/analyses.js.
  const ALGOS = { kmeans: 'K-means', gmm: 'Gaussian Mixture', dbscan: 'DBSCAN' };
  const prof = { algo: 'kmeans', k: 4, eps: '0.5', key: '', res: null };
  function profile() {
    const AN = window.ANALYSES.clustering, key = prof.algo + '|' + prof.k + '|' + prof.eps;
    if (prof.key === key && prof.res) return prof.res;
    const byId = new Map(state.all.map(m => [m.id, m]));
    const keep = AN.ids.map((id, i) => [byId.get(id), i]).filter(x => x[0]);
    const r = prof.algo === 'dbscan' ? AN.dbscan.runs[prof.eps] : AN[prof.algo][prof.k];
    const ncl = r.centroids.length;
    let labels = keep.map(x => r.labels[x[1]]);
    const names = ncl ? C.nameClusters(r.centroids, AN.vars) : [];
    const hasNoise = labels.some(l => l < 0);
    if (hasNoise) { labels = labels.map(l => l < 0 ? ncl : l); names.push('Bruit (DBSCAN)'); }
    prof.key = key;
    return prof.res = {
      V: AN.vars.map((k, j) => [k, AN.labels[j]]), base: keep.map(x => x[0]), X: keep.map(x => AN.X[x[1]]),
      km: { labels, centroids: r.centroids, sil: r.silhouette }, ncl, noise: hasNoise ? labels.filter(l => l === ncl).length : 0,
      pca: { values: AN.pca.values, explained: AN.pca.explained, loadings: AN.pca.loadings, scores: keep.map(x => AN.pca.scores[x[1]]) },
      elbow: Object.keys(AN.kmeans).map(Number).sort((a, b) => a - b).map(k => ({ k, inertia: AN.kmeans[k].inertia, sil: AN.kmeans[k].silhouette, gsil: AN.gmm[k] ? AN.gmm[k].silhouette : null, bic: AN.gmm[k] ? AN.gmm[k].bic : null })),
      names, k: names.length
    };
  }
  D.push({
    key: 'profiles', name: 'Profils de films', title: 'Familles de films : clustering & ACP.',
    q: 'Quels films ont des caractéristiques similaires ? Peut-on dégager des profils types ?',
    intro: 'TP « Clustering beyond K-means ». Six variables (budget, recettes, rentabilité en log, note, votes et vues Wikipédia en log) sont centrées-réduites avec <code>StandardScaler</code>, puis regroupées par trois algorithmes de <b>scikit-learn</b> : K-means, Gaussian Mixture et DBSCAN. Les calculs sont faits en Python (<code>scripts/compute_analyses.py</code>) sur les films dont budget et recettes sont connus ; ils ne dépendent donc pas des filtres. Le site affiche les résultats.',
    kpis: M => { const p = profile(); return [[nf(p.base.length), 'films analysés'], [ALGOS[prof.algo], 'algorithme'], [p.ncl, 'clusters', 1], [pct(p.pca.explained[0] + p.pca.explained[1], 1), 'variance expliquée (axes 1+2)'], [f2(p.km.sil), 'silhouette']]; },
    charts: [
      { t: 'Paramètres', sub: 'Algorithme et nombre de clusters (k = 1 à 8 pour K-means, 2 à 8 pour GMM ; eps pour DBSCAN).', w: 2, html: true, cfg: true,
        render(el) {
          const AN = window.ANALYSES.clustering;
          el.innerHTML = `<div class="varpick">${Object.entries(ALGOS).map(([k, v]) => `<button class="chip ${prof.algo === k ? 'on' : ''}" data-pa="${k}">${v}</button>`).join('')}</div>
            <div class="sliders">${prof.algo === 'dbscan'
              ? `<label><span>eps (rayon de voisinage, min_samples = ${AN.dbscan.min_samples})</span><select data-peps>${Object.keys(AN.dbscan.runs).map(e => `<option ${e === prof.eps ? 'selected' : ''}>${e}</option>`).join('')}</select></label>`
              : `<label><span>Nombre de clusters k <output>${prof.k}</output></span><input type="range" min="2" max="8" value="${prof.k}" data-pk></label>`}
            <label><span>&nbsp;</span><button class="ghost" data-papply>Placer la salle par profil →</button></label></div>`;
          el.querySelectorAll('[data-pa]').forEach(b => b.onclick = () => { prof.algo = b.dataset.pa; rerenderAll(); });
          const sl = el.querySelector('[data-pk]');
          if (sl) { sl.oninput = () => sl.previousElementSibling.querySelector('output').textContent = sl.value; sl.onchange = () => { prof.k = +sl.value; rerenderAll(); }; }
          const se = el.querySelector('[data-peps]'); if (se) se.onchange = () => { prof.eps = se.value; rerenderAll(); };
          el.querySelector('[data-papply]').onclick = () => {
            const p = profile();
            state.clusters = Object.assign(state.clusters || {}, { names: p.names, byId: new Map(p.base.map((m, i) => [m.id, p.km.labels[i]])), pcaById: new Map(p.base.map((m, i) => [m.id, p.pca.scores[i]])), pca: p.pca, vars: p.V.map(v => v[1]), k: p.k });
            state.colorBy = 'cluster'; C.emit('color'); C.emit('colorUI'); close(); window.C360Map.setView('profils');
          };
          return '';
        } },
      { t: 'Projection ACP (axes 1 & 2)', sub: 'ACP de scikit-learn ; chaque point est un film, coloré par cluster.', w: 2, h: 'tall',
        ctrls: [{ k: 'd', opts: [['2', '2D'], ['3', '3D (axes 1-2-3)']] }],
        render(el, c) {
          const p = profile(), three = c.d === '3';
          const tr = p.names.map((n, k) => {
            const idx = p.base.map((_, i) => i).filter(i => p.km.labels[i] === k);
            const col = n.startsWith('Bruit') ? '#6b5a5c' : CLUSTER_COLORS[k % CLUSTER_COLORS.length];
            return Object.assign({ type: three ? 'scatter3d' : 'scattergl', mode: 'markers', name: `${n} (${idx.length})`, x: idx.map(i => p.pca.scores[i][0]), y: idx.map(i => p.pca.scores[i][1]),
              text: idx.map(i => hoverFilm(p.base[i])), hoverinfo: 'text', marker: { color: col, size: three ? 2.6 : 5.5, opacity: .75 } }, three ? { z: idx.map(i => p.pca.scores[i][2] || 0) } : {});
          });
          const ax = i => `Axe ${i + 1} (${pct(p.pca.explained[i], 1)})`;
          plot(el, tr, three ? { scene: { bgcolor: 'rgba(0,0,0,0)', xaxis: { title: ax(0), gridcolor: '#33191e', color: PAL.muted }, yaxis: { title: ax(1), gridcolor: '#33191e', color: PAL.muted }, zaxis: { title: ax(2), gridcolor: '#33191e', color: PAL.muted } }, margin: { l: 0, r: 0, t: 0, b: 0 } }
            : { xaxis: { title: { text: ax(0) }, zeroline: true }, yaxis: { title: { text: ax(1) }, zeroline: true } });
          return prof.algo === 'dbscan'
            ? `DBSCAN (eps = ${prof.eps}) trouve <b class="ac">${p.ncl}</b> cluster(s) et classe <b>${nf(p.noise)}</b> films comme du bruit. Les films forment un nuage continu, sans zones denses bien séparées : DBSCAN fusionne tout ou rejette les films isolés.`
            : `Les deux premiers axes résument <b class="ac">${pct(p.pca.explained[0] + p.pca.explained[1], 1)}</b> de la variance. Clusters nommés automatiquement d'après leurs centroïdes.`;
        } },
      { t: 'Choix de k : coude et silhouette', sub: 'Inertie intra-cluster de K-means (barres) ; silhouette de K-means et de GMM (lignes).',
        render(el) {
          const p = profile(), e = p.elbow;
          plot(el, [{ type: 'bar', x: e.map(r => r.k), y: e.map(r => r.inertia), name: 'Inertie (K-means)', marker: { color: e.map(r => r.k === prof.k ? PAL.yellow : '#553036') }, hovertemplate: 'k=%{x} : inertie %{y:.0f}<extra></extra>' },
            { x: e.filter(r => r.sil != null).map(r => r.k), y: e.filter(r => r.sil != null).map(r => r.sil), name: 'Silhouette K-means', yaxis: 'y2', mode: 'lines+markers', line: { color: PAL.cyan, width: 2 } },
            { x: e.filter(r => r.gsil != null).map(r => r.k), y: e.filter(r => r.gsil != null).map(r => r.gsil), name: 'Silhouette GMM', yaxis: 'y2', mode: 'lines+markers', line: { color: PAL.orange, width: 2, dash: 'dot' } }],
            { xaxis: { title: { text: 'k' }, dtick: 1 }, yaxis: { title: { text: 'Inertie' } }, yaxis2: { overlaying: 'y', side: 'right', title: { text: 'Silhouette' }, range: [0, .5] }, legend: { orientation: 'h', y: 1.15 } });
          const bs = e.filter(r => r.sil != null).sort((a, b) => b.sil - a.sil)[0];
          return `Meilleure silhouette K-means pour <b>k = ${bs.k}</b> (${f2(bs.sil)}). GMM fait moins bien à k égal : ses clusters elliptiques se chevauchent davantage.`;
        } },
      { t: 'DBSCAN : choix de eps', sub: `Distance de chaque film à son ${window.ANALYSES.clustering.dbscan.min_samples}e voisin, triée (heuristique du coude).`,
        render(el) {
          const DB = window.ANALYSES.clustering.dbscan, kd = DB.kdist;
          plot(el, [{ x: kd.map((_, i) => i), y: kd, mode: 'lines', line: { color: PAL.yellow, width: 2 }, hovertemplate: 'distance %{y:.2f}<extra></extra>' }],
            { xaxis: { title: { text: 'Films (triés)' }, showticklabels: false }, yaxis: { title: { text: 'Distance au k-ième voisin' } } });
          const rows = Object.entries(DB.runs).map(([e, r]) => `eps ${e} : ${r.n_clusters} cluster(s), ${r.noise} bruit`).join(' · ');
          return `Le coude se situe vers 0,6 à 0,8. ${rows}.`;
        } },
      { t: 'Valeurs propres', sub: 'Part de variance expliquée par axe et cumul (ACP scikit-learn).',
        render(el) {
          const p = profile(), e = p.pca.explained; let cum = 0;
          plot(el, [{ type: 'bar', x: e.map((_, i) => 'F' + (i + 1)), y: e, marker: { color: PAL.cyan }, name: 'Par axe', hovertemplate: '%{x} : %{y:.1%}<extra></extra>' },
            { x: e.map((_, i) => 'F' + (i + 1)), y: e.map(v => cum += v), mode: 'lines+markers', name: 'Cumul', line: { color: PAL.yellow, width: 2 }, hovertemplate: '%{x} : %{y:.1%}<extra>cumul</extra>' }],
            { yaxis: { tickformat: '.0%', range: [0, 1.05] } });
          const kaiser = p.pca.values.filter(v => v > 1).length;
          return `Critère de Kaiser (valeur propre > 1) : <b>${kaiser} axe(s)</b> à retenir. Le dernier axe vaut 0 % : la rentabilité est exactement recettes − budget en log, donc une variable redondante.`;
        } },
      { t: 'Cercle des corrélations', sub: 'Corrélation de chaque variable avec les axes 1 et 2.',
        render(el) {
          const p = profile(), L = p.pca.loadings, t = range(0, 100).map(i => i / 100 * 2 * Math.PI);
          const tr = [{ x: t.map(Math.cos), y: t.map(Math.sin), mode: 'lines', line: { color: '#3d2026', width: 1 }, hoverinfo: 'skip' }];
          p.V.forEach((v, j) => tr.push({ x: [0, L[0][j]], y: [0, L[1][j]], mode: 'lines+text', text: ['', v[1]], textposition: L[0][j] >= 0 ? 'middle right' : 'middle left', textfont: { size: 10.5, color: PAL.ink }, line: { color: PAL.yellow, width: 1.6 }, hoverinfo: 'skip' }));
          plot(el, tr, { showlegend: false, xaxis: { range: [-1.25, 1.25], zeroline: true, title: { text: 'Axe 1' } }, yaxis: { range: [-1.1, 1.1], zeroline: true, scaleanchor: 'x', title: { text: 'Axe 2' } } });
          const a1 = p.V.map((v, j) => [v[1], L[0][j]]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
          return `L'axe 1 est surtout porté par <b>${a1[0][0]}</b> et <b>${a1[1][0]}</b>. Deux flèches proches = variables corrélées ; opposées = anti-corrélées.`;
        } },
      { t: 'Profil des clusters', sub: 'Centroïdes (en écarts-types par rapport à la moyenne), calculés par scikit-learn.',
        render(el) {
          const p = profile(), Z = p.km.centroids;
          if (!Z.length) { el.innerHTML = '<p class="sub">Aucun cluster pour ce réglage.</p>'; return ''; }
          plot(el, [{ type: 'heatmap', z: Z, x: p.V.map(v => v[1]), y: p.names.slice(0, Z.length), zmid: 0, zmin: -2, zmax: 2, colorscale: DIV, text: Z.map(r => r.map(v => f2(v, 1))), texttemplate: '%{text}', textfont: { family: C.MONO, size: 10, color: PAL.ink },
            hovertemplate: '%{y} · %{x} : %{z:.2f} σ<extra></extra>', showscale: false }], { yaxis: { autorange: 'reversed' }, margin: { l: 170, r: 10, t: 10, b: 80 } });
          return 'Orange = au-dessus de la moyenne, bleu = en dessous.';
        } },
      { t: 'Coordonnées parallèles', sub: 'Chaque ligne est un film ; faites glisser sur un axe pour filtrer.', w: 2,
        render(el) {
          const p = profile(), k = p.k, col = i => p.names[i].startsWith('Bruit') ? '#6b5a5c' : CLUSTER_COLORS[i % CLUSTER_COLORS.length];
          plot(el, [{ type: 'parcoords', line: { color: p.km.labels, colorscale: range(0, k - 1).flatMap(i => [[i / k, col(i)], [(i + 1) / k, col(i)]]), cmin: -.5, cmax: k - .5 },
            dimensions: p.V.map((v, j) => ({ label: v[1], values: p.X.map(r => r[j]) })), labelfont: { family: C.MONO, size: 10, color: PAL.ink2 }, tickfont: { family: C.MONO, size: 9, color: PAL.muted }, rangefont: { size: 9, color: PAL.dim } }],
            { margin: { l: 60, r: 60, t: 40, b: 20 } });
          return 'Couleur = cluster (même légende que la projection ACP).';
        } },
      { t: 'Fiche des clusters', sub: 'Taille, valeurs médianes, famille dominante et exemples (équivalent d\'un groupby pandas).', w: 2, html: true,
        render(el) {
          const p = profile();
          const rows = p.names.map((n, k) => {
            const a = p.base.filter((_, i) => p.km.labels[i] === k);
            if (!a.length) return '';
            const fam = [...d3.rollup(a, v => v.length, m => m.fam)].sort((x, y) => y[1] - x[1])[0];
            const col = n.startsWith('Bruit') ? '#6b5a5c' : CLUSTER_COLORS[k % CLUSTER_COLORS.length];
            return `<tr><td><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${col};margin-right:8px"></i>${esc(n)}</td><td class="num">${a.length}</td><td class="num">${money(med(a.map(budget)))}</td><td class="num">${money(med(a.map(revenue)))}</td><td class="num">×${f2(med(a.map(m => m.roi)), 1)}</td><td class="num">${f2(med(a.map(m => m.vote_average)), 1)}</td><td>${esc(FAM[fam[0]] ? FAM[fam[0]].label : fam[0])}</td><td>${a.sort((x, y) => y.vote_count - x.vote_count).slice(0, 3).map(m => esc(m.title)).join(', ')}</td></tr>`;
          });
          el.innerHTML = `<div class="tblwrap"><table class="tbl"><tr><th>Cluster</th><th class="num">Films</th><th class="num">Budget méd.</th><th class="num">Recettes méd.</th><th class="num">Rentab.</th><th class="num">Note</th><th>Famille dominante</th><th>Exemples</th></tr>${rows.join('')}</table></div>`;
          return '';
        } },
    ]
  });

  // ---------------------------------------------------------------- 10  RÉGRESSION
  const RPRED = [['lb', 'Budget (log)', m => m.hasMoney ? lg(budget(m)) : null, 0], ['rt', 'Durée (min)', m => m.runtime, 0], ['yr', 'Année', m => m.year, 0],
    ['nt', 'Note', m => m.vote_average, 0], ['lv', 'Votes (log)', m => lg(m.vote_count + 1), 0], ['lp', 'Vues Wikipédia (log)', C.lgPop, 0],
    ['fr', 'Franchise', m => +(m.type === 'Franchise'), 1], ['vg', 'Adaptation JV', m => +m.is_vg, 1], ['en', 'Anglophone', m => +(m.original_language === 'en'), 1],
    ['su', 'Sortie mai–août', m => +(m.month >= 5 && m.month <= 8), 1],
    ...['Action', 'Comédie', 'Drame', 'Horreur', 'Animation', 'Science-Fiction', 'Familial', 'Thriller'].map(g => ['g_' + g, g, m => +m.genres.includes(g), 1])];
  const RTARGET = { lr: ['log10(Recettes)', m => m.hasMoney ? lg(revenue(m)) : null, v => money(10 ** v)], nt: ['Note', m => m.vote_average, v => f2(v, 2)],
    lroi: ['log10(Rentabilité)', m => m.roi ? lg(m.roi) : null, v => '×' + f2(10 ** v, 2)], lp: ['log10(Vues Wikipédia)', C.lgPop, v => nf(10 ** v) + ' vues/mois'] };
  const reg = { y: 'lr', x: new Set(['lb', 'rt', 'yr', 'nt', 'fr', 'vg', 'g_Horreur', 'g_Animation', 'g_Drame']), key: '', res: null, sim: {} };
  function regression(M) {
    const tk = { lr: 'lb', nt: 'nt', lroi: 'lb', lp: 'lp' };
    const P = RPRED.filter(p => reg.x.has(p[0]) && !(reg.y === 'nt' && p[0] === 'nt') && !(reg.y === 'lp' && p[0] === 'lp'));
    const key = reg.y + '|' + P.map(p => p[0]).join() + '|' + M.length + '|' + state.infl;
    if (reg.key === key) return reg.res;
    const fy = RTARGET[reg.y][1];
    const rows = M.map(m => ({ m, y: fy(m), x: P.map(p => p[2](m)) })).filter(r => fin(r.y) && r.x.every(fin));
    // retirer les indicatrices constantes
    const keep = P.map((p, j) => new Set(rows.map(r => r.x[j])).size > 1);
    const P2 = P.filter((_, j) => keep[j]);
    const X = rows.map(r => r.x.filter((_, j) => keep[j]));
    const o = rows.length > P2.length + 5 ? S.ols(X, rows.map(r => r.y), P2.map(p => p[1])) : null;
    reg.key = key;
    return reg.res = o ? Object.assign(o, { P: P2, rows, X }) : null;
  }
  D.push({
    key: 'regression', name: 'Laboratoire de régression', title: 'Modéliser le succès.',
    q: 'Quels facteurs, toutes choses égales par ailleurs, sont associés aux recettes, à la note ou à la popularité ?',
    intro: 'Régression linéaire multiple par moindres carrés ordinaires. Avec une variable cible en log10, un coefficient b se lit : +1 unité du prédicteur ↔ recettes multipliées par 10^b. Les p-values utilisent l\'approximation normale (n grand). Un coefficient significatif reste une association, pas un effet causal.',
    kpis: M => { const r = regression(M); return r ? [[f2(r.r2, 3), 'R²', 1], [f2(r.adjR2, 3), 'R² ajusté'], [nf(r.n), 'observations'], [r.P.length, 'prédicteurs'], [f2(r.rmse, 3), 'RMSE']] : []; },
    charts: [
      { t: 'Spécification du modèle', sub: 'Variable à expliquer et prédicteurs.', w: 2, html: true, cfg: true,
        render(el) {
          el.innerHTML = `<div class="sliders"><label><span>Variable à expliquer</span><select data-ry>${Object.entries(RTARGET).map(([k, v]) => `<option value="${k}" ${k === reg.y ? 'selected' : ''}>${v[0]}</option>`).join('')}</select></label></div>
            <div class="varpick">${RPRED.map(p => `<button class="chip ${reg.x.has(p[0]) ? 'on' : ''}" data-rx="${p[0]}">${p[1]}</button>`).join('')}</div>`;
          el.querySelector('[data-ry]').onchange = e => { reg.y = e.target.value; reg.sim = {}; rerenderAll(); };
          el.querySelectorAll('[data-rx]').forEach(b => b.onclick = () => { const k = b.dataset.rx; reg.x.has(k) ? reg.x.delete(k) : reg.x.add(k); if (!reg.x.size) reg.x.add(k); reg.sim = {}; rerenderAll(); });
          el.querySelectorAll('select').forEach(s => s.style.cssText = 'background:#1b0c10;border:1px solid #3d2026;color:#f4ead5;padding:6px;font-family:var(--mono);font-size:11px');
          return '';
        } },
      { t: 'Coefficients estimés', sub: 'Avec intervalle de confiance à 95 %. Doré = significatif à 5 %.', h: 'tall',
        render(el, c, M) {
          const r = regression(M); if (!r) { el.innerHTML = '<p class="sub">Modèle non estimable (trop peu d\'observations ou colinéarité).</p>'; return ''; }
          const idx = r.names.map((_, i) => i).slice(1).sort((a, b) => r.beta[a] - r.beta[b]);
          plot(el, [{ type: 'scatter', mode: 'markers', y: idx.map(i => r.names[i]), x: idx.map(i => r.beta[i]), error_x: { type: 'data', array: idx.map(i => 1.96 * r.se[i]), color: PAL.dim, thickness: 1.2, width: 4 },
            marker: { size: 9, color: idx.map(i => r.p[i] < .05 ? PAL.yellow : PAL.muted) }, hovertemplate: '%{y} : %{x:.4f}<extra></extra>' }],
            { xaxis: { title: { text: 'Coefficient' }, zeroline: true, zerolinecolor: PAL.ink2 }, yaxis: { automargin: true, tickfont: { family: C.FONT, size: 11.5, color: PAL.ink2 } }, margin: { l: 10, r: 20, t: 10, b: 40 } });
          const sig = idx.filter(i => r.p[i] < .05).map(i => r.names[i]);
          return `R² = <b class="ac">${f2(r.r2, 3)}</b> : le modèle explique ${pct(r.r2)} de la variance de ${RTARGET[reg.y][0]}. Prédicteurs significatifs : ${sig.length ? sig.map(s => '<b>' + esc(s) + '</b>').join(', ') : 'aucun'}.`;
        } },
      { t: 'Tableau de régression', sub: 'Estimation, erreur-type, t et p-value.', html: true,
        render(el, c, M) {
          const r = regression(M); if (!r) return '';
          el.innerHTML = `<div class="tblwrap"><table class="tbl"><tr><th>Variable</th><th class="num">β</th><th class="num">Err. type</th><th class="num">t</th><th class="num">p</th><th></th></tr>${r.names.map((n, i) => `<tr><td>${esc(n)}</td><td class="num">${f2(r.beta[i], 4)}</td><td class="num">${f2(r.se[i], 4)}</td><td class="num">${f2(r.t[i], 2)}</td><td class="num">${r.p[i] < .001 ? '<0,001' : f2(r.p[i], 3)}</td><td>${r.p[i] < .05 ? `<span class="sig y">${r.p[i] < .001 ? '***' : r.p[i] < .01 ? '**' : '*'}</span>` : '<span class="sig n">n.s.</span>'}</td></tr>`).join('')}</table></div>`;
          return `n = ${nf(r.n)} · R² ajusté = ${f2(r.adjR2, 3)} · *** p<0,001 · ** p<0,01 · * p<0,05`;
        } },
      { t: 'Valeurs prédites vs observées', sub: 'Un modèle parfait placerait tous les points sur la diagonale.',
        render(el, c, M) {
          const r = regression(M); if (!r) return '';
          const y = r.rows.map(x => x.y), lo = Math.min(...y, ...r.yhat), hi = Math.max(...y, ...r.yhat);
          plot(el, [{ type: 'scattergl', mode: 'markers', x: r.yhat, y, text: r.rows.map(x => x.m.title), hovertemplate: '%{text}<br>prédit %{x:.2f} · observé %{y:.2f}<extra></extra>', marker: { color: PAL.cyan, size: 4.5, opacity: .55 } },
            { x: [lo, hi], y: [lo, hi], mode: 'lines', line: { color: PAL.yellow, dash: 'dash', width: 1 }, hoverinfo: 'skip' }],
            { showlegend: false, xaxis: { title: { text: 'Prédit' } }, yaxis: { title: { text: 'Observé' } } });
          return `Corrélation prédit/observé : ${f2(Math.sqrt(Math.max(0, r.r2)), 3)}.`;
        } },
      { t: 'Diagnostic des résidus', sub: 'Distribution des résidus (doit être centrée et symétrique).',
        render(el, c, M) {
          const r = regression(M); if (!r) return '';
          plot(el, [{ type: 'histogram', x: r.resid, nbinsx: 50, marker: { color: PAL.violet, line: { color: PAL.bg, width: 1 } }, hovertemplate: '%{y}<extra></extra>' }], { bargap: .02, xaxis: { title: { text: 'Résidu' } } });
          const sk = S.mean(r.resid.map(e => e ** 3)) / Math.pow(S.mean(r.resid.map(e => e * e)), 1.5);
          return `Moyenne des résidus ≈ ${f2(S.mean(r.resid), 4)}, asymétrie = ${f2(sk)}. ${Math.abs(sk) > 1 ? 'Asymétrie marquée : envisager une transformation ou une régression robuste.' : 'Pas d\'asymétrie majeure.'}`;
        } },
      { t: 'Simulateur', sub: 'Faites varier les prédicteurs : le modèle estime la valeur attendue.', w: 2, html: true,
        render(el, c, M) {
          const r = regression(M); if (!r) return '';
          const inputs = r.P.map((p, j) => {
            const col = r.X.map(x => x[j]);
            if (p[3]) { if (reg.sim[p[0]] == null) reg.sim[p[0]] = 0; return `<label class="chk"><input type="checkbox" data-sim="${p[0]}" ${reg.sim[p[0]] ? 'checked' : ''}> ${p[1]}</label>`; }
            const lo = S.quantile(col, .02), hi = S.quantile(col, .98);
            if (reg.sim[p[0]] == null) reg.sim[p[0]] = S.median(col);
            const lab = v => p[0] === 'lb' ? money(10 ** v) : p[0] === 'lv' ? nf(10 ** v) : p[0] === 'lp' ? f2(10 ** v, 1) : f2(v, p[0] === 'yr' || p[0] === 'rt' ? 0 : 1);
            return `<label><span>${p[1]} <output>${lab(reg.sim[p[0]])}</output></span><input type="range" min="${lo}" max="${hi}" step="${(hi - lo) / 200}" value="${reg.sim[p[0]]}" data-sim="${p[0]}" data-lab="${p[0]}"></label>`;
          });
          const pred = () => r.beta[0] + S.sum(r.P.map((p, j) => r.beta[j + 1] * reg.sim[p[0]]));
          el.innerHTML = `<div style="display:grid;grid-template-columns:1fr 240px;gap:24px;align-items:center"><div class="sliders">${inputs.join('')}</div><div><div class="d-k">${RTARGET[reg.y][0].replace(/log10\((.*)\)/, '$1')} attendu(e)</div><div class="predict" data-pred>${RTARGET[reg.y][2](pred())}</div><div class="sub">± ${f2(r.rmse, 2)} (RMSE, échelle du modèle)</div></div></div>`;
          el.querySelectorAll('[data-sim]').forEach(inp => inp.oninput = () => {
            const k = inp.dataset.sim; reg.sim[k] = inp.type === 'checkbox' ? +inp.checked : +inp.value;
            if (inp.type !== 'checkbox') { const v = reg.sim[k]; inp.previousElementSibling.querySelector('output').textContent = k === 'lb' ? money(10 ** v) : k === 'lv' ? nf(10 ** v) : k === 'lp' ? f2(10 ** v, 1) : f2(v, k === 'yr' || k === 'rt' ? 0 : 1); }
            el.querySelector('[data-pred]').textContent = RTARGET[reg.y][2](pred());
          });
          return 'Extrapoler hors de la plage observée n\'a pas de sens : les curseurs sont bornés aux percentiles 2–98 %.';
        } },
    ]
  });

  // ---------------------------------------------------------------- 11  EXPLORATEUR
  const ex = { q: '', sort: 'vote_count', dir: -1, page: 0, cmp: [] };
  const COLS = [['title', 'Film'], ['year', 'Année', 1], ['type', 'Type'], ['g0', 'Genre'], ['vote_average', 'Note', 1], ['vote_count', 'Votes', 1], ['budget', 'Budget', 1], ['revenue', 'Recettes', 1], ['roi', '×', 1], ['popularity', 'Vues Wiki/mois', 1]];
  D.push({
    key: 'explorer', name: 'Explorateur', title: 'Toute la base, film par film.',
    q: 'Rechercher, trier, comparer.',
    intro: 'Tableau complet des films de la sélection (filtres globaux appliqués). Cliquez sur un film pour trouver son fauteuil dans la salle, ou ajoutez-le au comparateur.',
    kpis: M => [[nf(M.length), 'films dans la sélection', 1], [nf(M.filter(money$).length), 'avec données financières']],
    charts: [
      { t: 'Tableau des films', sub: 'Cliquez sur un en-tête pour trier · ⊕ pour comparer.', w: 2, html: true,
        render(el, c, M) {
          const q = ex.q.toLowerCase();
          let rows = M.filter(m => !q || m.title.toLowerCase().includes(q) || (m.director || '').toLowerCase().includes(q) || (m.collection || '').toLowerCase().includes(q));
          rows = rows.sort((a, b) => { const x = a[ex.sort], y = b[ex.sort]; if (x == null) return 1; if (y == null) return -1; return (x > y ? 1 : x < y ? -1 : 0) * ex.dir; });
          const per = 40, pages = Math.max(1, Math.ceil(rows.length / per)); ex.page = Math.min(ex.page, pages - 1);
          const cell = (m, k) => k === 'budget' || k === 'revenue' ? money(k === 'budget' ? budget(m) : revenue(m)) : k === 'roi' ? (m.roi ? f2(m.roi, 1) : '—') : k === 'vote_average' ? f2(m.vote_average, 1) : k === 'popularity' ? nf(m.popularity) : k === 'vote_count' ? nf(m.vote_count) : k === 'type' ? `<span style="color:${TYP[m.type].color}">${m.type}</span>` : esc(m[k]);
          el.innerHTML = `<div style="display:flex;gap:10px;align-items:center;margin-bottom:8px"><input data-exq placeholder="Filtrer par titre, réalisateur, franchise…" value="${esc(ex.q)}" style="flex:1;background:#1b0c10;border:1px solid #3d2026;padding:8px 10px;color:#f4ead5;font-size:13px"><span class="d-k">${nf(rows.length)} films</span></div>
            <div class="tblwrap" style="max-height:560px"><table class="tbl"><tr><th></th>${COLS.map(([k, l, n]) => `<th class="${n ? 'num' : ''}" data-sort="${k}">${l}${ex.sort === k ? (ex.dir > 0 ? ' ↑' : ' ↓') : ''}</th>`).join('')}</tr>
            ${rows.slice(ex.page * per, ex.page * per + per).map(m => `<tr class="click" data-film="${m.id}"><td><button data-cmp="${m.id}" title="Ajouter au comparateur" style="color:${ex.cmp.includes(m.id) ? 'var(--accent)' : 'var(--dim)'}">⊕</button></td>${COLS.map(([k, , n]) => `<td class="${n ? 'num' : ''}">${cell(m, k)}</td>`).join('')}</tr>`).join('')}</table></div>
            <div style="display:flex;gap:10px;align-items:center;justify-content:flex-end;margin-top:8px"><button class="ghost" data-pg="-1">‹</button><span class="d-k">PAGE ${ex.page + 1} / ${pages}</span><button class="ghost" data-pg="1">›</button></div>`;
          const inp = el.querySelector('[data-exq]');
          inp.oninput = () => { ex.q = inp.value; ex.page = 0; clearTimeout(inp._t); inp._t = setTimeout(() => { const s = inp.selectionStart; rerenderCard(0); const n = document.querySelector('[data-exq]'); n.focus(); n.setSelectionRange(s, s); }, 200); };
          el.querySelectorAll('[data-sort]').forEach(th => th.onclick = () => { const k = th.dataset.sort; if (ex.sort === k) ex.dir *= -1; else { ex.sort = k; ex.dir = k === 'title' || k === 'type' || k === 'g0' ? 1 : -1; } rerenderCard(0); });
          el.querySelectorAll('[data-pg]').forEach(b => b.onclick = () => { ex.page = Math.max(0, ex.page + +b.dataset.pg); rerenderCard(0); });
          el.querySelectorAll('[data-cmp]').forEach(b => b.onclick = e => { e.stopPropagation(); const id = +b.dataset.cmp; ex.cmp = ex.cmp.includes(id) ? ex.cmp.filter(x => x !== id) : [...ex.cmp, id].slice(-4); rerenderCard(0); rerenderCard(1); });
          return '';
        } },
      { t: 'Comparateur', sub: 'Jusqu\'à 4 films (⊕ dans le tableau). Percentiles par rapport à toute la sélection.', w: 2, h: 'tall',
        render(el, c, M) {
          if (!ex.cmp.length) ex.cmp = M.filter(money$).sort((a, b) => b.vote_count - a.vote_count).slice(0, 3).map(m => m.id);
          const films = ex.cmp.map(id => state.byId.get(id)).filter(Boolean);
          const ind = [['Budget', m => m.budget], ['Recettes', m => m.revenue], ['Rentabilité', m => m.roi], ['Note', m => m.vote_average], ['Votes', m => m.vote_count], ['Vues Wiki', m => m.popularity], ['Durée', m => m.runtime]];
          const dist = ind.map(([, f]) => M.map(f).filter(fin));
          const cols = [PAL.yellow, PAL.cyan, PAL.orange, PAL.violet];
          plot(el, films.map((m, i) => { const r = ind.map(([, f], j) => fin(f(m)) ? S.percentile(dist[j], f(m)) : 0); return { type: 'scatterpolar', name: `${m.title} (${m.year})`, r: [...r, r[0]], theta: [...ind.map(x => x[0]), ind[0][0]], fill: 'toself', fillcolor: hexA(cols[i], .1), line: { color: cols[i], width: 2 }, hovertemplate: '%{theta} : percentile %{r:.0f}<extra>' + esc(m.title) + '</extra>' }; }),
            { polar: { bgcolor: 'rgba(0,0,0,0)', radialaxis: { range: [0, 100], gridcolor: '#33191e', tickfont: { size: 8, color: PAL.dim }, linecolor: '#33191e' }, angularaxis: { gridcolor: '#33191e', tickfont: { size: 11.5, color: PAL.ink2 }, linecolor: '#3d2026' } } });
          return films.map((m, i) => `<span style="color:${cols[i]}">●</span> <b>${esc(m.title)}</b> : ${money(budget(m))} → ${money(revenue(m))}, note ${f2(m.vote_average, 1)}`).join('<br>');
        } },
    ]
  });

  // ---------------------------------------------------------------- 12  QUALITÉ
  D.push({
    key: 'quality', name: 'Sources & qualité', title: 'D\'où viennent les données.',
    q: 'Quelles sources, quelle couverture, quelles précautions ?',
    intro: 'Toutes les données sont réelles et publiques. La base centrale regroupe les films IMDb sortis entre 2000 et 2025 avec au moins 20 000 votes ; les autres sources y sont rattachées par l\'identifiant IMDb (Wikidata, Wikipédia, TweetAMovie) ou par le titre (Netflix).',
    kpis: M => [[nf(M.length), 'films dans la sélection', 1], [pct(M.filter(m => m.hasMoney).length / M.length), 'budget & recettes connus'],
      [pct(M.filter(m => m.popularity).length / M.length), 'avec article Wikipédia'], [pct(M.filter(m => m.netflix.length).length / M.length), 'vus ≥ 1 M h sur Netflix']],
    charts: [
      { t: 'Couverture par variable', sub: 'Part des films de la sélection pour lesquels l\'information est disponible.',
        render(el, c, M) {
          const F = [['Note & votes (IMDb)', m => m.vote_count], ['Genres (IMDb)', m => m.genres.length && m.genres[0] !== 'Autre'], ['Durée (IMDb)', m => m.runtime],
            ['Date de sortie (Wikidata)', m => m.release_date], ['Réalisateur (Wikidata)', m => m.director], ['Acteurs (Wikidata)', m => (m.cast || []).length],
            ['Langue (Wikidata)', m => m.original_language], ['Budget (Wikidata)', m => m.budget], ['Recettes (Wikidata)', m => m.revenue], ['Budget ET recettes', m => m.hasMoney],
            ['Franchise (Wikidata)', m => m.collection], ['Vues Wikipédia', m => m.popularity], ['Courbe autour de la sortie', m => m.social && m.social.timeline],
            ['Tweets (TweetAMovie)', m => m.social && m.social.tweets], ['Netflix ≥ 1 M h', m => m.netflix.length]];
          const v = F.map(([, f]) => M.filter(f).length / M.length);
          plot(el, [{ type: 'bar', orientation: 'h', y: F.map(x => x[0]), x: v, marker: { color: v.map(x => x < .3 ? PAL.orange : x < .7 ? PAL.yellow : PAL.cyan) }, text: v.map(x => pct(x)), textposition: 'outside', cliponaxis: false, textfont: { family: C.MONO, size: 10, color: PAL.ink2 }, hovertemplate: '%{y} : %{x:.1%}<extra></extra>' }],
            { xaxis: { tickformat: '.0%', range: [0, 1.15] }, yaxis: { autorange: 'reversed' }, margin: { l: 10, r: 20, t: 10, b: 30 } });
          return 'Les analyses financières ne portent que sur les films dont budget <b>et</b> recettes (USD) sont renseignés dans Wikidata : un biais vers les productions importantes et anglophones. La franchise, les tweets et Netflix ne concernent par nature qu\'une partie des films.';
        } },
      { t: 'Couverture financière par année', sub: 'Part des films avec budget & recettes connus.',
        render(el, c, M) {
          const ys = yearsOf(M), g = groupBy(M, m => m.year);
          plot(el, [{ x: ys, y: ys.map(y => { const a = g.get(y) || []; return a.filter(money$).length / (a.length || 1); }), mode: 'lines+markers', line: { color: PAL.yellow, width: 2 }, marker: { size: 5 }, hovertemplate: '%{x} : %{y:.0%}<extra></extra>' }],
            { yaxis: { tickformat: '.0%', range: [0, 1] } });
          return 'Les films les plus récents ont souvent des recettes incomplètes ou non encore saisies dans Wikidata.';
        } },
      { t: 'Distribution du nombre de votes IMDb', sub: 'Échelle log — seuil d\'inclusion : 20 000 votes.',
        render(el, c, M) {
          plot(el, [{ type: 'histogram', x: M.map(m => lg(m.vote_count)), nbinsx: 50, marker: { color: PAL.cyan, line: { color: PAL.bg, width: 1 } }, hovertemplate: '%{y} films<extra></extra>' }],
            { bargap: .02, xaxis: { title: { text: 'Votes IMDb' }, tickvals: [4.3, 4.5, 5, 5.5, 6, 6.5], ticktext: ['20k', '30k', '100k', '300k', '1M', '3M'] } });
          return 'Le seuil de 20 000 votes écarte les films confidentiels, dont la note serait peu fiable, mais biaise la base vers les films à large audience.';
        } },
      { t: 'Sources & méthodologie', sub: '', w: 2, html: true,
        render(el) {
          const src = (state.meta.sources || {}), cov = state.meta.coverage || {};
          el.innerHTML = `<div class="prose">
          <h3>Sources</h3><ul>
          <li><b>IMDb Non-Commercial Datasets</b> — <a href="https://datasets.imdbws.com/" target="_blank" rel="noopener">datasets.imdbws.com</a> (title.basics, title.ratings) : titre, année, durée, genres, note moyenne, nombre de votes. Usage personnel et non commercial.</li>
          <li><b>Wikidata</b> — <a href="https://query.wikidata.org/" target="_blank" rel="noopener">query.wikidata.org</a> (CC0), rattaché par l'identifiant IMDb (P345) : budget (P2130) et recettes (P2142) en dollars US, date de sortie (P577), réalisateur (P57), acteurs (P161), série (P179) / franchise (P8345), « basé sur » un jeu vidéo (P144), langue originale (P364).</li>
          <li><b>Wikipédia — API Wikimedia Pageviews</b> — <a href="https://wikimedia.org/api/rest_v1/" target="_blank" rel="noopener">wikimedia.org/api/rest_v1</a> : vues de l'article anglophone (utilisateurs humains), moyenne mensuelle sur ${esc(state.meta.pv_window || '12 mois')}, et vues hebdomadaires de 8 semaines avant à 12 semaines après la sortie (films sortis après août 2015).</li>
          <li><b>TweetAMovie</b> — <a href="https://data.mendeley.com/datasets/n46hbnzhpy" target="_blank" rel="noopener">Mendeley Data, DOI 10.17632/n46hbnzhpy.1</a> : tweets en anglais mentionnant des films, avec score de sentiment (${esc(state.meta.tweets_window || 'fin 2019')}).</li>
          <li><b>Netflix — What We Watched: A Netflix Engagement Report</b> — <a href="https://about.netflix.com/en/news/what-we-watched-a-netflix-engagement-report" target="_blank" rel="noopener">about.netflix.com</a> : heures vues par film, 5 semestres (2023-S2 → 2025-S2 ; le premier rapport, 2023-S1, ne sépare pas films et séries et a été écarté), films ≥ 1 M d'heures.</li>
          <li><b>Inflation</b> — indice CPI-U du U.S. Bureau of Labor Statistics, série <a href="https://fred.stlouisfed.org/series/CPIAUCNS" target="_blank" rel="noopener">CPIAUCNS</a> via FRED, moyennes annuelles.</li></ul>
          <p>Construction : <code>python scripts/build_real_data.py</code> (données générées le ${esc(state.meta.generated || '')}). ${cov.both != null ? `Couverture : ${nf(cov.both)} films avec budget et recettes, ${nf(cov.collection)} dans une franchise, ${nf(cov.vg)} adaptations de jeux vidéo.` : ''}</p>
          <h3>Rapprochements</h3><ul>
          <li>Wikidata, Wikipédia, TweetAMovie : par identifiant IMDb (exact).</li>
          <li>Netflix : par titre normalisé ; si Netflix indique une date de mise en ligne éloignée de plus d'un an de l'année IMDb, le titre est considéré comme un homonyme (production Netflix).</li>
          <li>Budget : médiane des valeurs Wikidata en USD ; recettes : valeur maximale en USD (le plus souvent les recettes mondiales).</li></ul>
          <h3>Méthodes (calculées en Python : <code>scripts/compute_analyses.py</code>)</h3><ul>
          <li><b>Exploration</b> (pandas, scipy) : nettoyage, describe, loi normale simulée, Shapiro-Wilk, corrélations de Pearson et de Spearman.</li>
          <li><b>Clustering</b> (scikit-learn) : StandardScaler, K-means, Gaussian Mixture, DBSCAN, silhouette, méthode du coude, ACP.</li>
          <li><b>Réseau</b> (networkx) : densité, transitivité, distances, comparaison avec un graphe aléatoire, centralités, Louvain ; export GraphML pour Gephi.</li>
          <li><b>Transformations</b> (scikit-learn, numpy) : ACP recodée et vérifiée, t-SNE, similarité cosinus → graphe.</li>
          <li><b>Tests du réseau</b> (networkx) : comparaison à 20 graphes aléatoires et à 10 graphes à degrés conservés (z-scores) ; centralité × succès (Spearman) ; profil des communautés (Kruskal-Wallis).</li>
          <li><b>Régression</b> (numpy) : modèle de référence par moindres carrés ordinaires, coefficients et p-values.</li>
          <li><b>Tests de groupes</b> (scipy) : Mann-Whitney pour comparer deux groupes de films, car les variables ne sont pas normales.</li>
          <li>Films similaires de la fiche : k plus proches voisins (scikit-learn NearestNeighbors).</li>
          <li>Dans le navigateur, seules restent les statistiques légères qui suivent les filtres (corrélations des légendes, test de Mann-Whitney, régression du laboratoire).</li></ul>
          <h3>Limites</h3><ul>
          <li>Les recettes ne sont pas des bénéfices ; le budget de production exclut le marketing et la distribution.</li>
          <li>Wikidata est collaboratif : budgets et recettes peuvent manquer, être arrondis ou ne couvrir qu'un marché.</li>
          <li>Les notes IMDb reflètent les utilisateurs qui votent sur IMDb, pas l'ensemble des spectateurs.</li>
          <li>Vues Wikipédia, tweets et heures Netflix mesurent des choses différentes : ne pas les additionner.</li>
          <li>Les tweets TweetAMovie datent de fin 2019 et non de la sortie de chaque film.</li>
          <li>Toutes les relations présentées sont des <b>associations</b>, pas des effets causaux.</li></ul>
          </div>`;
          return '';
        } },
    ]
  });
  D.forEach((d, i) => d.num = String(i + 1).padStart(2, '0'));

  // =====================================================================
  //  moteur d'affichage des dossiers
  // =====================================================================
  let cur = null;
  const ctrlVals = {};   // dossier.key + chart index + ctrl key -> valeur

  function ctrlValue(d, i, ct) {
    const id = `${d.key}.${i}.${ct.k}`, opts = typeof ct.opts === 'function' ? ct.opts() : ct.opts;
    if (ctrlVals[id] == null || !opts.some(o => o[0] === ctrlVals[id])) ctrlVals[id] = opts.length ? opts[0][0] : '';
    return ctrlVals[id];
  }
  const vals = (d, i) => Object.fromEntries((d.charts[i].ctrls || []).map(ct => [ct.k, ctrlValue(d, i, ct)]));

  function cardHTML(d, ch, i) {
    const ctrls = (ch.ctrls || []).map(ct => {
      const opts = typeof ct.opts === 'function' ? ct.opts() : ct.opts, v = ctrlValue(d, i, ct);
      return `<select data-ctrl="${ct.k}" data-card="${i}">${opts.map(o => `<option value="${esc(o[0])}" ${o[0] === v ? 'selected' : ''}>${esc(o[1])}</option>`).join('')}</select>`;
    }).join('');
    return `<article class="card ${ch.w === 2 ? 'w2' : ''}" id="card-${i}">
      <div class="card-h"><div><div class="card-n">${d.num}.${String(i + 1).padStart(2, '0')}</div><h3>${ch.t}</h3>${ch.sub ? `<p class="sub">${ch.sub}</p>` : ''}${ch.read ? `<p class="read"><b>Comment lire :</b> ${ch.read}</p>` : ''}</div><div class="ctrls">${ctrls}</div></div>
      <div class="${ch.html ? 'htmlbox' : 'chart ' + (ch.h || '')}" id="chart-${i}"></div>
      <div class="insight" id="ins-${i}" hidden></div></article>`;
  }

  function renderCard(d, i, M) {
    const ch = d.charts[i], el = document.getElementById('chart-' + i), ins = document.getElementById('ins-' + i);
    if (!el) return;
    let txt = '';
    try { txt = ch.render(el, vals(d, i), M) || ''; } catch (e) { console.error(e); txt = 'Graphique indisponible pour cette sélection (' + esc(e.message) + ').'; }
    ins.innerHTML = txt; ins.hidden = !txt;
  }
  function rerenderCard(i) { if (cur) renderCard(cur, i, state.M); }
  function rerenderAll() { if (cur) open(cur.key, true); }

  function kpisHTML(d, M) {
    let k = [];
    try { k = d.kpis ? d.kpis(M) : []; } catch (e) { console.error(e); }
    return k.length ? `<div class="d-kpis">${k.map(([v, l, a]) => `<div><b class="${a ? 'acc' : ''}">${v}</b><span>${l}</span></div>`).join('')}</div>` : '';
  }

  function open(key, keepScroll) {
    const d = D.find(x => x.key === key); if (!d) return;
    cur = d;
    const box = document.getElementById('dossier'), body = document.getElementById('dossier-body');
    const st = box.scrollTop;
    box.hidden = false;
    const M = state.M;
    body.innerHTML = `<div class="d-k">DOSSIER ${d.num} / ${String(D.length).padStart(2, '0')} · ${nf(M.length)} FILMS DANS LA SÉLECTION</div>
      <h1 class="d-title">${d.title}</h1><p class="d-q">${d.q}</p><p class="d-intro">${d.intro}</p>
      ${kpisHTML(d, M)}${d.verdict ? `<div class="d-verdict"><div class="d-verdict-k">Verdict</div><p>${d.verdict}</p>${d.caution !== false ? `<p class="d-caution"><b>Corrélation ≠ causalité.</b> ${d.caution || 'Ces résultats décrivent des <i>associations</i> observées dans les données, pas des liens de cause à effet : un troisième facteur (budget marketing, studio, date de sortie…) peut expliquer les deux variables à la fois.'}</p>` : ''}</div>` : ''}${d.warn ? `<div class="warn">${d.warn}</div>` : ''}
      <div class="cards">${d.charts.map((ch, i) => cardHTML(d, ch, i)).join('')}</div>`;
    body.querySelectorAll('select[data-ctrl]').forEach(s => s.onchange = () => {
      ctrlVals[`${d.key}.${s.dataset.card}.${s.dataset.ctrl}`] = s.value; renderCard(d, +s.dataset.card, state.M);
    });
    // rendu progressif (garde l'interface réactive)
    let i = 0;
    const step = () => { if (cur !== d) return; const t0 = performance.now(); while (i < d.charts.length && performance.now() - t0 < 40) renderCard(d, i++, M); if (i < d.charts.length) requestAnimationFrame(step); };
    step();
    box.scrollTop = keepScroll ? st : 0;
    C.emit('dossier', d.key);
  }
  function close() { cur = null; document.getElementById('dossier').hidden = true; C.emit('dossier', null); }

  // clics délégués : lignes de tableau -> carte
  document.addEventListener('click', e => {
    const tr = e.target.closest('#dossier tr[data-film]');
    if (tr && !e.target.closest('[data-cmp]')) { close(); C.emit('focus', +tr.dataset.film); return; }
    const ts = e.target.closest('#dossier tr[data-search]');
    if (ts) { close(); const s = document.getElementById('search'); s.value = ts.dataset.search; C.emit('search', ts.dataset.search); }
  });
  C.on('filter', () => { if (cur) open(cur.key, true); });

  window.C360Dossiers = { D, open, close, current: () => cur, renderChartInto: (key, i, el) => {
    const d = D.find(x => x.key === key); if (!d) return '';
    try { return d.charts[i].render(el, vals(d, i), state.M) || ''; } catch (e) { console.error(e); return ''; }
  } };
  // accès interne pour les cartes qui se re-rendent elles-mêmes
  function rerenderCardPublic(i) { rerenderCard(i); }
  window.C360Dossiers.rerenderCard = rerenderCardPublic;
})();
