""" Builds backend/f1_2026.json: what the app's Formula 1 mode races with, from 2026's Grands Prix to date.

- The roster: the field of the last Grand Prix (datasets/f1/results.csv), each driver under
  the name, number and team he raced it with, and his ratings after it
  (datasets/f1/ratings_now.csv): race pace (his team's pace plus his gap to his teammate) and
  one-lap pace (his team's pace plus his qualifying gap to his teammate), both as a share of a
  lap. The engine's base lap is 30.5 × (1 + race pace). Passing and defending are the field's
  middle for everyone: in Formula 1 they aren't stable enough to rate.
- The middle of the field (the players' car unless they drive as a real driver): the roster's
  median race pace and one-lap pace.
- Form on the day: the spread of a car's race pace around its rating before the race, over
  2025 and 2026 (as the backtest draws it).
- The tires: 2026's measured loss of pace with age.
- Pit loss: each app circuit's measured green-flag loss, from every race there since 2021
  (the field's median where Formula 1 hasn't raced since: the Nürburgring).
- Safety cars, virtual safety cars and retirements: the rates of every race so far, rolled
  forward as in the backtest (backend/f1sim.py).
- Qualifying: how far the real grids of 2026 stray from the order of each car's race pace that
  day, moved by his one-lap gap against his race gap: the qualifying spread is the noise on a
  car's lap whose order gives the same rank correlation.
- A card for every driver who has started a 2026 Grand Prix: his 2026 season from the cleaned results, with his place, points
  and wins in the standings Jolpica gives today (sprint points in them;
  data/raw/f1/2026/driver_standings.json, from tools/collect_f1.py).

  python tools/build_f1_model.py
"""

import argparse
import csv
import gzip
import json
import os
import random
import statistics
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import backtest_f1 as bt                           # noqa: E402
from backend.cup import DEFENDING, PASSING         # noqa: E402
from backend.modes import ENGINE_LAP               # noqa: E402

derive = bt.derive
SEASON = 2026
AFTER = "999999"                                   # a race id after every real one: the rates as they stand now
OUT = os.path.join(ROOT, "backend", f"f1_{SEASON}.json")
STANDINGS = os.path.join(ROOT, "data", "raw", "f1", str(SEASON), "driver_standings.json")
# the app's Grand Prix tracks (backend/modes.py) as Jolpica's circuits; None: not raced since 2021
CIRCUITS = {"monaco": "monaco", "silverstone": "silverstone", "spa": "spa", "monza": "monza", "suzuka": "suzuka",
            "interlagos": "interlagos", "nurburgring": None, "cota": "americas", "singapore": "marina_bay",
            "lasvegas": "vegas", "baku": "baku", "zandvoort": "zandvoort", "yasmarina": "yas_marina", "bahrain": "bahrain",
            "albertpark": "albert_park", "shanghai": "shanghai", "jeddah": "jeddah", "miami": "miami", "montreal": "villeneuve",
            "barcelona": "catalunya", "redbullring": "red_bull_ring", "hungaroring": "hungaroring", "mexicocity": "rodriguez",
            "lusail": "losail", "imola": "imola"}
COUNTRIES = {"British": "United Kingdom", "Dutch": "Netherlands", "Monegasque": "Monaco", "Australian": "Australia",
             "Spanish": "Spain", "Mexican": "Mexico", "French": "France", "German": "Germany", "Japanese": "Japan",
             "Canadian": "Canada", "Brazilian": "Brazil", "Argentine": "Argentina", "Finnish": "Finland",
             "New Zealander": "New Zealand", "Thai": "Thailand", "Italian": "Italy", "American": "United States",
             "Danish": "Denmark", "Chinese": "China"}


def read(name):
    return derive.read(name)


def spearman(a, b):
    ra = {k: i for i, k in enumerate(sorted(a, key=a.get))}
    rb = {k: i for i, k in enumerate(sorted(b, key=b.get))}
    n = len(a)
    return 1 - 6 * sum((ra[k] - rb[k]) ** 2 for k in a) / (n * (n * n - 1))


def form_spread():
    """The spread of a car's race pace around its rating before the race, over 2025 and 2026 (share of a lap)."""
    s, resid = bt.STATE, []
    for rid in s["order"]:
        if int(rid[:4]) >= SEASON - 1 and rid in s["series"]["pace"]:
            for d, pace in s["series"]["pace"][rid].items():
                rated = s["team_rolling"][rid].get(s["teams"][(rid, d)], 0.0) + s["gap_rolling"][rid].get(d, (0.0, 0))[0]
                resid.append(pace - rated)
    return statistics.pstdev(resid)


def qualifying_spread():
    """The noise on a car's lap (share of a lap) whose order matches 2026's real grids against the race-day pace."""
    s = bt.STATE
    positions = defaultdict(dict)
    for q in read("qualifying.csv"):
        if q["position"]:
            positions[q["race_id"]][q["driver_id"]] = int(q["position"])
    fields, real = [], []
    for rid in s["order"]:
        if rid[:4] != str(SEASON) or rid not in s["series"]["pace"]:
            continue
        pace = s["series"]["pace"][rid]
        shift = lambda d: s["quali_rolling"][rid].get(d, (0.0, 0))[0] - s["gap_rolling"][rid].get(d, (0.0, 0))[0]
        predicted = {d: pace[d] + shift(d) for d in pace if d in positions[rid]}
        if len(predicted) < 15:
            continue
        real.append(spearman(predicted, {d: positions[rid][d] for d in predicted}))
        fields.append(predicted)
    target = statistics.mean(real)
    rng = random.Random(7)

    def agreement(sd):
        return statistics.mean(spearman(p, {d: v + rng.gauss(0, sd) for d, v in p.items()}) for p in fields for _ in range(40))

    low, high = 0.0, 0.05
    for _ in range(30):
        mid = (low + high) / 2
        low, high = (mid, high) if agreement(mid) > target else (low, mid)
    return {"real_grid_vs_race_pace_rho": round(target, 3), "races": len(fields), "qualifying_sd_pct": round(100 * (low + high) / 2, 4)}


def pit_losses():
    """Each app circuit's median green-flag pit loss in seconds, from every race there since 2021."""
    s = bt.STATE
    by_circuit = defaultdict(list)
    for rid, loss in s["pit_loss"].items():
        by_circuit[s["races"][rid]["circuit"]].append(loss)
    field = statistics.median(s["pit_loss"].values())
    return {app: round(statistics.median(by_circuit[c]) if c and by_circuit[c] else field, 2) for app, c in CIRCUITS.items()}, round(field, 2)


def fastest_laps(race_ids):
    """How many of these races each driver set the fastest lap in (the quickest lap time of the race)."""
    best = {}
    with gzip.open(os.path.join(derive.DATA, "laps.csv.gz"), "rt", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["race_id"] in race_ids and row["seconds"]:
                t = float(row["seconds"])
                if row["race_id"] not in best or t < best[row["race_id"]][0]:
                    best[row["race_id"]] = (t, row["driver_id"])
    counts = defaultdict(int)
    for _, d in best.values():
        counts[d] += 1
    return counts


def season_profile(rows, person, standing, fastest, poles):
    """A 2026 season as a card's profile (the fields tools/build_driver_profiles.py writes for Formula 1)."""
    classified = [r for r in rows if r["classified"] == "True" and r["finish"]]
    started = [r for r in rows if r["status_code"] != "30"]
    average = lambda values: round(statistics.mean(values), 1) if values else None
    return {"series": "Formula 1", "season": SEASON, "number": int(rows[-1]["number"]), "team": rows[-1]["team"],
            "code": rows[-1]["code"], "country": COUNTRIES.get(person["nationality"], person["nationality"]),
            "born": person["dob"] or None, "rank": int(standing["position"]) if standing else None,
            "points": float(standing["points"]) if standing else sum(float(r["points"] or 0) for r in rows),
            "wins": sum(r["finish"] == "1" for r in rows), "podiums": sum(r["finish"] in ("1", "2", "3") for r in rows),
            "poles": poles, "starts": len(started), "fastest_laps": fastest,
            "avg_start": average([int(r["grid"]) or 20 for r in started]),
            "avg_finish": average([int(r["finish"]) for r in classified]),
            "places_gained": average([(int(r["grid"]) or 20) - int(r["finish"]) for r in classified]),
            "dnfs": len(started) - len(classified)}


def main():
    bt.setup(argparse.Namespace(season=SEASON, runs=0, traffic=False))
    s = bt.STATE
    season_ids = [rid for rid in s["order"] if rid[:4] == str(SEASON)]
    last = season_ids[-1]
    rated = {r["driver_id"]: r for r in read("ratings_now.csv")}
    people = {d["driver_id"]: d for d in read("drivers.csv") if d["season"] == str(SEASON)}
    with open(STANDINGS, encoding="utf-8") as file:
        table = json.load(file)["MRData"]["StandingsTable"]["StandingsLists"][0]["DriverStandings"]
    standings = {row["Driver"]["driverId"]: row for row in table}
    results = defaultdict(list)
    for rid in season_ids:
        for row in s["results"][rid]:
            results[row["driver_id"]].append(row)
    poles = defaultdict(int)
    for q in read("qualifying.csv"):
        if q["race_id"] in season_ids and q["position"] == "1":
            poles[q["driver_id"]] += 1
    fastest = fastest_laps(set(season_ids))

    drivers, profiles = [], {}
    for row in s["results"][last]:
        d = row["driver_id"]
        r = rated[d]
        team, gap, quali = float(r["team_pace_pct"]) / 100, float(r["gap"]) / 100, float(r["quali"]) / 100
        drivers.append({"name": row["driver"], "driver_id": d, "code": row["code"], "number": int(row["number"]), "team": row["team"],
                        "starts": len(results[d]), "team_pace_pct": round(100 * team, 4), "gap_pct": round(100 * gap, 4),
                        "quali_gap_pct": round(100 * quali, 4), "pace_pct": round(100 * (team + gap), 4),
                        "one_lap_pct": round(100 * (team + quali), 4), "lap": round(ENGINE_LAP * (1 + team + gap), 5),
                        "engine_passing": PASSING[0], "engine_defending": DEFENDING[0]})
    for d, rows in results.items():
        profiles[rows[-1]["driver"]] = season_profile(rows, people[d], standings.get(d), fastest[d], poles[d])
    drivers.sort(key=lambda x: x["lap"])
    pits, field_pit = pit_losses()
    tire = [s["effects"][rid]["tire_age"] for rid in season_ids if rid in s["effects"]]
    model = {"season": SEASON, "through": s["races"][last]["name"],
             "source": "datasets/f1: the 2026 Grands Prix to date (tools/build_f1_model.py)",
             "drivers": drivers,
             "middle": {"lap": round(ENGINE_LAP * (1 + statistics.median(x["pace_pct"] for x in drivers) / 100), 5),
                        "pace_pct": round(statistics.median(x["pace_pct"] for x in drivers), 4),
                        "one_lap_pct": round(statistics.median(x["one_lap_pct"] for x in drivers), 4),
                        "passing": PASSING[0], "defending": DEFENDING[0]},
             "form_sd_pct": round(100 * form_spread(), 4),
             "tire_pct_per_10_laps": round(1000 * statistics.median(tire), 4),
             "pit_loss_s": pits, "pit_loss_field_s": field_pit,
             "rates": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in bt.rates_for(AFTER).items()},
             "qualifying": qualifying_spread(),
             "profiles": profiles}
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(model, file, indent=1, ensure_ascii=False)
    shown = {k: model[k] for k in ("through", "middle", "form_sd_pct", "tire_pct_per_10_laps", "pit_loss_s", "qualifying")}
    shown["rates"] = {k: v for k, v in model["rates"].items() if not k.endswith("lengths")}
    print(json.dumps(shown, indent=1))
    print(len(drivers), "drivers:", ", ".join(f"{x['name']} {x['lap']:.3f}" for x in drivers))


if __name__ == "__main__":
    main()
