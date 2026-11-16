/* CINÉMA 360 — interface : panneaux, recherche, filtres, fiche film, mode présentation */
(function () {
  const C = window.C360, MAP = window.C360Map, DOS = window.C360Dossiers;
  const { S, state, on, emit, PAL, FAMILIES, FAM, TYPES, TYP, CLUSTER_COLORS, budget, revenue, nf, money, big, pct, esc, groupBy, range, plot } = C;
  const $ = s => document.querySelector(s);
  const f2 = (v, d = 1) => v != null && isFinite(v) ? v.toFixed(d).replace('.', ',') : '—';

  // ---------------- colonne gauche : dossiers ----------------
  function renderFiles() {
    const hot = new Set(['gaming', 'social', 'streaming', 'profiles']);
    $('#files').innerHTML = DOS.D.map((d, i) => {
      const off = [0, 64, 18, 82, 36, 6, 70, 26, 58, 12, 44, 30][i % 12];
      return `<li class="file ${hot.has(d.key) ? 'hot' : ''}" data-key="${d.key}"><button style="${i % 2 ? 'right' : 'left'}:${off % 60}px" data-open="${d.key}"><i>${d.num}</i>${d.name}</button></li>`;
    }).join('');
    $('#files').querySelectorAll('[data-open]').forEach(b => b.onclick = () => DOS.open(b.dataset.open));
  }
  on('dossier', key => {
    document.querySelectorAll('.file').forEach(f => f.classList.toggle('open', f.dataset.key === key));
    document.querySelectorAll('.topnav button').forEach(b => b.classList.toggle('on', key ? (b.dataset.nav === 'about' ? key === 'quality' : b.dataset.nav === 'index' && key === '__index') : b.dataset.nav === 'map'));
  });

  // ---------------- onglets ----------------
  document.querySelectorAll('.tab').forEach(t => t.onclick = () => {
    document.querySelectorAll('.tab').forEach(x => x.classList.toggle('on', x === t));
    $('#pane-files').hidden = t.dataset.tab !== 'files'; $('#pane-filters').hidden = t.dataset.tab !== 'filters';
  });

  // ---------------- filtres ----------------
  function seg(el, opts, get, set) {
    el.innerHTML = opts.map(([v, l]) => `<button data-v="${v}">${l}</button>`).join('');
    const sync = () => el.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === String(get())));
    el.querySelectorAll('button').forEach(b => b.onclick = () => { set(b.dataset.v); sync(); });
    sync(); return sync;
  }
  let syncType, syncLang, syncColor;
  function initFilters() {
    const f = state.f, y0 = $('#y0'), y1 = $('#y1');
    [y0, y1].forEach(s => { s.min = state.Y0; s.max = state.Y1; s.step = 1; });
    y0.value = f.y0; y1.value = f.y1;
    const yo = () => $('#year-out').textContent = `${f.y0} – ${f.y1}`;
    let t;
    const deb = () => { clearTimeout(t); t = setTimeout(() => C.applyFilters(), 180); };
    y0.oninput = () => { f.y0 = Math.min(+y0.value, f.y1); y0.value = f.y0; yo(); deb(); };
    y1.oninput = () => { f.y1 = Math.max(+y1.value, f.y0); y1.value = f.y1; yo(); deb(); };
    yo();
    syncType = seg($('#f-type'), [['all', 'Tous'], ['Original', 'Orig.'], ['Franchise', 'Franch.'], ['Adaptation JV', 'Jeu vidéo']], () => f.type, v => { f.type = v; C.applyFilters(); });
    syncLang = seg($('#f-lang'), [['all', 'Toutes'], ['en', 'Anglais'], ['other', 'Autres']], () => f.lang, v => { f.lang = v; C.applyFilters(); });
    const fams = $('#f-fams');
    fams.innerHTML = FAMILIES.map(x => `<button class="chip" data-f="${x.key}"><i style="background:${x.color}"></i>${x.label}</button>`).join('');
    fams.querySelectorAll('.chip').forEach(b => b.onclick = () => { const k = b.dataset.f; f.fams.has(k) ? f.fams.delete(k) : f.fams.add(k); b.classList.toggle('on', f.fams.has(k)); C.applyFilters(); });
    const v = $('#f-votes'); v.oninput = () => { f.minVotes = +v.value; $('#votes-out').textContent = nf(f.minVotes); deb(); };
    $('#votes-out').textContent = '0';
    $('#f-money').onchange = e => { f.moneyOnly = e.target.checked; C.applyFilters(); };
    $('#f-infl').onchange = e => { state.infl = e.target.checked; C.applyFilters(); };
    $('#f-export').onclick = C.exportCSV;
    $('#f-reset').onclick = () => {
      Object.assign(f, { y0: state.Y0, y1: state.Y1, type: 'all', minVotes: 0, moneyOnly: false, lang: 'all' }); f.fams.clear(); state.infl = false;
      y0.value = f.y0; y1.value = f.y1; v.value = 0; $('#votes-out').textContent = '0'; $('#f-money').checked = false; $('#f-infl').checked = false;
      fams.querySelectorAll('.chip').forEach(b => b.classList.remove('on')); syncType(); syncLang(); yo(); C.applyFilters();
    };
  }
  function badge() {
    const f = state.f, n = (f.y0 !== state.Y0 || f.y1 !== state.Y1) + (f.type !== 'all') + (f.fams.size > 0) + (f.minVotes > 0) + f.moneyOnly + (f.lang !== 'all') + state.infl;
    $('#filter-badge').textContent = n ? `· ${n}` : '';
  }

  // ---------------- légende / couleur ----------------
  function initColor() {
    syncColor = seg($('#colorby'), [['family', 'Genre'], ['type', 'Type'], ['cluster', 'Cluster']], () => state.colorBy, v => {
      if (v === 'cluster' && !state.clusters) MAP.computeClusters();
      state.colorBy = v; state.highlight = null; emit('color'); renderLegend();
    });
  }
  on('colorUI', () => { syncColor && syncColor(); renderLegend(); });
  function renderLegend() {
    const groups = MAP.groupList();
    const key = m => state.colorBy === 'type' ? m.type : state.colorBy === 'cluster' ? (state.clusters && state.clusters.byId.has(m.id) ? 'c' + state.clusters.byId.get(m.id) : '') : m.fam;
    const cnt = d3.rollup(state.M, v => v.length, key);
    const ul = $('#legend');
    ul.innerHTML = groups.map(g => `<li data-k="${g.key}" class="${state.highlight && state.highlight.key === g.key ? 'on' : ''}"><i style="background:${g.color}"></i>${esc(g.label)}<span>${nf(cnt.get(g.key) || 0)}</span></li>`).join('');
    ul.classList.toggle('has-on', !!state.highlight);
    ul.querySelectorAll('li').forEach(li => li.onclick = () => {
      const k = li.dataset.k;
      state.highlight = state.highlight && state.highlight.key === k ? null : { kind: state.colorBy === 'type' ? 'type' : 'fam', key: k };
      renderLegend(); emit('redraw');
    });
  }

  // ---------------- colonne droite : vue d'ensemble ----------------
  function overview() {
    const M = state.M, mm = M.filter(m => m.hasMoney), tot = S.sum(mm.map(revenue));
    const famRev = FAMILIES.map(f => ({ f, v: S.sum(mm.filter(m => m.fam === f.key).map(revenue)) })).sort((a, b) => b.v - a.v);
    const nFr = M.filter(m => m.type === 'Franchise').length, nVg = M.filter(m => m.is_vg).length;
    const lede = FAMILIES.map(f => `<em style="color:${f.color}">${f.label.toLowerCase()}</em>`).join(', ');
    $('#right').innerHTML = `
      <div class="r-head"><span class="kicker">INDEX / VUE D'ENSEMBLE</span><span class="kicker">IMDb · WIKIDATA · ${esc(state.meta.generated || '')}</span></div>
      <h1 class="r-title">Le box-office, cartographié.</h1>
      <p class="r-q">Qu'est-ce qui fait le succès d'un film à l'ère des franchises, des réseaux sociaux et du streaming ?</p>
      <div class="kpis"><div class="kpi"><b>${nf(M.length)}</b><span>films</span></div><div class="kpi"><b>${nf(nFr)}</b><span>franchises</span></div><div class="kpi"><b>${nf(nVg)}</b><span>jeux vidéo</span></div></div>
      <div class="hero"><b>${money(tot)}</b><span>recettes cumulées${state.infl ? ' ($ 2025)' : ''},<br>${state.f.y0} – ${state.f.y1}</span></div>
      <div class="stackbar">${famRev.map(r => `<i style="flex:${r.v};background:${r.f.color}" title="${r.f.label}"></i>`).join('')}</div>
      <ul class="flows">${famRev.map(r => `<li data-fam="${r.f.key}"><i style="background:${r.f.color}"></i><span>${r.f.label} <small style="color:var(--dim)">· ${pct(r.v / (tot || 1))}</small></span><b>${money(r.v)}</b></li>`).join('')}</ul>
      <p class="r-small">Recettes mondiales des ${nf(mm.length)} films dont budget et recettes sont connus (${pct(mm.length / (M.length || 1))} de la sélection), par famille de genre principal. Les recettes ne sont pas des bénéfices.</p>
      <div class="sec"><div class="lh">SORTIES PAR AN ET PAR TYPE</div><div class="spark" id="spark"></div></div>
      <p class="r-lede">Chaque point de la carte est un film, coloré par famille de genre : ${lede}. Cercle plein = film original, anneau = franchise, losange = adaptation de jeu vidéo ; taille = nombre de votes IMDb.</p>
      <div class="sec"><div class="lh">POUR COMMENCER</div><ul class="sim">
        ${[['boxoffice', 'Un gros budget garantit-il le succès ?'], ['popularity', 'Populaire = bien noté ?'], ['gaming', 'Les adaptations de jeux vidéo réussissent-elles ?'], ['social', 'Le buzz fait-il le succès ?'], ['streaming', 'Le streaming a-t-il changé nos habitudes ?']]
          .map(([k, q]) => `<li><button data-open="${k}">${q}<small>→</small></button></li>`).join('')}</ul></div>`;
    $('#right').querySelectorAll('[data-fam]').forEach(li => li.onclick = () => {
      if (state.colorBy !== 'family') { state.colorBy = 'family'; syncColor(); emit('color'); }
      state.highlight = state.highlight && state.highlight.key === li.dataset.fam ? null : { kind: 'fam', key: li.dataset.fam }; renderLegend(); emit('redraw');
    });
    $('#right').querySelectorAll('[data-open]').forEach(b => b.onclick = () => DOS.open(b.dataset.open));
    const ys = range(state.f.y0, state.f.y1), g = groupBy(M, m => m.year);
    plot('spark', TYPES.map(t => ({ type: 'bar', x: ys, y: ys.map(y => (g.get(y) || []).filter(m => m.type === t.key).length), name: t.label, marker: { color: t.color }, hovertemplate: `%{x} · %{y} ${t.key.toLowerCase()}<extra></extra>` })),
      { barmode: 'stack', showlegend: false, margin: { l: 28, r: 4, t: 4, b: 20 }, bargap: .15, xaxis: { tickfont: { size: 9 } }, yaxis: { tickfont: { size: 9 } } });
  }

  // ---------------- fiche film ----------------
  const SIMF = [m => m.vote_average, m => Math.log10(m.vote_count + 1), m => Math.log10(m.popularity || 300), m => m.year, m => m.runtime || 110];
  let simZ = null;
  function similar(m, k = 6) {
    if (!simZ) simZ = S.standardize(state.all.map(x => SIMF.map(f => f(x)))).Z;
    const zi = simZ[m.idx];
    return state.all.map((x, j) => {
      let d = 0; for (let a = 0; a < zi.length; a++) d += (simZ[j][a] - zi[a]) ** 2;
      const shared = x.genres.filter(g => m.genres.includes(g)).length;
      return [x, d - shared * 0.8 - (x.collection && x.collection === m.collection ? 3 : 0) - (x.director === m.director ? 1 : 0)];
    }).filter(([x]) => x !== m).sort((a, b) => a[1] - b[1]).slice(0, k).map(x => x[0]);
  }
  function filmCard(m) {
    const peers = state.all.filter(x => x.fam === m.fam);
    const pr = (f, v) => { const a = peers.map(f).filter(x => x != null && isFinite(x)); return v == null || !isFinite(v) ? null : S.percentile(a, v); };
    const bars = [['Budget', m.budget, x => x.budget], ['Recettes', m.revenue, x => x.revenue], ['Rentabilité', m.roi, x => x.roi], ['Note', m.vote_average, x => x.vote_average], ['Votes IMDb', m.vote_count, x => x.vote_count], ['Vues Wikipédia', m.popularity, x => x.popularity]]
      .map(([l, v, f]) => { const p = pr(f, v); return `<div class="pctbar"><span>${l}</span><div class="tr"><i style="width:${p || 0}%"></i></div><em>${p == null ? '—' : Math.round(p)}</em></div>`; }).join('');
    const sims = similar(m);
    const t = TYP[m.type];
    $('#right').innerHTML = `
      <div class="r-head"><button class="film-back" id="film-back">← VUE D'ENSEMBLE</button><span class="kicker">FICHE FILM · ${m.id}</span></div>
      <div class="film-type" style="color:${t.color}"><i style="background:${t.color}"></i>${t.label}${m.collection ? ' · ' + esc(m.collection) : ''}</div>
      <h1 class="r-title" style="font-size:32px;margin-top:10px">${esc(m.title)}</h1>
      <div class="film-meta">${m.year} · ${esc(m.genres.join(', '))}${m.runtime ? ' · ' + m.runtime + ' min' : ''} · ${esc((m.original_language || '').toUpperCase())}<br>
        Réalisation <b>${esc(m.director || '—')}</b><br>Avec <b>${esc((m.cast || []).join(', ') || '—')}</b></div>
      <div class="grid2"><div><span>Budget</span><b>${money(budget(m))}</b></div><div><span>Recettes</span><b>${money(revenue(m))}</b></div>
        <div><span>Rentabilité</span><b style="color:${m.roi >= 2.5 ? 'var(--accent)' : m.roi && m.roi < 1 ? 'var(--orange)' : 'inherit'}">${m.roi ? '×' + f2(m.roi, 2) : '—'}</b></div>
        <div><span>Note IMDb</span><b>${f2(m.vote_average)}</b></div><div><span>Votes IMDb</span><b>${nf(m.vote_count)}</b></div><div><span>Vues Wiki / mois</span><b>${m.popularity ? nf(m.popularity) : '—'}</b></div></div>
      <div class="film-meta">${C.links(m)}${m.release_date ? ' · sortie le ' + esc(m.release_date) : ''}</div>
      <div class="sec"><div class="lh">PERCENTILE DANS SA FAMILLE (${FAM[m.fam].label.toUpperCase()})</div>${bars}</div>
      ${m.social && m.social.timeline ? `<div class="sec"><div class="lh">VUES WIKIPÉDIA AUTOUR DE LA SORTIE (SEMAINES)</div><div class="spark" id="film-buzz"></div></div>` : ''}
      ${m.social && m.social.tweets ? `<div class="sec"><div class="lh">TWEETAMOVIE (FIN 2019)</div><div class="film-meta">${nf(m.social.tweets)} tweets · ${nf(m.social.favorites)} favoris · sentiment moyen ${f2(m.social.sentiment, 2)} · ${pct(m.social.pos_share)} positifs</div></div>` : ''}
      ${m.netflix.length ? `<div class="sec"><div class="lh">NETFLIX · HEURES VUES PAR SEMESTRE</div><div class="spark" id="film-nf"></div></div>` : ''}
      ${m.vg_source ? `<div class="sec"><div class="lh">ADAPTÉ DU JEU VIDÉO</div><div class="chips"><span class="chip">${esc(m.vg_source)}</span></div></div>` : ''}
      <div class="sec"><div class="lh">FILMS SIMILAIRES (k-NN)</div><ul class="sim">${sims.map(s => `<li><button data-film="${s.id}">${esc(s.title)}<small>${s.year} · ${f2(s.vote_average)}</small></button></li>`).join('')}</ul></div>`;
    $('#film-back').onclick = () => { state.selected = null; emit('select', null); emit('redraw'); };
    $('#right').querySelectorAll('[data-film]').forEach(b => b.onclick = () => emit('focus', +b.dataset.film));
    if (m.social && m.social.timeline) plot('film-buzz', [{ type: 'bar', x: range(-8, 12), y: m.social.timeline, marker: { color: range(-8, 12).map(w => w === 0 ? PAL.yellow : w < 0 ? PAL.violet : PAL.cyan) }, hovertemplate: 'S%{x} : %{y:,} vues<extra></extra>' }],
      { margin: { l: 34, r: 4, t: 4, b: 20 }, xaxis: { tickfont: { size: 9 } }, yaxis: { tickfont: { size: 9 } } });
    if (m.netflix.length) { const r = [...m.netflix].sort((a, b) => a.period.localeCompare(b.period)); plot('film-nf', [{ type: 'bar', x: r.map(x => x.period), y: r.map(x => x.hours), marker: { color: PAL.orange }, hovertemplate: '%{x} : %{y:.3s} h<extra></extra>' }], { margin: { l: 34, r: 4, t: 4, b: 20 }, xaxis: { tickfont: { size: 9 } }, yaxis: { tickfont: { size: 9 } } }); }
  }
  on('select', m => { if (m) filmCard(m); else overview(); });

  // ---------------- recherche ----------------
  function initSearch() {
    const inp = $('#search'), box = $('#search-results');
    let act = -1, items = [];
    const run = () => {
      const q = inp.value.trim().toLowerCase(); emit('search', q);
      if (q.length < 2) { box.hidden = true; return; }
      const films = state.all.filter(m => m.title.toLowerCase().includes(q)).sort((a, b) => b.vote_count - a.vote_count).slice(0, 8).map(m => ({ kind: 'film', m, l: m.title, s: m.year + ' · ' + m.type }));
      const ppl = new Map();
      state.all.forEach(m => [[m.director, 'réalisateur'], ...(m.cast || []).map(c => [c, 'acteur']), [m.collection, 'franchise']].forEach(([p, k]) => { if (p && p.toLowerCase().includes(q)) { const e = ppl.get(p) || { l: p, s: k, n: 0 }; e.n++; ppl.set(p, e); } }));
      const others = [...ppl.values()].sort((a, b) => b.n - a.n).slice(0, 5).map(e => ({ kind: 'q', l: e.l, s: `${e.s} · ${e.n} films` }));
      items = [...films, ...others]; act = -1;
      box.innerHTML = items.length ? items.map((it, i) => `<button data-i="${i}">${esc(it.l)}<small>${esc(it.s)}</small></button>`).join('') : '<button disabled>Aucun résultat</button>';
      box.hidden = false;
      box.querySelectorAll('[data-i]').forEach(b => b.onmousedown = e => { e.preventDefault(); pick(+b.dataset.i); });
    };
    const pick = i => {
      const it = items[i]; if (!it) return; box.hidden = true;
      if (it.kind === 'film') { inp.value = ''; emit('search', ''); DOS.close(); emit('focus', it.m.id); }
      else { inp.value = it.l; emit('search', it.l.toLowerCase()); DOS.close(); }
    };
    inp.oninput = run;
    inp.onkeydown = e => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); act = (act + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; box.querySelectorAll('[data-i]').forEach((b, i) => b.classList.toggle('act', i === act)); }
      if (e.key === 'Enter') pick(act >= 0 ? act : 0);
      if (e.key === 'Escape') { inp.value = ''; run(); inp.blur(); }
    };
    inp.onblur = () => setTimeout(() => box.hidden = true, 120);
    document.addEventListener('keydown', e => { if (e.key === '/' && document.activeElement !== inp && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); inp.focus(); } });
  }

  // ---------------- index des dossiers ----------------
  function openIndex() {
    const box = $('#dossier'), body = $('#dossier-body');
    DOS.close(); box.hidden = false;
    body.innerHTML = `<div class="d-k">INDEX · ${DOS.D.length} DOSSIERS · ${nf(state.M.length)} FILMS</div><h1 class="d-title">CINÉMA 360</h1>
      <p class="d-q">Le succès des films à l'ère du numérique.</p>
      <p class="d-intro">Une base centrale de films IMDb, enrichie par Wikidata (budget, recettes, franchises, adaptations de jeux vidéo), Wikipédia (attention en ligne), TweetAMovie (tweets) et les rapports d'engagement Netflix (streaming). Chaque dossier répond à une question ; la carte permet d'explorer les films un par un.</p>
      <div class="index-grid">${DOS.D.map(d => `<button class="index-card" data-open="${d.key}"><span class="d-k">DOSSIER ${d.num} · ${d.charts.length} ANALYSES</span><h4>${d.name}</h4><span class="q">${d.q}</span></button>`).join('')}</div>`;
    body.querySelectorAll('[data-open]').forEach(b => b.onclick = () => DOS.open(b.dataset.open));
    emit('dossier', '__index');
  }

  // ---------------- navigation ----------------
  function initNav() {
    document.querySelectorAll('.topnav button').forEach(b => b.onclick = () => {
      const n = b.dataset.nav;
      if (n === 'map') DOS.close(); else if (n === 'index') openIndex(); else if (n === 'about') DOS.open('quality'); else if (n === 'present') Present.open();
    });
    $('#dossier-close').onclick = () => DOS.close();
    const step = d => { const c = DOS.current(), i = c ? DOS.D.indexOf(c) : -1; DOS.open(DOS.D[(i + d + DOS.D.length) % DOS.D.length].key); };
    $('#dossier-prev').onclick = () => step(-1); $('#dossier-next').onclick = () => step(1);
    $('#open-present').onclick = () => Present.open();
    $('#names').onclick = e => { state.names = !state.names; e.target.textContent = state.names ? 'ON' : 'OFF'; emit('redraw'); };
    document.addEventListener('keydown', e => {
      if (!$('#present').hidden || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
      if (e.key === 'Escape') { if (!$('#dossier').hidden) DOS.close(); else if (state.selected) { state.selected = null; emit('select', null); emit('redraw'); } }
      const n = +e.key; if (n >= 1 && n <= MAP.VIEWS.length && $('#dossier').hidden) MAP.setView(MAP.VIEWS[n - 1].key);
    });
  }

  // ---------------- mode présentation ----------------
  const Present = (() => {
    const slides = [
      { cover: true },
      { d: 'boxoffice', c: 0, h: 'Le budget ne fait pas tout.' },
      { d: 'boxoffice', c: 1, h: 'Une loterie très asymétrique.' },
      { d: 'boxoffice', c: 4, h: 'Ce qui va ensemble.' },
      { d: 'genres', c: 1, h: 'Le paysage des genres bouge.' },
      { d: 'popularity', c: 0, h: 'Populaire ≠ apprécié.' },
      { d: 'franchises', c: 0, h: 'L\'ère des franchises.' },
      { d: 'franchises', c: 3, h: 'Les suites s\'essoufflent-elles ?' },
      { d: 'gaming', c: 0, h: 'Les adaptations de jeux vidéo.' },
      { d: 'gaming', c: 1, h: 'Game over… ou nouveau niveau ?' },
      { d: 'social', c: 0, h: 'Le buzz et le box-office.' },
      { d: 'social', c: 2, h: 'Le bouche-à-oreille.' },
      { d: 'streaming', c: 3, h: 'Le temps long du streaming.' },
      { d: 'streaming', c: 5, h: 'Deux succès différents.' },
      { d: 'profiles', c: 1, h: 'Des familles de films.' },
      { d: 'regression', c: 1, h: 'Modéliser le succès.' },
      { end: true },
    ];
    let i = 0;
    function render() {
      const s = slides[i], box = $('#p-slide');
      box.className = s.cover || s.end ? 'cover' : '';
      $('#p-count').textContent = `${String(i + 1).padStart(2, '0')} / ${slides.length}`;
      $('#p-dots').innerHTML = slides.map((_, k) => `<button class="${k === i ? 'on' : ''}" data-k="${k}" aria-label="Diapositive ${k + 1}"></button>`).join('');
      $('#p-dots').querySelectorAll('button').forEach(b => b.onclick = () => { i = +b.dataset.k; render(); });
      if (s.cover) {
        const M = state.M;
        box.innerHTML = `<div><div class="kicker">PROJET D'ANALYSE DE DONNÉES · ${state.f.y0}–${state.f.y1}</div><h1>CINÉMA<b>·</b>360</h1>
          <p>Le succès des films à l'ère du numérique</p><div class="kpis" style="max-width:640px;margin:30px auto 0;text-align:left">
          <div class="kpi"><b>${nf(M.length)}</b><span>films</span></div><div class="kpi"><b>${DOS.D.length}</b><span>dossiers</span></div><div class="kpi"><b>6</b><span>sources réelles</span></div></div></div>`;
        return;
      }
      if (s.end) {
        const M = state.M, mm = M.filter(m => m.hasMoney);
        const rs = S.spearman(mm.map(budget), mm.map(revenue)), rp = S.spearman(M.filter(m => m.popularity).map(m => m.popularity), M.filter(m => m.popularity).map(m => m.vote_average));
        const frs = S.sum(mm.filter(m => m.collection).map(revenue)) / S.sum(mm.map(revenue));
        box.innerHTML = `<div style="max-width:980px;text-align:left"><div class="kicker">CONCLUSIONS</div><h1 style="font-size:64px">Ce qu'il faut retenir.</h1>
          <ul class="prose" style="font-size:19px;line-height:1.7;max-width:none">
          <li>Budget et recettes sont fortement associés (ρ = ${f2(rs, 2)}), mais la <b>rentabilité</b> est très dispersée.</li>
          <li>L'attention en ligne (vues Wikipédia) et la note IMDb : ρ = ${f2(rp, 2)}.</li>
          <li>Les franchises captent <b style="color:var(--accent)">${pct(frs)}</b> des recettes.</li>
          <li>Adaptations de jeux vidéo : ${nf(M.filter(m => m.is_vg).length)} films, note médiane ${f2(S.median(M.filter(m => m.is_vg).map(m => m.vote_average)), 1)} contre ${f2(S.median(M.filter(m => !m.is_vg).map(m => m.vote_average)), 1)} pour les autres.</li>
          <li>Attention en ligne et succès vont ensemble — sans que l'on puisse parler de causalité.</li>
          <li>Le streaming mesure un autre succès, largement porté par des films absents des salles.</li></ul>
          <p class="kicker">Sources : IMDb · Wikidata · Wikipédia · TweetAMovie · Netflix · BLS/FRED</p></div>`;
        return;
      }
      const d = DOS.D.find(x => x.key === s.d), ch = d.charts[s.c];
      box.innerHTML = `<div class="p-text"><div class="kicker">DOSSIER ${d.num} · ${d.name.toUpperCase()}</div><h2>${s.h}</h2><div class="p-q">${d.q}</div><p class="p-ins"></p></div><div class="p-chart" id="p-chart"></div>`;
      requestAnimationFrame(() => {
        const txt = DOS.renderChartInto(s.d, s.c, $('#p-chart'));
        box.querySelector('.p-ins').innerHTML = txt || ch.sub || '';
      });
    }
    const go = d => { i = Math.max(0, Math.min(slides.length - 1, i + d)); render(); };
    function open() { $('#present').hidden = false; i = 0; render(); if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => { }); }
    function close() { $('#present').hidden = true; if (document.fullscreenElement) document.exitFullscreen().catch(() => { }); }
    $('#p-prev').onclick = () => go(-1); $('#p-next').onclick = () => go(1); $('#p-close').onclick = close;
    document.addEventListener('keydown', e => {
      if ($('#present').hidden) return;
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { e.preventDefault(); go(1); }
      if (e.key === 'ArrowLeft' || e.key === 'PageUp') go(-1);
      if (e.key === 'Escape') close();
    });
    return { open, close };
  })();

  // ---------------- démarrage ----------------
  function boot() {
    if (!window.d3 || !window.Plotly) {
      document.body.innerHTML = '<p style="padding:40px;font-family:monospace;color:#e8ff00">Impossible de charger D3 / Plotly : une connexion Internet est nécessaire au premier chargement.</p>'; return;
    }
    if (!state.all.length) { $('#right').innerHTML = '<p class="r-small" style="padding-top:30px">Aucune donnée : lancez <code>python scripts/build_real_data.py</code>.</p>'; return; }
    $('#brand-sub').textContent = `BASE DE DONNÉES / ${state.Y0}–${state.Y1} · IMDb · WIKIDATA · NETFLIX`;
    renderFiles(); initFilters(); initColor(); initSearch(); initNav();
    on('filter', () => { badge(); renderLegend(); if (!state.selected) overview(); });
    on('color', () => { syncColor && syncColor(); renderLegend(); });
    MAP.init();
    renderLegend(); overview();
  }
  boot();
})();
