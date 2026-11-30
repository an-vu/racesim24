""" Builds backend/cup_2026.json: what the app's NASCAR mode races with, from the 2026 Cup season.

- The roster: every 2026 regular (datasets/nascar/drivers.csv), under the name NASCAR's driver
  list gives them, with his car number and team, his 2026 ratings (ratings_2026.csv: pace, road
  pace, passing, defending) and the engine's numbers for them: base lap 30.5 × (1 + pace), and
  passing and defending as z-scores across the roster on the engine's ranges (21 ± 2.5,
  −13 ∓ 2, capped at ±2.5 SD), as the backtest maps them.
- The middle of the field (the players' default car): the roster's median pace and road pace,
  passing 21, defending −13.
- Form on the day: the measured spread of a driver's pace from race to race in 2026.
- The tire rate: 2026's measured loss of pace with tire age, by track type.
- Qualifying: how far the real grid strays from the race's pace order. Each race's grid
  against its fitted pace, as a rank correlation; the qualifying spread is the noise on a
  car's pace that day which gives the same correlation.
- The options' numbers (wrecks, cautions, retirements, traffic, noise), measured on 2026
  (tools/engine_options.py), and the options chosen (datasets/nascar/final_2025.json).
- A card for each roster driver the app has no profile for: his 2026 season from the cleaned
  results, his birthday and hometown from NASCAR's driver list (data/raw/nascar/drivers.json).

  python tools/build_cup_model.py
"""

import csv
import json
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import backtest_nascar as bt                       # noqa: E402
from backend.cup import DEFENDING, PASSING        # noqa: E402
from backend.modes import ENGINE_LAP              # noqa: E402

derive, options = bt.derive, bt.options
SEASON = 2026
OUT = os.path.join(ROOT, "backend", f"cup_{SEASON}.json")
RAW_DRIVERS = os.path.join(ROOT, "data", "raw", "nascar", "drivers.json")
FINAL = os.path.join(derive.DATA, "final_2025.json")
PROFILES = os.path.join(ROOT, "backend", "driver_profiles.json")
COUNTRIES = {"United States": "United States", "USA": "United States", "New Zealand": "New Zealand", "Mexico": "Mexico",
             "Australia": "Australia", "Canada": "Canada"}


def read(name):
    with open(os.path.join(derive.DATA, name), encoding="utf-8") as file:
        return list(csv.DictReader(file))


def spearman(a, b):
    ra = {k: i for i, k in enumerate(sorted(a, key=a.get))}
    rb = {k: i for i, k in enumerate(sorted(b, key=b.get))}
    n = len(a)
    return 1 - 6 * sum((ra[k] - rb[k]) ** 2 for k in a) / (n * (n * n - 1))


def qualifying_spread(races, results, per_race):
    """The noise on a car's pace (share of a lap) whose order matches the real grids' agreement with the race's pace."""
    fields = []
    real = []
    for rid, fit in per_race.items():
        if races[rid]["season"] != str(SEASON):
            continue
        grid = {r["driver_id"]: int(r["start"]) for r in results if r["race_id"] == rid and r["start"] and r["driver_id"] in fit["pace"]}
        if len(grid) < 20:
            continue
        pace = {d: fit["pace"][d] for d in grid}
        real.append(spearman(pace, grid))
        fields.append(pace)
    target = statistics.mean(real)
    rng = random.Random(7)

    def agreement(sd):
        values = []
        for pace in fields:
            for _ in range(40):
                values.append(spearman(pace, {d: p + rng.gauss(0, sd) for d, p in pace.items()}))
        return statistics.mean(values)

    low, high = 0.0, 0.05
    for _ in range(30):
        mid = (low + high) / 2
        if agreement(mid) > target:
            low = mid
        else:
            high = mid
    return {"real_grid_vs_race_pace_rho": round(target, 3), "races": len(fields), "qualifying_sd_pct": round(100 * (low + high) / 2, 4)}


def season_profile(rows, person, number, team, make):
    """A 2026 season as a card's profile (the fields tools/build_driver_profiles.py writes)."""
    loop = [r for r in rows if r["has_loop_data"] == "True"]
    number_of = lambda key: sum(int(float(r[key] or 0)) for r in loop)
    born = (person.get("DOB") or "")[:10] or None
    city, state = ((person.get(key) or "").strip() for key in ("Hometown_City", "Hometown_State"))
    country = COUNTRIES.get((person.get("Hometown_Country") or "").strip(), (person.get("Hometown_Country") or "").strip() or "United States")
    # an American hometown with its state; anywhere else with its country (Monterrey, Mexico, not Monterey)
    hometown = ", ".join(part for part in ((city, state) if country == "United States" else (city, country)) if part) or None
    return {"series": "NASCAR Cup Series", "season": SEASON, "number": number, "team": team, "car": make,
            "crew_chief": Counter(r["crew_chief"] for r in rows).most_common(1)[0][0] or None,
            "country": country, "born": born, "hometown": hometown, "rank": None,
            "starts": len(rows), "wins": sum(r["finish"] == "1" for r in rows),
            "top5": sum(int(r["finish"]) <= 5 for r in rows), "top10": sum(int(r["finish"]) <= 10 for r in rows),
            "poles": sum(r["start"] == "1" for r in rows), "laps_led": sum(int(r["laps_led"] or 0) for r in rows),
            "avg_start": round(statistics.mean(int(r["start"]) for r in rows if r["start"]), 1),
            "avg_finish": round(statistics.mean(int(r["finish"]) for r in rows), 1),
            "dnfs": sum(r["status"] != "Running" for r in rows),
            "driver_rating": round(statistics.mean(float(r["driver_rating"]) for r in loop), 1) if loop else None,
            "passes": number_of("gf_passes"), "times_passed": number_of("gf_times_passed"),
            "quality_passes": number_of("quality_passes"), "fastest_laps": number_of("fastest_laps")}


def main():
    races, results, entry, laps, per_race, rows = derive.build()
    with open(RAW_DRIVERS, encoding="utf-8") as file:
        people = {str(d["Nascar_Driver_ID"]): d for d in json.load(file)["response"]}
    with open(PROFILES, encoding="utf-8") as file:
        app_profiles = json.load(file)
    report = json.load(open(os.path.join(derive.DATA, "derivation_report.json"), encoding="utf-8"))
    rated = {r["driver_id"]: r for r in read(f"ratings_{SEASON}.csv")}
    roster = [r for r in read("drivers.csv") if r["season"] == str(SEASON) and r["regular"] == "True" and r["driver_id"] in rated]
    season_rows = defaultdict(list)
    for r in results:
        if races[r["race_id"]]["season"] == str(SEASON):
            season_rows[r["driver_id"]].append(r)

    passing = [float(rated[r["driver_id"]]["passing"]) for r in roster]
    defending = [float(rated[r["driver_id"]]["defending"]) for r in roster]
    pz = (statistics.mean(passing), statistics.pstdev(passing))
    dz = (statistics.mean(defending), statistics.pstdev(defending))
    clamp = lambda value: max(-2.5, min(2.5, value))
    drivers, profiles = [], {}
    for r in roster:
        rating = rated[r["driver_id"]]
        person = people.get(r["driver_id"], {})
        name = (person.get("Full_Name") or r["driver"]).strip()
        mine = season_rows[r["driver_id"]]
        number = int("".join(ch for ch in Counter(x["car_number"] for x in mine).most_common(1)[0][0] if ch.isdigit()))
        team = Counter(x["team"] for x in mine[-10:]).most_common(1)[0][0]
        make = Counter(x["make"] for x in mine).most_common(1)[0][0]
        pace, road = float(rating["pace_pct"]) / 100, float(rating["road_pace_pct"]) / 100
        drivers.append({"name": name, "driver_id": r["driver_id"], "number": number, "team": team, "starts": int(rating["starts"]),
                        "pace_pct": round(100 * pace, 4), "road_pace_pct": round(100 * road, 4),
                        "passing": float(rating["passing"]), "defending": float(rating["defending"]),
                        "lap": round(ENGINE_LAP * (1 + pace), 5), "road_lap": round(ENGINE_LAP * (1 + road), 5),
                        "engine_passing": round(PASSING[0] + PASSING[1] * clamp((float(rating["passing"]) - pz[0]) / pz[1]), 3),
                        "engine_defending": round(DEFENDING[0] - DEFENDING[1] * clamp((float(rating["defending"]) - dz[0]) / dz[1]), 3)})
        if name not in app_profiles:
            profiles[name] = season_profile(mine, person, number, team, make)
    drivers.sort(key=lambda d: d["lap"])

    tire = {}
    for kind in ("oval", "road"):
        values = [per_race[rid]["beta"]["tire_age"] for rid in per_race
                  if races[rid]["season"] == str(SEASON) and races[rid]["track_type"] == kind]
        tire[kind] = round(1000 * statistics.median(values), 4)
    tire["superspeedway"] = tire["oval"]

    params = options.measure(SEASON, races, results, laps, per_race)
    final = json.load(open(FINAL, encoding="utf-8")) if os.path.exists(FINAL) else {}
    settings = {k: v for k, v in final.get("final_settings", {}).items() if k not in ("tire", "road")}

    model = {"season": SEASON,
             "source": "datasets/nascar: the 2026 Cup season (tools/build_cup_model.py)",
             "drivers": drivers,
             "middle": {"lap": round(ENGINE_LAP * (1 + statistics.median(d["pace_pct"] for d in drivers) / 100), 5),
                        "road_lap": round(ENGINE_LAP * (1 + statistics.median(d["road_pace_pct"] for d in drivers) / 100), 5),
                        "passing": PASSING[0], "defending": DEFENDING[0]},
             "form_sd_pct": report["by_season"][str(SEASON)]["spread"]["form_sd_within_driver_pct"],
             "tire_pct_per_10_laps": tire,
             "qualifying": qualifying_spread(races, results, per_race),
             "settings": settings,
             "params": params,
             "profiles": profiles}
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(model, file, indent=1, ensure_ascii=False)
    print(json.dumps({k: model[k] for k in ("middle", "form_sd_pct", "tire_pct_per_10_laps", "qualifying", "settings")}, indent=1))
    print(len(drivers), "drivers,", len(profiles), "new cards:", ", ".join(profiles))


if __name__ == "__main__":
    main()
