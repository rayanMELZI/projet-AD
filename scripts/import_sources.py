"""
CINÉMA 360 — Import des sources complémentaires (Netflix, réseaux sociaux)
et rapprochement avec la base TMDB (data/movies.js).

Netflix : téléchargez un « What We Watched » Engagement Report (.xlsx) sur
  https://about.netflix.com/fr/news  (rubrique engagement report)
  python scripts/import_sources.py netflix rapport_2024S1.xlsx --period 2024-S1
  (répéter pour chaque semestre ; les périodes s'accumulent dans data/netflix.js)
  Nécessite : pip install pandas openpyxl

Réseaux sociaux : n'importe quel CSV contenant au moins une colonne d'identifiant
  (imdb_id, tmdb_id ou title + year) et des colonnes numériques, ex. TweetAMovie
  agrégé par film ou un dataset de vues YouTube de bandes-annonces :
  python scripts/import_sources.py social mon_fichier.csv --map tweets=nb_tweets trailer_views=views

Le rapprochement par titre se fait sur le titre normalisé + année (±1 an) ;
les correspondances ambiguës sont listées dans data/unmatched_*.csv pour vérification manuelle.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def load_js(name, var):
    p = DATA / name
    if not p.exists():
        return None
    txt = p.read_text(encoding="utf-8")
    return json.loads(txt[txt.index("=") + 1:].rstrip().rstrip(";"))


def save_js(name, var, obj):
    (DATA / name).write_text(f"window.{var} = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n",
                             encoding="utf-8")


def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\(.*?\)|//.*$", "", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def index_movies(movies):
    idx = {}
    for m in movies:
        for t in {m.get("title"), m.get("original_title")} - {None}:
            idx.setdefault(norm(t), []).append(m)
    return idx


def match(idx, title, year):
    c = idx.get(norm(title), [])
    if year:
        c = [m for m in c if abs(m["year"] - int(year)) <= 1]
    return c[0] if len(c) == 1 else None


def netflix(a, movies):
    raw = pd.read_excel(a.file, sheet_name=a.sheet, header=None)
    hdr = raw.index[raw.apply(lambda r: r.astype(str).str.strip().eq("Title").any(), axis=1)][0]
    df = pd.read_excel(a.file, sheet_name=a.sheet, header=hdr)
    df.columns = [str(c).strip() for c in df.columns]
    idx = index_movies(movies)
    by_id = {m["id"]: m for m in movies}
    old = load_js("netflix.js", "NETFLIX_DATA")
    rows = [r for r in (old["rows"] if old and old["meta"].get("source") != "demo" else []) if r["period"] != a.period]
    unmatched = []
    for _, r in df.iterrows():
        title = str(r.get("Title", "")).strip()
        if not title or title == "nan":
            continue
        rd = r.get("Release Date")
        ry = pd.to_datetime(rd).year if pd.notna(rd) else None
        m = match(idx, title, ry)
        if m is None:
            unmatched.append({"title": title, "release_year": ry})
        hours = float(r.get("Hours Viewed") or 0)
        rt = r.get("Runtime")
        runtime = None
        if isinstance(rt, str) and ":" in rt:
            h, mi = rt.split(":")[:2]
            runtime = int(h) * 60 + int(mi)
        views = r.get("Views")
        rows.append({"title": title, "movie_id": m["id"] if m else None, "original": m is None,
                     "release_year": ry, "genre": (m["genres"][0] if m and m["genres"] else "Inconnu"),
                     "runtime": runtime or (m and m.get("runtime")), "period": a.period,
                     "views": int(views) if pd.notna(views) else (int(hours * 60 / runtime) if runtime else None),
                     "hours": int(hours)})
    periods = sorted({r["period"] for r in rows})
    save_js("netflix.js", "NETFLIX_DATA", {"meta": {"source": "netflix", "periods": periods,
                                                    "note": "Netflix Engagement Reports"}, "rows": rows})
    pd.DataFrame(unmatched).to_csv(DATA / f"unmatched_netflix_{a.period}.csv", index=False)
    print(f"{len(rows)} lignes Netflix ; {len(unmatched)} titres non rapprochés (films originaux ou à vérifier).")


def social(a, movies):
    df = pd.read_csv(a.file)
    mapping = dict(x.split("=") for x in a.map)  # cible=colonne_source
    idx = index_movies(movies)
    by_imdb = {m.get("imdb_id"): m for m in movies if m.get("imdb_id")}
    by_id = {m["id"]: m for m in movies}
    rows, unmatched = [], []
    for _, r in df.iterrows():
        m = None
        if "imdb_id" in df.columns:
            m = by_imdb.get(str(r["imdb_id"]))
        if m is None and "tmdb_id" in df.columns:
            m = by_id.get(int(r["tmdb_id"])) if pd.notna(r["tmdb_id"]) else None
        if m is None and "title" in df.columns:
            m = match(idx, r["title"], r.get("year"))
        if m is None:
            unmatched.append(r.to_dict()); continue
        row = {"movie_id": m["id"]}
        for target, src in mapping.items():
            v = r.get(src)
            row[target] = float(v) if pd.notna(v) else None
        rows.append(row)
    save_js("social.js", "SOCIAL_DATA", {"meta": {"source": Path(a.file).name, "note": "Import CSV"}, "rows": rows})
    pd.DataFrame(unmatched).to_csv(DATA / "unmatched_social.csv", index=False)
    print(f"{len(rows)} films rapprochés ; {len(unmatched)} non rapprochés (voir data/unmatched_social.csv).")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("netflix"); n.add_argument("file"); n.add_argument("--period", required=True)
    n.add_argument("--sheet", default="Film")
    so = sub.add_parser("social"); so.add_argument("file")
    so.add_argument("--map", nargs="+", required=True,
                    help="tweets=col trailer_views=col trailer_likes=col trailer_comments=col sentiment=col")
    a = ap.parse_args()
    data = load_js("movies.js", "CINEMA_DATA")
    if not data:
        sys.exit("data/movies.js introuvable : lancez d'abord fetch_tmdb.py")
    (netflix if a.cmd == "netflix" else social)(a, data["movies"])


if __name__ == "__main__":
    main()
