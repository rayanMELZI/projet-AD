/* CINÉMA 360 — la salle : chaque fauteuil est un film (D3 zoom + canvas)
 * Placements : ANNÉE · GENRE · BOX-OFFICE · NOTE · PROFILS (K-means)
 * Géométrie : rangées en arc de cercle face à l'écran ; dans chaque rangée,
 * les films les plus votés occupent les places du centre (les « meilleures places »). */
(function () {
  const { state, on, emit, PAL, FAMILIES, FAM, TYPES, TYP, CLUSTER_COLORS, colorOf, S, budget, revenue, money, nf, esc } = window.C360;

  const VIEWS = [
    { key: 'annee', label: 'Par année', title: 'Une rangée par année', help: 'Les films les plus récents sont au premier rang, ceux de 2000 au fond. Au centre de chaque rangée, les films les plus votés : les meilleures places.' },
    { key: 'genre', label: 'Par genre', title: 'Un bloc par famille de genre', help: 'Chaque bloc de rangées regroupe une famille de genre, de la plus nombreuse (devant) à la moins nombreuse (au fond).' },
    { key: 'boxoffice', label: 'Par box-office', title: 'Les recettes décident du rang', help: 'Les plus grosses recettes mondiales sont au premier rang. Seuls les films aux recettes connues ont un billet.' },
    { key: 'note', label: 'Par note IMDb', title: 'Les mieux notés devant', help: 'Une tranche de note IMDb par bloc : les films les mieux notés sont au premier rang.' },
    { key: 'profils', label: 'Par profil', title: 'Les familles de films (K-means)', help: 'Profils obtenus par K-means sur budget, recettes, rentabilité, note, votes, vues Wikipédia, durée et année. Films sans données financières : hors salle.' },
  ];

  // ---------- géométrie de la salle ----------
  const CY = -620;             // centre des arcs (au-dessus de l'écran)
  const R_SCREEN = 540, R0 = 640;
  const SP = 10.5, ROW = 12.5, GROUP_GAP = 16, SEAT = 7.2;
  const TMAX = 0.64, AISLE = 0.215;

  let canvas, ctx, W = 0, H = 0, dpr = 1, transform = d3.zoomIdentity, zoom;
  let view = 'annee', tween = null, hover = null, groupLabels = [], empties = [], extent = null;
  const nodes = state.all.map(m => ({ m, x: 0, y: 960, a: 0, th: 0, alpha: 0, vis: true, placed: false }));
  const nodeById = new Map(nodes.map(n => [n.m.id, n]));

  // ---------- regroupement / couleurs ----------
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

  // ---------- K-means + ACP (utilisés par le placement « profils » et la couleur « profil ») ----------
  const PCA_VARS = [
    ['Budget (log)', m => Math.log10(m.budget)], ['Recettes (log)', m => Math.log10(m.revenue)],
    ['Rentabilité (log)', m => Math.log10(m.roi)], ['Note', m => m.vote_average],
    ['Votes (log)', m => Math.log10(m.vote_count + 1)], ['Vues Wikipédia (log)', m => Math.log10(m.popularity)],
    ['Durée', m => m.runtime || 105], ['Année', m => m.year]];
  function computeClusters(k = 5) {
    const base = state.all.filter(m => m.hasMoney && m.vote_count > 0 && m.popularity && m.runtime);
    const X = base.map(m => PCA_VARS.map(v => v[1](m)));
    const { Z, mu, sd } = S.standardize(X);
    const km = S.kmeans(Z, k, { seed: 11, nInit: 4 });
    const pca = S.pca(Z);
    const names = window.C360.nameClusters(km.centroids, ['lb', 'lr', 'roi', 'note', 'lv', 'lp', 'rt', 'yr']);
    state.clusters = { k, base, X, Z, mu, sd, km, pca, names, vars: PCA_VARS.map(v => v[0]),
      byId: new Map(base.map((m, i) => [m.id, km.labels[i]])), pcaById: new Map(base.map((m, i) => [m.id, pca.scores[i]])) };
  }

  // ---------- groupes de rangées pour chaque placement ----------
  const byVotes = (a, b) => (b.m.vote_count || 0) - (a.m.vote_count || 0);
  function groupsFor(v, vis) {
    if (v === 'annee') {
      const g = d3.group(vis, n => n.m.year);
      return [...g.keys()].sort((a, b) => b - a).map(y => ({ label: String(y), color: PAL.ink2, items: g.get(y).sort(byVotes) }));
    }
    if (v === 'genre') {
      const g = d3.group(vis, n => n.m.fam);
      return FAMILIES.filter(f => g.has(f.key)).map(f => ({ label: f.label, color: f.color, items: g.get(f.key).sort(byVotes) }))
        .sort((a, b) => b.items.length - a.items.length);
    }
    if (v === 'boxoffice') {
      const bins = [[1e9, Infinity, 'Plus de 1 Md $'], [5e8, 1e9, '500 M – 1 Md $'], [2e8, 5e8, '200 – 500 M $'], [1e8, 2e8, '100 – 200 M $'],
        [5e7, 1e8, '50 – 100 M $'], [2e7, 5e7, '20 – 50 M $'], [5e6, 2e7, '5 – 20 M $'], [0, 5e6, 'Moins de 5 M $']];
      const mm = vis.filter(n => n.m.revenue);
      return bins.map(([lo, hi, l]) => ({ label: l, color: PAL.yellow, items: mm.filter(n => revenue(n.m) >= lo && revenue(n.m) < hi).sort((a, b) => revenue(b.m) - revenue(a.m)) }))
        .filter(g => g.items.length);
    }
    if (v === 'note') {
      const bins = [[8, 11, 'Note ≥ 8'], [7.5, 8, '7,5 – 8'], [7, 7.5, '7 – 7,5'], [6.5, 7, '6,5 – 7'], [6, 6.5, '6 – 6,5'], [5.5, 6, '5,5 – 6'], [0, 5.5, 'Moins de 5,5']];
      return bins.map(([lo, hi, l]) => ({ label: l, color: PAL.ink2, items: vis.filter(n => n.m.vote_average >= lo && n.m.vote_average < hi).sort(byVotes) }))
        .filter(g => g.items.length);
    }
    if (v === 'profils') {
      if (!state.clusters) computeClusters();
      const c = state.clusters, g = d3.group(vis.filter(n => c.byId.has(n.m.id)), n => c.byId.get(n.m.id));
      return c.names.map((nm, i) => ({ label: nm, color: CLUSTER_COLORS[i], items: (g.get(i) || []).sort(byVotes) }))
        .filter(x => x.items.length).sort((a, b) => b.items.length - a.items.length);
    }
    return [];
  }

  // places d'une rangée de rayon r : angles triés du centre vers les bords (allées exclues)
  function rowSlots(r) {
    const step = SP / r, gap = (SP * 1.15) / r, out = [];
    for (let t = -TMAX; t <= TMAX + 1e-9; t += step) {
      if (Math.abs(Math.abs(t) - AISLE) < gap) continue;
      out.push(t);
    }
    return out;
  }
  const pos = (r, t) => [r * Math.sin(t), CY + r * Math.cos(t)];

  function layout() {
    nodes.forEach(n => n.vis = false);
    const visSet = new Set(state.M.map(m => m.id));
    const vis = nodes.filter(n => visSet.has(n.m.id));
    const groups = groupsFor(view, vis);
    let r = R0, rang = 0;
    groupLabels = []; empties = [];
    groups.forEach(g => {
      const r0 = r;
      let i = 0;
      while (i < g.items.length) {
        rang++;
        const slots = rowSlots(r), byAngle = [...slots].sort((a, b) => a - b);
        const center = [...slots].sort((a, b) => Math.abs(a) - Math.abs(b) || a - b);
        const used = new Set();
        for (const t of center) {
          if (i >= g.items.length) break;
          const n = g.items[i++], [x, y] = pos(r, t);
          n.tx = x; n.ty = y; n.th = t; n.vis = true; n.rang = rang; n.seat = byAngle.indexOf(t) + 1; n.group = g.label;
          used.add(t);
        }
        slots.forEach(t => { if (!used.has(t)) { const [x, y] = pos(r, t); empties.push([x, y, t]); } });
        r += ROW;
      }
      const tl = -TMAX - 26 / r0, [lx, ly] = pos(r0 + (r - ROW - r0) / 2, tl);
      groupLabels.push({ x: lx, y: ly, label: g.label, n: g.items.length, color: g.color });
      r += GROUP_GAP;
    });
    const rMax = r;
    extent = { x0: Math.sin(-TMAX) * rMax - 170, x1: Math.sin(TMAX) * rMax + 40, y0: CY + R_SCREEN - 60, y1: CY + rMax + 30, rMax };
    animate();
  }

  function animate() {
    if (tween) tween.stop();
    const entry = [0, (extent ? extent.y1 : 900) + 120];
    nodes.forEach(n => {
      n.sx = n.x; n.sy = n.y; n.sa = n.alpha;
      if (n.vis) { if (!n.placed) { n.sx = entry[0] + (Math.random() - .5) * 400; n.sy = entry[1]; n.sa = 0; } n.ta = 1; n.placed = true; }
      else { n.tx = n.x; n.ty = n.y; n.ta = 0; }
      n.delay = n.vis ? Math.min(380, (n.rang || 0) * 4) + Math.random() * 120 : 0;
    });
    const t0 = performance.now(), D = 900;
    tween = d3.timer(() => {
      const now = performance.now() - t0;
      let done = true;
      for (const n of nodes) {
        const t = Math.max(0, Math.min(1, (now - n.delay) / D)), e = d3.easeCubicInOut(t);
        if (t < 1) done = false;
        n.x = n.sx + (n.tx - n.sx) * e; n.y = n.sy + (n.ty - n.sy) * e; n.alpha = n.sa + (n.ta - n.sa) * e;
        if (!n.vis && t >= 1) n.placed = false;
      }
      draw();
      if (done) { tween.stop(); tween = null; }
    });
  }

  // ---------- rendu ----------
  function dimmed(n) {
    const h = state.highlight;
    if (state.search) return !n.match;
    if (state.selected) return n.m.id !== state.selected && !(sameFranchise(n));
    if (!h) return false;
    if (h.kind === 'type') return n.m.type !== h.key;
    return groupKey(n.m) !== h.key;
  }
  function sameFranchise(n) {
    const s = nodeById.get(state.selected);
    return s && s.m.collection && n.m.collection === s.m.collection;
  }

  // fauteuil dessiné dans son propre repère (l'écran est vers -y) : assise colorée + dossier
  function drawSeat(n, col, alpha, scale) {
    const s = SEAT * (scale || 1);
    ctx.save();
    ctx.translate(n.x, n.y); ctx.rotate(-n.th);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = col;
    ctx.fillRect(-s / 2, -s / 2, s, s * 0.66);
    // dossier : doré pour les franchises
    ctx.fillStyle = n.m.type === 'Franchise' ? PAL.yellow : 'rgba(0,0,0,.55)';
    ctx.fillRect(-s / 2, s * 0.26, s, s * 0.3);
    if (n.m.type === 'Adaptation JV') {
      ctx.fillStyle = PAL.ink; const d = s * 0.26;
      ctx.beginPath(); ctx.moveTo(0, -d * 1.4); ctx.lineTo(d, -s * 0.17); ctx.lineTo(0, d * 0.7); ctx.lineTo(-d, -s * 0.17); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  }

  function drawRoom() {
    const k = transform.k, e = extent;
    if (!e) return;
    // faisceau du projecteur
    const px = 0, py = e.y1 + 40;
    const [sx0, sy0] = pos(R_SCREEN, -0.5), [sx1, sy1] = pos(R_SCREEN, 0.5);
    const gb = ctx.createLinearGradient(0, py, 0, sy0);
    gb.addColorStop(0, 'rgba(255,236,190,0.10)'); gb.addColorStop(1, 'rgba(255,236,190,0.015)');
    ctx.globalAlpha = 1; ctx.fillStyle = gb;
    ctx.beginPath(); ctx.moveTo(px - 6, py); ctx.lineTo(sx0, sy0 + 10); ctx.lineTo(sx1, sy1 + 10); ctx.lineTo(px + 6, py); ctx.closePath(); ctx.fill();
    // projecteur
    ctx.fillStyle = PAL.yellow; ctx.beginPath(); ctx.arc(px, py + 6, 6, 0, 6.2832); ctx.fill();
    // écran
    ctx.save();
    ctx.shadowColor = 'rgba(255,240,200,.65)'; ctx.shadowBlur = 40 * Math.min(1, k * 2);
    ctx.strokeStyle = '#f6ecd4'; ctx.lineWidth = 9; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(0, CY, R_SCREEN, Math.PI / 2 + 0.5, Math.PI / 2 - 0.5, true); ctx.stroke();
    ctx.restore();
    // rideaux de part et d'autre de l'écran
    [-1, 1].forEach(sg => {
      const [x, y] = pos(R_SCREEN, sg * 0.56);
      ctx.fillStyle = '#6a1424'; ctx.globalAlpha = 0.9;
      ctx.beginPath(); ctx.ellipse(x, y - 6, 12, 26, sg * 0.5, 0, 6.2832); ctx.fill();
    });
    ctx.globalAlpha = 1;
    ctx.font = `500 ${10.5 / k}px "DM Mono", monospace`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = PAL.muted; ctx.fillText('É C R A N', 0, CY + R_SCREEN - 22 / k);
    // places vides
    ctx.strokeStyle = '#4a2a2e'; ctx.lineWidth = 0.8;
    ctx.globalAlpha = 0.55;
    for (const [x, y, t] of empties) {
      ctx.save(); ctx.translate(x, y); ctx.rotate(-t); ctx.strokeRect(-SEAT / 2, -SEAT / 2, SEAT, SEAT * 0.9); ctx.restore();
    }
    // étiquettes des blocs
    // une ligne par bloc : « libellé  n » ; on saute une étiquette trop proche de la précédente (à l'écran)
    ctx.globalAlpha = 1; ctx.textAlign = 'right';
    let lastY = -Infinity;
    groupLabels.forEach(g => {
      const sy = g.y * k;
      if (sy - lastY < 15) return;
      lastY = sy;
      ctx.font = `400 ${10 / k}px "DM Mono", monospace`; ctx.fillStyle = PAL.dim;
      const cnt = ' ' + nf(g.n);
      ctx.fillText(cnt, g.x, g.y);
      const w = ctx.measureText(cnt).width;
      ctx.font = `600 ${12 / k}px "DM Sans", sans-serif`; ctx.fillStyle = g.color;
      ctx.fillText(g.label, g.x - w - 3 / k, g.y);
    });
  }

  function draw() {
    if (!ctx || !W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.translate(transform.x, transform.y); ctx.scale(transform.k, transform.k);
    drawRoom();
    const sel = state.selected ? nodeById.get(state.selected) : null;
    if (sel && sel.vis) {
      const g = ctx.createRadialGradient(sel.x, sel.y, 0, sel.x, sel.y, 70);
      g.addColorStop(0, 'rgba(255,236,190,.35)'); g.addColorStop(1, 'rgba(255,236,190,0)');
      ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.beginPath(); ctx.arc(sel.x, sel.y, 70, 0, 6.2832); ctx.fill();
    }
    const active = [];
    for (const n of nodes) {
      if (n.alpha <= 0.01) continue;
      if (dimmed(n)) drawSeat(n, colorOf(n.m), 0.13 * n.alpha); else active.push(n);
    }
    for (const n of active) drawSeat(n, colorOf(n.m), 0.95 * n.alpha);
    // titres des films trouvés par la recherche / de la franchise sélectionnée
    const lab = state.search ? active.filter(n => n.match).sort(byVotes).slice(0, 40) : [];
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.font = `500 ${11 / transform.k}px "DM Sans", sans-serif`;
    lab.forEach(n => { ctx.globalAlpha = 0.95; ctx.fillStyle = PAL.ink; ctx.fillText(n.m.title, n.x + 7, n.y); });
    [sel, hover].forEach((n, i) => {
      if (!n || !n.vis) return;
      ctx.save(); ctx.shadowColor = colorOf(n.m); ctx.shadowBlur = 18;
      drawSeat(n, i ? PAL.ink : colorOf(n.m), 1, 1.9); ctx.restore();
      if (!i) {
        ctx.globalAlpha = 1; ctx.font = `700 ${13 / transform.k}px "DM Sans", sans-serif`; ctx.fillStyle = PAL.yellow;
        ctx.fillText(n.m.title, n.x + 12 / Math.sqrt(transform.k) + 6, n.y);
      }
    });
    ctx.globalAlpha = 1;
  }

  // ---------- interactions ----------
  function nodeAt(px, py) {
    const [wx, wy] = transform.invert([px, py]);
    let best = null, bd = Math.max(SEAT, 9 / transform.k) ** 2;
    for (const n of nodes) {
      if (!n.vis || n.alpha < 0.5) continue;
      const d = (n.x - wx) ** 2 + (n.y - wy) ** 2;
      if (d < bd) { bd = d; best = n; }
    }
    return best;
  }

  const tip = () => document.getElementById('tooltip');
  function showTip(n, ev) {
    const t = tip(); if (!n) { t.hidden = true; return; }
    const m = n.m;
    t.innerHTML = `<div class="tt-k">Rang ${n.rang} · fauteuil ${n.seat}</div>
      <div class="tt-t">${esc(m.title)}</div>
      <div class="tt-s">${m.year} · ${esc(m.genres.slice(0, 2).join(' / '))}${m.director ? ' · ' + esc(m.director) : ''}</div>
      <div class="tt-g"><span>Note</span><b>${nf(m.vote_average, 1)}</b><span>Votes</span><b>${nf(m.vote_count)}</b>
      <span>Budget</span><b>${money(budget(m))}</b><span>Recettes</span><b>${money(revenue(m))}</b></div>
      <div class="tt-k" style="color:${TYP[m.type].color}">${TYP[m.type].label}${m.collection ? ' · ' + esc(m.collection) : ''}</div>`;
    t.hidden = false;
    let x = ev.clientX + 18, y = ev.clientY + 18;
    if (x + 270 > window.innerWidth) x = ev.clientX - 280;
    if (y + 170 > window.innerHeight) y = ev.clientY - 170;
    t.style.left = x + 'px'; t.style.top = y + 'px';
  }

  function resize() {
    if (!canvas) return;
    const box = canvas.parentElement.getBoundingClientRect();
    if (!box.width) return;
    const first = !W;
    W = box.width; H = box.height; dpr = window.devicePixelRatio || 1;
    canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    if (first) fit(false); else draw();
  }
  function fit(animate = true) {
    if (!extent || !W) return;
    const e = extent, bw = e.x1 - e.x0, bh = e.y1 - e.y0 + 60;
    const padTop = 150, padBottom = 90;
    const side = W > 1100 ? 280 : 0; // place laissée à la légende, en bas à gauche
    const k = Math.min((W - side) / (bw * 1.04), (H - padTop - padBottom) / bh);
    const t = d3.zoomIdentity.translate((W + side) / 2 - (e.x0 + bw / 2) * k, padTop - e.y0 * k).scale(k);
    d3.select(canvas).transition().duration(animate ? 650 : 0).call(zoom.transform, t);
  }

  function setView(v) {
    if (v === 'acp') v = 'profils';
    if (!VIEWS.some(x => x.key === v)) v = 'annee';
    view = v;
    document.querySelectorAll('.place-pill').forEach(b => b.classList.toggle('on', b.dataset.view === v));
    const h = VIEWS.find(x => x.key === v);
    document.getElementById('salle-title').textContent = h.title;
    document.getElementById('salle-help').textContent = h.help;
    if (v === 'profils' && state.colorBy !== 'cluster') { if (!state.clusters) computeClusters(); state.colorBy = 'cluster'; emit('color'); }
    layout();
    setTimeout(() => fit(true), 60);
  }

  function focus(id) {
    const n = nodeById.get(id); if (!n) return;
    state.selected = id; emit('select', n.m);
    if (!n.vis) { draw(); return; }
    const k = Math.max(transform.k, 2.6), x = n.tx ?? n.x, y = n.ty ?? n.y;
    const off = W > 900 ? 190 : 0; // laisse la place au billet à droite
    d3.select(canvas).transition().duration(850).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - off - x * k, H / 2 - y * k).scale(k));
  }

  function init() {
    canvas = document.getElementById('map');
    ctx = canvas.getContext('2d');
    zoom = d3.zoom().scaleExtent([0.08, 14]).on('zoom', e => { transform = e.transform; draw(); });
    d3.select(canvas).call(zoom).on('dblclick.zoom', null);
    canvas.addEventListener('mousemove', e => {
      const r = canvas.getBoundingClientRect();
      const n = nodeAt(e.clientX - r.left, e.clientY - r.top);
      if (n !== hover) { hover = n; canvas.style.cursor = n ? 'pointer' : 'grab'; if (!tween) draw(); }
      showTip(n, e);
    });
    canvas.addEventListener('mouseleave', () => { hover = null; showTip(null); draw(); });
    canvas.addEventListener('click', e => {
      const r = canvas.getBoundingClientRect(), n = nodeAt(e.clientX - r.left, e.clientY - r.top);
      state.selected = n ? n.m.id : null; emit('select', n ? n.m : null); draw();
    });
    document.getElementById('placements').innerHTML = VIEWS.map((v, i) =>
      `<button class="place-pill" data-view="${v.key}" title="Touche ${i + 1}">${v.label}</button>`).join('');
    document.querySelectorAll('.place-pill').forEach(b => b.onclick = () => setView(b.dataset.view));
    document.getElementById('zoom-in').onclick = () => d3.select(canvas).transition().call(zoom.scaleBy, 1.5);
    document.getElementById('zoom-out').onclick = () => d3.select(canvas).transition().call(zoom.scaleBy, 1 / 1.5);
    document.getElementById('zoom-fit').onclick = () => fit();
    document.getElementById('zoom-shot').onclick = () => {
      const a = document.createElement('a'); a.download = `cinema360_salle_${view}.png`; a.href = canvas.toDataURL('image/png'); a.click();
    };
    window.addEventListener('resize', resize);
    setView('annee');
    resize();

    on('filter', () => layout());
    on('color', () => draw());
    on('redraw', () => draw());
    on('focus', id => focus(id));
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

  const seatOf = id => { const n = nodeById.get(id); return n && n.vis ? { rang: n.rang, seat: n.seat } : null; };

  window.C360Map = { init, setView, computeClusters, groupList, VIEWS, getView: () => view, draw, resize, fit, seatOf };
})();
