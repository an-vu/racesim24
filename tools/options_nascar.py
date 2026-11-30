""" The options round: engine options tried on the tuning season (2025) and scored.

Each option (tools/engine_options.py) runs every 2025 race (ratings from 2024, k = 20) and is
scored the way the review set out:

1. Calibration first, against the season's real numbers: positions changed on track per race,
   the share of laps under caution, cautions per race, the spread of a regular's finishing
   place, retirements by cause.
2. Rank correlation as a check, race by race against the engine as it is (the mean change and
   its standard error), for the covered drivers and for all. An option that lowers it by more
   than one standard error is out.
3. The bar: rank correlation within one standard error of the regression's, and the chances
   (who wins, who's in the top five) better than the regression's.

The push options also get the strategy test: a test car with the field's middle ratings, from
the middle of the grid, held at one push level all race (1 to 5) or left to the AI, in every
race with the same random draws; its average finishing place at each.

  python tools/options_nascar.py --group dnf|traffic|push|road [--base '{...}'] [--runs 200]

Each group's options are tried on top of --base (the options already picked). The results go
to datasets/nascar/options_2025.json, a section per group.
"""

import argparse
import json
import math
import multiprocessing
import os
import random
import statistics
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import calibrate_nascar as cal                    # noqa: E402
bt, derive = cal.bt, cal.derive
from backend.modes import ENGINE_LAP   # noqa: E402

SEASON = 2025
# lap-to-lap noise by track type, read off the single-share scan (measured follower cost): the
# share that gives each type's real position changes (ovals 1,553 a race, road 1,441, superspeedways 3,529)
NOISE_BY_TYPE = {"oval": 0.45, "road": 1.35, "superspeedway": 2.2}
GROUPS = {
    "dnf": [("crash retires", {"dnf": "crash_retires"}),
            ("wrecks", {"dnf": "wrecks"}),
            ("caution lengths", {"caution_length": "data"}),
            ("crash retires + caution lengths", {"dnf": "crash_retires", "caution_length": "data"}),
            ("wrecks + caution lengths", {"dnf": "wrecks", "caution_length": "data"})],
    "traffic": [("measured follower cost", {"traffic": "measured"}),
                ("measured, all terms", {"traffic": "measured_all"}),
                ("measured + defender cost", {"traffic": "measured_defender"}),
                ("no traffic effect", {"traffic": "none"}),
                ("measured follower cost, skill-scaled", {"traffic": "measured_skill"}),
                *((f"current dirty air + noise x{share:g}", {"noise": share}) for share in (0.25, 0.5, 0.75, 1.0)),
                *((f"measured follower cost + noise x{share:g}", {"traffic": "measured", "noise": share}) for share in (0.25, 0.5, 0.75, 1.0)),
                ("measured follower cost + noise by track type", {"traffic": "measured", "noise": NOISE_BY_TYPE}),
                ("skill-scaled follower cost + noise by track type", {"traffic": "measured_skill", "noise": NOISE_BY_TYPE})],
    "push": [("balanced ladder", {"push": "balanced"}),
             ("risk", {"push": "risk"}),
             ("balanced ladder + risk", {"push": "balanced_risk"})],
    "road": [("oval pace on road courses", {"road": "oval"}),
             ("road rating rolls in the season's road races", {"road": "rolling"})],
}
STRATEGY_RUNS = 40
TARGET_KEYS = ("on_track_position_changes_per_race", "caution_lap_share_pct", "cautions_per_race", "dnf_crash_pct", "dnf_mechanical_pct")


def paired(a, b, key):
    """b minus a, race by race, on one score: mean, standard error, races where b is higher."""
    diffs = [b["races"][rid][key] - a["races"][rid][key] for rid in a["races"]]
    return bt.lead(diffs)


def row(name, settings, result, reference):
    """One option's line in the report: calibration first, then the checks."""
    overall = result["summary"]["overall"]
    out = {"option": name, "settings": settings,
           "calibration": {kind: {k: v for k, v in block.items() if k in TARGET_KEYS + ("push_share_pct",)}
                           for kind, block in result["calibration"].items()},
           "finish_sd_regulars": result["finish_spread"]["sim_median_sd"]}
    out["rank"] = {}
    for subset in ("covered", "all"):
        out["rank"][subset] = {"rho": overall[f"{subset}_sim_rho"],
                               "change_vs_engine_as_it_is": paired(reference, result, f"{subset}_sim_rho") if reference else None,
                               "sim_minus_regression": overall[f"{subset}_sim_minus_regression"],
                               "top5_hits": overall[f"{subset}_sim_top5"], "regression_top5_hits": overall[f"{subset}_regression_top5"]}
    out["chances"] = {"winner_logloss": overall["sim_winner_logloss"], "regression_winner_logloss": overall["regression_winner_logloss"],
                      "winner_sim_minus_regression": overall["winner_logloss_sim_minus_regression"],
                      **{f"{subset}_top5_logloss": overall[f"{subset}_sim_top5_logloss"] for subset in ("covered", "all")},
                      **{f"{subset}_regression_top5_logloss": overall[f"{subset}_regression_top5_logloss"] for subset in ("covered", "all")},
                      **{f"{subset}_top5_sim_minus_regression": overall[f"{subset}_top5_logloss_sim_minus_regression"]
                         for subset in ("covered", "all")}}
    out["by_type"] = {kind: {f"{subset}_rho": block[f"{subset}_sim_rho"] for subset in ("covered", "all")}
                      for kind, block in result["summary"].items() if kind != "overall"}
    if reference:
        out["by_type_change_vs_engine_as_it_is"] = {}
        for kind in ("oval", "road", "superspeedway"):
            ids = [rid for rid in result["races"] if result["races"][rid]["type"] == kind]
            for subset in ("covered", "all"):
                out["by_type_change_vs_engine_as_it_is"][f"{kind}_{subset}"] = bt.lead(
                    [result["races"][rid][f"{subset}_sim_rho"] - reference["races"][rid][f"{subset}_sim_rho"] for rid in ids])
    return out


def timing_rule(car, race):
    """
    The strategy test's timing rule: the middle level (3), and flat out (5) for the last third of
    each stint. A stint runs until the tires or the fuel (at push 3) or the race run out; the car
    is in its last third when what's left is a third of the stint or less.
    """
    def push(_level):
        laps_to_go = race.lap_count - race.lap + 1
        tires = (car.tire_life - car.tire_life_threshold) / car.wear(3)
        fuel = (car.fuel_level - car.fuel_threshold) / car.fuel_per_lap if car.refuel else laps_to_go
        left = max(0.0, min(tires, fuel, laps_to_go))
        car.push_tire = 5 if left <= (car.tire_age + left) / 3 else 3
    return push


def strategy_race(task):
    """The strategy test in one race: the test car's place in each run, at a push level (0: the AI's own; "timing": timing_rule)."""
    race_id, seed, settings, level, runs = task
    field, values, numbers = bt.race_values(race_id, settings)
    pace = statistics.median(v[0] for v in values.values())
    test = ("TEST", ENGINE_LAP * (1 + pace), bt.PASSING[0], bt.DEFENDING[0], len(field) / 2 + 0.5)
    rng = random.Random(seed)
    places = []
    for run in range(runs):
        random.seed(rng.random())
        race, saved = bt.build_race(race_id, field, numbers, settings, extra=[test])
        if level:
            car = next(c for c in race.cars if c.name == "TEST")
            if level == "timing":
                car.edit_push = timing_rule(car, race)
                car.edit_push(3)
            else:
                car.push_tire = car.push_level = level
                car.edit_push = lambda push, car=car: setattr(car, "push_tire", level)
        order, _ = bt.run_one(race, saved)
        places.append(order.index("TEST") + 1)
    return race_id, level, places


def strategy_test(pool, ids, settings, runs=STRATEGY_RUNS, levels=(0, 1, 2, 3, 4, 5)):
    """The test car's average place at each fixed push level, with the AI's own choice (and the timing rule), overall and by track type."""
    tasks = [(rid, 5000 + i, settings, level, runs) for i, rid in enumerate(ids) for level in levels]
    places = defaultdict(dict)
    for rid, level, values in pool.map(strategy_race, tasks):
        places[level][rid] = values
    races = bt.STATE["races"]
    name = lambda level: "ai" if level == 0 else ("timing_rule" if level == "timing" else f"push_{level}")
    out = {}
    for kind in ("all", "oval", "road", "superspeedway"):
        chosen = [rid for rid in ids if kind == "all" or races[rid]["track_type"] == kind]
        block = {}
        for level in levels:
            block[name(level)] = round(statistics.mean(p for rid in chosen for p in places[level][rid]), 2)
        # how much better push 5 does than push 3, race by race (paired: the same draws)
        diffs = [statistics.mean(places[5][rid]) - statistics.mean(places[3][rid]) for rid in chosen]
        block["push_5_minus_push_3"] = bt.lead(diffs) if len(diffs) > 1 else None
        if "timing" in levels:
            fixed = {level: statistics.mean(p for rid in chosen for p in places[level][rid]) for level in levels if isinstance(level, int) and level}
            best = min(fixed, key=fixed.get)
            diffs = [statistics.mean(places["timing"][rid]) - statistics.mean(places[best][rid]) for rid in chosen]
            block["best_fixed_level"] = best
            block["timing_minus_best_fixed"] = bt.lead(diffs) if len(diffs) > 1 else None
        out[kind] = block
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=list(GROUPS) + ["check"], required=True)
    parser.add_argument("--check", default="[]", help='for --group check: [["name", {settings}], ...], run with fresh draws')
    parser.add_argument("--base", default="{}", help="the options already picked, as JSON")
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--no-strategy", action="store_true")
    args = parser.parse_args()
    args.season, args.ratings, args.k, args.pack = SEASON, "prev", None, 1.0
    base = json.loads(args.base)
    bt.setup(args)
    ids = bt.season_races(SEASON)
    path = os.path.join(derive.DATA, f"options_{SEASON}.json")
    report = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    with multiprocessing.Pool(initializer=bt.setup, initargs=(args,)) as pool:
        if args.group == "check":
            # the rank check again, with more runs and fresh draws: how much of a change is the runs' own noise
            fresh = bt.evaluate(args, ids, pool, {}, seed=9000)
            rows = [row("engine as it is", {}, fresh, None)]
            for name, settings in json.loads(args.check):
                rows.append(row(name, settings, bt.evaluate(args, ids, pool, settings, seed=9000), fresh))
            report[f"check_{args.runs}_runs"] = {"options": rows}
            with open(path, "w", encoding="utf-8") as file:
                json.dump(report, file, indent=1)
            for one in rows:
                print(one["option"], one["rank"]["covered"]["change_vs_engine_as_it_is"], one["rank"]["all"]["change_vs_engine_as_it_is"])
            return
        if "real" not in report:
            _, _, _, laps, _, _ = derive.build()
            report["real"] = {"season": SEASON, **cal.real_side(bt.STATE, SEASON, laps)}
        engine = bt.evaluate(args, ids, pool, {})
        report["real"]["finish_sd_regulars"] = engine["finish_spread"]["real_median_sd"]
        report["settings"] = {"season": SEASON, "ratings_from": SEASON - 1, "k": args.k, "runs": args.runs,
                              "form_sd_pct": round(100 * bt.STATE["form"], 3), "measured": bt.options.summary(bt.STATE["params"])}
        rows = [row("engine as it is", {}, engine, None)]
        reference = engine
        if base:
            picked = bt.evaluate(args, ids, pool, base)
            rows.append(row("base: " + json.dumps(base), base, picked, engine))
        for name, settings in GROUPS[args.group]:
            merged = {**base, **settings}
            result = bt.evaluate(args, ids, pool, merged)
            rows.append(row(name, merged, result, reference))
            print(name, json.dumps(rows[-1]["calibration"]["all"]), rows[-1]["finish_sd_regulars"],
                  rows[-1]["rank"]["covered"]["change_vs_engine_as_it_is"], flush=True)
        section = {"base": base, "options": rows}
        if args.group == "push" and not args.no_strategy:
            section["strategy_test"] = {"runs_per_race_and_level": STRATEGY_RUNS,
                                        "base": strategy_test(pool, ids, base),
                                        **{name: strategy_test(pool, ids, {**base, **settings}) for name, settings in GROUPS["push"]}}
            if base:
                section["strategy_test"]["engine as it is"] = strategy_test(pool, ids, {})
    report[args.group] = section
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=1)
    print(json.dumps({"real": report["real"]}, indent=1))


if __name__ == "__main__":
    main()
