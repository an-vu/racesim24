""" The calibration table: the real 2026 NASCAR Cup races against RS24's engine running them.

The engine runs each 2026 race the way the backtest does (tools/backtest_nascar.py: the real
field, grid, laps, stages, lap scale and pit loss, ratings from 2025), a few times each, and
counts what happened. The real side comes from the cleaned data (datasets/nascar).

  caution periods per race, and the share of laps run under caution
  the time a green-flag stop costs
  the time a lap loses per 10 laps of tire age, and running in traffic
  positions changed on track per race (consecutive green laps, no stops)

  python tools/calibrate_nascar.py [--runs 3]
"""

import argparse
import importlib.util
import json
import os
import random
import statistics
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from backend.car_ai import AI                    # noqa: E402
from backend.modes import ENGINE_LAP, rules      # noqa: E402
from backend.race import Race                    # noqa: E402

_spec = importlib.util.spec_from_file_location("backtest_nascar", os.path.join(ROOT, "tools", "backtest_nascar.py"))
bt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bt)
derive = bt.derive


def real_side(state):
    races, results, laps, per_race = state["races"], state["results"], state["laps"], state["per_race"]
    out = {}
    for kind in ("oval", "road", "superspeedway", "all"):
        ids = [rid for rid in races if races[rid]["season"] == "2026" and (kind == "all" or races[rid]["track_type"] == kind)]
        if not ids:
            continue
        cautions = [int(races[rid]["cautions"] or 0) for rid in ids]
        share = [int(races[rid]["caution_laps"] or 0) / int(races[rid]["laps"]) for rid in ids]
        pit = [state["pit_loss"][rid] for rid in ids if state["pit_loss"].get(rid)]
        pit_laps = [state["pit_loss"][rid] / state["medians"][rid] for rid in ids if state["pit_loss"].get(rid)]
        fitted = [per_race[rid]["beta"] for rid in ids if rid in per_race]
        # positions changed on track: consecutive green laps, no stops, no restarts
        changes = []
        for rid in ids:
            by_car = defaultdict(dict)
            for r in laps[rid]:
                by_car[r["driver_id"]][int(r["lap"])] = r
            total = 0
            for history in by_car.values():
                for lap, r in history.items():
                    before = history.get(lap - 1)
                    if before and r["green"] == "True" and before["green"] == "True" and r["restart"] == "False" \
                            and r["pit_lap"] == "False" and before["pit_lap"] == "False":
                        total += max(0, int(before["position"]) - int(r["position"]))
            changes.append(total)
        out[kind] = {"races": len(ids), "cautions_per_race": round(statistics.mean(cautions), 2),
                     "caution_lap_share_pct": round(100 * statistics.mean(share), 1),
                     "green_pit_loss_s": round(statistics.median(pit), 1) if pit else None,
                     "green_pit_loss_laps": round(statistics.median(pit_laps), 2) if pit_laps else None,
                     "tire_loss_per_10_laps_pct": round(100 * 10 * statistics.median(b["tire_age"] for b in fitted), 3) if fitted else None,
                     "traffic_cost_pct": round(100 * statistics.median(b["traffic"] for b in fitted), 3) if fitted else None,
                     "on_track_position_changes_per_race": round(statistics.mean(changes))}
    return out


def engine_side(state, runs):
    races = state["races"]
    ids = sorted((rid for rid in races if races[rid]["season"] == "2026"), key=lambda rid: int(races[rid]["round"]))
    per_kind = defaultdict(lambda: defaultdict(list))
    for rid in ids:
        race_row = races[rid]
        field = [row for row in state["results"] if row["race_id"] == rid]
        rated, teams = bt.ratings_for(rid, state["args"].k, "2025")
        numbers = bt.engine_numbers(rated, teams, race_row["track_type"], [row["driver_id"] for row in field])
        laps, scale = int(race_row["laps"]), state["medians"][rid] / ENGINE_LAP
        track = {"id": f"cal-{rid}", "km": float(race_row["km"] or 2.4), "lap": state["medians"][rid],
                 "series": "Road" if race_row["track_type"] == "road" else "Oval",
                 "weather": {"condition": "Sunny", "temperature": 75, "surface": "Dry"}, "forecast": [], "start_time": 840}
        for run in range(runs):
            random.seed(hash((rid, run)) & 0xffffffff)
            race = Race()
            race.team_radio = lambda *a, **k: None
            race.broadcast = lambda *a, **k: None
            race.mode, race.lap_count, race.scale = "nascar", laps, scale
            race_rules = rules("nascar", track, laps, scale)
            if state["pit_loss"].get(rid):
                race_rules.update(pit_time=state["pit_loss"][rid] / scale, sc_pit_time=0.6 * state["pit_loss"][rid] / scale,
                                  penalty_time=2 * state["pit_loss"][rid] / scale)
            if race_row["stage_1"] and race_row["stage_2"]:
                race_rules["stages"] = [int(race_row["stage_1"]), int(race_row["stage_1"]) + int(race_row["stage_2"])]
            race.set_rules(race_rules)
            race.set_track(track)
            form = state["form"] * (state["args"].pack if race_row["track_type"] == "superspeedway" else 1)
            for row in sorted(field, key=lambda row: int(row["start"] or 99)):
                base, passing, defending = numbers[row["driver_id"]]
                number = int("".join(ch for ch in row["car_number"] if ch.isdigit()) or 0) or 900 + len(race.cars)
                car = AI(row["driver_id"], number, base * (1 + random.gauss(0, form)), passing, defending, race, 3)
                car.weather = race.weather
                car.set_starting_pos(bt.GRID_GAP * (int(row["start"] or len(field)) - 1))
                race.cars.append(car)
            race.record_trace(0)
            caution_laps, changes, dirty = 0, 0, []
            while not race.is_finished():
                caution = race.safety_car > 0
                order = [car.number for car in sorted(race.cars, key=lambda car: car.total_race_time)]
                stops = {car.number: car.pit_stops for car in race.cars}
                before_time = {car.number: car.total_race_time for car in race.cars}
                race.next_lap()
                caution_laps += caution
                if not caution:
                    after = [car.number for car in sorted(race.cars, key=lambda car: car.total_race_time)]
                    position = {n: i for i, n in enumerate(after)}
                    for i, n in enumerate(order):
                        car = next(c for c in race.cars if c.number == n)
                        if car.pit_stops == stops[n]:
                            changes += max(0, i - position[n])
            cautions = sum(1 for e in race.events if e["kind"] == "control" and e.get("code") == "sc_out")
            kind = race_row["track_type"]
            # the engine's own numbers for tires and traffic at this race
            falloff = race.cars[0].falloff(3) / ENGINE_LAP
            skill = statistics.mean(numbers[d][1] for d in numbers) + statistics.mean(numbers[d][2] for d in numbers)
            dirty_mean = min(0.8, max(0.05, 0.5 - 0.02 * skill)) / 2 / ENGINE_LAP
            for group in (kind, "all"):
                per_kind[group]["cautions"].append(cautions)
                per_kind[group]["share"].append(caution_laps / laps)
                per_kind[group]["changes"].append(changes)
                per_kind[group]["falloff"].append(falloff)
                per_kind[group]["dirty"].append(dirty_mean)
                per_kind[group]["pit_default"].append(36.0)
    out = {}
    for kind, values in per_kind.items():
        out[kind] = {"cautions_per_race": round(statistics.mean(values["cautions"]), 2),
                     "caution_lap_share_pct": round(100 * statistics.mean(values["share"]), 1),
                     "green_pit_loss_s": "measured (set from the real race); the engine's NASCAR default is 36 s at every track",
                     "tire_loss_per_10_laps_pct": round(100 * 10 * statistics.median(values["falloff"]), 3),
                     "traffic_cost_pct": round(100 * statistics.median(values["dirty"]), 3),
                     "on_track_position_changes_per_race": round(statistics.mean(values["changes"]))}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--k", type=float, default=15)
    parser.add_argument("--pack", type=float, default=3.0)
    args = parser.parse_args()
    args.ratings = "2025"
    bt.setup(args)
    state = bt.STATE
    table = {"real_2026": real_side(state), "engine": engine_side(state, args.runs),
             "notes": {"traffic_cost": "real: the fitted effect of a lap run within 1.0 s of the car ahead (negative is quicker); "
                                       "engine: the average time lost a lap within 0.4 engine-s of the car ahead",
                       "tire_loss": "real: fitted per 10 laps of tire age; engine: push level 3's falloff at this track"}}
    with open(os.path.join(derive.DATA, "calibration.json"), "w", encoding="utf-8") as file:
        json.dump(table, file, indent=1)
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
