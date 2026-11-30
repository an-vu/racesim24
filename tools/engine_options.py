""" The numbers RS24's NASCAR options use, measured from a season's cleaned tables (datasets/nascar).

The options themselves are in backend/cup.py, where the app's NASCAR mode and the backtest
(tools/backtest_nascar.py) both run them; the settings are described there. measure() takes
from the tuning season everything they need: wreck and caution rates per green lap, wreck
sizes, retirement chances, caution lengths, the traffic effects and the lap-to-lap noise.
"""

import csv
import os
import statistics
import sys
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
DATA = os.path.join(ROOT, "datasets", "nascar")

# the options themselves, run by the app and the backtest alike
from backend.cup import (ENGINE_CRASH, GAP_BANDS, KINDS, RISK, SKILL_MIDDLE, balanced_ladder,  # noqa: E402,F401
                         falloff_for, install, ladder_levels, uninstall)

CRASH = {"Accident", "DVP"}       # finishing statuses that are crash retirements (DVP: damaged vehicle policy)


def read(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as file:
        return list(csv.DictReader(file))


def cause(status):
    """A finishing status as a retirement cause: None (running), "crash" or "mechanical"."""
    if status == "Running":
        return None
    return "crash" if status in CRASH else "mechanical"


def traffic_fit(season, races, laps, per_race, kind):
    """
    The measured traffic effects for one season and track type: each clean lap (as a share of the
    race's median) against tire age and progress, plus a term for each gap band to the car ahead,
    split by whether that car is slower or quicker on the race's pace, and a term for each gap band
    to the car behind; within each driver in each race. Also the lap-to-lap noise left over: its
    standard deviation and lag-1 correlation. Values in % of a lap.
    """
    X, Y, groups = [], [], []
    for rid, fit in per_race.items():
        if races[rid]["season"] != str(season) or races[rid]["track_type"] != kind:
            continue
        pace = fit["pace"]
        by_lap = defaultdict(dict)
        for r in laps[rid]:
            by_lap[int(r["lap"])][int(r["position"])] = r
        clean = [r for r in laps[rid] if r["clean"] == "True" and r["driver_id"] in pace]
        median = statistics.median(float(r["seconds"]) for r in clean)
        n = int(races[rid]["laps"])
        for r in clean:
            lap, pos = int(r["lap"]), int(r["position"])
            ahead, behind = by_lap[lap].get(pos - 1), by_lap[lap].get(pos + 1)
            gap_ahead = float(r["gap_ahead"]) if r["gap_ahead"] else 99.0
            gap_behind = float(behind["gap_ahead"]) if behind and behind["gap_ahead"] else 99.0
            slower = bool(ahead) and pace.get(ahead["driver_id"], -1) > pace[r["driver_id"]]
            row = [int(r["tire_age"]), lap / n]
            row += [float(slower and a <= gap_ahead < b) for a, b in GAP_BANDS]
            row += [float(not slower and a <= gap_ahead < b) for a, b in GAP_BANDS]
            row += [float(a <= gap_behind < b) for a, b in GAP_BANDS]
            X.append(row)
            Y.append(float(r["seconds"]) / median - 1)
            groups.append((rid, r["driver_id"]))
    X, Y = np.array(X), np.array(Y)
    index = {g: i for i, g in enumerate(sorted(set(groups)))}
    gi = np.array([index[g] for g in groups])
    def demean(values):
        sums = np.zeros((len(index),) + values.shape[1:])
        np.add.at(sums, gi, values)
        counts = np.bincount(gi, minlength=len(index)).reshape((-1,) + (1,) * (values.ndim - 1))
        return values - (sums / counts)[gi]
    xd, yd = demean(X), demean(Y)
    with np.errstate(all="ignore"):      # Accelerate's matmul warns spuriously on big arrays; the results are checked finite
        beta, *_ = np.linalg.lstsq(xd, yd, rcond=None)
        resid = yd - xd @ beta
        se = np.sqrt(np.diag(resid.var() * np.linalg.inv(xd.T @ xd)))
    assert np.isfinite(beta).all() and np.isfinite(resid).all()
    order = np.lexsort((np.arange(len(gi)), gi))
    r_sorted, g_sorted = resid[order], gi[order]
    same = g_sorted[1:] == g_sorted[:-1]
    pct = lambda i: round(100 * float(beta[i]), 4)
    return {"laps": len(Y),
            "tire_per_10_laps_pct": round(1000 * float(beta[0]), 3),
            "follow_slower_pct": [pct(2 + i) for i in range(3)],
            "follow_faster_pct": [pct(5 + i) for i in range(3)],
            "car_behind_pct": [pct(8 + i) for i in range(3)],
            "se_pct": [round(100 * float(s), 4) for s in se[2:]],
            "noise_sd_pct": round(100 * float(resid.std()), 3),
            "noise_lag1": round(float(np.corrcoef(r_sorted[1:][same], r_sorted[:-1][same])[0, 1]), 3)}


def measure(season, races, results, laps, per_race):
    """Everything the options take from the tuning season, by track type ("all" for the simple crash option)."""
    cautions = read("cautions.csv")
    ids = {rid for rid in races if races[rid]["season"] == str(season)}
    params = {}
    for kind in KINDS + ("all",):
        chosen = [rid for rid in ids if kind == "all" or races[rid]["track_type"] == kind]
        laps_run = sum(int(races[rid]["laps"]) for rid in chosen)
        caution_laps = sum(int(races[rid]["caution_laps"] or 0) for rid in chosen)
        green = laps_run - caution_laps
        segments = [c for c in cautions if c["race_id"] in set(chosen)]
        wrecks = [c for c in segments if c["reason"] == "Accident" and c["stage_end"] == "False"]
        others = [c for c in segments if c["reason"] != "Accident" and c["stage_end"] == "False"]
        starts = [row for row in results if row["race_id"] in set(chosen)]
        crash = sum(cause(row["status"]) == "crash" for row in starts)
        mechanical = sum(cause(row["status"]) == "mechanical" for row in starts)
        sizes = [max(1, len(c["cars"].split())) for c in wrecks]
        params[kind] = {
            "races": len(chosen),
            "wreck_per_green_lap": len(wrecks) / green,
            "other_per_green_lap": len(others) / green,
            "spin_share": sum(c["reason"] == "Spin" for c in others) / max(1, len(others)),
            "wreck_sizes": sizes,
            "retire_in_wreck": min(1.0, crash / max(1, sum(sizes))),
            "crash_retire_per_engine_crash": min(1.0, crash / (ENGINE_CRASH * sum(int(races[rid]["laps"]) * 1 for rid in chosen))),
            "mechanical_per_car_lap": mechanical / max(1, sum(int(races[row["race_id"]]["laps"]) for row in starts)),
            "stage_lengths": [int(c["laps"]) - 1 for c in segments if c["stage_end"] == "True"] or [3],
            "other_lengths": [int(c["laps"]) - 1 for c in segments if c["stage_end"] == "False"] or [4],
        }
    for kind in ("oval", "road"):
        params[kind]["traffic"] = traffic_fit(season, races, laps, per_race, kind)
    params["superspeedway"]["traffic"] = params["oval"]["traffic"]   # no pace model there: the oval's
    params["all"]["traffic"] = params["oval"]["traffic"]
    return params


def summary(params):
    """The measured numbers, readable (for the report)."""
    out = {}
    for kind, p in params.items():
        out[kind] = {"races": p["races"],
                     "wrecks_per_100_green_laps": round(100 * p["wreck_per_green_lap"], 3),
                     "other_cautions_per_100_green_laps": round(100 * p["other_per_green_lap"], 3),
                     "spin_share_of_other_cautions": round(p["spin_share"], 3),
                     "cars_per_wreck": round(statistics.mean(p["wreck_sizes"]), 2) if p["wreck_sizes"] else None,
                     "retire_chance_in_a_wreck": round(p["retire_in_wreck"], 3),
                     "retire_chance_per_engine_crash": round(p["crash_retire_per_engine_crash"], 3),
                     "mechanical_per_1000_car_laps": round(1000 * p["mechanical_per_car_lap"], 3),
                     "stage_caution_laps_behind_pace_car": round(statistics.mean(p["stage_lengths"]), 2),
                     "other_caution_laps_behind_pace_car": round(statistics.mean(p["other_lengths"]), 2),
                     "traffic": p["traffic"]}
    return out
