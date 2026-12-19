/* CINÉMA 360 — état global, préparation des données, filtres, utilitaires */
(function () {
  const S = window.Stats;
  const RAW = (window.CINEMA_DATA || { meta: {}, movies: [] });
  const SOCIAL = (window.SOCIAL_DATA || { meta: {}, rows: [] });
  const NETFLIX = (window.NETFLIX_DATA || { meta: { periods: [] }, rows: [] });

  const CPI = { 1990: 130.7, 1991: 136.2, 1992: 140.3, 1993: 144.5, 1994: 148.2, 1995: 152.4, 1996: 156.9, 1997: 160.5,
    1998: 163.0, 1999: 166.6, 2000: 172.2, 2001: 177.1, 2002: 179.9, 2003: 184.0, 2004: 188.9, 2005: 195.3, 2006: 201.6,
    2007: 207.3, 2008: 215.3, 2009: 214.5, 2010: 218.1, 2011: 224.9, 2012: 229.6, 2013: 233.0, 2014: 236.7, 2015: 237.0,
    2016: 240.0, 2017: 245.1, 2018: 251.1, 2019: 255.7, 2020: 258.8, 2021: 271.0, 2022: 292.7, 2023: 304.7, 2024: 313.7, 2025: 322.0 };
  // indice officiel (data/cpi.js, FRED CPIAUCNS) ; table de secours approximative sinon
  const CPI_SRC = window.CPI_DATA && Object.keys(window.CPI_DATA).length ? window.CPI_DATA : CPI;
  const CPI_YEARS = Object.keys(CPI_SRC).map(Number).sort((a, b) => a - b);
  const CPI_LAST = CPI_YEARS[CPI_YEARS.length - 1];
  const cpi = y => CPI_SRC[Math.min(CPI_LAST, Math.max(CPI_YEARS[0], y))];

  // palette « salle de cinéma » : velours sombre, or, crème (les clés historiques sont conservées : yellow = or)
  const PAL = {
    yellow: '#e8b64c', cyan: '#5ec4b6', orange: '#ff8a3d', violet: '#b996ff',
    blue: '#6aa8ff', red: '#ff5468', green: '#9ad36a', sand: '#efe3c8',
    ink: '#f4ead5', ink2: '#d8cab3', muted: '#a48f88', dim: '#6d5755', line: '#2b1519', bg: '#120709', panel: '#1b0c10'
  };

  // familles de genres (8 groupes -> 8 couleurs fixes)
  const FAMILIES = [
    { key: 'action', label: 'Action / Aventure', color: PAL.yellow, genres: ['Action', 'Aventure', 'Guerre', 'Western'] },
    { key: 'scifi', label: 'SF / Fantastique', color: PAL.violet, genres: ['Science-Fiction', 'Fantastique'] },
    { key: 'thriller', label: 'Thriller / Crime', color: PAL.blue, genres: ['Thriller', 'Crime', 'Mystère'] },
    { key: 'horror', label: 'Horreur', color: PAL.red, genres: ['Horreur'] },
    { key: 'comedy', label: 'Comédie', color: PAL.orange, genres: ['Comédie', 'Musique'] },
    { key: 'drama', label: 'Drame / Romance', color: PAL.sand, genres: ['Drame', 'Romance', 'Histoire', 'Biographie'] },
    { key: 'family', label: 'Animation / Famille', color: PAL.green, genres: ['Animation', 'Familial'] },
    { key: 'other', label: 'Documentaire & autres', color: PAL.cyan, genres: ['Documentaire', 'Sport'] },
  ];
  const famOfGenre = g => (FAMILIES.find(f => f.genres.includes(g)) || FAMILIES[7]).key;
  // IMDb liste les genres par ordre alphabétique : la famille est choisie par priorité, pas par le 1er genre
  const FAM_PRIORITY = ['Animation', 'Documentaire', 'Horreur', 'Science-Fiction', 'Fantastique', 'Action', 'Aventure', 'Guerre', 'Western',
    'Familial', 'Thriller', 'Crime', 'Mystère', 'Comédie', 'Musique', 'Romance', 'Biographie', 'Histoire', 'Sport', 'Drame'];
  const mainGenre = gs => FAM_PRIORITY.find(g => gs.includes(g)) || gs[0];
  const FAM = Object.fromEntries(FAMILIES.map(f => [f.key, f]));

  const TYPES = [
    { key: 'Original', label: 'Films originaux', color: PAL.cyan, shape: 'circle' },
    { key: 'Franchise', label: 'Franchises & suites', color: PAL.yellow, shape: 'ring' },
    { key: 'Adaptation JV', label: 'Adaptations de jeux vidéo', color: PAL.orange, shape: 'diamond' },
  ];
  const TYP = Object.fromEntries(TYPES.map(t => [t.key, t]));
  const CLUSTER_COLORS = [PAL.yellow, PAL.cyan, PAL.orange, PAL.violet, PAL.green, PAL.blue, PAL.red, PAL.sand];

  // ---------- préparation ----------
  const socialById = new Map(SOCIAL.rows.map(r => [r.movie_id, r]));
  const all = RAW.movies.filter(m => m.year && m.title).map((m, i) => {
    const o = Object.assign({}, m);
    o.idx = i;
    o.genres = o.genres && o.genres.length ? o.genres : ['Autre'];
    o.g0 = mainGenre(o.genres);
    o.popularity = o.popularity > 0 ? o.popularity : null;
    o.fam = famOfGenre(o.g0);
    o.type = o.is_vg ? 'Adaptation JV' : (o.collection ? 'Franchise' : 'Original');
    o.date = o.release_date ? new Date(o.release_date) : new Date(o.year, 6, 1);
    o.month = o.date.getMonth() + 1;
    o.social = socialById.get(o.id) || null;
    o.hasMoney = !!(o.budget && o.revenue && o.budget >= 1e4 && o.revenue >= 1e3);
    o.roi = o.hasMoney ? o.revenue / o.budget : null;
    o.netflix = [];
    return o;
  });
  const byId = new Map(all.map(m => [m.id, m]));
  NETFLIX.rows.forEach(r => { const m = byId.get(r.movie_id); if (m) m.netflix.push(r); });

  const years = all.map(m => m.year);
  const Y0 = Math.min(...years), Y1 = Math.max(...years);

  const state = {
    meta: RAW.meta, social: SOCIAL, netflix: NETFLIX, all, byId,
    Y0, Y1,
    f: { y0: Y0, y1: Y1, type: 'all', fams: new Set(), minVotes: 0, moneyOnly: false, lang: 'all' },
    infl: false, colorBy: 'family', highlight: null, selected: null, search: '', names: false,
    M: all, clusters: null
  };

  const subs = {};
  const on = (ev, fn) => (subs[ev] = subs[ev] || []).push(fn);
  const emit = (ev, d) => (subs[ev] || []).forEach(fn => fn(d));

  function applyFilters() {
    const f = state.f;
    state.M = all.filter(m => m.year >= f.y0 && m.year <= f.y1 &&
      (f.type === 'all' || m.type === f.type) &&
      (!f.fams.size || f.fams.has(m.fam)) &&
      (m.vote_count || 0) >= f.minVotes &&
      (!f.moneyOnly || m.hasMoney) &&
      (f.lang === 'all' || (f.lang === 'en' ? m.original_language === 'en' : m.original_language !== 'en')));
    emit('filter', state.M);
  }

  // montants (avec option dollars constants 2025)
  const adj = (v, y) => v == null ? null : (state.infl ? v * cpi(2025) / cpi(y) : v);
  const budget = m => adj(m.budget, m.year);
  const revenue = m => adj(m.revenue, m.year);

  // ---------- formats ----------
  const nf = (v, d = 0) => v == null || isNaN(v) ? '—' : v.toLocaleString('fr-FR', { maximumFractionDigits: d, minimumFractionDigits: d });
  const money = v => {
    if (v == null || isNaN(v)) return '—';
    const a = Math.abs(v);
    if (a >= 1e9) return '$' + (v / 1e9).toFixed(2) + 'B';
    if (a >= 1e6) return '$' + (v / 1e6).toFixed(a >= 1e8 ? 0 : 1) + 'M';
    if (a >= 1e3) return '$' + (v / 1e3).toFixed(0) + 'K';
    return '$' + v.toFixed(0);
  };
  const big = v => v >= 1e9 ? (v / 1e9).toFixed(1).replace('.', ',') + ' Md' : v >= 1e6 ? (v / 1e6).toFixed(1).replace('.', ',') + ' M' : v >= 1e3 ? (v / 1e3).toFixed(0) + ' k' : nf(v);
  const pct = (v, d = 0) => v == null || isNaN(v) ? '—' : (v * 100).toFixed(d).replace('.', ',') + ' %';
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

  const colorOf = m => state.colorBy === 'type' ? TYP[m.type].color
    : state.colorBy === 'cluster' && state.clusters && state.clusters.byId.has(m.id) ? CLUSTER_COLORS[state.clusters.byId.get(m.id)]
      : state.colorBy === 'cluster' ? PAL.dim : FAM[m.fam].color;

  // groupage générique
  const groupBy = (arr, fn) => { const g = new Map(); arr.forEach(x => { const k = fn(x); if (!g.has(k)) g.set(k, []); g.get(k).push(x); }); return g; };
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

  // ---------- Plotly : thème commun ----------
  const FONT = '"DM Sans", "Helvetica Neue", Arial, sans-serif';
  const MONO = '"DM Mono", ui-monospace, Consolas, monospace';
  const axis = o => Object.assign({
    gridcolor: '#2a1519', linecolor: '#3d2026', zerolinecolor: '#4a2a2e', tickfont: { family: MONO, size: 10, color: PAL.muted },
    title: { font: { family: MONO, size: 10, color: PAL.muted } }, automargin: true
  }, o || {});
  function layout(l) {
    l = l || {};
    const base = {
      paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
      font: { family: FONT, color: PAL.ink2, size: 12 },
      margin: { l: 50, r: 14, t: 10, b: 40 },
      hoverlabel: { bgcolor: '#1b0c10', bordercolor: '#8a6a3a', font: { family: FONT, color: PAL.ink, size: 12 } },
      legend: { orientation: 'h', x: 0, y: 1.1, font: { family: MONO, size: 10, color: PAL.ink2 }, bgcolor: 'rgba(0,0,0,0)' },
      colorway: [PAL.yellow, PAL.cyan, PAL.orange, PAL.violet, PAL.green, PAL.blue, PAL.red, PAL.sand],
      bargap: 0.25
    };
    const out = Object.assign(base, l);
    Object.keys(out).forEach(k => { if (/^[xy]axis\d*$/.test(k) || k === 'xaxis' || k === 'yaxis') out[k] = axis(out[k]); });
    if (!out.xaxis) out.xaxis = axis(); if (!out.yaxis) out.yaxis = axis();
    return out;
  }
  const CONFIG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d'],
    toImageButtonOptions: { format: 'png', scale: 2, filename: 'cinema360' } };
  function plot(el, traces, l) {
    const node = typeof el === 'string' ? document.getElementById(el) : el;
    if (!node || !window.Plotly) return;
    Plotly.react(node, traces, layout(l), CONFIG);
  }

  // export CSV des films filtrés
  function exportCSV() {
    const cols = ['imdb_id', 'title', 'original_title', 'year', 'release_date', 'runtime', 'budget', 'revenue', 'vote_average', 'vote_count',
      'popularity', 'genres', 'director', 'cast', 'collection', 'is_vg', 'vg_source', 'type', 'original_language', 'wiki'];
    const q = v => { v = Array.isArray(v) ? v.join('|') : v ?? ''; v = String(v); return /[",;\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    const csv = [cols.join(','), ...state.M.map(m => cols.map(c => q(m[c])).join(','))].join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' }));
    a.download = 'cinema360_films_filtres.csv'; a.click();
  }

  // nom lisible d'un cluster à partir de son centroïde (z-scores par clé de variable)
  const DESC = { lb: ['Gros budgets', 'Petits budgets'], lr: ['Gros succès', 'Faibles recettes'], roi: ['Très rentables', 'Déficitaires'],
    note: ['Bien notés', 'Mal notés'], lv: ['Très votés', 'Confidentiels'], lp: ['Populaires', 'Peu consultés'], rt: ['Films longs', 'Films courts'], yr: ['Récents', 'Anciens'] };
  function nameClusters(centroids, keys) {
    const names = centroids.map(c => {
      const d = keys.map((k, j) => [k, c[j]]).filter(([k, v]) => DESC[k] && Math.abs(v) > 0.35).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 2);
      if (!d.length) return 'Profil moyen';
      return d.map(([k, v], i) => { const s = DESC[k][v > 0 ? 0 : 1]; return i ? s.toLowerCase() : s; }).join(' · ');
    });
    return names.map((n, i) => names.indexOf(n) !== i ? `${n} (${i + 1})` : n);
  }

  const lgPop = m => m.popularity ? Math.log10(m.popularity) : null;
  const links = m => `<a href="https://www.imdb.com/title/${esc(m.imdb_id)}/" target="_blank" rel="noopener">IMDb ↗</a>` +
    (m.wiki ? ` · <a href="https://en.wikipedia.org/wiki/${encodeURIComponent(m.wiki)}" target="_blank" rel="noopener">Wikipédia ↗</a>` : '');

  window.C360 = { lgPop, links, mainGenre, nameClusters, S, state, on, emit, applyFilters, PAL, FAMILIES, FAM, TYPES, TYP, CLUSTER_COLORS, famOfGenre,
    budget, revenue, cpi, nf, money, big, pct, esc, colorOf, groupBy, range, plot, layout, axis, FONT, MONO, exportCSV };
})();
