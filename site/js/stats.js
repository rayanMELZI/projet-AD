/* CINÉMA 360 — moteur statistique (sans dépendance)
 * Statistiques descriptives légères qui réagissent aux filtres du site (corrélations des légendes,
 * test de Mann-Whitney, régression du laboratoire). Les méthodes des TPs sont calculées en Python. */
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

  // K-means, silhouette, ACP et plus proches voisins ne sont PAS recodés ici : ils sont calculés en Python
  // (scikit-learn) par scripts/compute_analyses.py et lus dans data/analyses.js.

  // percentile d'une valeur dans une distribution
  S.percentile = (arr, v) => arr.length ? arr.filter(x => x <= v).length / arr.length * 100 : NaN;

  window.Stats = S;
})();
