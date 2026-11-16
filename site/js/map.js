/* CINÉMA 360 — carte interactive des films (D3 + canvas)
 * Vues : RÉSEAU · CLUSTERS · ORBITE · BOX-OFFICE · TIMELINE · ACP */
(function () {
  const { state, on, emit, PAL, FAMILIES, FAM, TYPES, TYP, CLUSTER_COLORS, colorOf, S, budget, revenue, money, nf, esc } = window.C360;

  const VIEWS = [
    { key: 'network', label: 'Réseau', help: 'Films reliés par un réalisateur, un acteur ou une franchise en commun.' },
    { key: 'clusters', label: 'Clusters', help: 'Films regroupés selon la couleur choisie (genre, type ou cluster K-means).' },
    { key: 'orbit', label: 'Orbite', help: 'Secteur = famille de genre · distance au centre = année de sortie.' },
    { key: 'boxoffice', label: 'Box-office', help: 'Budget (x) vs recettes (y), échelles log. Diagonale = recettes = budget.' },
    { key: 'timeline', label: 'Timeline', help: 'Date de sortie (x) vs note moyenne TMDB (y).' },
    { key: 'acp', label: 'ACP', help: 'Projection sur les 2 premiers axes d\'une ACP normée · couleur = clusters K-means.' },
  ];

  let canvas, ctx, W = 0, H = 0, dpr = 1, transform = d3.zoomIdentity, zoom;
  let view = 'network', sim = null, tween = null, hover = null;
  const nodes = state.all.map(m => ({ m, x: (Math.random() - .5) * 600, y: (Math.random() - .5) * 600, r: 1.4, vis: true }));
  const nodeById = new Map(nodes.map(n => [n.m.id, n]));
  let links = [], decorations = null, neighbors = new Map();

  nodes.forEach(n => {
    const v = n.m.vote_count || 1;
    n.r = Math.max(1.1, Math.min(6.5, Math.sqrt(v) / 15));
  });

  // ---------- liens (chaînes chronologiques -> nb de liens ~ linéaire) ----------
  function buildLinks() {
    const vis = nodes.filter(n => n.vis), L = [], seen = new Set();
    const chain = (groups, kind) => groups.forEach(arr => {
      if (arr.length < 2) return;
      arr.sort((a, b) => a.m.date - b.m.date);
      for (let i = 1; i < arr.length; i++) {
        const k = arr[i - 1].m.id + '-' + arr[i].m.id;
        if (seen.has(k)) continue; seen.add(k);
        L.push({ source: arr[i - 1], target: arr[i], kind });
      }
    });
    const g = (fn) => { const mp = new Map(); vis.forEach(n => [].concat(fn(n.m) || []).forEach(k => { if (!k) return; if (!mp.has(k)) mp.set(k, []); mp.get(k).push(n); })); return mp.values(); };
    chain(g(m => m.collection), 'franchise');
    chain(g(m => m.director), 'director');
    chain(g(m => (m.cast || []).slice(0, 2)), 'cast');
    links = L;
    neighbors = new Map();
    L.forEach(l => {
      [[l.source, l.target], [l.target, l.source]].forEach(([a, b]) => { if (!neighbors.has(a)) neighbors.set(a, []); neighbors.get(a).push(b); });
    });
  }

  // ---------- regroupement courant ----------
  function groupKey(m) {
    if (state.colorBy === 'type') return m.type;
    if (state.colorBy === 'cluster' && state.clusters) return state.clusters.byId.has(m.id) ? 'c' + state.clusters.byId.get(m.id) : 'none';
    return m.fam;
  }
  function groupList() {
    if (state.colorBy === 'type') return TYPES.map(t => ({ key: t.key, label: t.label, color: t.color }));
    if (state.colorBy === 'cluster' && state.clusters) return state.clusters.names.map((nm, i) => ({ key: 'c' + i, label: nm, color: CLUSTER_COLORS[i] }));
    return FAMILIES.map(f => ({ key: f.key, label: f.label, color: f.color }));
  }

  // ---------- K-means + ACP utilisés par la vue ACP / couleur "cluster" ----------
  const PCA_VARS = [
    ['Budget (log)', m => Math.log10(m.budget)], ['Recettes (log)', m => Math.log10(m.revenue)],
    ['Rentabilité (log)', m => Math.log10(m.roi)], ['Note', m => m.vote_average],
    ['Votes (log)', m => Math.log10(m.vote_count + 1)], ['Popularité (log)', m => Math.log10(m.popularity + 0.01)],
    ['Durée', m => m.runtime || 105], ['Année', m => m.year]];
  function computeClusters(k = 5) {
    const base = state.all.filter(m => m.hasMoney && m.vote_count > 0);
    const X = base.map(m => PCA_VARS.map(v => v[1](m)));
    const { Z, mu, sd } = S.standardize(X);
    const km = S.kmeans(Z, k, { seed: 11, nInit: 4 });
    const pca = S.pca(Z);
    // nommage automatique des clusters à partir des centroïdes
    const names = window.C360.nameClusters(km.centroids, ['lb', 'lr', 'roi', 'note', 'lv', 'lp', 'rt', 'yr']);
    state.clusters = { k, base, X, Z, mu, sd, km, pca, names, vars: PCA_VARS.map(v => v[0]),
      byId: new Map(base.map((m, i) => [m.id, km.labels[i]])), pcaById: new Map(base.map((m, i) => [m.id, pca.scores[i]])) };
  }

  // ---------- layouts ----------
  function stopAll() { if (sim) sim.stop(); sim = null; if (tween) tween.stop(); tween = null; }

  function layoutForce(kind) {
    stopAll();
    const vis = nodes.filter(n => n.vis);
    decorations = null;
    sim = d3.forceSimulation(vis).alphaDecay(0.028).velocityDecay(0.35)
      .force('collide', d3.forceCollide(d => d.r + 0.9).iterations(1));
    if (kind === 'network') {
      buildLinks();
      sim.force('charge', d3.forceManyBody().strength(-16).distanceMax(320).theta(1.1))
        .force('link', d3.forceLink(links).distance(l => l.kind === 'franchise' ? 12 : 30).strength(l => l.kind === 'franchise' ? 0.6 : 0.12))
        .force('x', d3.forceX(0).strength(0.03)).force('y', d3.forceY(0).strength(0.03));
    } else {
      links = [];
      const groups = groupList(), R = 300;
      const centers = new Map(groups.map((g, i) => {
        const a = -Math.PI / 2 + i / groups.length * 2 * Math.PI;
        return [g.key, { x: Math.cos(a) * R, y: Math.sin(a) * R * 0.85, g }];
      }));
      centers.set('none', { x: 0, y: 0, g: { label: 'Hors analyse', color: PAL.dim } });
      const counts = d3.rollup(vis, v => v.length, n => groupKey(n.m));
      decorations = { type: 'clusters', centers, counts };
      sim.force('x', d3.forceX(n => centers.get(groupKey(n.m)).x).strength(0.09))
        .force('y', d3.forceY(n => centers.get(groupKey(n.m)).y).strength(0.09))
        .force('charge', d3.forceManyBody().strength(-1.2).distanceMax(60));
    }
    sim.on('tick', draw);
  }

  function layoutStatic(fn) {
    stopAll(); links = [];
    nodes.forEach(n => { n.sx = n.x; n.sy = n.y; const p = n.vis ? fn(n) : null; n.hidden = !p; if (p) { n.tx = p[0]; n.ty = p[1]; } else { n.tx = n.x; n.ty = n.y; } });
    const t0 = performance.now();
    tween = d3.timer(() => {
      const t = Math.min(1, (performance.now() - t0) / 950), e = d3.easeCubicInOut(t);
      nodes.forEach(n => { n.x = n.sx + (n.tx - n.sx) * e; n.y = n.sy + (n.ty - n.sy) * e; });
      draw();
      if (t >= 1) { tween.stop(); tween = null; }
    });
  }

  const jitter = id => { const x = Math.sin(id * 12.9898) * 43758.5453; return x - Math.floor(x); };

  function setLayout() {
    nodes.forEach(n => n.hidden = false);
    if (view === 'network' || view === 'clusters') return layoutForce(view);
    if (view === 'orbit') {
      const fams = groupList(), span = state.Y1 - state.Y0 || 1;
      const idx = new Map(fams.map((f, i) => [f.key, i]));
      decorations = { type: 'orbit', fams, span };
      return layoutStatic(n => {
        const i = idx.has(groupKey(n.m)) ? idx.get(groupKey(n.m)) : 0;
        const a = -Math.PI / 2 + (i + 0.08 + jitter(n.m.id) * 0.84) / fams.length * 2 * Math.PI;
        const rr = 40 + (n.m.year - state.Y0 + jitter(n.m.id + 7)) / (span + 1) * 380;
        return [Math.cos(a) * rr, Math.sin(a) * rr];
      });
    }
    if (view === 'boxoffice') {
      const bx = d3.scaleLog().domain([1e5, 5e8]).range([-430, 430]).clamp(true);
      const ry = d3.scaleLog().domain([1e4, 3e9]).range([380, -380]).clamp(true);
      decorations = { type: 'axes', x: bx, y: ry, xl: 'BUDGET', yl: 'RECETTES', log: true, diag: true };
      return layoutStatic(n => n.m.hasMoney ? [bx(budget(n.m)), ry(revenue(n.m))] : null);
    }
    if (view === 'timeline') {
      const tx = d3.scaleTime().domain([new Date(state.Y0, 0, 1), new Date(state.Y1 + 1, 0, 1)]).range([-450, 450]);
      const ty = d3.scaleLinear().domain([2, 9]).range([360, -360]);
      decorations = { type: 'axes', x: tx, y: ty, xl: 'DATE DE SORTIE', yl: 'NOTE TMDB', time: true };
      return layoutStatic(n => n.m.vote_count >= 5 ? [tx(n.m.date), ty(n.m.vote_average + (jitter(n.m.id) - .5) * 0.09)] : null);
    }
    if (view === 'acp') {
      if (!state.clusters) computeClusters();
      const c = state.clusters, xs = c.pca.scores.map(s => s[0]), ys = c.pca.scores.map(s => s[1]);
      const ext = Math.max(...xs.map(Math.abs), ...ys.map(Math.abs)) || 1;
      const sc = d3.scaleLinear().domain([-ext, ext]).range([-420, 420]);
      decorations = { type: 'pca', sc, c };
      return layoutStatic(n => { const p = c.pcaById.get(n.m.id); return p ? [sc(p[0]), sc(-p[1])] : null; });
    }
  }

  // ---------- rendu ----------
  function dimmed(n) {
    const h = state.highlight;
    if (state.search) return !n.match;
    if (state.selected) {
      const s = nodeById.get(state.selected);
      if (s === n) return false;
      if (view === 'network') return !(neighbors.get(s) || []).includes(n);
      return true;
    }
    if (!h) return false;
    if (h.kind === 'type') return n.m.type !== h.key;
    if (h.kind === 'fam') return groupKey(n.m) !== h.key;
    return false;
  }

  function drawShape(n, col, alpha) {
    const { x, y, r } = n, t = n.m.type;
    ctx.globalAlpha = alpha;
    if (t === 'Franchise') {
      ctx.strokeStyle = col; ctx.lineWidth = Math.max(0.8, r * 0.32) / transform.k ** 0.3;
      ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.stroke();
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, Math.max(0.7, r * 0.35), 0, 6.2832); ctx.fill();
    } else if (t === 'Adaptation JV') {
      const s = r * 1.25; ctx.fillStyle = col;
      ctx.beginPath(); ctx.moveTo(x, y - s); ctx.lineTo(x + s, y); ctx.lineTo(x, y + s); ctx.lineTo(x - s, y); ctx.closePath(); ctx.fill();
    } else {
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
    }
  }

  function drawDecor() {
    const d = decorations; if (!d) return;
    const k = transform.k;
    ctx.font = `500 ${10 / k}px "IBM Plex Mono", monospace`;
    ctx.textBaseline = 'middle';
    if (d.type === 'clusters') {
      const top = new Map(), cx = new Map();
      for (const n of nodes) {
        if (!n.vis) continue;
        const k2 = groupKey(n.m), y = n.y - n.r;
        if (!top.has(k2) || y < top.get(k2)) top.set(k2, y);
        const a = cx.get(k2) || [0, 0]; a[0] += n.x; a[1]++; cx.set(k2, a);
      }
      ctx.textAlign = 'center'; ctx.lineJoin = 'round';
      d.centers.forEach((c, key) => {
        const n = d.counts.get(key); if (!n || !top.has(key)) return;
        const x = cx.get(key)[0] / cx.get(key)[1], y = top.get(key) - 12 / k, txt = `${c.g.label.toUpperCase()} · ${n}`;
        ctx.globalAlpha = 1; ctx.strokeStyle = PAL.bg; ctx.lineWidth = 4 / k; ctx.strokeText(txt, x, y);
        ctx.fillStyle = c.g.color; ctx.fillText(txt, x, y);
      });
    }
    if (d.type === 'orbit') {
      ctx.strokeStyle = '#262624'; ctx.lineWidth = 1 / k; ctx.fillStyle = PAL.dim; ctx.textAlign = 'left';
      for (let y = state.Y0; y <= state.Y1 + 1; y += 5) {
        const rr = 40 + (y - state.Y0) / (d.span + 1) * 380;
        ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(0, 0, rr, 0, 6.2832); ctx.stroke();
        ctx.fillText(String(y), 4 / k, -rr - 6 / k);
      }
      d.fams.forEach((f, i) => {
        const a = -Math.PI / 2 + (i + 0.5) / d.fams.length * 2 * Math.PI;
        ctx.fillStyle = f.color; ctx.textAlign = Math.cos(a) > 0.2 ? 'left' : Math.cos(a) < -0.2 ? 'right' : 'center';
        ctx.fillText(f.label.toUpperCase(), Math.cos(a) * 445, Math.sin(a) * 445);
        const a0 = -Math.PI / 2 + i / d.fams.length * 2 * Math.PI;
        ctx.strokeStyle = '#1c1c1a'; ctx.beginPath(); ctx.moveTo(Math.cos(a0) * 40, Math.sin(a0) * 40); ctx.lineTo(Math.cos(a0) * 425, Math.sin(a0) * 425); ctx.stroke();
      });
    }
    if (d.type === 'axes') {
      const [x0, x1] = d.x.range(), [y0, y1] = d.y.range();
      ctx.strokeStyle = '#2c2c2a'; ctx.lineWidth = 1 / k; ctx.globalAlpha = 1;
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y0); ctx.moveTo(x0, y0); ctx.lineTo(x0, y1); ctx.stroke();
      ctx.fillStyle = PAL.muted;
      const xt = d.log ? [1e5, 1e6, 1e7, 1e8] : d.x.ticks(8), yt = d.log ? [1e4, 1e5, 1e6, 1e7, 1e8, 1e9] : d.y.ticks(7);
      ctx.textAlign = 'center';
      xt.forEach(t => { const px = d.x(t); ctx.strokeStyle = '#161615'; ctx.beginPath(); ctx.moveTo(px, y0); ctx.lineTo(px, y1); ctx.stroke(); ctx.fillText(d.log ? money(t) : d.time ? t.getFullYear() : t, px, y0 + 14 / k); });
      ctx.textAlign = 'right';
      yt.forEach(t => { const py = d.y(t); ctx.strokeStyle = '#161615'; ctx.beginPath(); ctx.moveTo(x0, py); ctx.lineTo(x1, py); ctx.stroke(); ctx.fillText(d.log ? money(t) : t, x0 - 8 / k, py); });
      ctx.textAlign = 'left'; ctx.fillStyle = PAL.ink2;
      ctx.fillText(d.xl + ' →', x1 - 120 / k, y0 - 12 / k);
      ctx.fillText('↑ ' + d.yl, x0 + 8 / k, y1 + 8 / k);
      if (d.diag) {
        ctx.setLineDash([4 / k, 4 / k]);
        [[1, PAL.ink2, 'RECETTES = BUDGET'], [2.5, PAL.yellow, '× 2,5 · SEUIL DE RENTABILITÉ APPROX.']].forEach(([f, c, lab]) => {
          ctx.strokeStyle = c; ctx.globalAlpha = 0.55; ctx.beginPath();
          ctx.moveTo(d.x(1e5), d.y(1e5 * f)); ctx.lineTo(d.x(5e8), d.y(Math.min(3e9, 5e8 * f))); ctx.stroke();
          ctx.globalAlpha = 0.9; ctx.fillStyle = c; ctx.fillText(lab, d.x(1.2e8), d.y(1.2e8 * f) - 10 / k);
        });
        ctx.setLineDash([]);
      }
    }
    if (d.type === 'pca') {
      const c = d.c, L = c.pca.loadings;
      ctx.strokeStyle = '#2c2c2a'; ctx.lineWidth = 1 / k; ctx.globalAlpha = 1;
      ctx.beginPath(); ctx.moveTo(-440, 0); ctx.lineTo(440, 0); ctx.moveTo(0, -440); ctx.lineTo(0, 440); ctx.stroke();
      ctx.fillStyle = PAL.muted; ctx.textAlign = 'left';
      ctx.fillText(`AXE 1 · ${(c.pca.explained[0] * 100).toFixed(1)} %`, 300, -10 / k);
      ctx.fillText(`AXE 2 · ${(c.pca.explained[1] * 100).toFixed(1)} %`, 6 / k, -425);
      // cercle des corrélations superposé
      ctx.strokeStyle = PAL.ink2; ctx.globalAlpha = 0.85; ctx.fillStyle = PAL.ink;
      c.vars.forEach((v, j) => {
        const ax = L[0][j] * 400, ay = -L[1][j] * 400;
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(ax, ay); ctx.stroke();
        ctx.textAlign = ax >= 0 ? 'left' : 'right'; ctx.fillText(v.toUpperCase(), ax + (ax >= 0 ? 5 : -5) / k, ay);
      });
    }
  }

  function draw() {
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.translate(transform.x, transform.y); ctx.scale(transform.k, transform.k);
    drawDecor();
    const sel = state.selected ? nodeById.get(state.selected) : null;
    // liens
    if (links.length) {
      ctx.lineWidth = 0.6 / transform.k;
      for (const l of links) {
        const a = l.source, b = l.target;
        if (!a.vis || !b.vis) continue;
        const hot = sel && (a === sel || b === sel);
        if (sel && !hot) continue;
        ctx.globalAlpha = hot ? 0.9 : l.kind === 'franchise' ? 0.22 : 0.07;
        ctx.strokeStyle = hot ? PAL.ink : l.kind === 'franchise' ? PAL.yellow : colorOf(a.m);
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      }
    }
    // nœuds (atténués d'abord, puis actifs par-dessus)
    const active = [];
    for (const n of nodes) {
      if (!n.vis || n.hidden) continue;
      if (dimmed(n)) drawShape(n, colorOf(n.m), 0.09); else active.push(n);
    }
    for (const n of active) drawShape(n, colorOf(n.m), 0.92);
    // sélection / survol
    [sel, hover].forEach((n, i) => {
      if (!n || !n.vis || n.hidden) return;
      ctx.globalAlpha = 1; ctx.strokeStyle = i ? PAL.ink : PAL.yellow; ctx.lineWidth = 1.6 / transform.k;
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 4 / transform.k, 0, 6.2832); ctx.stroke();
    });
    // étiquettes
    if (state.names || state.search) {
      const lab = (state.search ? active.filter(n => n.match) : active).filter(n => !n.hidden)
        .sort((a, b) => b.m.vote_count - a.m.vote_count).slice(0, state.search ? 60 : Math.round(25 * transform.k ** 1.3));
      ctx.font = `${10.5 / transform.k}px "Hanken Grotesk", sans-serif`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      lab.forEach(n => { ctx.globalAlpha = 0.95; ctx.fillStyle = PAL.ink; ctx.fillText(n.m.title, n.x + n.r + 3 / transform.k, n.y); });
    }
    if (sel && !sel.hidden && sel.vis) {
      ctx.font = `600 ${12 / transform.k}px "Hanken Grotesk", sans-serif`; ctx.fillStyle = PAL.yellow; ctx.globalAlpha = 1;
      ctx.textAlign = 'left'; ctx.fillText(sel.m.title, sel.x + sel.r + 7 / transform.k, sel.y);
    }
    ctx.globalAlpha = 1;
    updateReadout();
  }

  // ---------- interactions ----------
  function nodeAt(px, py) {
    const [wx, wy] = transform.invert([px, py]);
    let best = null, bd = (10 / transform.k) ** 2;
    for (const n of nodes) {
      if (!n.vis || n.hidden) continue;
      const d = (n.x - wx) ** 2 + (n.y - wy) ** 2;
      if (d < Math.max(bd, n.r * n.r) && d < (n.r + 8 / transform.k) ** 2) { bd = d; best = n; }
    }
    return best;
  }

  const tip = () => document.getElementById('tooltip');
  function showTip(n, ev) {
    const t = tip(); if (!n) { t.hidden = true; return; }
    const m = n.m;
    t.innerHTML = `<div class="tt-k">${esc(m.year)} · ${esc(m.genres.slice(0, 2).join(' / ')).toUpperCase()}</div>
      <div class="tt-t">${esc(m.title)}</div>
      <div class="tt-g"><span>Note</span><b>${nf(m.vote_average, 1)}</b><span>Votes</span><b>${nf(m.vote_count)}</b>
      <span>Budget</span><b>${money(budget(m))}</b><span>Recettes</span><b>${money(revenue(m))}</b></div>
      <div class="tt-k" style="color:${TYP[m.type].color}">${TYP[m.type].label.toUpperCase()}${m.collection ? ' · ' + esc(m.collection) : ''}</div>`;
    t.hidden = false;
    const r = canvas.getBoundingClientRect();
    let x = ev.clientX + 16, y = ev.clientY + 16;
    if (x + 260 > window.innerWidth) x = ev.clientX - 270;
    if (y + 150 > window.innerHeight) y = ev.clientY - 150;
    t.style.left = x + 'px'; t.style.top = y + 'px';
  }

  let mouse = [0, 0];
  function updateReadout() {
    const el = document.getElementById('readout'); if (!el) return;
    const [wx, wy] = transform.invert(mouse);
    const vis = nodes.filter(n => n.vis && !n.hidden).length;
    el.innerHTML = `X ${wx.toFixed(1)} · Y ${wy.toFixed(1)}<br>${VIEWS.find(v => v.key === view).label.toUpperCase()} · ×${transform.k.toFixed(2)} · ${nf(vis)} FILMS<br>DONNÉES ${esc(state.meta.source === 'demo' ? 'DÉMO' : 'TMDB')} · ${esc(state.meta.generated || '')}`;
  }

  function resize() {
    const box = canvas.parentElement.getBoundingClientRect();
    W = box.width; H = box.height; dpr = window.devicePixelRatio || 1;
    canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    draw();
  }
  function fit(animate = true) {
    const k = Math.min(W, H) / 1000;
    const t = d3.zoomIdentity.translate(W / 2, H / 2 + 10).scale(k);
    d3.select(canvas).transition().duration(animate ? 600 : 0).call(zoom.transform, t);
  }

  function setView(v) {
    view = v;
    document.querySelectorAll('.view-pill').forEach(b => b.classList.toggle('on', b.dataset.view === v));
    const h = VIEWS.find(x => x.key === v);
    document.getElementById('view-help').textContent = h.help;
    if (v === 'acp' && state.colorBy !== 'cluster') { if (!state.clusters) computeClusters(); state.colorBy = 'cluster'; emit('color'); }
    setLayout();
  }

  function init() {
    canvas = document.getElementById('map');
    ctx = canvas.getContext('2d');
    zoom = d3.zoom().scaleExtent([0.2, 14]).on('zoom', e => { transform = e.transform; draw(); });
    d3.select(canvas).call(zoom).on('dblclick.zoom', null);
    canvas.addEventListener('mousemove', e => {
      const r = canvas.getBoundingClientRect(); mouse = [e.clientX - r.left, e.clientY - r.top];
      const n = nodeAt(...mouse);
      if (n !== hover) { hover = n; canvas.style.cursor = n ? 'pointer' : 'grab'; }
      showTip(n, e); if (!sim && !tween) draw();
    });
    canvas.addEventListener('mouseleave', () => { hover = null; showTip(null); draw(); });
    canvas.addEventListener('click', e => {
      const r = canvas.getBoundingClientRect(), n = nodeAt(e.clientX - r.left, e.clientY - r.top);
      state.selected = n ? n.m.id : null; emit('select', n ? n.m : null); draw();
    });
    document.getElementById('views').innerHTML = VIEWS.map(v =>
      `<button class="view-pill" data-view="${v.key}"><i></i>${v.label.toUpperCase()}</button>`).join('');
    document.querySelectorAll('.view-pill').forEach(b => b.onclick = () => setView(b.dataset.view));
    document.getElementById('zoom-in').onclick = () => d3.select(canvas).transition().call(zoom.scaleBy, 1.5);
    document.getElementById('zoom-out').onclick = () => d3.select(canvas).transition().call(zoom.scaleBy, 1 / 1.5);
    document.getElementById('zoom-fit').onclick = () => fit();
    document.getElementById('zoom-shot').onclick = () => {
      const a = document.createElement('a'); a.download = `cinema360_${view}.png`; a.href = canvas.toDataURL('image/png'); a.click();
    };
    window.addEventListener('resize', resize);
    resize(); fit(false);
    refreshVisible();
    setView('network');

    on('filter', () => { refreshVisible(); setLayout(); });
    on('color', () => { if (view === 'clusters' || view === 'orbit') setLayout(); else draw(); });
    on('redraw', () => draw());
    on('focus', id => {
      const n = nodeById.get(id); if (!n) return;
      state.selected = id; emit('select', n.m);
      const k = Math.max(transform.k, 2.2);
      d3.select(canvas).transition().duration(800).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - n.x * k, H / 2 - n.y * k).scale(k));
    });
    on('search', q => {
      q = (q || '').trim().toLowerCase(); state.search = q;
      nodes.forEach(n => {
        const m = n.m;
        n.match = !!q && (m.title.toLowerCase().includes(q) || (m.director || '').toLowerCase().includes(q) ||
          (m.collection || '').toLowerCase().includes(q) || (m.cast || []).some(c => c.toLowerCase().includes(q)));
      });
      draw();
    });
  }
  function refreshVisible() {
    const vis = new Set(state.M.map(m => m.id));
    nodes.forEach(n => n.vis = vis.has(n.m.id));
  }

  window.C360Map = { init, setView, computeClusters, groupList, VIEWS, getView: () => view, draw };
})();
