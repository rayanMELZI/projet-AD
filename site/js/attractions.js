/* CINÉMA 360 — les attractions : le Studio (produis ton film), le Quiz (devine le box-office), le Duel */
(function () {
  const C = window.C360;
  const { S, state, PAL, FAMILIES, FAM, TYP, budget, revenue, money, nf, pct, esc } = C;
  const lg = Math.log10, fin = v => v != null && isFinite(v);
  const f2 = (v, d = 1) => fin(v) ? v.toFixed(d).replace('.', ',') : '—';
  const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  const MONTHS_S = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];

  // =====================================================================
  //  LE STUDIO — un modèle « avant la sortie » : seulement ce qu'un producteur connaît
  // =====================================================================
  const FAM_DUMMIES = FAMILIES.filter(f => f.key !== 'drama'); // drame/romance = référence
  const PRED = [
    ['lb', 'Budget (log)', m => lg(budget(m))],
    ['rt', 'Durée', m => m.runtime],
    ['yr', 'Année', m => m.year],
    ['fr', 'Franchise / suite', m => +(m.type === 'Franchise')],
    ['vg', 'Adaptation de jeu vidéo', m => +!!m.is_vg],
    ['su', 'Sortie mai–août', m => +(m.month >= 5 && m.month <= 8)],
    ['ho', 'Sortie nov.–déc.', m => +(m.month >= 11)],
    ...FAM_DUMMIES.map(f => ['f_' + f.key, f.label, m => +(m.fam === f.key)])
  ];
  let model = null, modelKey = '';
  function fitModel() {
    let M = state.M.filter(m => m.hasMoney && m.runtime);
    let scope = 'la sélection';
    if (M.length < 80) { M = state.all.filter(m => m.hasMoney && m.runtime); scope = 'toute la base (sélection trop petite)'; }
    const key = M.length + '|' + state.infl + '|' + (M[0] && M[0].id);
    if (key === modelKey) return model;
    const cols = PRED.filter(p => new Set(M.map(p[2])).size > 1);
    const o = S.ols(M.map(m => cols.map(p => p[2](m))), M.map(m => lg(revenue(m))), cols.map(p => p[1]));
    modelKey = key;
    return model = o ? Object.assign(o, { cols, M, scope }) : null;
  }

  const prod = { title: '', fam: 'action', budget: 60e6, runtime: 115, year: 2025, month: 7, fr: false, vg: false };
  function studioPredict(r) {
    const x = { lb: lg(prod.budget), rt: prod.runtime, yr: prod.year, fr: +prod.fr, vg: +prod.vg, su: +(prod.month >= 5 && prod.month <= 8), ho: +(prod.month >= 11) };
    FAM_DUMMIES.forEach(f => x['f_' + f.key] = +(prod.fam === f.key));
    return r.beta[0] + S.sum(r.cols.map((p, j) => r.beta[j + 1] * x[p[0]]));
  }
  function verdict(roi, rev) {
    if (rev >= 1e9) return ['BLOCKBUSTER', 'gold', 'Le milliard ! Votre film entre dans le club très fermé des films à plus de 1 Md $.'];
    if (roi >= 5) return ['CARTON', 'gold', 'Recettes attendues de plus de cinq fois le budget.'];
    if (roi >= 2.5) return ['SUCCÈS', 'green', 'Au-dessus du seuil de rentabilité indicatif (×2,5 le budget, marketing et part des salles compris).'];
    if (roi >= 1) return ['TOUT JUSTE', 'orange', 'Les recettes couvrent le budget de production, mais probablement pas le marketing ni la part des exploitants.'];
    return ['FLOP', 'red', 'Recettes attendues inférieures au budget de production.'];
  }

  function studio(el) {
    const r = fitModel();
    if (!r) { el.innerHTML = '<div class="studio"><p class="small">Modèle non estimable pour cette sélection : élargissez les filtres.</p></div>'; return; }
    if (prod.year > state.Y1 || prod.year < state.Y0) prod.year = state.Y1;
    el.innerHTML = `<div class="studio">
      <div class="studio-intro"><div class="sec-k">Le studio · simulateur</div><h1>Produisez votre film.</h1>
        <p>Choisissez ce qu'un producteur décide <em>avant</em> la sortie. Un modèle de régression estimé sur ${nf(r.n)} films réels de ${r.scope} prédit les recettes mondiales.</p></div>
      <div class="studio-grid">
        <div class="poster-wrap"><div class="poster" id="st-poster"></div></div>
        <form class="studio-form" id="st-form" onsubmit="return false">
          <label class="fl">Titre du film</label>
          <input class="txt" id="st-title" maxlength="40" placeholder="Sans titre" value="${esc(prod.title)}">
          <label class="fl">Genre</label>
          <div class="chips" id="st-fam">${FAMILIES.map(f => `<button type="button" class="chip ${prod.fam === f.key ? 'on' : ''}" data-f="${f.key}"><i style="background:${f.color}"></i>${f.label}</button>`).join('')}</div>
          <label class="fl">Budget de production <output id="st-b-out"></output></label>
          <input type="range" id="st-b" min="${lg(1e6)}" max="${lg(4e8)}" step="0.01" value="${lg(prod.budget)}">
          <div class="two">
            <div><label class="fl">Durée <output id="st-rt-out"></output></label><input type="range" id="st-rt" min="80" max="180" step="1" value="${prod.runtime}"></div>
            <div><label class="fl">Année de sortie <output id="st-yr-out"></output></label><input type="range" id="st-yr" min="${state.Y0}" max="${state.Y1}" step="1" value="${prod.year}"></div>
          </div>
          <label class="fl">Mois de sortie</label>
          <div class="months" id="st-month">${MONTHS.map((mo, i) => `<button type="button" data-m="${i + 1}" class="${prod.month === i + 1 ? 'on' : ''}" title="${mo}">${MONTHS_S[i]}</button>`).join('')}</div>
          <div class="toggles">
            <label class="switch"><input type="checkbox" id="st-fr" ${prod.fr ? 'checked' : ''}><span></span> Suite ou franchise</label>
            <label class="switch"><input type="checkbox" id="st-vg" ${prod.vg ? 'checked' : ''}><span></span> Adapté d'un jeu vidéo</label>
          </div>
        </form>
        <div class="verdict" id="st-verdict"></div>
      </div>
      <div class="studio-more">
        <div><div class="sec-k">Ce que dit le modèle, à budget égal</div><ul class="effects" id="st-effects"></ul></div>
        <div><div class="sec-k">De vrais films comparables</div><ul class="sim" id="st-peers"></ul></div>
      </div>
      <p class="small">Régression linéaire (MCO) de log<sub>10</sub>(recettes) sur le budget, la durée, l'année, le mois de sortie, le genre, franchise et jeu vidéo. R² = ${f2(r.r2, 2)} : le modèle explique ${pct(r.r2)} des écarts de recettes entre films. Il décrit des associations observées, pas des effets causaux ; la fourchette couvre environ deux films sur trois.</p>
    </div>`;
    const $ = s => el.querySelector(s);
    const update = () => {
      const p = studioPredict(r), rev = 10 ** p, roi = rev / prod.budget;
      const lo = 10 ** (p - r.rmse), hi = 10 ** (p + r.rmse);
      const pWin = 1 - S.normCdf((lg(2.5 * prod.budget) - p) / r.rmse);
      const [v, cls, txt] = verdict(roi, rev), f = FAM[prod.fam];
      $('#st-b-out').textContent = money(prod.budget); $('#st-rt-out').textContent = prod.runtime + ' min'; $('#st-yr-out').textContent = prod.year;
      $('#st-poster').style.setProperty('--pc', f.color);
      $('#st-poster').innerHTML = `<div class="p-tag">${prod.fr ? 'Le retour tant attendu' : prod.vg ? 'Le jeu devient film' : 'Un film original'}</div>
        <div class="p-title">${esc(prod.title || 'Sans titre')}</div>
        <div class="p-genre">${f.label}</div>
        <div class="p-date">Au cinéma en ${MONTHS[prod.month - 1]} ${prod.year}</div>
        <div class="p-credits">UNE PRODUCTION CINÉMA 360 · BUDGET ${money(prod.budget).toUpperCase()} · DURÉE ${prod.runtime} MIN · ${prod.fr ? 'FRANCHISE' : 'ORIGINAL'}${prod.vg ? ' · D\'APRÈS LE JEU VIDÉO' : ''}</div>`;
      $('#st-verdict').innerHTML = `<div class="sec-k">Recettes mondiales attendues</div>
        <div class="v-rev">${money(rev)}</div>
        <div class="v-range">fourchette ${money(lo)} – ${money(hi)}</div>
        <div class="stamp ${cls}" data-v="${v}">${v}</div>
        <p>${txt}</p>
        <div class="v-row"><span>Multiplicateur attendu</span><b>×${f2(roi, 2)}</b></div>
        <div class="v-row"><span>Chance de dépasser ×2,5</span><b>${pct(pWin)}</b></div>
        <div class="meter"><i style="width:${Math.round(pWin * 100)}%"></i></div>`;
      // films réels comparables
      const peers = r.M.filter(m => m.fam === prod.fam && (m.type === 'Franchise') === prod.fr)
        .map(m => [m, Math.abs(lg(budget(m)) - lg(prod.budget)) * 3 + Math.abs(m.year - prod.year) / 8 + (m.is_vg === prod.vg ? 0 : 1)])
        .sort((a, b) => a[1] - b[1]).slice(0, 5).map(x => x[0]);
      $('#st-peers').innerHTML = peers.map(m => `<li><button data-film="${m.id}">${esc(m.title)} <small>${m.year} · ${money(budget(m))} → ${money(revenue(m))} · ×${f2(m.roi, 1)}</small></button></li>`).join('') || '<li class="small">Aucun film comparable dans la sélection.</li>';
      $('#st-peers').querySelectorAll('[data-film]').forEach(b => b.onclick = () => C.emit('goFilm', +b.dataset.film));
      const stamp = $('.stamp'); stamp.classList.remove('hit'); void stamp.offsetWidth; stamp.classList.add('hit');
    };
    // effets lisibles (coefficients significatifs, en multiplicateurs)
    const eff = r.cols.map((p, j) => ({ p, b: r.beta[j + 1], pv: r.p[j + 1] })).filter(e => e.p[0] !== 'lb' && e.p[0] !== 'rt' && e.p[0] !== 'yr' && e.pv < 0.05)
      .sort((a, b) => Math.abs(b.b) - Math.abs(a.b)).slice(0, 6);
    const bl = r.cols.findIndex(p => p[0] === 'lb');
    $('#st-effects').innerHTML = (bl >= 0 ? `<li><b>Budget ×2</b> → recettes ×${f2(2 ** r.beta[bl + 1], 2)}</li>` : '') +
      eff.map(e => `<li><b>${esc(e.p[1])}</b> → recettes ×${f2(10 ** e.b, 2)} <small>${e.p[0].startsWith('f_') ? 'vs drame / romance' : ''}</small></li>`).join('');
    $('#st-title').oninput = e => { prod.title = e.target.value; update(); };
    el.querySelectorAll('#st-fam .chip').forEach(b => b.onclick = () => { prod.fam = b.dataset.f; el.querySelectorAll('#st-fam .chip').forEach(x => x.classList.toggle('on', x === b)); update(); });
    $('#st-b').oninput = e => { prod.budget = Math.round(10 ** +e.target.value / 1e5) * 1e5; update(); };
    $('#st-rt').oninput = e => { prod.runtime = +e.target.value; update(); };
    $('#st-yr').oninput = e => { prod.year = +e.target.value; update(); };
    el.querySelectorAll('#st-month button').forEach(b => b.onclick = () => { prod.month = +b.dataset.m; el.querySelectorAll('#st-month button').forEach(x => x.classList.toggle('on', x === b)); update(); });
    $('#st-fr').onchange = e => { prod.fr = e.target.checked; update(); };
    $('#st-vg').onchange = e => { prod.vg = e.target.checked; update(); };
    update();
  }

  // =====================================================================
  //  LES JEUX
  // =====================================================================
  const quiz = { round: 0, score: 0, film: null, opts: null, answered: false, pick: null, used: new Set(), N: 6 };
  const duel = { a: null, b: null };

  function jeux(el, tab) {
    tab = tab === 'duel' ? 'duel' : 'quiz';
    el.innerHTML = `<div class="jeux">
      <div class="jeux-head"><div class="sec-k">Les jeux</div>
        <div class="jeux-tabs"><a href="#/jeux/quiz" class="${tab === 'quiz' ? 'on' : ''}">Devine le box-office</a><a href="#/jeux/duel" class="${tab === 'duel' ? 'on' : ''}">Le duel</a></div></div>
      <div id="jeux-body"></div></div>`;
    const body = el.querySelector('#jeux-body');
    if (tab === 'quiz') quizRender(body); else duelRender(body);
  }

  // ---------------- quiz ----------------
  function quizPool() {
    const known = state.M.filter(m => m.hasMoney && m.vote_count >= 150000);
    return known.length >= 20 ? known : state.M.filter(m => m.hasMoney);
  }
  function quizNext() {
    const pool = quizPool().filter(m => !quiz.used.has(m.id));
    if (!pool.length) { quiz.film = null; return; }
    const m = pool[Math.floor(Math.random() * pool.length)];
    quiz.used.add(m.id); quiz.film = m; quiz.answered = false;
    const rev = revenue(m), facs = [0.15, 0.3, 0.5, 2, 3.5, 6].sort(() => Math.random() - .5);
    const opts = [rev], seen = new Set([money(rev)]);
    for (const f of facs) { const v = rev * f; if (!seen.has(money(v)) && opts.length < 4) { opts.push(v); seen.add(money(v)); } }
    quiz.opts = opts.sort((a, b) => a - b);
  }
  function quizRender(body) {
    if (!quiz.film && quiz.round < quiz.N) { quizNext(); }
    if (!quiz.film) { body.innerHTML = '<p class="small">Pas assez de films avec des recettes connues dans la sélection : élargissez les filtres.</p>'; return; }
    if (quiz.round >= quiz.N) {
      const s = quiz.score, msg = s === quiz.N ? 'Sans faute : vous pouvez diriger un studio.' : s >= quiz.N * .6 ? 'Bel instinct de producteur.' : s >= quiz.N * .3 ? 'Le box-office est imprévisible : c\'est justement le propos de l\'étude.' : 'Rassurez-vous : les studios se trompent aussi.';
      body.innerHTML = `<div class="quiz-end"><div class="sec-k">Fin de la séance</div><div class="score-big">${s}<small>/${quiz.N}</small></div><p>${msg}</p><button class="btn-gold" id="q-again">Rejouer</button></div>`;
      body.querySelector('#q-again').onclick = () => { Object.assign(quiz, { round: 0, score: 0, film: null, answered: false, pick: null }); quizRender(body); };
      return;
    }
    const m = quiz.film, rev = revenue(m);
    body.innerHTML = `<div class="quiz">
      <div class="quiz-progress">${Array.from({ length: quiz.N }, (_, i) => `<i class="${i < quiz.round ? 'done' : i === quiz.round ? 'cur' : ''}"></i>`).join('')}<span>Question ${quiz.round + 1} / ${quiz.N} · score ${quiz.score}</span></div>
      <div class="quiz-card">
        <div class="q-film" style="--pc:${FAM[m.fam].color}">
          <div class="sec-k">${m.year} · ${esc(m.genres.slice(0, 3).join(' / '))}</div>
          <h2>${esc(m.title)}</h2>
          <p>Réalisé par <b>${esc(m.director || '—')}</b>${m.cast && m.cast.length ? `<br>avec ${esc(m.cast.slice(0, 3).join(', '))}` : ''}</p>
          <div class="q-budget"><span>Budget de production</span><b>${money(budget(m))}</b></div>
          ${m.collection ? `<div class="q-tag">Franchise · ${esc(m.collection)}</div>` : ''}
        </div>
        <div class="q-ask"><h3>Combien a-t-il rapporté dans le monde ?</h3>
          <div class="q-opts">${quiz.opts.map((v, i) => `<button data-i="${i}">${money(v)}</button>`).join('')}</div>
          <div class="q-reveal" id="q-reveal" hidden></div></div>
      </div></div>`;
    // affiche la réponse ; « count » = false quand on revient sur une question déjà répondue (ex. après un passage par le duel)
    const reveal = (i, count) => {
      const v = quiz.opts[i], ok = v === rev;
      if (count && ok) quiz.score++;
      body.querySelectorAll('.q-opts button').forEach(x => { const xv = quiz.opts[+x.dataset.i]; x.classList.add(xv === rev ? 'good' : +x.dataset.i === i ? 'bad' : 'off'); });
      const rv = body.querySelector('#q-reveal'); rv.hidden = false;
      rv.innerHTML = `<b class="${ok ? 'ok' : 'ko'}">${ok ? 'Bonne réponse !' : 'Raté.'}</b> ${esc(m.title)} a rapporté <b>${money(rev)}</b> pour un budget de ${money(budget(m))}, soit <b>×${f2(m.roi, 1)}</b>. ${verdict(m.roi, rev)[0] === 'FLOP' ? 'Un flop.' : m.roi >= 2.5 ? 'Un succès rentable.' : 'Rentabilité incertaine.'}
        <div class="q-actions"><button class="btn-ghost" data-film="${m.id}">Voir son fauteuil</button><button class="btn-gold" id="q-next">${quiz.round + 1 < quiz.N ? 'Question suivante →' : 'Voir mon score'}</button></div>`;
      rv.querySelector('[data-film]').onclick = () => C.emit('goFilm', m.id);
      rv.querySelector('#q-next').onclick = () => { quiz.round++; quiz.film = null; quiz.answered = false; quiz.pick = null; quizRender(body); };
    };
    body.querySelectorAll('.q-opts button').forEach(b => b.onclick = () => {
      if (quiz.answered) return;
      quiz.answered = true; quiz.pick = +b.dataset.i;
      reveal(quiz.pick, true);
    });
    if (quiz.answered && quiz.pick != null) reveal(quiz.pick, false);
  }

  // ---------------- duel ----------------
  const DUEL_STATS = [
    ['Budget', m => budget(m), money, true], ['Recettes mondiales', m => revenue(m), money, true],
    ['Rentabilité', m => m.roi, v => '×' + f2(v, 1), true], ['Note IMDb', m => m.vote_average, v => f2(v, 1), false],
    ['Votes IMDb', m => m.vote_count, nf, true], ['Vues Wikipédia / mois', m => m.popularity, nf, true],
    ['Heures vues sur Netflix', m => m.netflix.length ? S.sum(m.netflix.map(r => r.hours)) : null, v => C.big(v) + ' h', true]];
  function duelDefault() {
    const top = state.M.filter(m => m.hasMoney).sort((a, b) => b.vote_count - a.vote_count);
    if (!duel.a && top[0]) duel.a = top[0].id;
    if (!duel.b && top[1]) duel.b = top.find(m => m.id !== duel.a).id;
  }
  function duelAdd(id) {
    if (duel.a === id || duel.b === id) return;
    if (!duel.a || duel.pendingSide === 'a') { duel.a = id; duel.pendingSide = 'b'; } else { duel.b = id; duel.pendingSide = 'a'; }
  }
  function picker(side) {
    return `<div class="d-pick"><input data-side="${side}" placeholder="Changer de film…" autocomplete="off"><div class="d-res" hidden></div></div>`;
  }
  function duelRender(body) {
    duelDefault();
    const A = state.byId.get(duel.a), B = state.byId.get(duel.b);
    if (!A || !B) { body.innerHTML = '<p class="small">Choisissez deux films.</p>'; return; }
    let sa = 0, sb = 0;
    const rows = DUEL_STATS.map(([l, f, fmt, logS]) => {
      const va = f(A), vb = f(B);
      if (!fin(va) && !fin(vb)) return '';
      const sc = v => !fin(v) || v <= 0 ? 0 : logS ? Math.max(0.04, lg(v) / lg(Math.max(fin(va) ? va : 0, fin(vb) ? vb : 0, 10))) : v / 10;
      const wa = fin(va) && (!fin(vb) || va > vb), wb = fin(vb) && (!fin(va) || vb > va);
      const pa = sc(va), pb = sc(vb);
      if (l !== 'Budget') { sa += wa; sb += wb; }
      return `<div class="d-row"><div class="d-v l ${wa ? 'win' : ''}">${fin(va) ? fmt(va) : '—'}</div><div class="d-bar l"><i style="width:${pa * 100}%"></i></div>
        <div class="d-lab">${l}</div><div class="d-bar r"><i style="width:${pb * 100}%"></i></div><div class="d-v r ${wb ? 'win' : ''}">${fin(vb) ? fmt(vb) : '—'}</div></div>`;
    }).join('');
    const card = (m, side, s, win) => `<div class="d-card ${win ? 'winner' : ''}" style="--pc:${FAM[m.fam].color}">
      ${picker(side)}<div class="sec-k">${m.year} · ${esc(FAM[m.fam].label)}</div><h2>${esc(m.title)}</h2>
      <p>${esc(m.director || '')}</p><div class="d-score">${s}</div>${win ? '<div class="d-crown">Vainqueur</div>' : ''}
      <button class="btn-ghost sm" data-film="${m.id}">Voir son fauteuil</button></div>`;
    body.innerHTML = `<div class="duel">
      <div class="d-cards">${card(A, 'a', sa, sa > sb)}<div class="d-vs">VS</div>${card(B, 'b', sb, sb > sa)}</div>
      <div class="d-rows">${rows}</div>
      <p class="small">Un point par indicateur gagné (le budget ne compte pas : dépenser plus n'est pas une victoire). Barres en échelle logarithmique, sauf la note. Montants ${state.infl ? 'en dollars constants 2025' : 'en dollars courants'}.</p></div>`;
    body.querySelectorAll('[data-film]').forEach(b => b.onclick = () => C.emit('goFilm', +b.dataset.film));
    body.querySelectorAll('.d-pick input').forEach(inp => {
      const box = inp.nextElementSibling;
      inp.oninput = () => {
        const q = inp.value.trim().toLowerCase();
        if (q.length < 2) { box.hidden = true; return; }
        const res = state.all.filter(m => m.title.toLowerCase().includes(q)).sort((a, b) => b.vote_count - a.vote_count).slice(0, 7);
        box.innerHTML = res.map(m => `<button data-id="${m.id}">${esc(m.title)} <small>${m.year}</small></button>`).join('') || '<span class="small">Aucun film</span>';
        box.hidden = false;
        box.querySelectorAll('[data-id]').forEach(b => b.onmousedown = e => { e.preventDefault(); duel[inp.dataset.side] = +b.dataset.id; duelRender(body); });
      };
      inp.onblur = () => setTimeout(() => box.hidden = true, 150);
    });
  }

  C.on('filter', () => { modelKey = ''; quiz.used.clear(); });
  window.C360Attr = { studio, jeux, duelAdd };
})();
