""" The calibration table: a season's real NASCAR Cup races against RS24's engine running them.

The engine runs each of the season's races the way the backtest does (tools/backtest_nascar.py:
the real field, grid, laps, stages, lap scale and pit loss, ratings from the season before),
and counts what happened. The real side comes from the cleaned data (datasets/nascar). Tuning is
against 2025 only; 2026 is left for the one final run.

  the targets: positions changed on track per race (consecutive green laps, no stops), the
  share of laps run under caution (NASCAR's count), cautions per race, the spread of a
  regular's finishing place from race to race, retirements by cause (crash, mechanical)
  and, for reference: caution lengths, the time a green-flag stop costs, tire age and traffic

It also checks the tire-age effect on the same tracks across seasons, so a change in it isn't a
change in which tracks were raced.

  python tools/calibrate_nascar.py [--season 2025] [--runs 200] [--engine '{}']
"""

import argparse
import json
import math
import multiprocessing
import os
import statistics
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import backtest_nascar as bt                      # noqa: E402  (a plain import, so its workers can find it)
derive, options = bt.derive, bt.options


def position_changes(race_laps):
    """Positions gained on track in one race: consecutive green laps, no restart, no stop in either lap."""
    by_car = defaultdict(dict)
    for r in race_laps:
        by_car[r["driver_id"]][int(r["lap"])] = r
    total = 0
    for history in by_car.values():
        for lap, r in history.items():
            before = history.get(lap - 1)
            if before and r["green"] == "True" and before["green"] == "True" and r["restart"] == "False" \
                    and r["pit_lap"] == "False" and before["pit_lap"] == "False":
                total += max(0, int(before["position"]) - int(r["position"]))
    return total


def real_side(state, season, laps):
    """The season's real numbers, overall and by track type."""
    races, results, per_race = state["races"], state["results"], state["per_race"]
    cautions = options.read("cautions.csv")
    out = {}
    for kind in ("all", "oval", "road", "superspeedway"):
        ids = [rid for rid in races if races[rid]["season"] == str(season) and (kind == "all" or races[rid]["track_type"] == kind)]
        if not ids:
            continue
        chosen = set(ids)
        starts = [row for row in results if row["race_id"] in chosen]
        segments = [c for c in cautions if c["race_id"] in chosen]
        pit = [state["pit_loss"][rid] for rid in ids if state["pit_loss"].get(rid)]
        fitted = [per_race[rid]["beta"] for rid in ids if rid in per_race]
        out[kind] = {
            "races": len(ids),
            "on_track_position_changes_per_race": round(statistics.mean(position_changes(laps[rid]) for rid in ids)),
            "caution_lap_share_pct": round(100 * sum(int(races[rid]["caution_laps"] or 0) for rid in ids)
                                           / sum(int(races[rid]["laps"]) for rid in ids), 1),
            "cautions_per_race": round(statistics.mean(int(races[rid]["cautions"] or 0) for rid in ids), 2),
            "dnf_crash_pct": round(100 * sum(options.cause(row["status"]) == "crash" for row in starts) / len(starts), 1),
            "dnf_mechanical_pct": round(100 * sum(options.cause(row["status"]) == "mechanical" for row in starts) / len(starts), 1),
            "caution_laps_behind_pace_car": {
                "stage_end": round(statistics.mean(int(c["laps"]) - 1 for c in segments if c["stage_end"] == "True"), 2),
                "other": round(statistics.mean(int(c["laps"]) - 1 for c in segments if c["stage_end"] == "False"), 2)},
            "green_pit_loss_s": round(statistics.median(pit), 1) if pit else None,
            "tire_loss_per_10_laps_pct": round(100 * 10 * statistics.median(b["tire_age"] for b in fitted), 3) if fitted else None,
            "traffic_cost_pct": round(100 * statistics.median(b["traffic"] for b in fitted), 3) if fitted else None}
    return out


def tire_check(state):
    """The tire-age effect (% of a lap per 10 laps) on the oval tracks raced in both of two seasons."""
    races, per_race = state["races"], state["per_race"]
    by_track = defaultdict(lambda: defaultdict(list))
    for rid, fit in per_race.items():
        if races[rid]["track_type"] == "oval":
            by_track[races[rid]["track"]][races[rid]["season"]].append(1000 * fit["beta"]["tire_age"])
    seasons = sorted({races[rid]["season"] for rid in races})
    out = {}
    for i, a in enumerate(seasons):
        for b in seasons[i + 1:]:
            common = sorted(t for t, v in by_track.items() if a in v and b in v)
            diffs = [statistics.mean(by_track[t][b]) - statistics.mean(by_track[t][a]) for t in common]
            out[f"{a}_to_{b}"] = {"tracks": len(common),
                                  a: round(statistics.mean(statistics.mean(by_track[t][a]) for t in common), 3),
                                  b: round(statistics.mean(statistics.mean(by_track[t][b]) for t in common), 3),
                                  "change": round(statistics.mean(diffs), 3),
                                  "se": round(statistics.stdev(diffs) / math.sqrt(len(diffs)), 3)}
    out["all_ovals_median"] = {s: round(statistics.median(1000 * per_race[rid]["beta"]["tire_age"] for rid in per_race
                                                          if races[rid]["season"] == s and races[rid]["track_type"] == "oval"), 3)
                               for s in seasons}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, default=2025)
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--k", type=float, default=None)
    parser.add_argument("--pack", type=float, default=1.0)
    parser.add_argument("--engine", default="{}", help="engine option settings, as JSON (tools/engine_options.py)")
    args = parser.parse_args()
    args.ratings = "prev"
    bt.setup(args)
    state = bt.STATE
    _, _, _, laps, _, _ = derive.build()
    ids = bt.season_races(args.season)
    with multiprocessing.Pool(initializer=bt.setup, initargs=(args,)) as pool:
        engine = bt.evaluate(args, ids, pool, json.loads(args.engine))
    spread = engine["finish_spread"]
    table = {"season": args.season, "engine_settings": engine["settings"]["engine"], "runs": args.runs,
             f"real_{args.season}": real_side(state, args.season, laps),
             "engine": engine["calibration"],
             "finish_spread_regulars": {"real_median_sd": spread["real_median_sd"], "engine_median_sd": spread["sim_median_sd"],
                                        "regulars": spread["regulars"]},
             "tire_check_same_tracks": tire_check(state),
             "measured_for_the_options": options.summary(state["params"]),
             "notes": {"caution_laps": "NASCAR's count: from the lap a caution comes out on to the last lap behind the pace car; "
                                       "the engine's count adds the lap each caution came out on to its laps behind the pace car",
                       "position_changes": "positions gained between consecutive green laps, neither a restart nor a lap the car "
                                           "stopped on or the lap after",
                       "dnf": "crash: Accident, DVP; mechanical: every other status but Running (engine, brakes, handling, fatigue...)",
                       "traffic_cost": "real: the fitted effect of a lap run within 1.0 s of the car ahead (negative is quicker)",
                       "tire_check": "% of a lap per 10 laps of tire age, the mean over oval tracks raced in both seasons"}}
    with open(os.path.join(derive.DATA, f"calibration_{args.season}.json"), "w", encoding="utf-8") as file:
        json.dump(table, file, indent=1)
    print(json.dumps({k: v for k, v in table.items() if k != "measured_for_the_options"}, indent=1))


if __name__ == "__main__":
    main()
