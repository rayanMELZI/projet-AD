"""
CINÉMA 360 — Construction de la base à partir de sources RÉELLES et publiques (aucune clé requise).

Sources :
  1. IMDb Non-Commercial Datasets  https://datasets.imdbws.com/            titre, année, durée, genres, note, nb de votes
  2. Wikidata (SPARQL)              https://query.wikidata.org/              budget, recettes (USD), réalisateur, acteurs,
                                                                             franchise, adaptation de jeu vidéo, langue, date
  3. Wikimedia Pageviews API        https://wikimedia.org/api/rest_v1/       vues des articles Wikipédia (attention en ligne)
  4. TweetAMovie (Mendeley Data)    https://data.mendeley.com/datasets/n46hbnzhpy   tweets + sentiment par film
  5. Netflix Engagement Reports     https://about.netflix.com/en/news/...    heures vues par film et par semestre
  6. FRED CPIAUCNS (BLS CPI-U)      https://fred.stlouisfed.org/series/CPIAUCNS      inflation

Usage :  python scripts/build_real_data.py [--min-votes 20000] [--start 2000] [--end 2025]
Les téléchargements sont mis en cache dans data/raw/ (non versionné) : relancer est rapide.
Dépendances : pandas, requests, openpyxl
"""
import argparse
import csv
import gzip
import io
import json
import re
import statistics
import sys
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
# Politique Wikimedia : un User-Agent identifiable avec un moyen de contact (sinon débit très limité)
UA = {"User-Agent": "cinema360-student-project/1.0 (https://github.com/rayanMELZI/projet-AD; academic data analysis) python-requests"}

IMDB_BASICS = "https://datasets.imdbws.com/title.basics.tsv.gz"
IMDB_RATINGS = "https://datasets.imdbws.com/title.ratings.tsv.gz"
TAM_API = "https://data.mendeley.com/public-api/datasets/n46hbnzhpy/files?folder_id=root&version=1"
# Le rapport 2023-S1 (premier rapport) n'a qu'un onglet « Engagement » mêlant films et séries, sans colonne de type :
# impossible d'isoler les films proprement -> exclu. Les rapports suivants ont un onglet Film/Movies dédié.
NETFLIX = {
    "2023-S2": "https://assets.ctfassets.net/4cd45et68cgf/inuAnzotdsAEgbInGLzH5/1be323ba419b2af3a96bffa29acc31a3/What_We_Watched_A_Netflix_Engagement_Report_2023Jul-Dec.xlsx",
    "2024-S1": "https://assets.ctfassets.net/4cd45et68cgf/2PoZlfdc46dH2gQvI8eUzI/9db5840720c47acfcf7b89ffe2402860/What_We_Watched_A_Netflix_Engagement_Report_2024Jan-Jun.xlsx",
    "2024-S2": "https://assets.ctfassets.net/4cd45et68cgf/6XSmoEjBjVMPRtYybT9d1E/8c0b0b2645b8712d5597b0bdbe0d64e2/What_We_Watched_A_Netflix_Engagement_Report_2024Jul-Dec.xlsx",
    "2025-S1": "https://assets.ctfassets.net/4cd45et68cgf/mplcXj5ulHDfbCPCr0f0I/5dbb6ec09f03df89706476e380e9b8bd/What_We_Watched_A_Netflix_Engagement_Report_2025Jan-Jun.xlsx",
    "2025-S2": "https://assets.ctfassets.net/4cd45et68cgf/2vdDPGLKA0XX2cjF2APJFn/7f1c367b39ed73a6a588751d3c5d0252/What_We_Watched_A_Netflix_Engagement_Report_2025Jul-Dec__6_.xlsx",
}
FRED_CPI = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS"

GENRES_FR = {"Action": "Action", "Adventure": "Aventure", "Animation": "Animation", "Biography": "Biographie",
             "Comedy": "Comédie", "Crime": "Crime", "Documentary": "Documentaire", "Drama": "Drame", "Family": "Familial",
             "Fantasy": "Fantastique", "History": "Histoire", "Horror": "Horreur", "Music": "Musique", "Musical": "Musique",
             "Mystery": "Mystère", "Romance": "Romance", "Sci-Fi": "Science-Fiction", "Sport": "Sport", "Thriller": "Thriller",
             "War": "Guerre", "Western": "Western", "News": "Documentaire"}


# ---------------------------------------------------------------- utilitaires
def download(url, dest: Path, desc=None):
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    print(f"  ↓ {desc or dest.name}")
    with requests.get(url, headers=UA, stream=True, timeout=120) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.replace(dest)
    return dest


def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"//.*$", "", t)
    t = re.sub(r"\(.*?\)", "", t)
    t = t.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def write_js(name, var, obj):
    p = DATA / name
    p.write_text(f"window.{var} = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"  -> data/{name} ({p.stat().st_size / 1024:.0f} Ko)")


# ---------------------------------------------------------------- 1. IMDb
def load_imdb(a):
    b = download(IMDB_BASICS, RAW / "title.basics.tsv.gz", "IMDb title.basics (~200 Mo)")
    r = download(IMDB_RATINGS, RAW / "title.ratings.tsv.gz", "IMDb title.ratings")
    ratings = {}
    with gzip.open(r, "rt", encoding="utf-8") as f:
        next(f)
        for line in f:
            t, avg, n = line.rstrip("\n").split("\t")
            n = int(n)
            if n >= a.min_votes:
                ratings[t] = (float(avg), n)
    films = {}
    with gzip.open(b, "rt", encoding="utf-8") as f:
        next(f)
        for line in f:
            p = line.rstrip("\n").split("\t")
            if p[1] != "movie" or p[0] not in ratings or p[4] == "1" or p[5] == "\\N":
                continue
            y = int(p[5])
            if not (a.start <= y <= a.end):
                continue
            g = [GENRES_FR.get(x, x) for x in p[8].split(",") if x != "\\N"]
            films[p[0]] = {"imdb_id": p[0], "title": p[2], "original_title": p[3], "year": y,
                           "runtime": int(p[7]) if p[7].isdigit() else None, "genres": list(dict.fromkeys(g)),
                           "vote_average": ratings[p[0]][0], "vote_count": ratings[p[0]][1]}
    print(f"  IMDb : {len(films)} films {a.start}-{a.end} avec ≥ {a.min_votes} votes")
    return films


# ---------------------------------------------------------------- 2. Wikidata
def sparql(query, cache: Path):
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    for attempt in range(5):
        try:
            r = requests.post("https://query.wikidata.org/sparql", data={"query": query},
                              headers={**UA, "Accept": "application/sparql-results+json"}, timeout=180)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(10 * (attempt + 1)); continue
            r.raise_for_status()
            rows = [{k: v["value"] for k, v in b.items()} for b in r.json()["results"]["bindings"]]
            cache.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            time.sleep(1)
            return rows
        except requests.RequestException as e:
            print("    (nouvel essai)", e); time.sleep(10 * (attempt + 1))
    raise RuntimeError("Wikidata indisponible")


# Dates : on ne garde que les dates précises au jour (timePrecision 11) ; une date « année seule » est stockée
# par Wikidata au 1er janvier et fausserait la courbe Wikipédia autour de la sortie.
# Libellés : beaucoup de noms n'existent plus qu'en « mul » (multilingue) sur Wikidata, d'où LANG IN ("en", "mul").
Q_CORE = """SELECT ?imdb ?film ?date ?budget ?bo ?series ?franchise ?lang ?wiki ?vgsrc WHERE {
  VALUES ?imdb { %s }
  ?film wdt:P345 ?imdb .
  OPTIONAL { ?film p:P577/psv:P577 [wikibase:timeValue ?date; wikibase:timePrecision 11] }
  OPTIONAL { ?film p:P2130/psv:P2130 [wikibase:quantityAmount ?budget; wikibase:quantityUnit wd:Q4917] }
  OPTIONAL { ?film p:P2142/psv:P2142 [wikibase:quantityAmount ?bo; wikibase:quantityUnit wd:Q4917] }
  OPTIONAL { ?film wdt:P179 ?s . ?s rdfs:label ?series FILTER(LANG(?series) IN ("en", "mul")) }
  OPTIONAL { ?film wdt:P8345 ?fr . ?fr rdfs:label ?franchise FILTER(LANG(?franchise) IN ("en", "mul")) }
  OPTIONAL { ?film wdt:P364/wdt:P218 ?lang }
  OPTIONAL { ?wiki schema:about ?film; schema:isPartOf <https://en.wikipedia.org/> }
  OPTIONAL { ?film wdt:P144 ?src . ?src wdt:P31/wdt:P279? ?vgc . VALUES ?vgc { wd:Q7889 wd:Q7058673 wd:Q865493 }
             ?src rdfs:label ?vgsrc FILTER(LANG(?vgsrc) IN ("en", "mul")) }
}"""
# requêtes « personnes » par identifiant d'élément Wikidata (bien plus rapides qu'une jointure sur P345 + UNION)
Q_PEOPLE = """SELECT ?film ?name ?links WHERE {
  VALUES ?film { %s }
  ?film wdt:%s ?p . ?p wikibase:sitelinks ?links .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". ?p rdfs:label ?name }
}"""

# Les « séries » Wikidata (P179) incluent des listes et des catalogues de studios : ce ne sont pas des franchises
NOT_FRANCHISE = re.compile(r"list of|greatest|feature films?$|feature film$|animated features|^\d+ |best |top \d+|canon|"
                           r"filmography|films? by |golden|selection|criterion|catalog", re.I)

# Adaptations de jeux vidéo : Wikidata (P144) + liste vérifiée manuellement (titre IMDb, année) pour les oublis
MANUAL_VG = {("Final Fantasy: The Spirits Within", 2001), ("Lara Croft: Tomb Raider", 2001), ("Resident Evil", 2002),
             ("Resident Evil: Apocalypse", 2004), ("Doom", 2005), ("BloodRayne", 2005), ("Silent Hill", 2006),
             ("Resident Evil: Extinction", 2007), ("Hitman", 2007), ("Max Payne", 2008), ("Far Cry", 2008),
             ("Street Fighter: The Legend of Chun-Li", 2009), ("Prince of Persia: The Sands of Time", 2010),
             ("Resident Evil: Afterlife", 2010), ("Resident Evil: Retribution", 2012), ("Silent Hill: Revelation", 2012),
             ("Need for Speed", 2014), ("Hitman: Agent 47", 2015), ("Warcraft", 2016), ("Ratchet & Clank", 2016),
             ("The Angry Birds Movie", 2016), ("Assassin's Creed", 2016), ("Resident Evil: The Final Chapter", 2016),
             ("Tomb Raider", 2018), ("Rampage", 2018), ("Pokémon Detective Pikachu", 2019), ("The Angry Birds Movie 2", 2019),
             ("Sonic the Hedgehog", 2020), ("Monster Hunter", 2020), ("Mortal Kombat", 2021),
             ("Resident Evil: Welcome to Raccoon City", 2021), ("Uncharted", 2022), ("Sonic the Hedgehog 2", 2022),
             ("The Super Mario Bros. Movie", 2023), ("Five Nights at Freddy's", 2023), ("Gran Turismo", 2023),
             ("Borderlands", 2024), ("Sonic the Hedgehog 3", 2024), ("A Minecraft Movie", 2025), ("Until Dawn", 2025),
             ("Five Nights at Freddy's 2", 2025)}
MANUAL_NOT_VG = {("Battleship", 2012)}   # adapté du jeu de société Hasbro, pas d'un jeu vidéo


def wd_labels(qids):
    """Libellés en/mul via l'API wbgetentities, pour les noms que le service de libellés SPARQL n'a pas résolus."""
    f = RAW / "wikidata" / "labels.json"
    cache = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    todo = sorted(set(qids) - set(cache))
    for k in range(0, len(todo), 50):
        r = requests.get("https://www.wikidata.org/w/api.php", headers=UA, timeout=60, params={
            "action": "wbgetentities", "ids": "|".join(todo[k:k + 50]), "props": "labels", "languages": "en|mul", "format": "json"})
        r.raise_for_status()
        for q, e in r.json().get("entities", {}).items():
            lab = e.get("labels", {})
            cache[q] = (lab.get("en") or lab.get("mul") or {}).get("value")
        time.sleep(0.5)
    f.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return cache


def load_wikidata(films):
    ids = sorted(films)
    out = {i: {"dates": set(), "budget": set(), "bo": set(), "series": set(), "franchise": set(), "lang": set(),
               "wiki": None, "vg": set(), "dir": {}, "cast": {}} for i in ids}
    (RAW / "wikidata").mkdir(exist_ok=True)
    B = 150
    for k in range(0, len(ids), B):
        batch = ids[k:k + B]
        vals = " ".join(f'"{i}"' for i in batch)
        print(f"  Wikidata {k + len(batch)}/{len(ids)}", flush=True)
        qid = {}
        for row in sparql(Q_CORE % vals, RAW / "wikidata" / f"core_{k}.json"):
            o = out[row["imdb"]]
            qid[row["film"].rsplit("/", 1)[1]] = row["imdb"]
            if "date" in row: o["dates"].add(row["date"][:10])
            if "budget" in row: o["budget"].add(float(row["budget"]))
            if "bo" in row: o["bo"].add(float(row["bo"]))
            for f in ("series", "franchise", "lang"):
                if f in row: o[f].add(row[f])
            if "wiki" in row: o["wiki"] = row["wiki"].rsplit("/wiki/", 1)[1]
            if "vgsrc" in row: o["vg"].add(row["vgsrc"])
        if not qid:
            continue
        fv = " ".join("wd:" + q for q in sorted(qid))
        for role, prop in (("dir", "P57"), ("cast", "P161")):
            for row in sparql(Q_PEOPLE % (fv, prop), RAW / "wikidata" / f"{role}_{k}.json"):
                imdb = qid.get(row["film"].rsplit("/", 1)[1])
                if imdb:
                    out[imdb][role][row["name"]] = int(row["links"])
    # noms restés sous forme d'identifiant (Q123) : résolution des libellés en/mul
    unresolved = {n for o in out.values() for role in ("dir", "cast") for n in o[role] if re.fullmatch(r"Q\d+", n)}
    if unresolved:
        print(f"  Libellés à résoudre : {len(unresolved)}", flush=True)
        lab = wd_labels(unresolved)
        for o in out.values():
            for role in ("dir", "cast"):
                o[role] = {(lab.get(n) or n) if re.fullmatch(r"Q\d+", n) else n: v for n, v in o[role].items()}
                o[role] = {n: v for n, v in o[role].items() if not re.fullmatch(r"Q\d+", n)}
    return out


# ---------------------------------------------------------------- 3. Wikipédia (pages vues)
PV = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{t}/{g}/{a}/{b}"


def pageviews(films, wd):
    cache_f = RAW / "pageviews.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    today = date.today()
    end12 = today.replace(day=1) - timedelta(days=1)                       # fin du dernier mois complet
    start12 = (end12.replace(day=1) - timedelta(days=330)).replace(day=1)  # 12 mois
    sess = requests.Session(); sess.headers.update(UA)
    lock, last = threading.Lock(), [0.0]
    MIN_GAP = 0.2   # ≤ 5 requêtes/s au total : au-delà, l'API Wikimedia répond 429

    class Failed(Exception):
        pass

    def get(url):
        for attempt in range(8):
            with lock:   # limiteur de débit global, partagé par les threads
                wait = last[0] + MIN_GAP - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                last[0] = time.monotonic()
            try:
                r = sess.get(url, timeout=30)
            except requests.RequestException:
                time.sleep(2 ** attempt); continue
            if r.status_code == 404:
                return []          # article sans données pour la période : vraie absence
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(60, float(r.headers.get("retry-after", 0) or 2 ** attempt)))
                continue
            r.raise_for_status()
            return r.json().get("items", [])
        raise Failed(url)          # échec réel : on ne met RIEN en cache, le film sera retenté

    def wants_weekly(i):
        rd = films[i].get("release_date")
        return bool(rd and rd >= "2015-09-01" and datetime.strptime(rd, "%Y-%m-%d").date() + timedelta(days=90) < today)

    def up_to_date(i):
        c = cache.get(i, "absent")
        if c == "absent":
            return False
        if c is None:
            return not wd[i]["wiki"]
        # la courbe hebdomadaire dépend de la date de sortie : à refaire si la date a changé
        return c.get("rd") == films[i].get("release_date") if wants_weekly(i) else True

    def job(i):
        if up_to_date(i):
            return
        w = wd[i]["wiki"]
        if not w:
            cache[i] = None; return
        t = quote(w, safe="")
        res = dict(cache.get(i) or {})
        try:
            if "pv12" not in res:
                items = get(PV.format(t=t, g="monthly", a=start12.strftime("%Y%m%d00"), b=end12.strftime("%Y%m%d00")))
                res["pv12"] = sum(x["views"] for x in items) if items else 0
            res.pop("weekly", None)
            rd = films[i].get("release_date")
            res["rd"] = rd
            if wants_weekly(i):
                d0 = datetime.strptime(rd, "%Y-%m-%d").date()
                a, b = d0 - timedelta(days=56), d0 + timedelta(days=12 * 7 + 6)
                items = get(PV.format(t=t, g="daily", a=a.strftime("%Y%m%d00"), b=b.strftime("%Y%m%d00")))
                wk = [0] * 21
                for x in items:
                    d = datetime.strptime(x["timestamp"][:8], "%Y%m%d").date()
                    k = (d - d0).days // 7 + 8
                    if 0 <= k < 21: wk[k] += x["views"]
                res["weekly"] = wk if sum(wk) else None
        except Failed:
            failed.append(i); return
        cache[i] = res

    failed = []
    todo = [i for i in films if not up_to_date(i)]
    print(f"  Wikipédia : {len(todo)} films à interroger ({len(cache)} en cache)", flush=True)
    with ThreadPoolExecutor(3) as ex:
        for n, _ in enumerate(ex.map(job, todo), 1):
            if n % 250 == 0:
                print(f"    {n}/{len(todo)} ({len(failed)} échecs)", flush=True)
                cache_f.write_text(json.dumps(cache), encoding="utf-8")
    cache_f.write_text(json.dumps(cache), encoding="utf-8")
    if failed:
        sys.exit(f"  {len(failed)} films en échec côté Wikipédia : relancez le script (le cache conserve le reste).")
    return cache, f"{start12:%Y-%m} → {end12:%Y-%m}"


# ---------------------------------------------------------------- 4. TweetAMovie
def tweetamovie():
    d = RAW / "tweetamovie"; d.mkdir(exist_ok=True)
    files = requests.get(TAM_API, headers=UA, timeout=60).json() if not (d / "Tweets.csv").exists() else []
    for f in files:
        download(f["content_details"]["download_url"], d / f["filename"], "TweetAMovie " + f["filename"])
    tw = pd.read_csv(d / "Tweets.csv", skipinitialspace=True, on_bad_lines="skip", low_memory=False,
                     encoding="utf-8", encoding_errors="replace",   # quelques octets invalides dans le texte des tweets
                     usecols=["tconst", "retweets", "favorites", "replies", "time", "SentimentScore", "label"])
    tw["tconst"] = tw["tconst"].astype(str).str.strip()
    for c in ("retweets", "favorites", "replies", "SentimentScore"):
        tw[c] = pd.to_numeric(tw[c], errors="coerce")
    tw["pos"] = tw["label"].astype(str).str.strip().eq("positive")
    g = tw.groupby("tconst").agg(tweets=("tconst", "size"), retweets=("retweets", "sum"), favorites=("favorites", "sum"),
                                 replies=("replies", "sum"), sentiment=("SentimentScore", "mean"), pos_share=("pos", "mean"))
    tp = pd.read_csv(d / "MovieTPop.csv")
    tp["tconst"] = tp["tconst"].astype(str).str.strip()
    pc = [c for c in tp.columns if c.startswith("p")]
    tp["tpop_weeks"] = (tp[pc] > 0).sum(axis=1)
    tp["tpop_peak"] = tp[pc].max(axis=1)
    tmin, tmax = pd.to_datetime(tw["time"], errors="coerce", utc=True).agg(["min", "max"])
    tp = tp.groupby("tconst")[["tpop_weeks", "tpop_peak"]].max()   # quelques films en double dans MovieTPop.csv
    return g, tp, f"{tmin:%Y-%m-%d} → {tmax:%Y-%m-%d}"


# ---------------------------------------------------------------- 5. Netflix
def netflix(films):
    d = RAW / "netflix"; d.mkdir(exist_ok=True)
    idx = {}
    for i, m in films.items():
        for t in {m["title"], m["original_title"]}:
            idx.setdefault(norm(t), []).append(m)
    rows, stats = [], {}
    for period, url in NETFLIX.items():
        f = download(url, d / f"{period}.xlsx", f"Netflix {period}")
        xl = pd.ExcelFile(f)
        sheet = next((s for s in xl.sheet_names if "film" in s.lower() or "movie" in s.lower()), None)
        if sheet is None:
            sys.exit(f"Rapport Netflix {period} : aucun onglet Film/Movies ({xl.sheet_names})")
        raw = pd.read_excel(f, sheet_name=sheet, header=None)
        hdr = next(i for i in range(30) if raw.iloc[i].astype(str).str.strip().eq("Title").any())
        df = pd.read_excel(f, sheet_name=sheet, header=hdr)
        df.columns = [str(c).strip() for c in df.columns]
        hcol = next(c for c in df.columns if c.lower().startswith("hours"))
        vcol = next((c for c in df.columns if c.lower() == "views"), None)
        df = df[pd.to_numeric(df[hcol], errors="coerce") >= 1_000_000]
        n_match = 0
        for _, r in df.iterrows():
            title = str(r["Title"]).strip()
            rdt = pd.to_datetime(r.get("Release Date"), errors="coerce")   # valeurs non-dates (« * ») -> NaT
            ry = int(rdt.year) if pd.notna(rdt) else None
            cand = idx.get(norm(title), [])
            m = None
            if cand:
                top = max(cand, key=lambda x: x["vote_count"])
                # « Release Date » = première mise en ligne sur Netflix (renseignée surtout pour les productions Netflix).
                # Date absente -> film de catalogue : on rapproche par le titre.
                # Date présente mais éloignée de l'année IMDb -> homonyme, pas le même film.
                if ry is None or abs(top["year"] - ry) <= 1:
                    m = top
            if m: n_match += 1
            rt = r.get("Runtime")
            runtime = None
            if isinstance(rt, str) and ":" in rt:
                hh, mm = rt.split(":")[:2]; runtime = int(hh) * 60 + int(mm)
            hours = float(r[hcol])
            views = pd.to_numeric(r.get(vcol), errors="coerce") if vcol else None   # « * » = non communiqué
            rows.append({"title": title, "imdb_id": m["imdb_id"] if m else None, "in_base": m is not None,
                         "release_year": ry if ry else (m["year"] if m else None),
                         "netflix_release": rdt.strftime("%Y-%m-%d") if ry else None,
                         "genre": m["genres"][0] if m and m["genres"] else None, "runtime": runtime, "period": period,
                         "hours": int(hours), "views": int(views) if views is not None and pd.notna(views) else None})
        stats[period] = {"rows": int(len(df)), "matched": n_match, "sheet": sheet}
        print(f"  Netflix {period} : {len(df)} titres ≥ 1 M h, {n_match} rapprochés de la base")
    return rows, stats


# ---------------------------------------------------------------- 6. Inflation
def cpi():
    f = download(FRED_CPI, RAW / "cpi.csv", "CPI-U (FRED CPIAUCNS)")
    df = pd.read_csv(f)
    df.columns = ["date", "cpi"]
    df["year"] = pd.to_datetime(df["date"]).dt.year
    df["cpi"] = pd.to_numeric(df["cpi"], errors="coerce")
    g = df.groupby("year")["cpi"].agg(["mean", "count"])
    # ≥ 10 mois : l'indice d'octobre 2025 n'a jamais été publié (shutdown fédéral américain)
    return {int(y): round(r["mean"], 3) for y, r in g.iterrows() if r["count"] >= 10 and y >= 1990}


# ---------------------------------------------------------------- assemblage
def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-votes", type=int, default=20000)
    ap.add_argument("--start", type=int, default=2000)
    ap.add_argument("--end", type=int, default=2025)
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    print("1/6 IMDb"); films = load_imdb(a)
    print("2/6 Wikidata"); wd = load_wikidata(films)

    for i, m in films.items():
        w = wd[i]
        # première date précise au jour, à ±1 an de l'année IMDb (festival ou sortie nationale la plus ancienne)
        ds = sorted(d for d in w["dates"] if d[:4].isdigit() and abs(int(d[:4]) - m["year"]) <= 1)
        m["release_date"] = ds[0] if ds else None
        bud = sorted(w["budget"]); bo = sorted(w["bo"])
        m["budget"] = int(statistics.median(bud)) if bud and 1e4 <= statistics.median(bud) <= 6e8 else None
        m["revenue"] = int(bo[-1]) if bo and 1e3 <= bo[-1] <= 3.5e9 else None
        m["director"] = ", ".join(sorted(w["dir"], key=lambda p: -w["dir"][p])[:2]) or None
        m["cast"] = sorted(w["cast"], key=lambda p: -w["cast"][p])[:3]
        series = sorted(s for s in w["series"] | w["franchise"] if not NOT_FRANCHISE.search(s))
        fr = sorted(s for s in w["franchise"] if not NOT_FRANCHISE.search(s))
        m["collection"] = fr[0] if fr else (series[0] if series else None)   # franchise médiatique en priorité
        key = (m["title"], m["year"])
        m["is_vg"] = (bool(w["vg"]) or key in MANUAL_VG) and key not in MANUAL_NOT_VG
        m["vg_source"] = (sorted(w["vg"])[0] if w["vg"] else "liste manuelle") if m["is_vg"] else None
        m["original_language"] = sorted(w["lang"])[0] if w["lang"] else None
        m["wiki"] = w["wiki"]

    print("3/6 Wikipédia"); pv, pv_window = pageviews(films, wd)
    print("4/6 TweetAMovie"); tw, tpop, tw_window = tweetamovie()
    print("5/6 Netflix"); nf_rows, nf_stats = netflix(films)
    print("6/6 Inflation"); cpi_y = cpi()

    movies, social = [], []
    for i, m in sorted(films.items(), key=lambda x: (x[1]["year"], x[0])):
        p = pv.get(i) or {}
        m["id"] = int(i[2:])
        m["popularity"] = round(p["pv12"] / 12, 1) if p.get("pv12") else None
        movies.append(m)
        s = {"movie_id": m["id"]}
        if i in tw.index:
            r = tw.loc[i]
            s.update(tweets=int(r.tweets), retweets=int(r.retweets), favorites=int(r.favorites), replies=int(r.replies),
                     sentiment=round(float(r.sentiment), 3) if pd.notna(r.sentiment) else None, pos_share=round(float(r.pos_share), 3))
        if i in tpop.index:
            s.update(tpop_weeks=int(tpop.loc[i].tpop_weeks), tpop_peak=int(tpop.loc[i].tpop_peak))
        if p.get("weekly"):
            s.update(weeks=list(range(-8, 13)), timeline=p["weekly"])
        if len(s) > 1:
            social.append(s)

    by_imdb = {m["imdb_id"]: m["id"] for m in movies}
    for r in nf_rows:
        r["movie_id"] = by_imdb.get(r.pop("imdb_id"))

    srcs = {
        "imdb": "IMDb Non-Commercial Datasets (datasets.imdbws.com) — usage personnel et non commercial",
        "wikidata": "Wikidata (query.wikidata.org) — CC0",
        "wikipedia": f"Wikimedia Pageviews API — vues en.wikipedia, utilisateurs humains, fenêtre {pv_window}",
        "tweetamovie": f"TweetAMovie, Mendeley Data, DOI 10.17632/n46hbnzhpy.1 — tweets du {tw_window}",
        "netflix": "Netflix, What We Watched: A Netflix Engagement Report (2023-S2 → 2025-S2 ; 2023-S1 exclu : films et séries non séparés)",
        "cpi": "U.S. BLS CPI-U, série CPIAUCNS via FRED (St. Louis Fed)",
    }
    meta = {"source": "real", "generated": date.today().isoformat(), "n": len(movies), "min_votes": a.min_votes,
            "sources": srcs, "pv_window": pv_window, "tweets_window": tw_window,
            "coverage": {"budget": sum(1 for m in movies if m["budget"]), "revenue": sum(1 for m in movies if m["revenue"]),
                         "both": sum(1 for m in movies if m["budget"] and m["revenue"]), "wiki": sum(1 for m in movies if m["wiki"]),
                         "vg": sum(1 for m in movies if m["is_vg"]), "collection": sum(1 for m in movies if m["collection"])}}
    write_js("movies.js", "CINEMA_DATA", {"meta": meta, "movies": movies})
    write_js("social.js", "SOCIAL_DATA", {"meta": {"source": "real", "tweets_window": tw_window, "pv_window": pv_window,
                                                   "n_tweets": int(tw.tweets.sum()), "n_tweet_films": int(len(tw))}, "rows": social})
    write_js("netflix.js", "NETFLIX_DATA", {"meta": {"source": "netflix", "periods": list(NETFLIX), "stats": nf_stats,
                                                     "threshold_hours": 1_000_000}, "rows": nf_rows})
    write_js("cpi.js", "CPI_DATA", cpi_y)
    with open(DATA / "movies.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(movies[0].keys()))
        w.writeheader()
        for m in movies:
            w.writerow({k: "|".join(v) if isinstance(v, list) else v for k, v in m.items()})
    print(json.dumps(meta["coverage"], indent=1))


if __name__ == "__main__":
    main()
