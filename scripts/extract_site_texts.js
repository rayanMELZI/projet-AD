// Extrait les textes des dossiers du site (titres, questions, introductions, verdicts, aides « Comment lire »)
// pour la version Dash : node scripts/extract_site_texts.js . dashboard/site_dash/site_texts.json
const fs = require('fs'), vm = require('vm'), path = require('path');
const root = process.argv[2];
const ctx = { console, Math, Date, JSON, Map, Set, Array, Object, Number, String, isFinite, isNaN, parseInt, parseFloat, setTimeout: () => 0, clearTimeout: () => 0, Intl };
ctx.window = ctx; ctx.document = { querySelector: () => null, querySelectorAll: () => [], getElementById: () => null, addEventListener: () => 0, createElement: () => ({}) };
ctx.location = { hash: '' }; ctx.addEventListener = () => 0; ctx.history = { replaceState: () => 0 };
vm.createContext(ctx);
for (const f of ['data/movies.js', 'data/social.js', 'data/netflix.js', 'data/cpi.js', 'data/analyses.js', 'site/js/stats.js', 'site/js/core.js', 'site/js/dossiers.js', 'site/js/methodes.js', 'site/js/verdicts.js'])
  vm.runInContext(fs.readFileSync(path.join(root, f), 'utf8'), ctx, { filename: f });
const ACTS = vm.runInContext(fs.readFileSync(path.join(root, 'site/js/ui.js'), 'utf8').match(/const ACTS = (\[[\s\S]*?\n  \]);/)[1], ctx);
const out = ctx.C360Dossiers.D.map(d => ({ key: d.key, name: d.name, title: d.title, q: d.q, intro: d.intro, warn: d.warn || null,
  verdict: d.verdict || null, caution: d.caution === undefined ? null : d.caution,
  charts: d.charts.map(c => ({ t: c.t, sub: c.sub || '', w: c.w || 1, tall: c.h === 'tall', html: !!c.html, read: c.read || null,
    ctrls: (c.ctrls || []).map(k => ({ k: k.k, opts: typeof k.opts === 'function' ? null : k.opts })) })) }));
fs.writeFileSync(process.argv[3], JSON.stringify({ acts: ACTS, dossiers: out }, null, 1));
console.log(out.length, 'dossiers,', out.reduce((s, d) => s + d.charts.length, 0), 'graphiques');
