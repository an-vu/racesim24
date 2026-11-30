""" Backtests RS24's race engine on real Grands Prix, rolling: each race predicted from the races before it.

Every Grand Prix of the season is run many times in RS24's engine, Formula 1 rules (two
compounds, no refuelling), with:
- the real field on the real starting grid, the real number of laps, the lap scaled to the
  race's green pace;
- each car's pace: its team's rating plus the driver's gap to his teammates (tools/derive_f1.py),
  as they stood before the race, and form on the day drawn from the measured spread;
- passing and defending at the field's middle for everyone (in F1 they aren't stable enough to
  rate: docs/F1_RATINGS.md);
- the pit loss measured at the circuit before (else the field's), the tires losing the measured
  pace with age (this season's races so far, else last season's);
- safety cars and virtual safety cars at the rates and lengths race control shows in the races
  before (2023 on), and retirements at the rate of every race before, a crash share from 2021-22
  (backend/f1sim.py).

Each race is scored like the NASCAR backtest: rank correlation, top five, the winner's and the
top five's log loss, for the drivers the data covers (10+ races against a teammate before) and
for all, against the starting grid, the season's average finish to date, the pace rating alone
and a regression on the grid and the ratings fitted on every race before. Wet races are reported
with and without.

  python tools/backtest_f1.py [--season 2025] [--runs 600]
"""

import argparse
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
import derive_f1 as derive                       # noqa: E402
import backtest_nascar as nbt                   # noqa: E402  (its scoring helpers)
from backend.car_ai import AI                    # noqa: E402
from backend.cup import DEFENDING, PASSING, falloff_for   # noqa: E402
from backend.modes import ENGINE_LAP, rules      # noqa: E402
from backend.race import Race                    # noqa: E402
from backend import cup, f1sim                   # noqa: E402

GRID_GAP = 0.2
COVERED = 10                     # races against a teammate before, for a driver to count as covered
REGRESSION_DRAWS = 4000
STATE = {}


def periods(flag_rows, column):
    """[(kind, length)] for each run of safety-car or virtual-safety-car laps in one race's flags."""
    out, run, kind = [], 0, None
    for row in flag_rows + [{column: "green"}]:
        state = row[column]
        if state == kind and state in ("sc", "vsc"):
            run += 1
            continue
        if kind in ("sc", "vsc") and run:
            out.append((kind, run))
        kind, run = state, 1
    return out


def setup(args):
    races, order, teams, series, effects = derive.build()
    report = json.load(open(os.path.join(derive.DATA, "derivation_report.json"), encoding="utf-8"))
    tuned = report["tuning"]
    team_rolling, _ = derive.team_ratings(series["team"], order, races, tuned["team"]["m"], tuned["team"]["beta"])
    gap_rolling = derive.rolling(series["gap"], order, tuned["gap"]["tau"])
    quali_rolling = derive.rolling(series["quali"], order, tuned["quali"]["tau"])
    results = defaultdict(list)
    for r in derive.read("results.csv"):
        results[r["race_id"]].append(r)
    flags = defaultdict(list)
    for f in derive.read("flags.csv"):
        flags[f["race_id"]].append(f)
    laps = defaultdict(list)
    for row in derive.read("laps.csv.gz"):
        laps[row["race_id"]].append(row)
    STATE.update(traffic=report.get("traffic"))
    STATE.update(args=args, races=races, order=order, teams=teams, series=series, effects=effects, results=results,
                 team_rolling=team_rolling, gap_rolling=gap_rolling, quali_rolling=quali_rolling,
                 pit_loss=pit_losses(races, order, laps), periods={rid: periods(flags[rid], "race_control") for rid in order
                                                                   if flags[rid] and flags[rid][0]["race_control"]},
                 green_laps={rid: sum(f["race_control"] == "green" for f in flags[rid]) for rid in order},
                 changes={rid: position_changes(laps[rid]) for rid in order})


def position_changes(rows):
    """Positions gained on track in a race: consecutive green laps, no stop on either (as the NASCAR calibration counts)."""
    by = defaultdict(dict)
    for r in rows:
        by[r["driver_id"]][int(r["lap"])] = r
    total = 0
    for history in by.values():
        for lap, r in history.items():
            b = history.get(lap - 1)
            if b and r["track"] == "green" and b["track"] == "green" and r["pit_in"] == "False" and r["pit_out"] == "False" \
                    and b["pit_in"] == "False" and b["pit_out"] == "False" and r["position"] and b["position"] and lap > 2:
                total += max(0, int(b["position"]) - int(r["position"]))
    return total


def pit_losses(races, order, laps):
    """Each race's green-flag pit loss: the in-lap and out-lap against two green laps (the median), in seconds."""
    out = {}
    for rid in order:
        pace = races[rid]["green_pace_s"]
        if not pace:
            continue
        by = {(r["driver_id"], int(r["lap"])): r for r in laps[rid]}
        losses = []
        for (d, lap), r in by.items():
            nxt = by.get((d, lap + 1))
            if r["pit_in"] == "True" and r["track"] == "green" and nxt and nxt["track"] == "green" and r["seconds"] and nxt["seconds"]:
                losses.append(float(r["seconds"]) + float(nxt["seconds"]) - 2 * float(pace))
        if len(losses) >= 5:
            out[rid] = statistics.median(losses)
    return out


def before(rid):
    return [r for r in STATE["order"] if r < rid]


def rates_for(rid):
    """The rolled-forward rates for a race: safety cars from race control (2023 on), retirements from every race before."""
    prior = before(rid)
    flagged = [r for r in prior if r in STATE["periods"]]
    green = sum(STATE["green_laps"][r] for r in flagged)
    sc = [n for r in flagged for k, n in STATE["periods"][r] if k == "sc"]
    vsc = [n for r in flagged for k, n in STATE["periods"][r] if k == "vsc"]
    starts = [row for r in prior for row in STATE["results"][r] if row["status_code"] not in ("30",)]
    car_laps = sum(int(row["laps_completed"]) for row in starts) or 1
    out = [row for row in starts if row["cause"] in ("crash", "mechanical", "unknown")]
    known = [row for r in prior if r[:4] in ("2021", "2022") for row in STATE["results"][r] if row["cause"] in ("crash", "mechanical")]
    return {"sc": len(sc) / max(green, 1), "vsc": len(vsc) / max(green, 1), "sc_lengths": sc or [4], "vsc_lengths": vsc or [2],
            "dnf": len(out) / car_laps, "crash_share": sum(r["cause"] == "crash" for r in known) / max(len(known), 1)}


def track_values(rid):
    """Pit loss (the circuit's before, else the field's), tire loss per 10 laps (% of a lap), form on the day (share of a lap)."""
    races, prior = STATE["races"], before(rid)
    circuit = races[rid]["circuit"]
    here = [STATE["pit_loss"][r] for r in prior if races[r]["circuit"] == circuit and r in STATE["pit_loss"]]
    pit = statistics.median(here) if here else statistics.median([STATE["pit_loss"][r] for r in prior if r in STATE["pit_loss"]])
    season = rid[:4]
    tire = [STATE["effects"][r]["tire_age"] for r in prior if r[:4] == season and r in STATE["effects"]]
    if len(tire) < 3:
        tire = [STATE["effects"][r]["tire_age"] for r in prior if r[:4] == str(int(season) - 1) and r in STATE["effects"]]
    # form: the race pace's spread around the rating before it, over the last two seasons' races before this one
    resid = []
    for r in prior:
        if int(r[:4]) >= int(season) - 2 and r in STATE["series"]["pace"]:
            for d, p in STATE["series"]["pace"][r].items():
                team = STATE["teams"][(r, d)]
                rated = STATE["team_rolling"][r].get(team, 0.0) + STATE["gap_rolling"][r].get(d, (0.0, 0))[0]
                resid.append(p - rated)
    return pit, 1000 * statistics.median(tire), statistics.pstdev(resid) if resid else 0.004


def field_values(rid):
    """Each starter's pace (share of a lap) as rated before the race, and how well covered he is."""
    out = {}
    for row in STATE["results"][rid]:
        if row["status_code"] == "30":
            continue
        d, team = row["driver_id"], STATE["teams"][(rid, row["driver_id"])]
        gap, weight = STATE["gap_rolling"][rid].get(d, (0.0, 0.0))
        prior_races = sum(1 for r in before(rid) if d in STATE["series"]["gap"].get(r, {}))
        out[d] = {"pace": STATE["team_rolling"][rid].get(team, 0.0) + gap, "quali": STATE["quali_rolling"][rid].get(d, (0.0, 0))[0],
                  "covered": prior_races >= COVERED, "grid": int(row["grid"]), "finish": int(row["finish"]) if row["finish"] else 99,
                  "number": int("".join(ch for ch in row["number"] if ch.isdigit()) or 0)}
    return out


def build_race(rid, values, rates, pit, tire, form):
    race_row = STATE["races"][rid]
    laps = int(race_row["laps"])
    scale = float(race_row["green_pace_s"]) / ENGINE_LAP
    km = 305 / laps
    track = {"id": f"backtest-{rid}", "km": km, "lap": float(race_row["green_pace_s"]), "series": "Circuit",
             "weather": {"condition": "Sunny", "temperature": 75, "surface": "Dry"}, "forecast": [], "start_time": 14 * 60}
    race = Race()
    race.team_radio = lambda *a, **k: None
    race.broadcast = lambda *a, **k: None
    race.map_helper = lambda *a, **k: None
    race.record_sectors = lambda *a, **k: None
    race.mode, race.lap_count, race.scale = "f1", laps, scale
    race_rules = rules("f1", track, laps, scale)
    race_rules.update(pit_time=pit / scale, sc_pit_time=pit / scale * 0.6, penalty_time=pit / scale * 2)
    race_rules["falloff_factor"] = falloff_for(tire, race_rules["tire_factor"])
    race.set_rules(race_rules)
    race.set_track(track)
    for d, v in sorted(values.items(), key=lambda kv: kv[1]["grid"]):
        car = AI(d, v["number"] or 900 + len(race.cars), ENGINE_LAP * (1 + v["pace"]) * (1 + random.gauss(0, form)),
                 PASSING[0], DEFENDING[0], race, 3)
        car.weather = race.weather
        car.set_starting_pos(GRID_GAP * (v["grid"] - 1))
        race.cars.append(car)
    if STATE["args"].traffic:
        # the measured traffic costs (tools/derive_f1.py, races through 2025), the way NASCAR's engine runs them
        cup.install(race, {"traffic": "measured_all"}, {"f1": {"traffic": STATE["traffic"]}}, "f1")
    f1sim.install(race, rates)
    race.record_trace(0)
    return race


def run_race(task):
    rid, seed, runs = task
    values = field_values(rid)
    rates = rates_for(rid)
    pit, tire, form = track_values(rid)
    rng = random.Random(seed)
    orders, stats = [], []
    for _ in range(runs):
        random.seed(rng.random())
        race = build_race(rid, values, rates, pit, tire, form)
        order, counts = nbt.run_one(race)
        counts["sc"] = sum(1 for e in race.events if e["kind"] == "control" and e["text"] == "SAFETY CAR DEPLOYED")
        counts["vsc"] = sum(1 for e in race.events if e["kind"] == "control" and e["text"] == "VIRTUAL SAFETY CAR DEPLOYED")
        orders.append(order)
        stats.append(counts)
    return rid, values, orders, stats, {"rates": rates, "pit_loss": pit, "tire_pct_per_10": tire, "form": form}


# --- scoring -------------------------------------------------------------------------------------

def season_average(rid, values):
    """Each driver's average finish this season so far; at the start, last season's shrunk toward the middle (5 pseudo-races)."""
    races = STATE["races"]
    season = int(races[rid]["season"])
    this, last = defaultdict(list), defaultdict(list)
    for r in before(rid):
        target = this if int(races[r]["season"]) == season else last if int(races[r]["season"]) == season - 1 else None
        if target is None:
            continue
        for row in STATE["results"][r]:
            if row["finish"]:
                target[row["driver_id"]].append(int(row["finish"]))
    middle = (len(values) + 1) / 2
    return {d: statistics.mean(this[d]) if this[d] else (sum(last[d]) + 5 * middle) / (len(last[d]) + 5) if last[d] else middle for d in values}


def features(values):
    n = len(values)
    return {d: [1.0, v["grid"] / n, v["pace"], v["quali"]] for d, v in values.items()}


def regression_for(rid, cache):
    """The regression of finishing place (share of the field) on grid and ratings, fitted on every race before."""
    rows = [row for r in before(rid) if r in cache for row in cache[r]]
    if len(rows) < 100:
        return None, None
    x = np.array([r[0] for r in rows])
    y = np.array([r[1] for r in rows])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    return beta, float(np.std(y - x @ beta))


def score(rid, values, orders, predictions, spread):
    real = {d: v["finish"] for d, v in values.items()}
    runs, n = len(orders), len(values)
    places, wins, top5 = defaultdict(list), Counter(), Counter()
    for order in orders:
        for place, d in enumerate(order, start=1):
            places[d].append(place)
            top5[d] += place <= 5
        wins[order[0]] += 1
    sim = {d: statistics.mean(places[d]) for d in values}
    rng = np.random.default_rng(int(rid))
    drivers = list(values)
    mean = np.array([predictions["regression"][d] for d in drivers])
    ranks = np.argsort(np.argsort(mean + rng.normal(0, spread, size=(REGRESSION_DRAWS, n)), axis=1), axis=1)
    r_wins = {d: runs * int((ranks[:, i] == 0).sum()) / REGRESSION_DRAWS for i, d in enumerate(drivers)}
    r_top5 = {d: runs * int((ranks[:, i] < 5).sum()) / REGRESSION_DRAWS for i, d in enumerate(drivers)}
    out = {"wet": STATE["races"][rid]["wet"] == "True"}
    real_top5_all = {d for d in real if real[d] <= 5}
    for subset, keep in (("covered", lambda d: values[d]["covered"]), ("all", lambda d: True)):
        ds = [d for d in real if keep(d)]
        real_top5 = set(sorted(ds, key=real.get)[:5])
        for name, guess in (("sim", sim), *predictions.items()):
            out[f"{subset}_{name}_rho"] = nbt.spearman([(d, guess[d], real[d]) for d in ds])
            out[f"{subset}_{name}_top5"] = len(set(sorted(ds, key=lambda d: guess[d])[:5]) & real_top5)
        for name, counts in (("sim", top5), ("regression", r_top5)):
            losses = [-math.log((counts[d] + 0.5) / (runs + 1) if d in real_top5_all else 1 - (counts[d] + 0.5) / (runs + 1)) for d in ds]
            out[f"{subset}_{name}_top5_logloss"] = statistics.mean(losses)
    winner = min(real, key=real.get)
    out["sim_winner_logloss"] = -math.log((wins[winner] + 0.5) / (runs + 0.5 * n))
    out["regression_winner_logloss"] = -math.log((r_wins[winner] + 0.5) / (runs + 0.5 * n))
    return out


def summary(scores, keep=lambda s: True):
    items = [s for s in scores.values() if keep(s)]
    keys = [k for k in items[0] if k != "wet"]
    block = {"races": len(items), **{k: round(statistics.mean(s[k] for s in items), 3) for k in keys}}
    for subset in ("covered", "all"):
        for base in ("grid", "season_avg", "pace", "regression"):
            block[f"{subset}_sim_minus_{base}"] = nbt.lead([s[f"{subset}_sim_rho"] - s[f"{subset}_{base}_rho"] for s in items])
        block[f"{subset}_top5_logloss_sim_minus_regression"] = nbt.lead([s[f"{subset}_sim_top5_logloss"] - s[f"{subset}_regression_top5_logloss"] for s in items])
    block["winner_logloss_sim_minus_regression"] = nbt.lead([s["sim_winner_logloss"] - s["regression_winner_logloss"] for s in items])
    return block


def calibration(done, ids):
    """What the engine did against the real races: safety cars, virtual ones, retirements, a regular's finish spread."""
    real_sc = [k for rid in ids for k, _ in STATE["periods"].get(rid, [])]
    real_len = defaultdict(list)
    for rid in ids:
        for k, n in STATE["periods"].get(rid, []):
            real_len[k].append(n)
    starts = [row for rid in ids for row in STATE["results"][rid] if row["status_code"] != "30"]
    stats = [s for rid in ids for s in done[rid][2]]
    sim_starts = sum(len(done[rid][0]) * len(done[rid][2]) for rid in ids)
    finishes_real = defaultdict(list)
    for rid in ids:
        for row in STATE["results"][rid]:
            if row["finish"]:
                finishes_real[row["driver_id"]].append(int(row["finish"]))
    regulars = [d for d, v in finishes_real.items() if len(v) >= len(ids) * 2 / 3]
    # a diagnostic, not a target: positions gained on track (consecutive green laps, no stop that lap or the one before)
    real_changes = statistics.mean(STATE["changes"][rid] for rid in ids)
    return {"real": {"sc_per_race": round(real_sc.count("sc") / len(ids), 2), "vsc_per_race": round(real_sc.count("vsc") / len(ids), 2),
                     "sc_laps_each": round(statistics.mean(real_len["sc"]), 2) if real_len["sc"] else None,
                     "vsc_laps_each": round(statistics.mean(real_len["vsc"]), 2) if real_len["vsc"] else None,
                     "retired_pct": round(100 * sum(r["cause"] in ("crash", "mechanical", "unknown") for r in starts) / len(starts), 1),
                     "finish_sd_regulars": round(statistics.median(statistics.pstdev(finishes_real[d]) for d in regulars), 2),
                     "position_changes_per_race": round(real_changes)},
            "engine": {"sc_per_race": round(statistics.mean(s["sc"] for s in stats), 2), "vsc_per_race": round(statistics.mean(s["vsc"] for s in stats), 2),
                       "sc_vsc_laps_each": round(statistics.mean(s["caution_laps"] for s in stats) / max(statistics.mean(s["cautions"] for s in stats), 0.01) - 1, 2),
                       "retired_pct": round(100 * sum(s["crash"] + s["mechanical"] for s in stats) / sim_starts, 1),
                       "crash_share": round(sum(s["crash"] for s in stats) / max(1, sum(s["crash"] + s["mechanical"] for s in stats)), 3),
                       "finish_sd_regulars": finish_spread_sim(done, ids, regulars),
                       "position_changes_per_race": round(statistics.mean(s["changes"] for s in stats))}}


def finish_spread_sim(done, ids, regulars):
    values = []
    for run in range(min(40, len(done[ids[0]][2]))):
        places = defaultdict(list)
        for rid in ids:
            for place, d in enumerate(done[rid][3][run], start=1):
                places[d].append(place)
        values.append(statistics.median(statistics.pstdev(places[d]) for d in regulars if len(places[d]) >= 3))
    return round(statistics.mean(values), 2)


def evaluate(args, ids, pool):
    # the regression's training rows: every race before, its real finishing places on the ratings as they stood
    cache = {}
    for rid in STATE["order"]:
        values = field_values(rid)
        if len(values) >= 10 and STATE["team_rolling"][rid]:
            f = features(values)
            cache[rid] = [(f[d], v["finish"] / len(values)) for d, v in values.items() if v["finish"] < 99]
    done = {}
    for rid, values, orders, stats, used in pool.map(run_race, [(rid, 1000 + i, args.runs) for i, rid in enumerate(ids)]):
        done[rid] = (values, used, stats, orders)
    scores = {}
    for rid in ids:
        values = done[rid][0]
        beta, spread = regression_for(rid, cache)
        f = features(values)
        predictions = {"grid": {d: v["grid"] for d, v in values.items()},
                       "season_avg": season_average(rid, values),
                       "pace": {d: v["pace"] for d, v in values.items()},
                       "regression": {d: float(np.dot(beta, f[d])) for d in values}}
        scores[rid] = score(rid, values, done[rid][3], predictions, spread)
    return {"settings": {"season": args.season, "runs": args.runs, "rolling": True, "traffic": "measured" if args.traffic else "engine dirty air",
                         "covered": f"{COVERED}+ races against a teammate before"},
            "summary": {"all_races": summary(scores), "dry_races": summary(scores, lambda s: not s["wet"])},
            "calibration": calibration(done, ids),
            "used": {rid: done[rid][1] for rid in ids}, "races": scores}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, default=2025)
    parser.add_argument("--runs", type=int, default=600)
    parser.add_argument("--traffic", action="store_true", help="the measured traffic costs in place of the engine's dirty air")
    args = parser.parse_args()
    setup(args)
    ids = [rid for rid in STATE["order"] if rid[:4] == str(args.season)]
    with multiprocessing.Pool(initializer=setup, initargs=(args,)) as pool:
        result = evaluate(args, ids, pool)
    out = os.path.join(derive.DATA, f"backtest_{args.season}_rolling{'_traffic' if args.traffic else ''}.json")
    with open(out, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=1)
    print(json.dumps({k: result[k] for k in ("settings", "calibration")}, indent=1))
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
