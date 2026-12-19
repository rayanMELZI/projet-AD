"""CINÉMA 360 — version Dash du site : données, filtres, formats et thème Plotly.

Port Python de site/js/core.js et site/js/stats.js. Toutes les statistiques sont
calculées ici (pandas / numpy / scipy) ; le navigateur ne fait qu'afficher.
"""
from __future__ import annotations

import html as _html
import json
import math
import os
from datetime import date

import warnings

import numpy as np
from scipy import stats as st

warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", module="scipy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "data")


def _read_js(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        s = fh.read()
    s = s[s.index("=") + 1:].strip().rstrip(";")
    return json.loads(s)


RAW = _read_js("movies.js")
SOCIAL = _read_js("social.js")
NETFLIX = _read_js("netflix.js")
CPI_DATA = {int(k): v for k, v in _read_js("cpi.js").items()}
AN = _read_js("analyses.js")
META = RAW.get("meta", {})

CPI_YEARS = sorted(CPI_DATA)
CPI_LAST = CPI_YEARS[-1]


def cpi(y):
    return CPI_DATA[min(CPI_LAST, max(CPI_YEARS[0], int(y)))]


# ---------------------------------------------------------------- palette (identique au site)
PAL = dict(yellow="#e8b64c", cyan="#5ec4b6", orange="#ff8a3d", violet="#b996ff", blue="#6aa8ff", red="#ff5468",
           green="#9ad36a", sand="#efe3c8", ink="#f4ead5", ink2="#d8cab3", muted="#a48f88", dim="#6d5755",
           line="#2b1519", bg="#120709", panel="#1b0c10")

FAMILIES = [
    dict(key="action", label="Action / Aventure", color=PAL["yellow"], genres=["Action", "Aventure", "Guerre", "Western"]),
    dict(key="scifi", label="SF / Fantastique", color=PAL["violet"], genres=["Science-Fiction", "Fantastique"]),
    dict(key="thriller", label="Thriller / Crime", color=PAL["blue"], genres=["Thriller", "Crime", "Mystère"]),
    dict(key="horror", label="Horreur", color=PAL["red"], genres=["Horreur"]),
    dict(key="comedy", label="Comédie", color=PAL["orange"], genres=["Comédie", "Musique"]),
    dict(key="drama", label="Drame / Romance", color=PAL["sand"], genres=["Drame", "Romance", "Histoire", "Biographie"]),
    dict(key="family", label="Animation / Famille", color=PAL["green"], genres=["Animation", "Familial"]),
    dict(key="other", label="Documentaire & autres", color=PAL["cyan"], genres=["Documentaire", "Sport"]),
]
FAM = {f["key"]: f for f in FAMILIES}
FAM_PRIORITY = ["Animation", "Documentaire", "Horreur", "Science-Fiction", "Fantastique", "Action", "Aventure", "Guerre", "Western",
                "Familial", "Thriller", "Crime", "Mystère", "Comédie", "Musique", "Romance", "Biographie", "Histoire", "Sport", "Drame"]
TYPES = [
    dict(key="Original", label="Films originaux", color=PAL["cyan"], shape="circle"),
    dict(key="Franchise", label="Franchises & suites", color=PAL["yellow"], shape="ring"),
    dict(key="Adaptation JV", label="Adaptations de jeux vidéo", color=PAL["orange"], shape="diamond"),
]
TYP = {t["key"]: t for t in TYPES}
CLUSTER_COLORS = [PAL[k] for k in ("yellow", "cyan", "orange", "violet", "green", "blue", "red", "sand")]


def fam_of_genre(g):
    for f in FAMILIES:
        if g in f["genres"]:
            return f["key"]
    return "other"


def main_genre(gs):
    for g in FAM_PRIORITY:
        if g in gs:
            return g
    return gs[0]


# ---------------------------------------------------------------- préparation des films
_social = {r["movie_id"]: r for r in SOCIAL.get("rows", [])}
ALL: list[dict] = []
for i, m0 in enumerate(x for x in RAW["movies"] if x.get("year") and x.get("title")):
    m = dict(m0)
    m["idx"] = i
    m["genres"] = m.get("genres") or ["Autre"]
    m["g0"] = main_genre(m["genres"])
    m["popularity"] = m["popularity"] if (m.get("popularity") or 0) > 0 else None
    m["fam"] = fam_of_genre(m["g0"])
    m["type"] = "Adaptation JV" if m.get("is_vg") else ("Franchise" if m.get("collection") else "Original")
    rd = m.get("release_date")
    try:
        d = date.fromisoformat(rd[:10]) if rd else date(m["year"], 7, 1)
    except ValueError:
        d = date(m["year"], 7, 1)
    m["month"] = d.month
    m["date"] = d
    m["social"] = _social.get(m["id"])
    b, r = m.get("budget"), m.get("revenue")
    m["hasMoney"] = bool(b and r and b >= 1e4 and r >= 1e3)
    m["roi"] = r / b if m["hasMoney"] else None
    m["netflix"] = []
    m["cast"] = m.get("cast") or []
    ALL.append(m)
BY_ID = {m["id"]: m for m in ALL}
for r in NETFLIX.get("rows", []):
    if r.get("movie_id") in BY_ID:
        BY_ID[r["movie_id"]]["netflix"].append(r)
Y0 = min(m["year"] for m in ALL)
Y1 = max(m["year"] for m in ALL)

DEFAULT_FILTERS = dict(y0=Y0, y1=Y1, type="all", fams=[], minVotes=0, moneyOnly=False, lang="all", infl=False)


class Ctx:
    """La sélection courante : films filtrés + option dollars constants (équivalent de state.M / state.infl)."""

    def __init__(self, f: dict | None):
        f = dict(DEFAULT_FILTERS, **(f or {}))
        self.f = f
        self.infl = bool(f.get("infl"))
        fams = set(f.get("fams") or [])
        lang = f.get("lang", "all")
        self.M = [m for m in ALL if f["y0"] <= m["year"] <= f["y1"]
                  and (f["type"] == "all" or m["type"] == f["type"])
                  and (not fams or m["fam"] in fams)
                  and (m.get("vote_count") or 0) >= f["minVotes"]
                  and (not f["moneyOnly"] or m["hasMoney"])
                  and (lang == "all" or ((m.get("original_language") == "en") if lang == "en" else (m.get("original_language") != "en")))]

    def adj(self, v, y):
        if v is None:
            return None
        return v * cpi(2025) / cpi(y) if self.infl else v

    def budget(self, m):
        return self.adj(m.get("budget"), m["year"])

    def revenue(self, m):
        return self.adj(m.get("revenue"), m["year"])


_CTX_CACHE: dict = {}


def ctx_of(f):
    key = json.dumps(f or {}, sort_keys=True)
    if key not in _CTX_CACHE:
        if len(_CTX_CACHE) > 32:
            _CTX_CACHE.clear()
        _CTX_CACHE[key] = Ctx(f)
    return _CTX_CACHE[key]


# ---------------------------------------------------------------- statistiques (port de stats.js)
def fin(v):
    return v is not None and isinstance(v, (int, float, np.floating, np.integer)) and math.isfinite(v)


def lg(v):
    return math.log10(v) if v and v > 0 else None


def lgpop(m):
    return math.log10(m["popularity"]) if m.get("popularity") else None


def quantile(a, q):
    a = [x for x in a if fin(x)]
    if not a:
        return float("nan")
    return float(np.quantile(a, q))  # interpolation linéaire, comme le site


def median(a):
    return quantile(a, 0.5)


def mean(a):
    a = [x for x in a if fin(x)]
    return float(np.mean(a)) if a else float("nan")


def ssum(a):
    return float(sum(x for x in a if fin(x)))


def std(a):
    a = [x for x in a if fin(x)]
    return float(np.std(a, ddof=1)) if len(a) > 1 else float("nan")


def pearson(x, y):
    if len(x) < 3:
        return float("nan")
    return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


def spearman(x, y):
    if len(x) < 3:
        return float("nan")
    return float(st.spearmanr(x, y).statistic)


def p_two(z):
    return float(2 * (1 - st.norm.cdf(abs(z))))


def corr_p(r, n):
    return p_two(r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))) if n > 2 and fin(r) else float("nan")


def strength(r):
    a = abs(r)
    return "négligeable" if a < .1 else "faible" if a < .3 else "modérée" if a < .5 else "forte" if a < .7 else "très forte"


def fmt_p(p):
    if not fin(p):
        return "p = —"
    return "p < 0,001" if p < 0.001 else "p = " + f"{p:.3f}".replace(".", ",")


def linfit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    slope, inter = np.polyfit(x, y, 1)
    return dict(slope=float(slope), intercept=float(inter))


def percentile(arr, v):
    arr = [a for a in arr if fin(a)]
    return sum(1 for a in arr if a <= v) / len(arr) * 100 if arr else float("nan")


def mann_whitney(a, b):
    """Mann-Whitney (scipy) + taille d'effet rang-bisériale, comme S.mannWhitney."""
    n1, n2 = len(a), len(b)
    if not n1 or not n2:
        return dict(U=float("nan"), z=float("nan"), p=float("nan"), effect=float("nan"))
    r = st.mannwhitneyu(a, b, alternative="two-sided")
    U = float(r.statistic)
    mu, sd = n1 * n2 / 2, math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    return dict(U=U, z=(U - mu) / sd, p=float(r.pvalue), effect=2 * U / (n1 * n2) - 1)


def ols(X, y, names):
    """Moindres carrés ordinaires (numpy) : coefficients, erreurs-types, t, p-values (approx. normale), R²."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    n = len(y)
    Xc = np.column_stack([np.ones(n), X]) if X.size else np.ones((n, 1))
    k = Xc.shape[1]
    XtX = Xc.T @ Xc
    try:
        if np.linalg.cond(XtX) > 1e14:
            return None
        inv = np.linalg.inv(XtX)
    except np.linalg.LinAlgError:
        return None
    beta = inv @ Xc.T @ y
    yhat = Xc @ beta
    resid = y - yhat
    sse = float(resid @ resid)
    sst = float(((y - y.mean()) ** 2).sum())
    s2 = sse / max(1, n - k)
    se = np.sqrt(np.maximum(0, np.diag(inv) * s2))
    t = beta / se
    p = 2 * (1 - st.norm.cdf(np.abs(t)))
    return dict(names=["Constante"] + list(names), beta=beta.tolist(), se=se.tolist(), t=t.tolist(), p=p.tolist(),
                yhat=yhat.tolist(), resid=resid.tolist(), n=n, k=k, r2=1 - sse / sst,
                adjR2=1 - (sse / (n - k)) / (sst / (n - 1)), rmse=math.sqrt(sse / n))


# ---------------------------------------------------------------- formats (identiques au site)
def nf(v, d=0):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    s = f"{v:,.{d}f}"
    return s.replace(",", "\u202f").replace(".", ",")


def f2(v, d=2):
    return f"{v:.{d}f}".replace(".", ",") if fin(v) else "—"


def money(v):
    if v is None or not fin(v):
        return "—"
    a = abs(v)
    if a >= 1e9:
        return "$" + f"{v / 1e9:.2f}" + "B"
    if a >= 1e6:
        return "$" + f"{v / 1e6:.{0 if a >= 1e8 else 1}f}" + "M"
    if a >= 1e3:
        return "$" + f"{v / 1e3:.0f}" + "K"
    return "$" + f"{v:.0f}"


def big(v):
    if v >= 1e9:
        return f"{v / 1e9:.1f}".replace(".", ",") + " Md"
    if v >= 1e6:
        return f"{v / 1e6:.1f}".replace(".", ",") + " M"
    if v >= 1e3:
        return f"{v / 1e3:.0f} k"
    return nf(v)


def pct(v, d=0):
    if v is None or not fin(v):
        return "—"
    return f"{v * 100:.{d}f}".replace(".", ",") + " %"


def esc(s):
    return _html.escape("" if s is None else str(s), quote=True)


def hexA(h, a):
    n = int(h[1:], 16)
    return f"rgba({n >> 16},{n >> 8 & 255},{n & 255},{a})"


def group_by(arr, fn):
    g: dict = {}
    for x in arr:
        g.setdefault(fn(x), []).append(x)
    return g


DESC = dict(lb=["Gros budgets", "Petits budgets"], lr=["Gros succès", "Faibles recettes"], roi=["Très rentables", "Déficitaires"],
            note=["Bien notés", "Mal notés"], lv=["Très votés", "Confidentiels"], lp=["Populaires", "Peu consultés"],
            rt=["Films longs", "Films courts"], yr=["Récents", "Anciens"])


def name_clusters(centroids, keys):
    names = []
    for c in centroids:
        d = sorted([(k, c[j]) for j, k in enumerate(keys) if k in DESC and abs(c[j]) > 0.35], key=lambda kv: -abs(kv[1]))[:2]
        if not d:
            names.append("Profil moyen")
            continue
        parts = [DESC[k][0 if v > 0 else 1] for k, v in d]
        names.append(" · ".join([parts[0]] + [p.lower() for p in parts[1:]]))
    return [f"{n} ({i + 1})" if names.index(n) != i else n for i, n in enumerate(names)]


# ---------------------------------------------------------------- thème Plotly (layout() de core.js)
FONT = '"DM Sans", "Helvetica Neue", Arial, sans-serif'
MONO = '"DM Mono", ui-monospace, Consolas, monospace'


def axis(o=None):
    base = dict(gridcolor="#2a1519", linecolor="#3d2026", zerolinecolor="#4a2a2e",
                tickfont=dict(family=MONO, size=10, color=PAL["muted"]),
                title=dict(font=dict(family=MONO, size=10, color=PAL["muted"])), automargin=True)
    o = dict(o or {})
    if "title" in o and isinstance(o["title"], dict):
        o["title"] = dict(base["title"], **o["title"])
    base.update(o)
    return base


def layout(l=None):
    l = dict(l or {})
    base = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family=FONT, color=PAL["ink2"], size=12), margin=dict(l=50, r=14, t=10, b=40),
                hoverlabel=dict(bgcolor="#1b0c10", bordercolor="#8a6a3a", font=dict(family=FONT, color=PAL["ink"], size=12)),
                legend=dict(orientation="h", x=0, y=1.1, font=dict(family=MONO, size=10, color=PAL["ink2"]), bgcolor="rgba(0,0,0,0)"),
                colorway=CLUSTER_COLORS, bargap=0.25)
    base.update(l)
    for k in list(base):
        if k.startswith("xaxis") or k.startswith("yaxis"):
            base[k] = axis(base[k])
    base.setdefault("xaxis", axis())
    base.setdefault("yaxis", axis())
    return base


def fig(traces, l=None):
    """Équivalent de plot(el, traces, layout) : renvoie une figure Plotly (dict) au thème du site."""
    return dict(data=traces, layout=layout(l))


GRAPH_CONFIG = dict(responsive=True, displaylogo=False, modeBarButtonsToRemove=["lasso2d", "select2d", "autoScale2d"],
                    toImageButtonOptions=dict(format="png", scale=2, filename="cinema360"))


def clean(o):
    """Remplace NaN / inf par None pour que la figure soit sérialisable en JSON."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, (np.floating,)):
        v = float(o)
        return v if math.isfinite(v) else None
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    return o


# ---------------------------------------------------------------- liens internes
BASE = os.environ.get("DASH_SITE_BASE", "/")
if not BASE.endswith("/"):
    BASE += "/"


def film_href(m):
    return f"{BASE}film/{m['id']}"


def film_a(m, label=None):
    """Lien vers la fiche d'un film (équivaut au clic « trouver son fauteuil » du site)."""
    return f'<a class="flink" href="{film_href(m)}">{esc(label if label is not None else m["title"])}</a>'
