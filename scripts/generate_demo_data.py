"""
CINÉMA 360 — Générateur de données de DÉMONSTRATION.

Produit des films FICTIFS (titres, franchises, personnes inventés) avec des
distributions réalistes, pour développer et tester l'interface sans clé API.
Remplacez-les par les vraies données avec scripts/fetch_tmdb.py.

Usage :  python scripts/generate_demo_data.py [--n 3200] [--seed 42]
Sortie : data/movies.js, data/social.js, data/netflix.js
"""
import argparse
import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

GENRES = ["Action", "Aventure", "Animation", "Comédie", "Crime", "Documentaire",
          "Drame", "Familial", "Fantastique", "Histoire", "Horreur", "Musique",
          "Mystère", "Romance", "Science-Fiction", "Thriller", "Guerre", "Western"]

# poids de base (2000) et tendance par an (multiplicative)
GENRE_W = {"Action": (10, 1.025), "Aventure": (7, 1.02), "Animation": (4, 1.03),
           "Comédie": (14, 0.985), "Crime": (6, 1.0), "Documentaire": (3, 1.01),
           "Drame": (16, 0.985), "Familial": (4, 1.01), "Fantastique": (4, 1.03),
           "Histoire": (2, 1.0), "Horreur": (5, 1.035), "Musique": (1.5, 1.0),
           "Mystère": (3, 1.01), "Romance": (7, 0.97), "Science-Fiction": (5, 1.03),
           "Thriller": (9, 1.01), "Guerre": (1.2, 0.99), "Western": (0.6, 0.98)}

GENRE_BUDGET = {"Action": 2.6, "Aventure": 2.8, "Animation": 3.0, "Science-Fiction": 2.5,
                "Fantastique": 2.4, "Familial": 1.6, "Guerre": 1.5, "Histoire": 1.2,
                "Horreur": 0.35, "Documentaire": 0.08, "Drame": 0.6, "Romance": 0.6,
                "Comédie": 0.9, "Musique": 0.7, "Crime": 0.9, "Thriller": 0.9,
                "Mystère": 0.8, "Western": 1.0}
GENRE_ROI = {"Horreur": 0.55, "Animation": 0.35, "Familial": 0.25, "Aventure": 0.15,
             "Documentaire": -0.4, "Drame": -0.25, "Western": -0.3, "Guerre": -0.15,
             "Musique": 0.1, "Science-Fiction": 0.1}
GENRE_NOTE = {"Documentaire": 0.6, "Animation": 0.35, "Drame": 0.35, "Histoire": 0.4,
              "Guerre": 0.3, "Musique": 0.2, "Horreur": -0.55, "Comédie": -0.1,
              "Action": -0.1, "Familial": 0.0, "Crime": 0.15, "Thriller": -0.05}

W1 = ["L'Ombre", "Le Dernier", "La Nuit", "Le Secret", "L'Écho", "La Chute", "Le Silence",
      "L'Héritage", "Le Retour", "La Promesse", "Le Royaume", "L'Éveil", "La Frontière",
      "Le Souffle", "La Légende", "Le Cri", "L'Empire", "La Mémoire", "Le Pacte", "L'Odyssée",
      "La Cité", "Le Gardien", "L'Abîme", "La Route", "Le Jardin", "La Tempête", "L'Exil"]
W2 = ["du Nord", "des Étoiles", "d'Argent", "de Minuit", "des Ombres", "sans Fin", "Perdu",
      "de Cristal", "des Anciens", "de Feu", "du Désert", "Interdit", "Sauvage", "des Rêves",
      "de l'Aube", "Écarlate", "des Glaces", "Éternel", "Infini", "Oublié", "de Verre",
      "des Loups", "d'Orage", "Secret", "Lointain", "des Marées", "Brisé"]
SOLO = ["Vertige", "Fracture", "Nébuleuse", "Mirage", "Spirale", "Rémanence", "Orbite",
        "Instinct", "Dérive", "Horizon", "Aurore", "Labyrinthe", "Équinoxe", "Prisme",
        "Résonance", "Altitude", "Mascarade", "Solstice", "Totem", "Vortex", "Hiver",
        "Monarque", "Persona", "Rivage", "Sillage", "Tumulte", "Zénith"]

FIRST = ["Léa", "Hugo", "Inès", "Noah", "Maya", "Liam", "Clara", "Adam", "Jade", "Elias",
         "Sofia", "Malik", "Nora", "Théo", "Alba", "Yanis", "Iris", "Oscar", "Lina", "Gabriel",
         "Ava", "Rayan", "Zoé", "Milan", "Emma", "Sacha", "Chloé", "Nathan", "Lou", "Victor",
         "Mila", "Ethan", "Anna", "Samuel", "Rose", "Jonas", "Eva", "Louis", "Kenza", "Marius"]
LAST = ["Moreau", "Kessler", "Dumont", "Okafor", "Lindqvist", "Ferreira", "Nakamura", "Rossi",
        "Bernard", "Haddad", "Novak", "Fontaine", "Alvarez", "Mercier", "Takahashi", "Dubois",
        "Sorensen", "Benali", "Marchetti", "Laurent", "Park", "Girard", "Ivanova", "Leclerc",
        "Mendes", "Garnier", "Schneider", "Petit", "Costa", "Rousseau", "Weber", "Blanc",
        "Kowalski", "Roux", "Nguyen", "Faure", "Andersen", "Lambert", "Silva", "Chevalier"]

# franchises fictives : nom, genres, facteur revenu, qualité
FRANCHISES = [
    ("Saga Nova", ["Science-Fiction", "Action"], 1.0, 0.2, "superhero"),
    ("Les Gardiens d'Azur", ["Action", "Aventure"], 1.1, 0.1, "superhero"),
    ("Chroniques d'Elyndor", ["Fantastique", "Aventure"], 1.0, 0.5, None),
    ("Agent Zéro", ["Action", "Thriller"], 0.6, 0.0, None),
    ("Les Petits Explorateurs", ["Animation", "Familial"], 0.9, 0.4, None),
    ("Nuit Noire", ["Horreur"], 0.8, -0.4, None),
    ("Titan Force", ["Action", "Science-Fiction"], 1.2, -0.2, "superhero"),
    ("Le Cercle des Mages", ["Fantastique", "Familial"], 1.1, 0.4, None),
    ("Vitesse Max", ["Action", "Crime"], 0.9, -0.3, None),
    ("Les Rois de la Jungle", ["Animation", "Comédie"], 0.8, 0.2, None),
    ("Dossier X", ["Thriller", "Mystère"], 0.3, 0.1, None),
    ("Épopée Galactique", ["Science-Fiction", "Aventure"], 1.3, 0.3, None),
    ("La Maison Hantée", ["Horreur", "Mystère"], 0.7, -0.3, None),
    ("Capitaine Éclair", ["Action", "Aventure"], 1.0, 0.0, "superhero"),
    ("Mondes Givrés", ["Animation", "Familial"], 1.1, 0.3, None),
    ("Pixel Quest", ["Aventure", "Animation"], 1.0, -0.2, "video game"),
    ("Hérisson Turbo", ["Familial", "Comédie"], 0.9, 0.0, "video game"),
    ("Dungeon Rift", ["Fantastique", "Action"], 0.5, -0.6, "video game"),
    ("Resident Night", ["Horreur", "Action"], 0.4, -0.7, "video game"),
    ("Arcadia Kombat", ["Action"], 0.4, -0.5, "video game"),
]

CPI = {1990: 130.7, 1991: 136.2, 1992: 140.3, 1993: 144.5, 1994: 148.2, 1995: 152.4,
       1996: 156.9, 1997: 160.5, 1998: 163.0, 1999: 166.6, 2000: 172.2, 2001: 177.1,
       2002: 179.9, 2003: 184.0, 2004: 188.9, 2005: 195.3, 2006: 201.6, 2007: 207.3,
       2008: 215.3, 2009: 214.5, 2010: 218.1, 2011: 224.9, 2012: 229.6, 2013: 233.0,
       2014: 236.7, 2015: 237.0, 2016: 240.0, 2017: 245.1, 2018: 251.1, 2019: 255.7,
       2020: 258.8, 2021: 271.0, 2022: 292.7, 2023: 304.7, 2024: 313.7, 2025: 322.0}


def write_js(path: Path, var: str, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    path.write_text(f"window.{var} = {txt};\n", encoding="utf-8")
    print(f"  -> {path.relative_to(ROOT)} ({path.stat().st_size / 1024:.0f} Ko)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3200)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    directors = [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(420)]
    directors = list(dict.fromkeys(directors))
    actors = list(dict.fromkeys(f"{f} {l}" for f in FIRST for l in LAST))
    rng.shuffle(actors)
    actors = actors[:1100]
    star = rng.pareto(1.6, len(actors)) + 0.2       # notoriété (Zipf-like)
    star_p = star / star.sum()
    dir_talent = rng.normal(0, 0.35, len(directors))

    years = np.arange(2000, 2026)
    per_year = np.round(np.linspace(0.8, 1.2, len(years)) / np.linspace(0.8, 1.2, len(years)).sum() * a.n).astype(int)

    used_titles, movies = set(), []
    fr_count = {f[0]: 0 for f in FRANCHISES}
    mid = 100000

    def new_title():
        for _ in range(200):
            r = rng.random()
            t = (f"{rng.choice(W1)} {rng.choice(W2)}" if r < 0.6 else
                 str(rng.choice(SOLO)) if r < 0.8 else f"{rng.choice(SOLO)} {rng.choice(W2)}")
            if t not in used_titles:
                used_titles.add(t)
                return t
        t = f"{rng.choice(SOLO)} {len(used_titles)}"
        used_titles.add(t)
        return t

    for y, ny in zip(years, per_year):
        t = y - 2000
        gw = np.array([GENRE_W[g][0] * GENRE_W[g][1] ** t for g in GENRES])
        gw = gw / gw.sum()
        p_fr = 0.10 + 0.008 * t
        for _ in range(ny):
            mid += int(rng.integers(1, 40))
            fr = None
            if rng.random() < p_fr:
                weights = np.array([0.12 if f[4] == "video game" and y < 2016 else
                                    0.45 if f[4] == "video game" else 1.0 for f in FRANCHISES])
                fr = FRANCHISES[rng.choice(len(FRANCHISES), p=weights / weights.sum())]
            is_vg = False
            if fr:
                fr_count[fr[0]] += 1
                k = fr_count[fr[0]]
                title = fr[0] if k == 1 else f"{fr[0]} {k}" if rng.random() < 0.6 else f"{fr[0]} : {rng.choice(W1)} {rng.choice(W2)}"
                genres = list(fr[1])
                is_vg = fr[4] == "video game"
            else:
                title = new_title()
                ng = rng.choice([1, 2, 3], p=[0.35, 0.45, 0.2])
                genres = list(rng.choice(GENRES, size=ng, replace=False, p=gw))
                if rng.random() < 0.002 + 0.0005 * t:  # adaptation JV hors franchise
                    is_vg = True
                    if "Action" not in genres and "Aventure" not in genres:
                        genres[0] = str(rng.choice(["Action", "Aventure", "Fantastique"]))
            g0 = genres[0]

            # date de sortie (saisonnalité : été et fin d'année pour les gros films)
            big = fr is not None or GENRE_BUDGET.get(g0, 1) > 2
            mp = np.array([7, 7, 8, 8, 10, 10, 10, 7, 8, 9, 9, 11], float) if big else np.ones(12)
            month = int(rng.choice(12, p=mp / mp.sum())) + 1
            day = int(rng.integers(1, 29))
            rel = date(int(y), month, day)

            infl = CPI[int(y)] / CPI[2000]
            gb = np.mean([GENRE_BUDGET.get(g, 1) for g in genres])
            budget = 14e6 * gb * (2.6 if fr else 1) * infl * math.exp(rng.normal(0, 0.75))
            d = int(rng.integers(len(directors)))
            cast = list(rng.choice(len(actors), size=3, replace=False, p=star_p))
            starpow = math.log1p(sum(star[c] for c in cast)) * 0.18
            roi_mu = 0.05 + np.mean([GENRE_ROI.get(g, 0) for g in genres]) + (0.45 + fr[2] * 0.3 if fr else 0) \
                     + dir_talent[d] + starpow - (0.25 if is_vg and y < 2015 else 0)
            covid = {2020: 0.3, 2021: 0.6, 2022: 0.85}.get(int(y), 1.0)
            revenue = budget * math.exp(rng.normal(roi_mu, 0.95)) * covid

            note = 6.25 + np.mean([GENRE_NOTE.get(g, 0) for g in genres]) + dir_talent[d] * 0.8 \
                   + (fr[3] * 0.6 if fr else 0) + (-0.55 if is_vg else 0) + rng.normal(0, 0.62) \
                   + 0.12 * (math.log(revenue / budget) - roi_mu)
            note = float(np.clip(note, 2.8, 8.9))
            age = 2026 - y
            vote_count = math.exp(4.2 + 0.55 * math.log(max(revenue, 1e5) / 1e6) + 0.35 * (note - 6)
                                  + 0.05 * min(age, 15) + rng.normal(0, 0.7))
            vote_count = int(max(5, vote_count))
            popularity = math.exp(0.6 + 0.32 * math.log(vote_count) + (1.1 if y >= 2024 else 0.5 if y >= 2022 else 0)
                                  + (0.4 if is_vg else 0) + rng.normal(0, 0.55))
            runtime = int(np.clip(rng.normal(92 if "Animation" in genres else 104 if "Horreur" in genres else 112, 16), 70, 200))

            kw = []
            if fr and fr[4]:
                kw.append({"superhero": "super-héros", "video game": "based on video game"}[fr[4]])
            if is_vg and "based on video game" not in kw:
                kw.append("based on video game")
            if fr:
                kw.append("sequel" if fr_count[fr[0]] > 1 else "franchise")
            if rng.random() < 0.07:
                kw.append("based on novel")

            # valeurs manquantes (petits films plus souvent sans budget/recettes)
            miss_p = 0.12 if (fr or budget > 4e7) else 0.42
            b_out = None if rng.random() < miss_p else int(round(budget, -4))
            r_out = None if (b_out is None and rng.random() < 0.8) or rng.random() < 0.06 else int(round(revenue, -3))

            movies.append({
                "id": mid, "imdb_id": None, "title": title, "year": int(y), "release_date": rel.isoformat(),
                "runtime": runtime, "budget": b_out, "revenue": r_out,
                "vote_average": round(note, 1), "vote_count": vote_count, "popularity": round(popularity, 2),
                "genres": genres, "director": directors[d], "cast": [actors[c] for c in cast],
                "collection": fr[0] if fr else None, "keywords": kw, "is_vg": bool(is_vg),
                "original_language": str(rng.choice(["en", "fr", "es", "ja", "ko", "de", "it", "hi"],
                                                    p=[.62, .12, .05, .06, .05, .03, .03, .04])),
            })

    write_js(DATA / "movies.js", "CINEMA_DATA",
             {"meta": {"source": "demo", "generated": date.today().isoformat(), "n": len(movies),
                       "note": "Données FICTIVES de démonstration — lancer scripts/fetch_tmdb.py pour les vraies données TMDB."},
              "movies": movies})

    # ---------------- Réseaux sociaux (démo) ----------------
    cand = [m for m in movies if m["year"] >= 2012 and m["revenue"]]
    cand.sort(key=lambda m: -m["popularity"])
    social = []
    for m in cand[:700]:
        z = math.log(m["popularity"])
        lr = math.log(m["revenue"] / 1e6)
        hype = rng.normal(0, 0.6)
        tweets = int(math.exp(5.2 + 0.55 * z + 0.32 * lr + hype + rng.normal(0, 0.45)))
        views = int(math.exp(13.0 + 0.35 * z + 0.28 * lr + 0.7 * hype + rng.normal(0, 0.5)))
        likes = int(views * rng.uniform(0.012, 0.045))
        comments = int(likes * rng.uniform(0.03, 0.11))
        sentiment = float(np.clip(0.08 + 0.11 * (m["vote_average"] - 6.2) + rng.normal(0, 0.09), -1, 1))
        weeks = list(range(-8, 13))
        base = []
        for w in weeks:
            v = (0.25 * math.exp(-((w + 8) ** 2) / 2) +                 # pic bande-annonce
                 (math.exp(-((w) ** 2) / 6) if w <= 0 else math.exp(-w / (2.2 + 2 * max(sentiment, 0)))) +
                 0.04)
            base.append(v * rng.uniform(0.85, 1.15))
        s = sum(base)
        timeline = [int(tweets * b / s) for b in base]
        social.append({"movie_id": m["id"], "tweets": tweets, "trailer_views": views, "trailer_likes": likes,
                       "trailer_comments": comments, "sentiment": round(sentiment, 3),
                       "weeks": weeks, "timeline": timeline})
    write_js(DATA / "social.js", "SOCIAL_DATA",
             {"meta": {"source": "demo", "note": "Indicateurs sociaux FICTIFS (structure inspirée de TweetAMovie / YouTube)."},
              "rows": social})

    # ---------------- Streaming Netflix (démo) ----------------
    periods = ["2023-S1", "2023-S2", "2024-S1", "2024-S2", "2025-S1"]
    pend = [2023.5, 2024.0, 2024.5, 2025.0, 2025.5]
    rows = []
    pool = [m for m in movies if m["vote_count"] > 150]
    probs = np.array([m["popularity"] for m in pool]) ** 0.6
    picks = rng.choice(len(pool), size=230, replace=False, p=probs / probs.sum())
    for i in picks:
        m = pool[i]
        base = math.exp(14.4 + 0.25 * math.log(m["popularity"]) + rng.normal(0, 0.8))
        rev = rng.random() < 0.12  # regain de popularité
        start = rng.integers(0, 5)
        for k, p in enumerate(periods):
            if k < start or rng.random() < 0.15:
                continue
            boost = math.exp(rng.normal(1.5, 0.4)) if rev and k == int(rng.integers(k, 5)) else 1
            views = int(base * boost * math.exp(rng.normal(0, 0.35)))
            rows.append({"title": m["title"], "movie_id": m["id"], "original": False, "release_year": m["year"],
                         "genre": m["genres"][0], "runtime": m["runtime"], "period": p,
                         "views": views, "hours": int(views * m["runtime"] / 60)})
    ogw = np.array([GENRE_W[g][0] for g in GENRES])
    for j in range(170):
        title = new_title()
        g = str(rng.choice(GENRES, p=ogw / ogw.sum()))
        ry = float(rng.uniform(2022.5, 2025.4))
        runtime = int(np.clip(rng.normal(108, 15), 75, 170))
        peak = math.exp(15.6 + rng.normal(0, 1.0))
        for k, p in enumerate(periods):
            if pend[k] < ry:
                continue
            lag = int((pend[k] - ry) / 0.5)
            views = int(peak * (0.22 ** lag) * math.exp(rng.normal(0, 0.25)))
            if views < 2e4:
                continue
            rows.append({"title": title, "movie_id": None, "original": True, "release_year": int(ry),
                         "genre": g, "runtime": runtime, "period": p, "views": views,
                         "hours": int(views * runtime / 60)})
    write_js(DATA / "netflix.js", "NETFLIX_DATA",
             {"meta": {"source": "demo", "periods": periods,
                       "note": "Engagement FICTIF (structure des Netflix Engagement Reports)."},
              "rows": rows})
    print(f"OK : {len(movies)} films, {len(social)} films avec indicateurs sociaux, {len(rows)} lignes Netflix.")


if __name__ == "__main__":
    main()
