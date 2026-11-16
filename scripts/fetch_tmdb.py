"""
CINÉMA 360 — Collecte des VRAIES données depuis l'API TMDB.

1. Créez un compte sur https://www.themoviedb.org puis une clé API
   (Paramètres > API). Utilisez la "clé API (v3)" ou le "jeton d'accès en lecture (v4)".
2. PowerShell :  $env:TMDB_API_KEY = "votre_cle"
   Bash       :  export TMDB_API_KEY=votre_cle
3. python scripts/fetch_tmdb.py --start 2000 --end 2025 --per-year 150

Sortie : data/movies.js (lu par le site) + data/movies.csv (pour Pandas).
Le cache (data/cache_tmdb/) permet de relancer sans tout re-télécharger.

Adaptation de jeu vidéo : mot-clé TMDB 41645 « based on video game »
(+ liste manuelle MANUAL_VG à compléter après vérification).
"""
import argparse
import csv
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = DATA / "cache_tmdb"
API = "https://api.themoviedb.org/3"
VG_KEYWORD_ID = 41645
MANUAL_VG = set()   # ids TMDB vérifiés à la main, ex. {502356, 454626}
MANUAL_NOT_VG = set()


def session(key: str) -> requests.Session:
    s = requests.Session()
    if len(key) > 60:          # jeton v4 (JWT)
        s.headers["Authorization"] = f"Bearer {key}"
    else:
        s.params = {"api_key": key}
    return s


def get(s, path, **params):
    for attempt in range(5):
        r = s.get(f"{API}{path}", params=params, timeout=20)
        if r.status_code == 429:
            time.sleep(2 + attempt * 2)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"Échec répété sur {path}")


def details(s, mid):
    f = CACHE / f"{mid}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    d = get(s, f"/movie/{mid}", language="fr-FR", append_to_response="credits,keywords,external_ids")
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.03)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2000)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--per-year", type=int, default=150, help="films par année (triés par nb de votes)")
    ap.add_argument("--min-votes", type=int, default=50)
    a = ap.parse_args()

    key = os.environ.get("TMDB_API_KEY")
    if not key:
        sys.exit("Définissez la variable d'environnement TMDB_API_KEY (voir l'en-tête du script).")
    CACHE.mkdir(parents=True, exist_ok=True)
    s = session(key)

    vg_ids = set(MANUAL_VG)
    page = 1
    while True:   # tous les films taggés « based on video game »
        r = get(s, "/discover/movie", with_keywords=VG_KEYWORD_ID, page=page,
                **{"primary_release_date.gte": f"{a.start}-01-01", "primary_release_date.lte": f"{a.end}-12-31"})
        vg_ids.update(m["id"] for m in r["results"])
        if page >= r["total_pages"] or page >= 20:
            break
        page += 1
    print(f"{len(vg_ids)} adaptations de jeux vidéo trouvées via le mot-clé TMDB.")

    ids = set(vg_ids)
    for y in range(a.start, a.end + 1):
        got, page = 0, 1
        while got < a.per_year:
            r = get(s, "/discover/movie", primary_release_year=y, sort_by="vote_count.desc",
                    **{"vote_count.gte": a.min_votes}, page=page, include_adult="false")
            for m in r["results"]:
                ids.add(m["id"]); got += 1
            if page >= r["total_pages"]:
                break
            page += 1
        print(f"  {y} : {got} films")

    movies = []
    for i, mid in enumerate(sorted(ids)):
        if i % 100 == 0:
            print(f"  détails {i}/{len(ids)}")
        try:
            d = details(s, mid)
        except Exception as e:  # noqa
            print("   ! ignoré", mid, e)
            continue
        rd = d.get("release_date") or ""
        if not rd:
            continue
        kws = [k["name"] for k in d.get("keywords", {}).get("keywords", [])]
        crew = d.get("credits", {}).get("crew", [])
        director = next((c["name"] for c in crew if c.get("job") == "Director"), None)
        is_vg = (mid in vg_ids or "based on video game" in kws) and mid not in MANUAL_NOT_VG
        movies.append({
            "id": mid, "imdb_id": d.get("imdb_id"), "title": d.get("title"),
            "original_title": d.get("original_title"), "year": int(rd[:4]), "release_date": rd,
            "runtime": d.get("runtime") or None,
            "budget": d.get("budget") or None, "revenue": d.get("revenue") or None,   # 0 = inconnu
            "vote_average": d.get("vote_average"), "vote_count": d.get("vote_count"),
            "popularity": round(d.get("popularity") or 0, 2),
            "genres": [g["name"] for g in d.get("genres", [])],
            "director": director,
            "cast": [c["name"] for c in d.get("credits", {}).get("cast", [])[:3]],
            "collection": (d.get("belongs_to_collection") or {}).get("name"),
            "keywords": kws[:15], "is_vg": bool(is_vg),
            "original_language": d.get("original_language"),
        })

    meta = {"source": "tmdb", "generated": date.today().isoformat(), "n": len(movies),
            "note": "This product uses the TMDB API but is not endorsed or certified by TMDB."}
    (DATA / "movies.js").write_text("window.CINEMA_DATA = " + json.dumps({"meta": meta, "movies": movies},
                                    ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    with open(DATA / "movies.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(movies[0].keys()))
        w.writeheader()
        for m in movies:
            w.writerow({k: "|".join(v) if isinstance(v, list) else v for k, v in m.items()})
    print(f"OK : {len(movies)} films -> data/movies.js et data/movies.csv")
    print("Pensez à relancer import_netflix.py / import_social.py pour relier les autres sources aux nouveaux ids.")


if __name__ == "__main__":
    main()
