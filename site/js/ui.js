/* CINÉMA 360 — interface : navigation (hall, salle, actes, studio, jeux), filtres, billet, recherche, projection */
(function () {
  const C = window.C360, MAP = window.C360Map, DOS = window.C360Dossiers, ATTR = window.C360Attr;
  const { S, state, on, emit, PAL, FAMILIES, FAM, TYPES, TYP, budget, revenue, nf, money, big, pct, esc, groupBy, range } = C;
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const f2 = (v, d = 1) => v != null && isFinite(v) ? v.toFixed(d).replace('.', ',') : '—';

  // ---------------- le programme : 4 actes + coulisses ----------------
  const ACTS = [
    { n: 'I', name: 'Le projet', sub: 'Avant le tournage', q: 'Genre, franchise, talents, jeu vidéo : quels choix de départ accompagnent le succès ?', ds: ['genres', 'franchises', 'talents', 'gaming'] },
    { n: 'II', name: 'La sortie', sub: 'En salle', q: 'Que rapportent les films, et le public suit-il les mêmes films que les votants ?', ds: ['boxoffice', 'popularity'] },
    { n: 'III', name: 'La seconde vie', sub: 'Après la salle', q: 'Le buzz en ligne et le streaming racontent-ils un autre succès ?', ds: ['social', 'streaming'] },
    { n: 'IV', name: 'Le verdict', sub: 'Ce qui fait un succès', q: 'Peut-on dresser des profils de films et modéliser leur réussite ?', ds: ['profiles', 'reseau', 'transfo', 'regression'] },
    { n: '✦', name: 'Les coulisses', sub: 'Méthode et données', q: 'Toute la base film par film, et d\'où viennent les données.', ds: ['projet', 'exploration', 'explorer', 'quality'] },
  ];
  const ORDER = ACTS.flatMap(a => a.ds).filter(k => DOS.D.some(d => d.key === k));
  DOS.D.forEach(d => { if (!ORDER.includes(d.key)) ORDER.push(d.key); });
  ORDER.forEach((k, i) => { DOS.D.find(d => d.key === k).num = String(i + 1).padStart(2, '0'); });
  const dos = k => DOS.D.find(d => d.key === k);
  const actOf = k => ACTS.find(a => a.ds.includes(k)) || ACTS[ACTS.length - 1];
  const actLabel = a => a.n === '✦' ? 'Coulisses' : 'Acte ' + a.n;

  // ---------------- routeur ----------------
  let cur = null;
  const VIEW_ID = { hall: 'v-hall', salle: 'v-salle', dossier: 'dossier', studio: 'v-studio', jeux: 'v-jeux' };
  function show(name, sub) {
    const prev = cur;
    cur = name;
    if (name !== 'dossier' && DOS.current()) DOS.close();
    Object.entries(VIEW_ID).forEach(([k, id]) => { document.getElementById(id).hidden = k !== name; });
    $$('#nav [data-nav]').forEach(a => a.classList.toggle('on', a.dataset.nav === (name === 'dossier' ? 'acte' : name)));
    document.body.dataset.view = name;
    $('#prog-menu').hidden = true;
    if (name !== 'salle') { $('#tooltip').hidden = true; }
    if (name === 'salle') MAP.resize();
    if (name === 'hall') renderHall();
    if (name === 'studio') ATTR.studio($('#v-studio'));
    if (name === 'jeux') ATTR.jeux($('#v-jeux'), sub);
    if (name !== prev && name !== 'dossier') document.getElementById(VIEW_ID[name]).scrollTop = 0;
  }
  function route() {
    const h = location.hash.replace(/^#\/?/, '').split('/');
    const v = h[0] || 'hall';
    if (v === 'd' && dos(h[1])) {
      show('dossier');
      if (!DOS.current() || DOS.current().key !== h[1]) DOS.open(h[1]);
    } else if (VIEW_ID[v] && v !== 'dossier') show(v, h[1]);
    else show('hall');
  }
  const go = hash => { if (location.hash === hash) route(); else location.hash = hash; };
  window.addEventListener('hashchange', route);

  // un dossier fermé par le moteur (clic sur un film, une franchise…) ramène à la salle
  on('dossier', key => {
    if (!key) { if (cur === 'dossier') { show('salle'); history.replaceState(null, '', '#/salle'); } return; }
    renderActe(key);
  });
  on('goFilm', id => { show('salle'); history.replaceState(null, '', '#/salle'); emit('focus', id); });

  // ---------------- menu « le programme » ----------------
  function renderProgMenu() {
    $('#prog-menu').innerHTML = ACTS.map(a => `<div class="pm-act"><div class="pm-h"><span>${actLabel(a)}</span>${a.name}</div>
      ${a.ds.map(k => `<a href="#/d/${k}"><i>${dos(k).num}</i>${dos(k).name}</a>`).join('')}</div>`).join('');
    $('#prog-btn').onclick = e => { e.stopPropagation(); $('#prog-menu').hidden = !$('#prog-menu').hidden; };
    document.addEventListener('click', e => { if (!e.target.closest('.nav-prog')) $('#prog-menu').hidden = true; });
    $('#prog-menu').addEventListener('click', e => { if (e.target.closest('a')) $('#prog-menu').hidden = true; });
  }

  // ---------------- les actes ----------------
  let lastAct = null;
  function renderActe(key) {
    const a = actOf(key), i = ORDER.indexOf(key);
    $('#acte-head').innerHTML = `<div class="acte-k">${actLabel(a)} · ${a.sub}</div><h1 class="acte-title">${a.name}</h1><p class="acte-q">${a.q}</p>
      <nav class="acte-tabs">${a.ds.map(k => `<a href="#/d/${k}" class="${k === key ? 'on' : ''}"><i>${dos(k).num}</i>${dos(k).name}</a>`).join('')}</nav>`;
    $('#filmstrip').innerHTML = ACTS.map(x => `<div class="fs-act ${x === a ? 'cur' : ''}"><span>${x.n}</span>${x.ds.map(k => `<a href="#/d/${k}" class="${k === key ? 'on' : ''}" title="${dos(k).num} · ${dos(k).name}"></a>`).join('')}</div>`).join('');
    const prev = ORDER[i - 1], next = ORDER[i + 1];
    const lk = (k, dir) => k ? `<a href="#/d/${k}" class="an-${dir}"><small>${dir === 'prev' ? '← Précédent' : 'Suite du programme →'}</small><b>${dos(k).name}</b><span>${actLabel(actOf(k))} · ${actOf(k).name}</span></a>` : '<span></span>';
    $('#acte-next').innerHTML = lk(prev, 'prev') + (next ? lk(next, 'next') : `<a href="#/hall" class="an-next"><small>Fin du programme</small><b>Retour au hall</b><span>Merci d'être venus</span></a>`);
    if (a !== lastAct) {
      const box = $('#dossier'); box.classList.remove('opening'); void box.offsetWidth; box.classList.add('opening');
      setTimeout(() => box.classList.remove('opening'), 1500);
      lastAct = a;
    }
  }

  // ---------------- le hall ----------------
  function renderHall() {
    const M = state.M, mm = M.filter(m => m.hasMoney), tot = S.sum(mm.map(revenue));
    $('#hall-years').textContent = `${state.f.y0} – ${state.f.y1}`;
    $('#hall-kpis').innerHTML = [[nf(M.length), 'films à l\'affiche'], [money(tot), 'de recettes cumulées'], [nf(M.filter(m => m.type === 'Franchise').length), 'franchises et suites'],
      [nf(M.filter(m => m.is_vg).length), 'adaptations de jeux vidéo'], ['6', 'sources réelles']].map(([v, l]) => `<div><b>${v}</b><span>${l}</span></div>`).join('');
    $('#hall-acts').innerHTML = ACTS.map(a => `<li><a href="#/d/${a.ds[0]}" class="lb-row"><span class="lb-n">${a.n}</span>
      <span class="lb-t"><b>${a.name}</b><small>${a.q}</small></span>
      <span class="lb-d">${a.ds.map(k => dos(k).name).join(' · ')}</span></a></li>`).join('');
    const icons = {
      salle: '<svg viewBox="0 0 40 28"><path d="M4 6q16-6 32 0"/><rect x="6" y="12" width="5" height="4"/><rect x="14" y="12" width="5" height="4"/><rect x="22" y="12" width="5" height="4"/><rect x="30" y="12" width="5" height="4"/><rect x="9" y="20" width="5" height="4"/><rect x="18" y="20" width="5" height="4"/><rect x="27" y="20" width="5" height="4"/></svg>',
      studio: '<svg viewBox="0 0 40 28"><path d="M6 10h28v14H6z"/><path d="M6 10l4-7 6 2-3 5M16 5l6 2-3 3M22 7l6 2-3 1"/></svg>',
      quiz: '<svg viewBox="0 0 40 28"><path d="M6 6h28v16H6z"/><path d="M16 11a4 4 0 118 0c0 3-4 3-4 6M20 20v.5"/></svg>',
      duel: '<svg viewBox="0 0 40 28"><path d="M8 4l18 18M32 4L14 22M6 20l4 4M34 20l-4 4"/></svg>',
      proj: '<svg viewBox="0 0 40 28"><circle cx="10" cy="9" r="5"/><circle cx="22" cy="9" r="5"/><path d="M6 15h22v9H6zM28 18l8-4v12l-8-4"/></svg>' };
    $('#hall-attr').innerHTML = [
      ['#/salle', 'salle', 'La salle', `${nf(M.length)} fauteuils, un par film. Réorganisez la salle par année, genre, recettes, note ou profil.`],
      ['#/studio', 'studio', 'Le studio', 'Produisez votre film : le modèle prédit son box-office.'],
      ['#/jeux/quiz', 'quiz', 'Devine le box-office', 'Six films, quatre réponses. Avez-vous l\'instinct d\'un producteur ?'],
      ['#/jeux/duel', 'duel', 'Le duel', 'Deux films face à face, indicateur par indicateur.'],
      ['present', 'proj', 'La projection', 'Le diaporama de soutenance, acte par acte.']
    ].map(([h, ic, t, d]) => `<a class="attr" ${h === 'present' ? 'href="#" data-present' : `href="${h}"`}><span class="attr-ic">${icons[ic]}</span><span><b>${t}</b><small>${d}</small></span><span class="attr-go">→</span></a>`).join('');
    $('#hall-attr [data-present]').onclick = e => { e.preventDefault(); Present.open(); };
    const famRev = FAMILIES.map(f => ({ f, v: S.sum(mm.filter(m => m.fam === f.key).map(revenue)) })).sort((a, b) => b.v - a.v);
    $('#hall-stack').innerHTML = famRev.map(r => `<i style="flex:${r.v};background:${r.f.color}" title="${r.f.label} · ${money(r.v)}"></i>`).join('');
    $('#hall-flows').innerHTML = famRev.map(r => `<li data-fam="${r.f.key}"><i style="background:${r.f.color}"></i><span>${r.f.label}</span><b>${money(r.v)}</b><small>${pct(r.v / (tot || 1))}</small></li>`).join('');
    $$('#hall-flows [data-fam]').forEach(li => li.onclick = () => {
      state.colorBy = 'family'; state.highlight = { kind: 'fam', key: li.dataset.fam }; emit('color'); go('#/salle'); MAP.setView('genre');
    });
    $('#hall-rev-note').textContent = `Recettes mondiales des ${nf(mm.length)} films dont le budget et les recettes sont connus (${pct(mm.length / (M.length || 1))} de la sélection${state.infl ? ', en dollars 2025' : ''}). Les recettes ne sont pas des bénéfices. Cliquez sur un genre pour le retrouver dans la salle.`;
    $('#hall-foot').innerHTML = `Sources : IMDb · Wikidata · Wikipédia (vues) · TweetAMovie · Netflix « What We Watched » · BLS / FRED (inflation). Base générée le ${esc(state.meta.generated || '—')}.`;
  }

  // ---------------- filtres (la billetterie) ----------------
  function seg(el, opts, get, set) {
    el.innerHTML = opts.map(([v, l]) => `<button data-v="${v}">${l}</button>`).join('');
    const sync = () => el.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === String(get())));
    el.querySelectorAll('button').forEach(b => b.onclick = () => { set(b.dataset.v); sync(); });
    sync(); return sync;
  }
  let syncColor;
  function initFilters() {
    const f = state.f, y0 = $('#y0'), y1 = $('#y1');
    [y0, y1].forEach(s => { s.min = state.Y0; s.max = state.Y1; s.step = 1; });
    y0.value = f.y0; y1.value = f.y1;
    const yo = () => $('#year-out').textContent = `${f.y0} – ${f.y1}`;
    let t;
    const deb = () => { clearTimeout(t); t = setTimeout(() => C.applyFilters(), 200); };
    y0.oninput = () => { f.y0 = Math.min(+y0.value, f.y1); y0.value = f.y0; yo(); deb(); };
    y1.oninput = () => { f.y1 = Math.max(+y1.value, f.y0); y1.value = f.y1; yo(); deb(); };
    yo();
    const syncType = seg($('#f-type'), [['all', 'Tous'], ['Original', 'Originaux'], ['Franchise', 'Franchises'], ['Adaptation JV', 'Jeux vidéo']], () => f.type, v => { f.type = v; C.applyFilters(); });
    const syncLang = seg($('#f-lang'), [['all', 'Toutes'], ['en', 'Anglais'], ['other', 'Autres']], () => f.lang, v => { f.lang = v; C.applyFilters(); });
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
    $('#filters-btn').onclick = () => { $('#filters').hidden = !$('#filters').hidden; };
    $('#filters-close').onclick = () => { $('#filters').hidden = true; };
  }
  function badge() {
    const f = state.f, n = (f.y0 !== state.Y0 || f.y1 !== state.Y1) + (f.type !== 'all') + (f.fams.size > 0) + (f.minVotes > 0) + f.moneyOnly + (f.lang !== 'all') + state.infl;
    $('#filter-badge').textContent = n ? n : '';
    $('#filters-btn').classList.toggle('active', n > 0);
    $('#f-count').innerHTML = `<b>${nf(state.M.length)}</b> films projetés sur ${nf(state.all.length)}`;
  }

  // ---------------- légende de la salle ----------------
  function initColor() {
    syncColor = seg($('#colorby'), [['family', 'Genre'], ['type', 'Type'], ['cluster', 'Profil']], () => state.colorBy, v => {
      if (v === 'cluster' && !state.clusters) MAP.computeClusters();
      state.colorBy = v; state.highlight = null; emit('color');
    });
  }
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
  on('color', () => { syncColor && syncColor(); renderLegend(); });
  on('colorUI', () => { syncColor && syncColor(); renderLegend(); });

  // ---------------- le billet (fiche film) ----------------
  // films similaires : k plus proches voisins précalculés en Python (scikit-learn NearestNeighbors, scripts/compute_analyses.py)
  let simById = null;
  function similar(m, k = 5) {
    if (!simById) simById = new Map(state.all.map(x => [x.id, x]));
    return ((window.ANALYSES.similar || {})[m.id] || []).map(id => simById.get(id)).filter(Boolean).slice(0, k);
  }
  // petit histogramme SVG (pas de Plotly dans le billet)
  function bars(vals, cols, title) {
    const mx = Math.max(...vals, 1), w = 100 / vals.length;
    return `<svg class="tk-bars" viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label="${esc(title)}">${vals.map((v, i) => `<rect x="${i * w + w * .12}" y="${30 - v / mx * 29}" width="${w * .76}" height="${v / mx * 29}" fill="${cols[i]}"><title>${esc(title)} : ${nf(v)}</title></rect>`).join('')}</svg>`;
  }
  function ticket(m) {
    const el = $('#ticket');
    if (!m) { el.hidden = true; return; }
    const peers = state.all.filter(x => x.fam === m.fam);
    const pr = (f, v) => { const a = peers.map(f).filter(x => x != null && isFinite(x)); return v == null || !isFinite(v) ? null : S.percentile(a, v); };
    const pbars = [['Budget', m.budget, x => x.budget], ['Recettes', m.revenue, x => x.revenue], ['Rentabilité', m.roi, x => x.roi], ['Note', m.vote_average, x => x.vote_average], ['Votes IMDb', m.vote_count, x => x.vote_count], ['Vues Wikipédia', m.popularity, x => x.popularity]]
      .map(([l, v, f]) => { const p = pr(f, v); return `<div class="pctbar"><span>${l}</span><div class="tr"><i style="width:${p || 0}%"></i></div><em>${p == null ? '—' : Math.round(p)}</em></div>`; }).join('');
    const seat = MAP.seatOf(m.id), t = TYP[m.type], sims = similar(m);
    const nfx = [...m.netflix].sort((a, b) => a.period.localeCompare(b.period));
    el.innerHTML = `<div class="tk">
      <div class="tk-top"><span>CINÉMA 360 · billet n° ${m.id}</span><button id="tk-close" aria-label="Fermer">✕</button></div>
      <div class="tk-seat"><div><small>Rang</small><b>${seat ? seat.rang : '—'}</b></div><div><small>Fauteuil</small><b>${seat ? seat.seat : '—'}</b></div><div><small>Séance</small><b>${m.year}</b></div></div>
      <div class="tk-type" style="--tc:${t.color}">${t.label}${m.collection ? ' · ' + esc(m.collection) : ''}</div>
      <h2>${esc(m.title)}</h2>
      <p class="tk-meta">${esc(m.genres.join(', '))}${m.runtime ? ' · ' + m.runtime + ' min' : ''}${m.original_language ? ' · ' + esc(m.original_language.toUpperCase()) : ''}<br>
        Réalisation <b>${esc(m.director || '—')}</b>${m.cast && m.cast.length ? `<br>Avec <b>${esc(m.cast.join(', '))}</b>` : ''}</p>
      <div class="tk-grid"><div><span>Budget</span><b>${money(budget(m))}</b></div><div><span>Recettes</span><b>${money(revenue(m))}</b></div>
        <div><span>Rentabilité</span><b class="${m.roi >= 2.5 ? 'up' : m.roi && m.roi < 1 ? 'down' : ''}">${m.roi ? '×' + f2(m.roi, 2) : '—'}</b></div>
        <div><span>Note IMDb</span><b>${f2(m.vote_average)}</b></div><div><span>Votes IMDb</span><b>${nf(m.vote_count)}</b></div><div><span>Vues Wiki / mois</span><b>${m.popularity ? nf(m.popularity) : '—'}</b></div></div>
      <div class="tk-sec"><div class="tk-h">Percentile parmi les films « ${FAM[m.fam].label.toLowerCase()} »</div>${pbars}</div>
      ${m.social && m.social.timeline ? `<div class="tk-sec"><div class="tk-h">Vues Wikipédia autour de la sortie (semaines −8 à +12)</div>${bars(m.social.timeline, range(-8, 12).map(w => w === 0 ? '#8a1a2c' : w < 0 ? '#b9a17a' : '#5b4a44'), 'Vues Wikipédia')}</div>` : ''}
      ${m.social && m.social.tweets ? `<div class="tk-sec"><div class="tk-h">TweetAMovie (fin 2019)</div><p class="tk-meta">${nf(m.social.tweets)} tweets · ${nf(m.social.favorites)} favoris · ${pct(m.social.pos_share)} de tweets positifs</p></div>` : ''}
      ${nfx.length ? `<div class="tk-sec"><div class="tk-h">Netflix · heures vues par semestre (${nfx.map(r => r.period).join(', ')})</div>${bars(nfx.map(r => r.hours), nfx.map(() => '#8a1a2c'), 'Heures Netflix')}</div>` : ''}
      ${m.vg_source ? `<div class="tk-sec"><div class="tk-h">Adapté du jeu vidéo</div><p class="tk-meta"><b>${esc(m.vg_source)}</b></p></div>` : ''}
      <div class="tk-sec"><div class="tk-h">Dans la même veine</div><ul class="tk-sim">${sims.map(s => `<li><button data-film="${s.id}">${esc(s.title)}<small>${s.year} · ${f2(s.vote_average)}</small></button></li>`).join('')}</ul></div>
      <div class="tk-tear"></div>
      <div class="tk-stub"><button class="tk-btn" id="tk-duel">⚔ Ajouter au duel</button><span class="tk-links">${C.links(m)}</span></div>
    </div>`;
    el.hidden = false; el.scrollTop = 0;
    el.classList.remove('in'); void el.offsetWidth; el.classList.add('in');
    $('#tk-close').onclick = () => { state.selected = null; emit('select', null); emit('redraw'); };
    el.querySelectorAll('[data-film]').forEach(b => b.onclick = () => emit('focus', +b.dataset.film));
    $('#tk-duel').onclick = () => { ATTR.duelAdd(m.id); go('#/jeux/duel'); };
  }
  on('select', m => ticket(m));

  // ---------------- recherche ----------------
  function initSearch() {
    const inp = $('#search'), box = $('#search-results');
    let act = -1, items = [];
    const run = () => {
      const q = inp.value.trim().toLowerCase();
      if (q.length < 2) { box.hidden = true; if (!q) emit('search', ''); return; }
      const films = state.all.filter(m => m.title.toLowerCase().includes(q)).sort((a, b) => b.vote_count - a.vote_count).slice(0, 7).map(m => ({ kind: 'film', m, l: m.title, s: m.year + ' · ' + TYP[m.type].label }));
      const ppl = new Map();
      state.all.forEach(m => [[m.director, 'réalisation'], ...(m.cast || []).map(c => [c, 'acteur·rice']), [m.collection, 'franchise']].forEach(([p, k]) => { if (p && p.toLowerCase().includes(q)) { const e = ppl.get(p) || { l: p, s: k, n: 0 }; e.n++; ppl.set(p, e); } }));
      const others = [...ppl.values()].sort((a, b) => b.n - a.n).slice(0, 5).map(e => ({ kind: 'q', l: e.l, s: `${e.s} · ${e.n} film${e.n > 1 ? 's' : ''}` }));
      items = [...films, ...others]; act = -1;
      box.innerHTML = items.length ? items.map((it, i) => `<button data-i="${i}" class="${it.kind}"><span>${esc(it.l)}</span><small>${esc(it.s)}</small></button>`).join('') : '<button disabled>Aucun résultat</button>';
      box.hidden = false;
      box.querySelectorAll('[data-i]').forEach(b => b.onmousedown = e => { e.preventDefault(); pick(+b.dataset.i); });
    };
    const pick = i => {
      const it = items[i]; if (!it) return; box.hidden = true;
      if (it.kind === 'film') { inp.value = ''; emit('search', ''); emit('goFilm', it.m.id); }
      else { inp.value = it.l; show('salle'); history.replaceState(null, '', '#/salle'); emit('search', it.l.toLowerCase()); }
      inp.blur();
    };
    inp.oninput = run;
    inp.onkeydown = e => {
      if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && items.length) { e.preventDefault(); act = (act + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; box.querySelectorAll('[data-i]').forEach((b, i) => b.classList.toggle('act', i === act)); }
      if (e.key === 'Enter') pick(act >= 0 ? act : 0);
      if (e.key === 'Escape') { inp.value = ''; run(); inp.blur(); }
    };
    inp.onblur = () => setTimeout(() => box.hidden = true, 120);
  }

  // ---------------- clavier ----------------
  function initKeys() {
    document.addEventListener('keydown', e => {
      if (!$('#present').hidden || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
      if (e.key === '/') { e.preventDefault(); $('#search').focus(); return; }
      if (e.key === 'Escape') {
        if (!$('#filters').hidden) $('#filters').hidden = true;
        else if (state.selected) { state.selected = null; emit('select', null); emit('redraw'); }
        else if (state.search) { $('#search').value = ''; emit('search', ''); }
        return;
      }
      const n = +e.key;
      if (cur === 'salle' && n >= 1 && n <= MAP.VIEWS.length) MAP.setView(MAP.VIEWS[n - 1].key);
      if (cur === 'dossier' && (e.key === 'ArrowRight' || e.key === 'ArrowLeft') && e.altKey) {
        const i = ORDER.indexOf(DOS.current().key), k = ORDER[i + (e.key === 'ArrowRight' ? 1 : -1)]; if (k) go('#/d/' + k);
      }
    });
  }

  // ---------------- la projection (mode présentation) ----------------
  const Present = (() => {
    const slides = [
      { cover: true },
      { intro: 'objectif' },
      { intro: 'donnees' },
      { intro: 'methode' },
      { act: 0 },
      { d: 'genres', c: 1, h: 'Le paysage des genres bouge.' },
      { d: 'franchises', c: 0, h: 'L\'ère des franchises.' },
      { d: 'franchises', c: 3, h: 'Les suites s\'essoufflent-elles ?' },
      { d: 'gaming', c: 0, h: 'Les adaptations de jeux vidéo.' },
      { d: 'gaming', c: 1, h: 'Game over… ou nouveau niveau ?' },
      { act: 1 },
      { d: 'boxoffice', c: 0, h: 'Le budget ne fait pas tout.' },
      { d: 'boxoffice', c: 1, h: 'Une loterie très asymétrique.' },
      { d: 'boxoffice', c: 4, h: 'Ce qui va ensemble.' },
      { d: 'popularity', c: 0, h: 'Populaire ≠ apprécié.' },
      { act: 2 },
      { d: 'social', c: 0, h: 'Le buzz et le box-office.' },
      { d: 'social', c: 2, h: 'Le bouche-à-oreille.' },
      { d: 'streaming', c: 0, h: 'Le streaming remplace-t-il les salles ?' },
      { d: 'streaming', c: 2, h: 'La seconde vie des films de salle.' },
      { d: 'streaming', c: 7, h: 'Le temps long du streaming.' },
      { d: 'streaming', c: 9, h: 'Deux succès différents.' },
      { act: 3 },
      { d: 'exploration', c: 3, h: 'Ce qui varie ensemble.' },
      { d: 'profiles', c: 1, h: 'Des familles de films ?' },
      { d: 'reseau', c: 0, h: 'Le petit monde des têtes d\'affiche.' },
      { d: 'transfo', c: 0, h: 'La carte des films.' },
      { d: 'regression', c: 1, h: 'Modéliser le succès.' },
      { end: true },
    ].filter(s => !s.d || (dos(s.d) && dos(s.d).charts[s.c]));
    // avant-propos : objectif, questions de départ, données, méthode
    const INTRO = {
      objectif: () => `<div class="p-intro"><div class="p-actn">Avant-propos · 1</div><h1 class="p-acttitle" style="font-size:clamp(44px,6vw,84px)">Notre point de départ.</h1>
        <p class="p-sub">Nous allons peu au cinéma et regardons surtout des films en streaming. D'où notre question : qu'est-ce qui est associé au succès d'un film entre 2000 et 2025, et les plateformes font-elles concurrence aux salles ?</p>
        <div class="p-grid3"><div><b>Succès commercial</b><span>les recettes mondiales</span></div><div><b>Succès critique</b><span>la note IMDb</span></div><div><b>Attention</b><span>vues Wikipédia, tweets, heures sur Netflix</span></div></div>
        <div class="p-qs"><div class="sec-k">Les questions posées au départ</div><ol>
          <li>Un gros budget garantit-il le succès ?</li><li>Quels genres réussissent, et auprès de qui ?</li><li>Populaire veut-il dire apprécié ?</li>
          <li>Les franchises dominent-elles le cinéma ?</li><li>Les stars font-elles le succès ?</li><li>Les adaptations de jeux vidéo réussissent-elles ?</li>
          <li>Le buzz en ligne va-t-il avec le succès ?</li><li>Les plateformes de streaming font-elles concurrence au cinéma ?</li><li>Peut-on dégager des profils types de films ?</li></ol></div></div>`,
      donnees: () => `<div class="p-intro"><div class="p-actn">Avant-propos · 2</div><h1 class="p-acttitle" style="font-size:clamp(44px,6vw,84px)">D'où viennent les données.</h1>
        <p class="p-sub">Six sources publiques et gratuites, sans clé d'API, assemblées par un script Python (<code>scripts/build_real_data.py</code>) et rattachées par l'identifiant IMDb.</p>
        <div class="p-src">
          <div><b>IMDb</b><span>fichiers officiels : titre, année, genres, durée, note, votes</span><i>Base centrale : ${nf(state.all.length)} films de 2000 à 2025 avec au moins 20 000 votes, pour des notes fiables.</i></div>
          <div><b>Wikidata</b><span>requêtes SPARQL par lots de 150 films</span><i>Budget et recettes en dollars, date de sortie, réalisateur, acteurs, franchise, adaptation de jeu vidéo.</i></div>
          <div><b>Wikipédia</b><span>API Wikimedia Pageviews</span><i>Vues de l'article : l'attention du public, mois par mois et autour de la sortie.</i></div>
          <div><b>TweetAMovie</b><span>jeu de données Mendeley</span><i>368 726 tweets avec leur sentiment, pour mesurer le buzz.</i></div>
          <div><b>Netflix</b><span>rapports « What We Watched »</span><i>Heures vues par film et par semestre : le succès en streaming.</i></div>
          <div><b>BLS / FRED</b><span>indice des prix CPI-U</span><i>Pour comparer les recettes en dollars constants.</i></div></div></div>`,
      methode: () => `<div class="p-intro"><div class="p-actn">Avant-propos · 3</div><h1 class="p-acttitle" style="font-size:clamp(44px,6vw,84px)">La méthode.</h1>
        <p class="p-sub">Toutes les analyses sont calculées en Python, avec les outils du cours ; le site les met en scène.</p>
        <div class="p-src">
          <div><b>Exploration</b><span>pandas, SciPy</span><i>Nettoyage, distributions, test de Shapiro-Wilk, corrélations de Pearson et de Spearman, p-values.</i></div>
          <div><b>Clustering</b><span>scikit-learn</span><i>K-means, Gaussian Mixture, DBSCAN, normalisation, silhouette.</i></div>
          <div><b>Réseau</b><span>networkx, Gephi</span><i>Réseau des co-vedettes, centralités, petit monde, communautés de Louvain.</i></div>
          <div><b>Transformations</b><span>scikit-learn, numpy</span><i>ACP, t-SNE, similarité cosinus et graphe de films.</i></div>
          <div><b>Restitution</b><span>Dash, D3, Plotly</span><i>Ce site, et un rapport interactif Dash qui reprend la méthode TP par TP.</i></div>
          <div><b>Précaution</b><span>corrélation ≠ causalité</span><i>Nos résultats sont des associations : facteurs de confusion, causalité inverse et biais de sélection sont possibles.</i></div></div></div>`,
    };
    let i = 0;
    const actIdxOf = k => { let a = 0; for (let j = 0; j <= k; j++) if (slides[j].act != null) a = slides[j].act; return a; };
    function render() {
      const s = slides[i], box = $('#p-slide');
      box.className = s.cover || s.end || s.act != null || s.intro ? 'cover' : '';
      $('#p-count').textContent = s.cover ? 'Générique' : s.end ? 'Fin' : s.intro ? `Avant-propos · ${String(i + 1).padStart(2, '0')} / ${slides.length}` : `${actLabel(ACTS[actIdxOf(i)])} · ${String(i + 1).padStart(2, '0')} / ${slides.length}`;
      $('#p-strip').innerHTML = slides.map((x, k) => `<button class="${k === i ? 'on' : ''} ${x.act != null ? 'act' : ''}" data-k="${k}" aria-label="Diapositive ${k + 1}"></button>`).join('');
      $('#p-strip').querySelectorAll('button').forEach(b => b.onclick = () => { i = +b.dataset.k; render(); });
      const pres = $('#present'); pres.classList.remove('curtain-in'); void pres.offsetWidth;
      if (s.cover || s.act != null || s.end) pres.classList.add('curtain-in');
      if (s.cover) {
        const M = state.M;
        box.innerHTML = `<div><div class="sec-k">Projet d'analyse de données · ${state.f.y0} – ${state.f.y1}</div><h1 class="p-logo">CINÉMA 360</h1>
          <p class="p-sub">Le succès des films à l'ère du numérique</p><div class="p-kpis">
          <div><b>${nf(M.length)}</b><span>films</span></div><div><b>4</b><span>actes</span></div><div><b>${DOS.D.length}</b><span>dossiers</span></div><div><b>6</b><span>sources réelles</span></div></div></div>`;
        return;
      }
      if (s.intro) { box.innerHTML = INTRO[s.intro](); return; }
      if (s.act != null) {
        const a = ACTS[s.act];
        box.innerHTML = `<div><div class="p-actn">${actLabel(a)}</div><h1 class="p-acttitle">${a.name}</h1><p class="p-sub">${a.q}</p>
          <div class="p-actds">${a.ds.map(k => `<span>${dos(k).name}</span>`).join('')}</div></div>`;
        return;
      }
      if (s.end) {
        const M = state.M, mm = M.filter(m => m.hasMoney);
        const rs = S.spearman(mm.map(budget), mm.map(revenue)), pm = M.filter(m => m.popularity), rp = S.spearman(pm.map(m => m.popularity), pm.map(m => m.vote_average));
        const frs = S.sum(mm.filter(m => m.collection).map(revenue)) / S.sum(mm.map(revenue));
        box.innerHTML = `<div style="max-width:1000px;text-align:left"><div class="p-actn">Générique de fin</div><h1 class="p-acttitle" style="font-size:64px">Ce qu'il faut retenir.</h1>
          <ul class="p-end">
          <li>Budget et recettes sont fortement associés (ρ = ${f2(rs, 2)}), mais la <b>rentabilité</b> est très dispersée.</li>
          <li>L'attention en ligne (vues Wikipédia) et la note IMDb : ρ = ${f2(rp, 2)}.</li>
          <li>Les franchises captent <b class="gold">${pct(frs)}</b> des recettes.</li>
          <li>Adaptations de jeux vidéo : ${nf(M.filter(m => m.is_vg).length)} films, note médiane ${f2(S.median(M.filter(m => m.is_vg).map(m => m.vote_average)), 1)} contre ${f2(S.median(M.filter(m => !m.is_vg).map(m => m.vote_average)), 1)} pour les autres.</li>
          <li>Attention en ligne et succès vont ensemble, sans que l'on puisse parler de causalité.</li>
          <li>Le streaming mesure un autre succès, largement porté par des films absents des salles.</li></ul>
          <p class="sec-k">Sources : IMDb · Wikidata · Wikipédia · TweetAMovie · Netflix · BLS / FRED</p></div>`;
        return;
      }
      const d = dos(s.d), ch = d.charts[s.c];
      box.innerHTML = `<div class="p-text"><div class="sec-k">${actLabel(actOf(s.d))} · ${d.name}</div><h2>${s.h}</h2><div class="p-q">${d.q}</div><p class="p-ins"></p></div><div class="p-chart" id="p-chart"></div>`;
      requestAnimationFrame(() => {
        const txt = DOS.renderChartInto(s.d, s.c, $('#p-chart'));
        box.querySelector('.p-ins').innerHTML = txt || ch.sub || '';
      });
    }
    const goS = d => { i = Math.max(0, Math.min(slides.length - 1, i + d)); render(); };
    function open() { $('#present').hidden = false; i = 0; render(); if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => { }); }
    function close() { $('#present').hidden = true; if (document.fullscreenElement) document.exitFullscreen().catch(() => { }); }
    $('#p-prev').onclick = () => goS(-1); $('#p-next').onclick = () => goS(1); $('#p-close').onclick = close;
    document.addEventListener('keydown', e => {
      if ($('#present').hidden) return;
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { e.preventDefault(); goS(1); }
      if (e.key === 'ArrowLeft' || e.key === 'PageUp') goS(-1);
      if (e.key === 'Escape') close();
    });
    return { open, close };
  })();

  // ---------------- démarrage ----------------
  function boot() {
    if (!window.d3 || !window.Plotly) {
      document.body.innerHTML = '<p style="padding:40px;font-family:monospace;color:#e8b64c">Impossible de charger D3 / Plotly.</p>'; return;
    }
    if (!state.all.length) { document.body.insertAdjacentHTML('beforeend', '<p style="padding:40px;color:#e8b64c">Aucune donnée : lancez <code>python scripts/build_real_data.py</code>.</p>'); return; }
    renderProgMenu(); initFilters(); initColor(); initSearch(); initKeys();
    $('#present-btn').onclick = () => Present.open();
    on('filter', () => {
      badge(); renderLegend();
      if (cur === 'hall') renderHall();
      if (cur === 'studio') ATTR.studio($('#v-studio'));
      if (cur === 'jeux') ATTR.jeux($('#v-jeux'), location.hash.split('/')[2]);
    });
    // la salle a besoin d'être visible pour mesurer son canevas
    document.getElementById('v-salle').hidden = false;
    MAP.init();
    renderLegend(); badge();
    route();
  }
  boot();
})();
