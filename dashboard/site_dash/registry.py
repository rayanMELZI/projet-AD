"""Assemble les 16 dossiers dans l'ordre du site, avec les textes exacts du site (site_texts.json,
extrait de site/js par scripts/extract_site_texts.js) et les fonctions de calcul Python."""
from __future__ import annotations

import json
import os

from . import dossiers_a, dossiers_b, dossiers_c, dossiers_d, dossiers_e
from .dossiers_c import STREAMING_ORIG, PROFILE_CHARTS, st_kpis, pr_kpis
from .dossiers_d import STREAMING_NEW, _profiles_interp, _reg_reference, projet
from .dossiers_e import reg_kpis, _rg_coefs, _rg_table, _rg_pred, _rg_resid, _ex_kpis

HERE = os.path.dirname(__file__)
with open(os.path.join(HERE, "site_texts.json"), encoding="utf-8") as fh:
    TEXTS = json.load(fh)
ACTS = TEXTS["acts"]
_T = {d["key"]: d for d in TEXTS["dossiers"]}

impl = {d["key"]: d for mod in (dossiers_a, dossiers_b, dossiers_d, dossiers_e) for d in mod.D}
impl["streaming"] = dict(key="streaming", kpis=st_kpis, charts=STREAMING_NEW + STREAMING_ORIG)
impl["profiles"] = dict(key="profiles", kpis=pr_kpis, params="profiles",
                        charts=[dict(kind="params"), dict(render=_profiles_interp), PROFILE_CHARTS["pca"]] + PROFILE_CHARTS["rest"])
impl["regression"] = dict(key="regression", kpis=reg_kpis, params="regression",
                          charts=[dict(kind="params"), dict(render=_reg_reference), dict(render=_rg_coefs), dict(render=_rg_table),
                                  dict(render=_rg_pred), dict(render=_rg_resid), dict(kind="simulator")])
impl["explorer"] = dict(key="explorer", kpis=_ex_kpis, charts=[dict(kind="table"), dict(kind="compare")])
impl["projet"] = projet({k: v["name"] for k, v in _T.items()})

# ordre du programme (actes), comme dans site/js/ui.js
ORDER = [k for a in ACTS for k in a["ds"] if k in _T]
ORDER += [k for k in _T if k not in ORDER]

DOSSIERS: dict = {}
for i, key in enumerate(ORDER):
    t, d = _T[key], impl[key]
    assert len(t["charts"]) == len(d["charts"]), (key, len(t["charts"]), len(d["charts"]))
    charts = []
    for j, (tc, dc) in enumerate(zip(t["charts"], d["charts"])):
        charts.append(dict(tc, **dc, i=j))
    DOSSIERS[key] = dict(t, kpis=d["kpis"], params=d.get("params"), charts=charts, num=f"{i + 1:02d}")


def act_of(key):
    for a in ACTS:
        if key in a["ds"]:
            return a
    return ACTS[-1]


def act_label(a):
    return "Coulisses" if a["n"] == "✦" else "Acte " + a["n"]
