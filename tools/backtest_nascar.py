""" Backtests RS24's race engine on the real 2026 NASCAR Cup season.

Every 2026 points race is run many times in RS24's engine with the real field (every car an
AI driver), the real starting grid, the real number of laps and stage lengths, the lap scaled
to the race's real median clean lap, and the track's measured green-flag pit loss. The
drivers' ratings come from tools/derive_nascar.py, built either from 2025 only ("2025", no
2026 race touches them) or, for each race, from 2025 and the 2026 races before it
("rolling"). Form on the day is drawn each race from the measured spread.

Each race's simulated order (the average finishing place over the runs) is compared with the
real one: Spearman rank correlation, how many of the real top five it has in its top five,
and the log loss of the real winner's simulated chance. Three baselines: random, the starting
grid, and the season's average finish to date (race 1, and anyone without a 2026 start yet,
use their 2025 average finish shrunk toward the field's middle with 5 pseudo-starts; nobody
without a 2025 start gets the middle). Everything is reported overall and by track type, with
and without the drivers the 2025 data doesn't cover well (no 2025 start, fewer than 10, or
another team in 2026).

  python tools/backtest_nascar.py [--runs 40] [--ratings 2025|rolling] [--k 15] [--pack 3] [--out file]
"""

import argparse
import importlib.util
import json
import math
import multiprocessing
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from backend.car_ai import AI                    # noqa: E402
from backend.modes import ENGINE_LAP, rules      # noqa: E402
from backend.race import Race                    # noqa: E402

_spec = importlib.util.spec_from_file_location("derive_nascar", os.path.join(ROOT, "tools", "derive_nascar.py"))
derive = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(derive)

GRID_GAP = 0.2                   # engine seconds between grid slots (the engine's own)
FORM_SD = None                   # share of a lap, measured (see derive_nascar's report)
PASSING = (21.0, 2.5)            # the engine's passing: middle and spread for one standard deviation
DEFENDING = (-13.0, 2.0)         # the engine's defending (more negative is harder to pass)
STATE = {}


def setup(args):
    """Loads everything once (in each worker)."""
    races, results, entry, laps, per_race, rows = derive.build()
    report = json.load(open(os.path.join(derive.DATA, "derivation_report.json"), encoding="utf-8"))
    STATE.update(races=races, results=results, entry=entry, laps=laps, per_race=per_race, rows=rows, args=args,
                 form=report["spread"]["form_sd_within_driver_pct"] / 100)
    # each race's median green lap (its scale) and its green-flag pit loss
    medians, losses = {}, {}
    for race_id, race_laps in laps.items():
        green = [float(r["seconds"]) for r in race_laps if r["green"] == "True" and r["pit_lap"] == "False" and r["restart"] == "False"]
        medians[race_id] = statistics.median(green)
        stops = defaultdict(dict)
        for r in race_laps:
            stops[(r["car_number"])][int(r["lap"])] = r
        loss = []
        for r in race_laps:
            if r["pit_lap"] == "True" and r["green"] == "True":
                nxt = stops[r["car_number"]].get(int(r["lap"]) + 1)
                if nxt and nxt["pit_lap"] == "True" and nxt["green"] == "True":
                    loss.append(float(r["seconds"]) + float(nxt["seconds"]) - 2 * medians[race_id])
        losses[race_id] = statistics.median(loss) if len(loss) >= 5 else None
    STATE.update(medians=medians, pit_loss=losses)


def ratings_for(race_id, k, source):
    """The ratings a race is run with: from 2025, or from 2025 and the 2026 races before it."""
    races = STATE["races"]
    race = races[race_id]
    ids = [rid for rid in races if races[rid]["season"] == "2025"]
    if source == "rolling":
        ids += [rid for rid in races if races[rid]["season"] == "2026" and int(races[rid]["round"]) < int(race["round"])]
    teams = {row["driver_id"]: row["team"] for row in STATE["results"] if row["race_id"] == race_id}
    return derive.ratings(ids, STATE["per_race"], STATE["entry"], STATE["rows"], k, target_team=teams), teams


def engine_numbers(rated, teams, race_type, field):
    """Each driver's (base lap, passing, defending) for the engine, from his ratings."""
    team_pace = defaultdict(list)
    for rating in rated.values():
        if rating["known_team"]:
            team_pace[rating["team"]].append(rating["pace"] - rating["gap"])
    team_pace = {team: statistics.mean(values) for team, values in team_pace.items()}
    passing = [rated[d]["passing"] for d in field if d in rated]
    defending = [rated[d]["defending"] for d in field if d in rated]
    pz = (statistics.mean(passing), statistics.pstdev(passing) or 1) if passing else (0, 1)
    dz = (statistics.mean(defending), statistics.pstdev(defending) or 1) if defending else (0, 1)
    clamp = lambda value: max(-2.5, min(2.5, value))
    numbers = {}
    for driver in field:
        rating = rated.get(driver)
        if rating:
            pace = rating["road_pace"] if race_type == "road" else rating["pace"]
            p, d = rating["passing"], rating["defending"]
        else:                    # nobody knows him: his team's pace, the field's middle otherwise
            pace = team_pace.get(teams[driver], 0.0)
            p, d = pz[0], dz[0]
        numbers[driver] = (ENGINE_LAP * (1 + pace), PASSING[0] + PASSING[1] * clamp((p - pz[0]) / pz[1]),
                           DEFENDING[0] - DEFENDING[1] * clamp((d - dz[0]) / dz[1]))
    return numbers


def run_race(task):
    """One race, run args.runs times: the finishing order of each run (driver ids)."""
    race_id, seed = task
    args, races = STATE["args"], STATE["races"]
    race_row = races[race_id]
    field = [row for row in STATE["results"] if row["race_id"] == race_id]
    rated, teams = ratings_for(race_id, args.k, args.ratings)
    numbers = engine_numbers(rated, teams, race_row["track_type"], [row["driver_id"] for row in field])
    laps = int(race_row["laps"])
    scale = STATE["medians"][race_id] / ENGINE_LAP
    km = float(race_row.get("km") or 0) or 2.4
    track = {"id": f"backtest-{race_id}", "km": km, "lap": STATE["medians"][race_id],
             "series": "Road" if race_row["track_type"] == "road" else "Oval",
             "weather": {"condition": "Sunny", "temperature": 75, "surface": "Dry"}, "forecast": [], "start_time": 14 * 60}
    form = STATE["form"] * (args.pack if race_row["track_type"] == "superspeedway" else 1)
    rng = random.Random(seed)
    orders = []
    for run in range(args.runs):
        random.seed(rng.random())
        race = Race()
        race.team_radio = lambda *a, **k: None
        race.broadcast = lambda *a, **k: None
        race.mode = "nascar"
        race.lap_count = laps
        race.scale = scale
        race_rules = rules("nascar", track, laps, scale)
        if STATE["pit_loss"].get(race_id):
            race_rules.update(pit_time=STATE["pit_loss"][race_id] / scale)
            race_rules.update(sc_pit_time=race_rules["pit_time"] * 0.6, penalty_time=race_rules["pit_time"] * 2)
        if race_row.get("stage_1") and race_row.get("stage_2"):
            race_rules["stages"] = [int(race_row["stage_1"]), int(race_row["stage_1"]) + int(race_row["stage_2"])]
        race.set_rules(race_rules)
        race.set_track(track)
        for row in sorted(field, key=lambda row: int(row["start"] or 99)):
            base, passing, defending = numbers[row["driver_id"]]
            base *= 1 + random.gauss(0, form)
            number = int("".join(ch for ch in row["car_number"] if ch.isdigit()) or 0) or 900 + len(race.cars)
            car = AI(row["driver_id"], number, base, passing, defending, race, 3)
            car.weather = race.weather
            car.set_starting_pos(GRID_GAP * (int(row["start"] or len(field)) - 1))
            race.cars.append(car)
        race.record_trace(0)
        while not race.is_finished():
            race.next_lap()
        orders.append([car.name for car in sorted(race.cars, key=lambda car: car.total_race_time)])
    return race_id, orders


def spearman(pairs):
    n = len(pairs)
    if n < 3:
        return float("nan")
    a = {d: r for r, d in enumerate(sorted(pairs, key=lambda p: p[1]))}
    b = {d: r for r, d in enumerate(sorted(pairs, key=lambda p: p[2]))}
    return 1 - 6 * sum((a[p] - b[p]) ** 2 for p in pairs) / (n * (n * n - 1))


def season_average_baseline(race_id):
    """Each driver's expected place before the race: 2026 average finish to date, else 2025 shrunk to the middle."""
    races, results = STATE["races"], STATE["results"]
    round_no = int(races[race_id]["round"])
    field = [row for row in results if row["race_id"] == race_id]
    middle = (len(field) + 1) / 2
    before = defaultdict(list)
    last_year = defaultdict(list)
    for row in results:
        race = races[row["race_id"]]
        if race["season"] == "2026" and int(race["round"]) < round_no:
            before[row["driver_id"]].append(int(row["finish"]))
        elif race["season"] == "2025":
            last_year[row["driver_id"]].append(int(row["finish"]))
    expected = {}
    for row in field:
        d = row["driver_id"]
        if before[d]:
            expected[d] = statistics.mean(before[d])
        elif last_year[d]:
            expected[d] = (sum(last_year[d]) + 5 * middle) / (len(last_year[d]) + 5)
        else:
            expected[d] = middle
    return expected


def score(race_id, orders):
    """The metrics for one race, for the simulation and the baselines, with and without the roster gap."""
    races, results = STATE["races"], STATE["results"]
    field = [row for row in results if row["race_id"] == race_id]
    real = {row["driver_id"]: int(row["finish"]) for row in field}
    start = {row["driver_id"]: int(row["start"] or 99) for row in field}
    places = defaultdict(list)
    wins = Counter()
    for order in orders:
        for place, d in enumerate(order, start=1):
            places[d].append(place)
        wins[order[0]] += 1
    sim = {d: statistics.mean(v) for d, v in places.items()}
    avg = season_average_baseline(race_id)
    gap = STATE["gap_drivers"]
    out = {}
    for subset, keep in (("all", lambda d: True), ("covered", lambda d: d not in gap)):
        ds = [d for d in real if keep(d)]
        real_top5 = set(sorted(ds, key=real.get)[:5])
        for name, expected in (("sim", sim), ("grid", start), ("season_avg", avg)):
            pairs = [(d, expected[d], real[d]) for d in ds]
            out[f"{subset}_{name}_rho"] = spearman(pairs)
            out[f"{subset}_{name}_top5"] = len(set(sorted(ds, key=lambda d: expected[d])[:5]) & real_top5)
        out[f"{subset}_random_top5"] = 25 / len(ds)
    winner = min(real, key=real.get)
    out["sim_winner_logloss"] = -math.log((wins[winner] + 0.5) / (len(orders) + 0.5 * len(field)))
    out["random_winner_logloss"] = math.log(len(field))
    out["type"] = races[race_id]["track_type"]
    return out


def summary(scores):
    groups = {"overall": list(scores.values())}
    for kind in ("oval", "road", "superspeedway"):
        groups[kind] = [s for s in scores.values() if s["type"] == kind]
    out = {}
    for group, items in groups.items():
        if not items:
            continue
        keys = [k for k in items[0] if k != "type"]
        out[group] = {"races": len(items), **{k: round(statistics.mean(s[k] for s in items), 3) for k in keys}}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=40)
    parser.add_argument("--ratings", choices=("2025", "rolling"), default="2025")
    parser.add_argument("--k", type=float, default=15)
    parser.add_argument("--pack", type=float, default=3.0, help="form on superspeedways, as a multiple of the oval form")
    parser.add_argument("--races", type=int, default=0, help="only the first n 2026 races (for a quick check)")
    parser.add_argument("--types", default="", help="only these track types, comma separated (oval, road, superspeedway)")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    setup(args)
    races = STATE["races"]
    # the roster gap: no 2025 start, fewer than 10, or another team in 2026
    drivers = derive.read("drivers.csv")
    STATE["gap_drivers"] = {d["driver_id"] for d in drivers if d["season"] == "2026"
                            and (d["rookie"] == "True" or int(d["starts_2025"] or 0) < 10 or d["team_change"] == "True")}
    ids = sorted((rid for rid in races if races[rid]["season"] == "2026"), key=lambda rid: int(races[rid]["round"]))
    if args.types:
        ids = [rid for rid in ids if races[rid]["track_type"] in args.types.split(",")]
    if args.races:
        ids = ids[:args.races]
    tasks = [(rid, 1000 + i) for i, rid in enumerate(ids)]
    with multiprocessing.Pool(initializer=setup, initargs=(args,)) as pool:
        done = dict(pool.map(run_race, tasks))
    scores = {rid: score(rid, done[rid]) for rid in ids}
    result = {"settings": {"runs": args.runs, "ratings": args.ratings, "k": args.k, "pack": args.pack, "form_sd_pct": round(100 * STATE["form"], 3)},
              "roster_gap_drivers": len(STATE["gap_drivers"]), "summary": summary(scores), "races": scores}
    suffix = f"_{args.types.replace(',', '-')}" if args.types else ""
    out = args.out or os.path.join(derive.DATA, f"backtest_{args.ratings}_k{args.k:g}_pack{args.pack:g}{suffix}.json")
    with open(out, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=1)
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
