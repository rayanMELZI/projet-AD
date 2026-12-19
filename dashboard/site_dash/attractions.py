"""Les attractions : le studio (produisez votre film), le quiz « Devine le box-office » et le duel
(port Python de site/js/attractions.js). La régression du studio est estimée en Python (numpy)."""
from __future__ import annotations

import math
import random

from scipy import stats as st

from .core import ALL, BY_ID, FAMILIES, FAM, PAL, BASE, fin, lg, ssum, ols, nf, f2, money, big, pct, film_href

MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS_S = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

# ================================================================ LE STUDIO : modèle « avant la sortie »
FAM_DUMMIES = [f for f in FAMILIES if f["key"] != "drama"]  # drame / romance = référence


def PRED(cx):
    return ([("lb", "Budget (log)", lambda m: lg(cx.budget(m))), ("rt", "Durée", lambda m: m["runtime"]), ("yr", "Année", lambda m: m["year"]),
             ("fr", "Franchise / suite", lambda m: int(m["type"] == "Franchise")), ("vg", "Adaptation de jeu vidéo", lambda m: int(bool(m.get("is_vg")))),
             ("su", "Sortie mai–août", lambda m: int(5 <= m["month"] <= 8)), ("ho", "Sortie nov.–déc.", lambda m: int(m["month"] >= 11))]
            + [("f_" + f["key"], f["label"], (lambda k: lambda m: int(m["fam"] == k))(f["key"])) for f in FAM_DUMMIES])


_MODEL: dict = {}


def fit_model(cx):
    M = [m for m in cx.M if m["hasMoney"] and m.get("runtime")]
    scope = "la sélection"
    if len(M) < 80:
        M = [m for m in ALL if m["hasMoney"] and m.get("runtime")]
        scope = "toute la base (sélection trop petite)"
    key = (len(M), cx.infl, M[0]["id"] if M else None)
    if key in _MODEL:
        return _MODEL[key]
    cols = [p for p in PRED(cx) if len({p[2](m) for m in M}) > 1]
    o = ols([[p[2](m) for p in cols] for m in M], [lg(cx.revenue(m)) for m in M], [p[1] for p in cols])
    res = dict(o, cols=cols, M=M, scope=scope) if o else None
    if len(_MODEL) > 32:
        _MODEL.clear()
    _MODEL[key] = res
    return res


DEFAULT_PROD = dict(title="", fam="action", budget=60e6, runtime=115, year=2025, month=7, fr=False, vg=False)


def studio_predict(r, prod):
    x = dict(lb=lg(prod["budget"]), rt=prod["runtime"], yr=prod["year"], fr=int(prod["fr"]), vg=int(prod["vg"]),
             su=int(5 <= prod["month"] <= 8), ho=int(prod["month"] >= 11))
    for f in FAM_DUMMIES:
        x["f_" + f["key"]] = int(prod["fam"] == f["key"])
    return r["beta"][0] + sum(r["beta"][j + 1] * x[p[0]] for j, p in enumerate(r["cols"]))


def verdict(roi, rev):
    if rev >= 1e9:
        return "BLOCKBUSTER", "gold", "Le milliard ! Votre film entre dans le club très fermé des films à plus de 1 Md $."
    if roi >= 5:
        return "CARTON", "gold", "Recettes attendues de plus de cinq fois le budget."
    if roi >= 2.5:
        return "SUCCÈS", "green", "Au-dessus du seuil de rentabilité indicatif (×2,5 le budget, marketing et part des salles compris)."
    if roi >= 1:
        return "TOUT JUSTE", "orange", "Les recettes couvrent le budget de production, mais probablement pas le marketing ni la part des exploitants."
    return "FLOP", "red", "Recettes attendues inférieures au budget de production."


def studio_result(cx, prod):
    r = fit_model(cx)
    if not r:
        return None
    p = studio_predict(r, prod)
    rev = 10 ** p
    roi = rev / prod["budget"]
    lo, hi = 10 ** (p - r["rmse"]), 10 ** (p + r["rmse"])
    p_win = 1 - st.norm.cdf((lg(2.5 * prod["budget"]) - p) / r["rmse"])
    v, cls, txt = verdict(roi, rev)
    peers = sorted([m for m in r["M"] if m["fam"] == prod["fam"] and (m["type"] == "Franchise") == bool(prod["fr"])],
                   key=lambda m: abs(lg(cx.budget(m)) - lg(prod["budget"])) * 3 + abs(m["year"] - prod["year"]) / 8 + (0 if bool(m.get("is_vg")) == bool(prod["vg"]) else 1))[:5]
    eff = sorted([dict(p=pp, b=r["beta"][j + 1], pv=r["p"][j + 1]) for j, pp in enumerate(r["cols"]) if pp[0] not in ("lb", "rt", "yr") and r["p"][j + 1] < 0.05],
                 key=lambda e: -abs(e["b"]))[:6]
    bl = next((j for j, pp in enumerate(r["cols"]) if pp[0] == "lb"), None)
    return dict(r=r, rev=rev, roi=roi, lo=lo, hi=hi, p_win=float(p_win), v=v, cls=cls, txt=txt, peers=peers, eff=eff,
                budget_x2=2 ** r["beta"][bl + 1] if bl is not None else None)


# ================================================================ LE QUIZ
N_QUIZ = 6


def quiz_pool(cx):
    known = [m for m in cx.M if m["hasMoney"] and m["vote_count"] >= 150000]
    return known if len(known) >= 20 else [m for m in cx.M if m["hasMoney"]]


def quiz_new_question(cx, used, seed=None):
    rnd = random.Random(seed)
    pool = [m for m in quiz_pool(cx) if m["id"] not in used]
    if not pool:
        return None
    m = rnd.choice(pool)
    rev = cx.revenue(m)
    facs = [0.15, 0.3, 0.5, 2, 3.5, 6]
    rnd.shuffle(facs)
    opts, seen = [rev], {money(rev)}
    for f in facs:
        v = rev * f
        if money(v) not in seen and len(opts) < 4:
            opts.append(v)
            seen.add(money(v))
    return dict(film=m["id"], opts=sorted(opts))


def quiz_end_message(s):
    if s == N_QUIZ:
        return "Sans faute : vous pouvez diriger un studio."
    if s >= N_QUIZ * .6:
        return "Bel instinct de producteur."
    if s >= N_QUIZ * .3:
        return "Le box-office est imprévisible : c'est justement le propos de l'étude."
    return "Rassurez-vous : les studios se trompent aussi."


# ================================================================ LE DUEL
def DUEL_STATS(cx):
    return [("Budget", lambda m: cx.budget(m), money, True), ("Recettes mondiales", lambda m: cx.revenue(m), money, True),
            ("Rentabilité", lambda m: m["roi"], lambda v: "×" + f2(v, 1), True), ("Note IMDb", lambda m: m["vote_average"], lambda v: f2(v, 1), False),
            ("Votes IMDb", lambda m: m["vote_count"], nf, True), ("Vues Wikipédia / mois", lambda m: m.get("popularity"), nf, True),
            ("Heures vues sur Netflix", lambda m: ssum([r["hours"] for r in m["netflix"]]) if m["netflix"] else None, lambda v: big(v) + " h", True)]


def duel_default(cx):
    top = sorted([m for m in cx.M if m["hasMoney"]], key=lambda m: -m["vote_count"])
    return (top[0]["id"], top[1]["id"]) if len(top) > 1 else (None, None)


def duel_rows(cx, A, B):
    sa = sb = 0
    rows = []
    for l, f, fmt, log_s in DUEL_STATS(cx):
        va, vb = f(A), f(B)
        if not fin(va) and not fin(vb):
            continue
        mx = max(va if fin(va) else 0, vb if fin(vb) else 0, 10)

        def sc(v):
            if not fin(v) or v <= 0:
                return 0
            return max(0.04, math.log10(v) / math.log10(mx)) if log_s else v / 10
        wa = fin(va) and (not fin(vb) or va > vb)
        wb = fin(vb) and (not fin(va) or vb > va)
        if l != "Budget":
            sa += int(bool(wa))
            sb += int(bool(wb))
        rows.append(dict(l=l, va=fmt(va) if fin(va) else "—", vb=fmt(vb) if fin(vb) else "—", pa=sc(va), pb=sc(vb), wa=wa, wb=wb))
    return rows, sa, sb
