/* CINÉMA 360 — moteur statistique (sans dépendance)
 * Corrélations, régression OLS, tests, K-means, ACP, k-NN. */
(function () {
  const S = {};

  S.sum = a => a.reduce((s, v) => s + v, 0);
  S.mean = a => a.length ? S.sum(a) / a.length : NaN;
  S.quantile = (a, q) => {
    if (!a.length) return NaN;
    const s = [...a].sort((x, y) => x - y), p = (s.length - 1) * q, i = Math.floor(p);
    return s[i + 1] !== undefined ? s[i] + (p - i) * (s[i + 1] - s[i]) : s[i];
  };
  S.median = a => S.quantile(a, 0.5);
  S.std = a => {
    const m = S.mean(a);
    return Math.sqrt(S.sum(a.map(v => (v - m) ** 2)) / Math.max(1, a.length - 1));
  };
  S.log10 = v => Math.log10(Math.max(v, 1e-9));

  // rangs moyens (gestion des ex-aequo)
  S.rank = a => {
    const idx = a.map((v, i) => [v, i]).sort((x, y) => x[0] - y[0]);
    const r = new Array(a.length);
    for (let i = 0; i < idx.length;) {
      let j = i;
      while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++;
      const avg = (i + j) / 2 + 1;
      for (let k = i; k <= j; k++) r[idx[k][1]] = avg;
      i = j + 1;
    }
    return r;
  };

  S.pearson = (x, y) => {
    const n = x.length; if (n < 3) return NaN;
    const mx = S.mean(x), my = S.mean(y);
    let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < n; i++) {
      const dx = x[i] - mx, dy = y[i] - my;
      sxy += dx * dy; sxx += dx * dx; syy += dy * dy;
    }
    return sxy / Math.sqrt(sxx * syy);
  };
  S.spearman = (x, y) => S.pearson(S.rank(x), S.rank(y));

  // fonction de répartition normale (Abramowitz-Stegun)
  S.normCdf = z => {
    const t = 1 / (1 + 0.2316419 * Math.abs(z));
    const d = 0.3989423 * Math.exp(-z * z / 2);
    const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    return z > 0 ? 1 - p : p;
  };
  // p-value bilatérale (approximation normale de la loi de Student, n > 30)
  S.pTwo = z => 2 * (1 - S.normCdf(Math.abs(z)));
  S.corrP = (r, n) => S.pTwo(r * Math.sqrt((n - 2) / Math.max(1e-12, 1 - r * r)));

  S.strength = r => {
    const a = Math.abs(r);
    return a < 0.1 ? 'négligeable' : a < 0.3 ? 'faible' : a < 0.5 ? 'modérée' : a < 0.7 ? 'forte' : 'très forte';
  };
  S.fmtP = p => p < 0.001 ? 'p < 0,001' : 'p = ' + p.toFixed(3).replace('.', ',');

  // régression linéaire simple
  S.linfit = (x, y) => {
    const mx = S.mean(x), my = S.mean(y);
    let sxy = 0, sxx = 0;
    for (let i = 0; i < x.length; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) ** 2; }
    const b = sxy / sxx;
    return { slope: b, intercept: my - b * mx };
  };

  // inversion de matrice (Gauss-Jordan)
  S.inv = A => {
    const n = A.length, M = A.map((r, i) => [...r, ...Array.from({ length: n }, (_, j) => +(i === j))]);
    for (let c = 0; c < n; c++) {
      let p = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      if (Math.abs(M[p][c]) < 1e-12) return null;
      [M[c], M[p]] = [M[p], M[c]];
      const d = M[c][c];
      for (let j = 0; j < 2 * n; j++) M[c][j] /= d;
      for (let r = 0; r < n; r++) if (r !== c) {
        const f = M[r][c];
        if (f) for (let j = 0; j < 2 * n; j++) M[r][j] -= f * M[c][j];
      }
    }
    return M.map(r => r.slice(n));
  };

  // moindres carrés ordinaires avec constante
  S.ols = (X, y, names) => {
    const n = y.length, Xc = X.map(r => [1, ...r]), k = Xc[0].length;
    const XtX = Array.from({ length: k }, () => new Array(k).fill(0)), Xty = new Array(k).fill(0);
    for (let i = 0; i < n; i++) for (let a = 0; a < k; a++) {
      Xty[a] += Xc[i][a] * y[i];
      for (let b = 0; b < k; b++) XtX[a][b] += Xc[i][a] * Xc[i][b];
    }
    const inv = S.inv(XtX);
    if (!inv) return null;
    const beta = inv.map(r => S.sum(r.map((v, j) => v * Xty[j])));
    const yhat = Xc.map(r => S.sum(r.map((v, j) => v * beta[j])));
    const resid = y.map((v, i) => v - yhat[i]);
    const my = S.mean(y), sse = S.sum(resid.map(e => e * e)), sst = S.sum(y.map(v => (v - my) ** 2));
    const s2 = sse / Math.max(1, n - k);
    const se = inv.map((r, i) => Math.sqrt(Math.max(0, r[i] * s2)));
    const t = beta.map((b, i) => b / se[i]);
    return {
      names: ['Constante', ...names], beta, se, t, p: t.map(S.pTwo), yhat, resid, n, k,
      r2: 1 - sse / sst, adjR2: 1 - (sse / (n - k)) / (sst / (n - 1)), rmse: Math.sqrt(sse / n)
    };
  };

  // test de Mann-Whitney (approximation normale) + taille d'effet (r rang-bisérial)
  S.mannWhitney = (a, b) => {
    const all = [...a, ...b], r = S.rank(all);
    const R1 = S.sum(r.slice(0, a.length)), n1 = a.length, n2 = b.length;
    const U = R1 - n1 * (n1 + 1) / 2;
    const mu = n1 * n2 / 2, sd = Math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12);
    const z = (U - mu) / sd;
    return { U, z, p: S.pTwo(z), effect: 2 * U / (n1 * n2) - 1 };
  };

  // générateur pseudo-aléatoire reproductible
  S.rng = seed => () => {
    seed |= 0; seed = seed + 0x6D2B79F5 | 0;
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };

  // centrage-réduction par colonne
  S.standardize = X => {
    const p = X[0].length, mu = [], sd = [];
    for (let j = 0; j < p; j++) {
      const c = X.map(r => r[j]); mu.push(S.mean(c)); sd.push(S.std(c) || 1);
    }
    return { Z: X.map(r => r.map((v, j) => (v - mu[j]) / sd[j])), mu, sd };
  };

  const d2 = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += (a[i] - b[i]) ** 2; return s; };

  // K-means (initialisation k-means++, plusieurs essais)
  S.kmeans = (X, k, { seed = 7, nInit = 5, maxIter = 60 } = {}) => {
    const rand = S.rng(seed);
    let best = null;
    for (let run = 0; run < nInit; run++) {
      const C = [X[Math.floor(rand() * X.length)].slice()];
      while (C.length < k) {
        const D = X.map(x => Math.min(...C.map(c => d2(x, c))));
        let r = rand() * S.sum(D), i = 0;
        while ((r -= D[i]) > 0 && i < D.length - 1) i++;
        C.push(X[i].slice());
      }
      let lab = new Array(X.length).fill(0);
      for (let it = 0; it < maxIter; it++) {
        let moved = false;
        for (let i = 0; i < X.length; i++) {
          let bi = 0, bd = Infinity;
          for (let c = 0; c < k; c++) { const d = d2(X[i], C[c]); if (d < bd) { bd = d; bi = c; } }
          if (lab[i] !== bi) { lab[i] = bi; moved = true; }
        }
        for (let c = 0; c < k; c++) {
          const pts = X.filter((_, i) => lab[i] === c);
          if (pts.length) C[c] = C[c].map((_, j) => S.mean(pts.map(p => p[j])));
        }
        if (!moved && it > 0) break;
      }
      const inertia = S.sum(X.map((x, i) => d2(x, C[lab[i]])));
      if (!best || inertia < best.inertia) best = { labels: lab, centroids: C, inertia };
    }
    // ré-étiquetage stable : clusters triés par taille décroissante
    const sizes = Array.from({ length: k }, (_, c) => best.labels.filter(l => l === c).length);
    const order = sizes.map((s, c) => [s, c]).sort((a, b) => b[0] - a[0]).map(x => x[1]);
    const remap = {}; order.forEach((c, i) => remap[c] = i);
    best.labels = best.labels.map(l => remap[l]);
    best.centroids = order.map(c => best.centroids[c]);
    best.sizes = order.map(c => sizes[c]);
    return best;
  };

  // silhouette moyenne (échantillon)
  S.silhouette = (X, labels, k, maxN = 500) => {
    const rand = S.rng(3), idx = X.map((_, i) => i).sort(() => rand() - 0.5).slice(0, maxN);
    let tot = 0, cnt = 0;
    for (const i of idx) {
      const dsum = new Array(k).fill(0), dn = new Array(k).fill(0);
      for (const j of idx) if (j !== i) { dsum[labels[j]] += Math.sqrt(d2(X[i], X[j])); dn[labels[j]]++; }
      const a = dn[labels[i]] ? dsum[labels[i]] / dn[labels[i]] : 0;
      let b = Infinity;
      for (let c = 0; c < k; c++) if (c !== labels[i] && dn[c]) b = Math.min(b, dsum[c] / dn[c]);
      if (isFinite(b)) { tot += (b - a) / Math.max(a, b); cnt++; }
    }
    return cnt ? tot / cnt : NaN;
  };

  // valeurs/vecteurs propres d'une matrice symétrique (Jacobi)
  S.eigSym = A0 => {
    const n = A0.length, A = A0.map(r => r.slice());
    const V = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => +(i === j)));
    for (let sweep = 0; sweep < 100; sweep++) {
      let off = 0;
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) off += A[i][j] ** 2;
      if (off < 1e-12) break;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
        if (Math.abs(A[p][q]) < 1e-14) continue;
        const th = (A[q][q] - A[p][p]) / (2 * A[p][q]);
        const t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1));
        const c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (let k = 0; k < n; k++) {
          const akp = A[k][p], akq = A[k][q];
          A[k][p] = c * akp - s * akq; A[k][q] = s * akp + c * akq;
        }
        for (let k = 0; k < n; k++) {
          const apk = A[p][k], aqk = A[q][k];
          A[p][k] = c * apk - s * aqk; A[q][k] = s * apk + c * aqk;
        }
        for (let k = 0; k < n; k++) {
          const vkp = V[k][p], vkq = V[k][q];
          V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq;
        }
      }
    }
    const vals = A.map((r, i) => r[i]);
    const ord = vals.map((v, i) => [v, i]).sort((a, b) => b[0] - a[0]).map(x => x[1]);
    return { values: ord.map(i => vals[i]), vectors: ord.map(i => V.map(r => r[i])) };
  };

  // ACP normée (sur données centrées-réduites)
  S.pca = Z => {
    const n = Z.length, p = Z[0].length;
    const C = Array.from({ length: p }, (_, a) => Array.from({ length: p }, (_, b) =>
      S.sum(Z.map(r => r[a] * r[b])) / (n - 1)));
    const { values, vectors } = S.eigSym(C);
    // orientation conventionnelle : la plus grande composante positive
    vectors.forEach(v => { const m = v.reduce((a, b) => Math.abs(b) > Math.abs(a) ? b : a, 0); if (m < 0) v.forEach((_, i) => v[i] *= -1); });
    const tot = S.sum(values);
    return {
      values, vectors,
      explained: values.map(v => v / tot),
      scores: Z.map(r => vectors.map(v => S.sum(v.map((w, j) => w * r[j])))),
      loadings: vectors.map((v, k) => v.map(w => w * Math.sqrt(Math.max(values[k], 0)))) // corrélations var/axe
    };
  };

  // k plus proches voisins (distance euclidienne sur données réduites)
  S.knn = (Z, i, k) => Z.map((z, j) => [j, d2(z, Z[i])]).filter(x => x[0] !== i)
    .sort((a, b) => a[1] - b[1]).slice(0, k);

  // percentile d'une valeur dans une distribution
  S.percentile = (arr, v) => arr.length ? arr.filter(x => x <= v).length / arr.length * 100 : NaN;

  window.Stats = S;
})();
