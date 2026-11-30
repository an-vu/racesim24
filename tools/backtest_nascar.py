""" Backtests RS24's race engine on a real NASCAR Cup season.

Every points race of the target season is run many times in RS24's engine:

- the real field, every car an AI driver, from the real starting grid;
- the real number of laps and stage lengths;
- the lap scaled to the race's real median clean lap, and the track's measured green-flag pit loss.

The drivers' ratings come from tools/derive_nascar.py, built from the season before ("prev":
no race of the target season touches them) or from that and the target season's races
before each race ("rolling"). The shrinkage k is 20 in every season (derive_nascar.K), and form
on the day is the one measured inside the rating season. 2025 is the season everything is tuned on (ratings from 2024);
2026 is run once, at the end.

Each race's simulated order (the average finishing place over the runs) is scored against
the real one:
- Spearman rank correlation;
- how many of the real top five it has in its top five;
- the log loss of the real winner's simulated chance of winning, smoothed:
  (wins + 0.5) / (runs + 0.5 × cars), so no driver's chance is ever zero.

The baselines:
- random;
- the starting grid;
- the season's average finish to date (the season before, shrunk toward the middle with 5
  pseudo-starts, where there's none yet; the middle for nobody);
- the pace rating alone;
- a regression of finishing place on the grid and the three ratings. For the tuning season
  it's fitted leaving the race out; for the test season, on the season before.
- The spread of each driver's finishing place from race to race, real against simulated.

The regression's chances (who wins, who's in the top five) come from its residual spread: each
car's predicted place plus a draw from that spread, ranked, many times over, and smoothed the
way the simulator's are. The top five is scored as the mean log loss of each car's chance of
a top five, smoothed (count + 0.5) / (runs + 1).

Everything is reported overall and by track type, for the drivers the rating season covers
well first, then for everyone (the roster gap: no start in the rating season, fewer than 10,
or another team since), with the standard error of the simulator's lead over each baseline
across races.

Engine options (tools/engine_options.py) are tried by passing their settings; a race's run also
counts what the calibration needs: cautions, laps under caution (counted NASCAR's way, the lap a
caution comes out on included), positions changed on track, retirements by cause, push levels.

  python tools/backtest_nascar.py [--season 2025] [--runs 200] [--ratings prev|rolling] [--k K] [--pack 1]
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

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from backend.car_ai import AI                    # noqa: E402
from backend.modes import ENGINE_LAP, rules      # noqa: E402
from backend.race import Race                    # noqa: E402
from backend.cup import DEFENDING, PASSING, falloff_for, ladder_levels   # noqa: E402

def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


derive = _load("derive_nascar")
options = _load("engine_options")
from backend import car as car_module             # noqa: E402

GRID_GAP = 0.2                   # engine seconds between grid slots (the engine's own)
STATE = {}
BASELINES = ("grid", "season_avg", "pace", "regression")
PARAMS_SEASON = 2025             # the engine options' numbers come from the tuning season, whatever is run
REGRESSION_DRAWS = 4000          # draws for the regression's chances
PER_CAR_RUNS = 60                # runs of each race whose per-car counts are kept (the passing spread)


def setup(args):
    """Loads everything once (in each worker)."""
    races, results, entry, laps, per_race, rows = derive.build()
    report = json.load(open(os.path.join(derive.DATA, "derivation_report.json"), encoding="utf-8"))
    source = str(args.season - 1)
    if args.k is None:
        args.k = derive.K
    STATE.update(races=races, results=results, entry=entry, per_race=per_race, rows=rows, args=args,
                 form=report["by_season"][source]["spread"]["form_sd_within_driver_pct"] / 100)
    medians, losses = {}, {}
    for race_id, race_laps in laps.items():
        green = [float(r["seconds"]) for r in race_laps if r["green"] == "True" and r["pit_lap"] == "False" and r["restart"] == "False"]
        medians[race_id] = statistics.median(green)
        by_car = defaultdict(dict)
        for r in race_laps:
            by_car[r["car_number"]][int(r["lap"])] = r
        loss = []
        for r in race_laps:
            if r["pit_lap"] == "True" and r["green"] == "True":
                nxt = by_car[r["car_number"]].get(int(r["lap"]) + 1)
                if nxt and nxt["pit_lap"] == "True" and nxt["green"] == "True":
                    loss.append(float(r["seconds"]) + float(nxt["seconds"]) - 2 * medians[race_id])
        losses[race_id] = statistics.median(loss) if len(loss) >= 5 else None
    STATE.update(medians=medians, pit_loss=losses, params=options.measure(PARAMS_SEASON, races, results, laps, per_race),
                 tire_rates=tire_rates(races, per_race))


def tire_rates(races, per_race):
    """Each season's measured tire-age loss by track type: % of a lap per 10 laps (the median race; superspeedways take the oval's)."""
    out = defaultdict(dict)
    for season in sorted({races[rid]["season"] for rid in per_race}):
        for kind in ("oval", "road"):
            values = [per_race[rid]["beta"]["tire_age"] for rid in per_race
                      if races[rid]["season"] == season and races[rid]["track_type"] == kind]
            out[int(season)][kind] = 1000 * statistics.median(values)
        out[int(season)]["superspeedway"] = out[int(season)]["oval"]
    return out


def season_races(season):
    races = STATE["races"]
    return sorted((rid for rid in races if races[rid]["season"] == str(season)), key=lambda rid: int(races[rid]["round"]))


def ratings_for(race_id, k, source="prev", road="shrunk"):
    """
    The ratings a race is run with: from the season before, or that and this season's races before
    it. road "rolling": a road race's ratings also take this season's road races before it.
    """
    races = STATE["races"]
    race = races[race_id]
    season = int(race["season"])
    ids = season_races(season - 1)
    earlier = [rid for rid in season_races(season) if int(races[rid]["round"]) < int(race["round"])]
    if source == "rolling":
        ids += earlier
    elif road == "rolling" and race["track_type"] == "road":
        ids += [rid for rid in earlier if races[rid]["track_type"] == "road"]
    teams = {row["driver_id"]: row["team"] for row in STATE["results"] if row["race_id"] == race_id}
    return derive.ratings(ids, STATE["per_race"], STATE["entry"], STATE["rows"], k, target_team=teams), teams


def expected(rated, teams, race_type, field, road="shrunk"):
    """
    Each driver's (pace, passing, defending) for the race: his ratings, else his team's pace and
    the field's middle. road "oval": the oval pace on road courses too.
    """
    team_pace = defaultdict(list)
    for rating in rated.values():
        if rating["known_team"]:
            team_pace[rating["team"]].append(rating["pace"] - rating["gap"])
    team_pace = {team: statistics.mean(values) for team, values in team_pace.items()}
    passing = statistics.mean(rated[d]["passing"] for d in field if d in rated) if any(d in rated for d in field) else 0.0
    defending = statistics.mean(rated[d]["defending"] for d in field if d in rated) if any(d in rated for d in field) else 0.0
    out = {}
    for driver in field:
        rating = rated.get(driver)
        if rating:
            out[driver] = (rating["road_pace"] if race_type == "road" and road != "oval" else rating["pace"],
                           rating["passing"], rating["defending"])
        else:
            out[driver] = (team_pace.get(teams[driver], 0.0), passing, defending)
    return out


def engine_numbers(values):
    """(pace, passing, defending) per driver as the engine's (base lap, passing, defending)."""
    passing = [v[1] for v in values.values()]
    defending = [v[2] for v in values.values()]
    pz = (statistics.mean(passing), statistics.pstdev(passing) or 1)
    dz = (statistics.mean(defending), statistics.pstdev(defending) or 1)
    clamp = lambda value: max(-2.5, min(2.5, value))
    return {d: (ENGINE_LAP * (1 + pace), PASSING[0] + PASSING[1] * clamp((p - pz[0]) / pz[1]),
                DEFENDING[0] - DEFENDING[1] * clamp((dd - dz[0]) / dz[1])) for d, (pace, p, dd) in values.items()}


def race_values(race_id, settings):
    """The field's (pace, passing, defending) for a race, and the engine's numbers for them."""
    args, races = STATE["args"], STATE["races"]
    road = settings.get("road", "shrunk")
    field = [row for row in STATE["results"] if row["race_id"] == race_id]
    rated, teams = ratings_for(race_id, args.k, args.ratings, road)
    values = expected(rated, teams, races[race_id]["track_type"], [row["driver_id"] for row in field], road)
    return field, values, engine_numbers(values)


def build_race(race_id, field, numbers, settings, extra=()):
    """
    One run of a race, ready for the green flag: the real field on its real grid (and any
    extra cars: (id, base lap, passing, defending, grid slot)), the race's rules, the options.
    Returns the race and the push ladder to restore after it (or None).
    """
    args, races = STATE["args"], STATE["races"]
    race_row = races[race_id]
    laps = int(race_row["laps"])
    scale = STATE["medians"][race_id] / ENGINE_LAP
    track = {"id": f"backtest-{race_id}", "km": float(race_row["km"] or 2.4), "lap": STATE["medians"][race_id],
             "series": "Road" if race_row["track_type"] == "road" else "Oval",
             "weather": {"condition": "Sunny", "temperature": 75, "surface": "Dry"}, "forecast": [], "start_time": 14 * 60}
    form = STATE["form"] * (args.pack if race_row["track_type"] == "superspeedway" else 1)
    race = Race()
    race.team_radio = lambda *a, **k: None
    race.broadcast = lambda *a, **k: None
    race.map_helper = lambda *a, **k: None             # the map: nothing the result depends on
    race.record_sectors = lambda *a, **k: None         # sector times: the same
    race.mode, race.lap_count, race.scale = "nascar", laps, scale
    race_rules = rules("nascar", track, laps, scale)
    if STATE["pit_loss"].get(race_id):
        pit = STATE["pit_loss"][race_id] / scale
        race_rules.update(pit_time=pit, sc_pit_time=pit * 0.6, penalty_time=pit * 2)
    if race_row["stage_1"] and race_row["stage_2"]:
        race_rules["stages"] = [int(race_row["stage_1"]), int(race_row["stage_1"]) + int(race_row["stage_2"])]
    if settings.get("tire"):
        # the tires lose the given season's measured pace with age, at this kind of track
        race_rules["falloff_factor"] = falloff_for(STATE["tire_rates"][int(settings["tire"])][race_row["track_type"]],
                                                   race_rules["tire_factor"])
    if settings.get("push") in ("balanced", "balanced_risk"):
        race_rules["push_levels"] = ladder_levels(race_rules, laps, car_module.WORN, 5)
    race.set_rules(race_rules)
    race.set_track(track)
    saved = None
    entries = [(row["driver_id"], *numbers[row["driver_id"]], int(row["start"] or len(field))) for row in field] + list(extra)
    for driver, base, passing, defending, slot in sorted(entries, key=lambda entry: entry[4]):
        row = next((r for r in field if r["driver_id"] == driver), None)
        digits = "".join(ch for ch in row["car_number"] if ch.isdigit()) if row else ""
        number = int(digits or 0) or 900 + len(race.cars)
        car = AI(driver, number, base * (1 + random.gauss(0, form)), passing, defending, race, 3)
        car.weather = race.weather
        car.set_starting_pos(GRID_GAP * (slot - 1))
        race.cars.append(car)
    options.install(race, settings, STATE["params"], race_row["track_type"])
    race.record_trace(0)
    return race, saved


def run_one(race, saved=None, keep=False):
    """
    Runs a built race to the flag. Returns the finishing order (driver ids: the running cars by
    time, then the retired ones by laps run) and what happened.
    """
    stats = {"cautions": 0, "caution_laps": 0, "changes": 0, "crash": 0, "mechanical": 0, "push": Counter()}
    # per car: positions gained and lost on green laps (counted as the real ones are), those
    # laps, the sum of its running positions and the laps run, and its pace that day
    per_car = {car.name: [0, 0, 0, 0, 0, car.fast_lap_time / ENGINE_LAP - 1] for car in race.cars} if keep else None
    last_stop = {}
    previous_caution = True                      # lap 1 is a start, like a restart: not counted
    try:
        while not race.is_finished():
            lap = race.lap
            caution = race.safety_car > 0
            before = {car.name: i for i, car in enumerate(sorted(race.cars, key=lambda car: car.total_race_time))}
            stops = {car.name: car.pit_stops for car in race.cars}
            race.next_lap()
            for car in race.cars:
                if car.pit_stops != stops.get(car.name, car.pit_stops):
                    last_stop[car.name] = lap
            after = sorted(race.cars, key=lambda car: car.total_race_time)
            if keep:
                for i, car in enumerate(after):
                    per_car[car.name][3] += i + 1
                    per_car[car.name][4] += 1
            if caution:
                stats["caution_laps"] += 1
            else:
                for car in race.cars:
                    stats["push"][car.push_tire] += 1
                if not previous_caution:
                    # positions gained on track: green laps both, no stop this lap or the one before
                    for i, car in enumerate(after):
                        if last_stop.get(car.name, -9) < lap - 1:
                            stats["changes"] += max(0, before[car.name] - i)
                            if keep:
                                per_car[car.name][0] += max(0, before[car.name] - i)
                                per_car[car.name][1] += max(0, i - before[car.name])
                                per_car[car.name][2] += 1
            previous_caution = caution
    finally:
        if saved:
            car_module.PUSH_LEVELS.update(saved)
    stats["cautions"] = sum(1 for e in race.events if e["kind"] == "control" and e.get("code") == "sc_out")
    stats["caution_laps"] += stats["cautions"]   # NASCAR counts the lap a caution comes out on
    retired = getattr(race, "retired", [])
    for out in retired:
        stats[out["cause"]] += 1
    order = [car.name for car in sorted(race.cars, key=lambda car: car.total_race_time)]
    order += [out["car"].name for out in sorted(retired, key=lambda out: -out["laps"])]
    if keep:
        stats["per_car"] = per_car
    return order, stats


def run_race(task):
    """One race, run args.runs times: its expected values, each run's finishing order (driver ids) and counts."""
    race_id, seed, settings, runs = (*task, {}, None)[:4] if len(task) == 2 else (*task, None)[:4]
    field, values, numbers = race_values(race_id, settings)
    rng = random.Random(seed)
    orders, stats = [], []
    for run in range(runs or STATE["args"].runs):
        random.seed(rng.random())
        race, saved = build_race(race_id, field, numbers, settings)
        order, counts = run_one(race, saved, keep=run < PER_CAR_RUNS)
        orders.append(order)
        stats.append(counts)
    return race_id, values, orders, stats


def features(race_id, values):
    """The regression's inputs for each car in a race: grid share, pace, passing, defending."""
    field = [row for row in STATE["results"] if row["race_id"] == race_id]
    n = len(field)
    return {row["driver_id"]: ([1.0, int(row["start"] or n) / n, *values[row["driver_id"]]], int(row["finish"]) / n) for row in field}


def fit(rows):
    x = np.array([r[0] for r in rows])
    y = np.array([r[1] for r in rows])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    return beta


def season_average(race_id):
    """Each driver's expected place: his season's average finish to date, else last season's shrunk to the middle."""
    races, results = STATE["races"], STATE["results"]
    race = races[race_id]
    season, round_no = race["season"], int(race["round"])
    field = [row for row in results if row["race_id"] == race_id]
    middle = (len(field) + 1) / 2
    before, last_year = defaultdict(list), defaultdict(list)
    for row in results:
        other = races[row["race_id"]]
        if other["season"] == season and int(other["round"]) < round_no:
            before[row["driver_id"]].append(int(row["finish"]))
        elif other["season"] == str(int(season) - 1):
            last_year[row["driver_id"]].append(int(row["finish"]))
    out = {}
    for row in field:
        d = row["driver_id"]
        out[d] = statistics.mean(before[d]) if before[d] else \
            (sum(last_year[d]) + 5 * middle) / (len(last_year[d]) + 5) if last_year[d] else middle
    return out


def spearman(pairs):
    n = len(pairs)
    if n < 3:
        return float("nan")
    a = {p: r for r, p in enumerate(sorted(pairs, key=lambda p: p[1]))}
    b = {p: r for r, p in enumerate(sorted(pairs, key=lambda p: p[2]))}
    return 1 - 6 * sum((a[p] - b[p]) ** 2 for p in pairs) / (n * (n * n - 1))


def chances(guess, field_size, draws, rng):
    """
    The regression's chances from its residual spread: (win counts, top-five counts) over draws,
    each draw its predicted place (a share of the field) plus N(0, spread), ranked.
    """
    drivers = list(guess)
    mean = np.array([guess[d] for d in drivers])
    noise = rng.normal(0.0, STATE["residual_sd"], size=(draws, len(drivers)))
    ranks = np.argsort(np.argsort(mean + noise, axis=1), axis=1)
    wins = Counter({d: int((ranks[:, i] == 0).sum()) for i, d in enumerate(drivers)})
    top5 = Counter({d: int((ranks[:, i] < 5).sum()) for i, d in enumerate(drivers)})
    return wins, top5


def score(race_id, orders, predictions):
    """The metrics for one race, for the simulation and every baseline, for the covered drivers and for all."""
    field = [row for row in STATE["results"] if row["race_id"] == race_id]
    real = {row["driver_id"]: int(row["finish"]) for row in field}
    places, wins, top5 = defaultdict(list), Counter(), Counter()
    for order in orders:
        for place, d in enumerate(order, start=1):
            places[d].append(place)
            if place <= 5:
                top5[d] += 1
        wins[order[0]] += 1
    runs, n = len(orders), len(field)
    sim = {d: statistics.mean(v) for d, v in places.items()}
    # the regression's chances, scaled to the same number of runs so both are smoothed alike
    draws = REGRESSION_DRAWS
    r_wins, r_top5 = chances(predictions["regression"], n, draws, np.random.default_rng(int(race_id)))
    as_runs = lambda counts: Counter({d: runs * c / draws for d, c in counts.items()})
    r_wins, r_top5 = as_runs(r_wins), as_runs(r_top5)
    out = {"type": STATE["races"][race_id]["track_type"]}
    for subset, keep in (("covered", lambda d: d not in STATE["gap_drivers"]), ("all", lambda d: True)):
        ds = [d for d in real if keep(d)]
        real_top5 = set(sorted(ds, key=real.get)[:5])
        for name, guess in (("sim", sim), *((base, predictions[base]) for base in BASELINES)):
            out[f"{subset}_{name}_rho"] = spearman([(d, guess[d], real[d]) for d in ds])
            out[f"{subset}_{name}_top5"] = len(set(sorted(ds, key=lambda d: guess[d])[:5]) & real_top5)
        out[f"{subset}_random_top5"] = 25 / len(ds)
        # the chance of a top five (of the whole field), for each driver in the subset
        real_top5_all = {d for d in real if real[d] <= 5}
        for name, counts in (("sim", top5), ("regression", r_top5)):
            losses = []
            for d in ds:
                p = (counts[d] + 0.5) / (runs + 1)
                losses.append(-math.log(p if d in real_top5_all else 1 - p))
            out[f"{subset}_{name}_top5_logloss"] = statistics.mean(losses)
    winner = min(real, key=real.get)
    out["sim_winner_logloss"] = -math.log((wins[winner] + 0.5) / (runs + 0.5 * n))
    out["regression_winner_logloss"] = -math.log((r_wins[winner] + 0.5) / (runs + 0.5 * n))
    out["random_winner_logloss"] = math.log(n)
    out["winner_covered"] = winner not in STATE["gap_drivers"]
    return out


def summary(scores):
    groups = {"overall": list(scores.values())}
    for kind in ("oval", "road", "superspeedway"):
        groups[kind] = [s for s in scores.values() if s["type"] == kind]
    out = {}
    for group, items in groups.items():
        if not items:
            continue
        keys = [k for k in items[0] if k not in ("type", "winner_covered")]
        block = {"races": len(items), **{k: round(statistics.mean(s[k] for s in items), 3) for k in keys}}
        # the simulator's lead over each baseline, race by race: mean, standard error, races it's ahead in
        for subset in ("covered", "all"):
            for base in BASELINES:
                block[f"{subset}_sim_minus_{base}"] = lead([s[f"{subset}_sim_rho"] - s[f"{subset}_{base}_rho"] for s in items])
            block[f"{subset}_top5_logloss_sim_minus_regression"] = lead(
                [s[f"{subset}_sim_top5_logloss"] - s[f"{subset}_regression_top5_logloss"] for s in items])
        block["winner_logloss_sim_minus_regression"] = lead([s["sim_winner_logloss"] - s["regression_winner_logloss"] for s in items])
        out[group] = block
    return out


def lead(diffs):
    """A difference race by race: its mean, its standard error, and the races it's above zero in."""
    se = statistics.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else float("nan")
    return {"mean": round(statistics.mean(diffs), 3), "se": round(se, 3), "above_zero_in": f"{sum(x > 0 for x in diffs)}/{len(diffs)}"}


def calibration(done, ids):
    """What the engine did over the runs, per race: the calibration counts."""
    races = STATE["races"]
    out = {}
    for kind in ("all", "oval", "road", "superspeedway"):
        chosen = [rid for rid in ids if kind == "all" or races[rid]["track_type"] == kind]
        if not chosen:
            continue
        per_run = [(rid, stat) for rid in chosen for stat in done[rid][2]]
        starts = sum(len(done[rid][1][0]) * len(done[rid][2]) for rid in chosen)
        laps = sum(int(races[rid]["laps"]) * len(done[rid][2]) for rid in chosen)
        push = Counter()
        for _, stat in per_run:
            push.update(stat["push"])
        total = sum(push.values()) or 1
        out[kind] = {"races": len(chosen),
                     "on_track_position_changes_per_race": round(statistics.mean(stat["changes"] for _, stat in per_run)),
                     "caution_lap_share_pct": round(100 * sum(stat["caution_laps"] for _, stat in per_run) / laps, 1),
                     "cautions_per_race": round(statistics.mean(stat["cautions"] for _, stat in per_run), 2),
                     "dnf_crash_pct": round(100 * sum(stat["crash"] for _, stat in per_run) / starts, 1),
                     "dnf_mechanical_pct": round(100 * sum(stat["mechanical"] for _, stat in per_run) / starts, 1),
                     "push_share_pct": {level: round(100 * push[level] / total, 1) for level in sorted(push)}}
    return out


def finish_spread(done, ids):
    """Each regular's race-to-race spread (standard deviation) of finishing place: real, and in the simulation (run by run)."""
    real = defaultdict(list)
    for row in STATE["results"]:
        if row["race_id"] in set(ids):
            real[row["driver_id"]].append(int(row["finish"]))
    enough = min(10, max(3, len(ids) // 2))        # starts to count as a regular (fewer in a short check)
    regulars = [d for d, v in real.items() if len(v) >= enough]
    runs = min(len(done[ids[0]][1]), 40)
    sim_medians = []
    for run in range(runs):
        sim = defaultdict(list)
        for rid in ids:
            for place, d in enumerate(done[rid][1][run], start=1):
                sim[d].append(place)
        sim_medians.append(statistics.median(statistics.pstdev(sim[d]) for d in regulars if len(sim[d]) >= enough))
    return {"regulars": len(regulars), "real_median_sd": round(statistics.median(statistics.pstdev(real[d]) for d in regulars), 2),
            "sim_median_sd": round(statistics.mean(sim_medians), 2), "sim_runs_used": runs}


def spread_of(rows):
    """
    The between-driver spread (standard deviation, over drivers with 10+ starts) of positions
    gained and lost per green lap, adjusted for pace and running position the way the ratings
    are (tools/derive_nascar.py: a fit across the drivers with 3+ starts, unshrunk here).
    rows: (driver, green laps, gained a lap, lost a lap, pace, average running position).
    """
    per_driver = defaultdict(list)
    for row in rows:
        if row[1]:
            per_driver[row[0]].append(row)
    fitted = [d for d, rs in per_driver.items() if len(rs) >= 3]
    if len(fitted) < 10:
        return None
    x = np.array([[1.0, statistics.mean(r[4] for r in per_driver[d]), statistics.mean(r[5] for r in per_driver[d])] for d in fitted])
    out = {}
    for name, col in (("gained", 2), ("lost", 3)):
        y = np.array([sum(r[col] * r[1] for r in per_driver[d]) / sum(r[1] for r in per_driver[d]) for d in fitted])
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        resid = y - x @ beta
        out[name] = float(np.std([resid[i] for i, d in enumerate(fitted) if len(per_driver[d]) >= 10]))
    return out


def real_spread(ids):
    """The real season's spread of adjusted positions gained and lost per green lap (spread_of)."""
    chosen = set(ids)
    spread = spread_of([(r["driver"], r["laps"], r["gained"], r["lost"], r["pace"], r["position"]) for r in STATE["rows"] if r["race_id"] in chosen])
    return spread and {k: round(v, 5) for k, v in spread.items()}


def sim_spread(done, ids):
    """The same in the simulation: each run as a season of its own (the races' run i together), averaged over the runs kept."""
    runs = min(len([s for s in done[ids[0]][2] if "per_car" in s]), PER_CAR_RUNS)
    if not runs:
        return None
    seasons = []
    for run in range(runs):
        rows = []
        for rid in ids:
            if rid not in STATE["per_race"]:
                continue        # as on the real side: no pace fit (superspeedways), no passing rows
            for driver, (gained, lost, green, position_sum, laps_run, pace) in done[rid][2][run]["per_car"].items():
                if green and laps_run:
                    rows.append((driver, green, gained / green, lost / green, pace, position_sum / laps_run))
        seasons.append(spread_of(rows))
    if None in seasons:
        return None
    out = {name: round(statistics.mean(s[name] for s in seasons), 5) for name in ("gained", "lost")}
    out["runs"] = runs
    return out


def roster_gap(season):
    """The drivers the rating season doesn't cover well: no start in it, fewer than 10, or another team since."""
    drivers = derive.read("drivers.csv")
    return {d["driver_id"] for d in drivers if d["season"] == str(season)
            and (d["rookie"] == "True" or int(d["starts_prev"] or 0) < 10 or d["team_change"] == "True")}


def evaluate(args, ids, pool, settings=None, seed=1000):
    """Runs the races with the settings (an engine option, or the engine as it is) and scores them."""
    settings = settings or {}
    races = STATE["races"]
    STATE["gap_drivers"] = roster_gap(args.season)
    done = {rid: (values, orders, stats) for rid, values, orders, stats in
            pool.map(run_race, [(rid, seed + i, settings, args.runs) for i, rid in enumerate(ids)])}

    # the regression baseline: fitted leaving each race out (the tuning season), or on the season before
    rows_by_race = {rid: features(rid, done[rid][0]) for rid in ids}
    if args.season == 2026:
        train = []
        for rid in season_races(args.season - 1):
            rated, teams = ratings_for(rid, args.k, "prev", settings.get("road", "shrunk"))
            values = expected(rated, teams, races[rid]["track_type"],
                              [row["driver_id"] for row in STATE["results"] if row["race_id"] == rid], settings.get("road", "shrunk"))
            train += list(features(rid, values).values())
        trains = {rid: train for rid in ids}
        regression = f"fitted on {args.season - 1}"
    else:
        trains = {rid: [row for other in ids if other != rid for row in rows_by_race[other].values()] for rid in ids}
        regression = "fitted leaving the race out"
    scores, spreads = {}, []
    for rid in ids:
        beta = fit(trains[rid])
        residuals = [y - float(np.dot(beta, x)) for x, y in trains[rid]]
        STATE["residual_sd"] = statistics.pstdev(residuals)
        spreads.append(STATE["residual_sd"])
        field = rows_by_race[rid]
        predictions = {"grid": {d: x[1] for d, (x, _) in field.items()},
                       "season_avg": season_average(rid),
                       "pace": {d: done[rid][0][d][0] for d in field},
                       "regression": {d: float(np.dot(beta, x)) for d, (x, _) in field.items()}}
        scores[rid] = score(rid, done[rid][1], predictions)
    return {"settings": {"season": args.season, "ratings_from": f"{args.season - 1}" + (" + rolling" if args.ratings == "rolling" else ""),
                         "runs": args.runs, "k": args.k, "pack": args.pack, "form_sd_pct": round(100 * STATE["form"], 3),
                         "engine": settings or "as it is",
                         "regression": regression,
                         "regression_residual_sd_share_of_field": round(statistics.mean(spreads), 4),
                         "logloss_smoothing": "winner: (wins + 0.5) / (runs + 0.5 x cars in the race); top five: (count + 0.5) / (runs + 1)"},
            "roster_gap_drivers": len(STATE["gap_drivers"]), "finish_spread": finish_spread(done, ids),
            "passing_spread": {"real": real_spread(ids), "sim": sim_spread(done, ids)},
            "calibration": calibration(done, ids), "summary": summary(scores), "races": scores}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, default=2025)
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--ratings", choices=("prev", "rolling"), default="prev")
    parser.add_argument("--k", type=float, default=None, help="default: derive_nascar.K (20)")
    parser.add_argument("--pack", type=float, default=1.0, help="form on superspeedways, as a multiple of the oval form")
    parser.add_argument("--races", type=int, default=0)
    parser.add_argument("--types", default="")
    parser.add_argument("--engine", default="{}", help="engine option settings, as JSON (tools/engine_options.py)")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    setup(args)
    races = STATE["races"]
    ids = season_races(args.season)
    if args.types:
        ids = [rid for rid in ids if races[rid]["track_type"] in args.types.split(",")]
    if args.races:
        ids = ids[:args.races]
    with multiprocessing.Pool(initializer=setup, initargs=(args,)) as pool:
        result = evaluate(args, ids, pool, json.loads(args.engine))
    suffix = f"_{args.types.replace(',', '-')}" if args.types else ""
    out = args.out or os.path.join(derive.DATA, f"backtest_{args.season}_{args.ratings}_k{args.k:g}_pack{args.pack:g}{suffix}.json")
    with open(out, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=1)
    print(json.dumps({key: result[key] for key in ("settings", "roster_gap_drivers", "finish_spread", "calibration")}, indent=1))
    print(json.dumps(result["summary"]["overall"], indent=1))


if __name__ == "__main__":
    main()
