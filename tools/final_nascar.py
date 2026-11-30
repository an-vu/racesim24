""" The last round of the NASCAR options on 2025, then the one run of 2026.

Every check runs every 2025 race 600 times (ratings from 2024, k = 20, the options' numbers and
the tire rate measured on 2025). The base is the options already chosen: wrecks and real caution
lengths, and 2025's tire rate. Each choice is kept or dropped by its rule, in order:

2. Traffic: the measured terms, with passing and defending as a time effect within 1.0 s of
   the car ahead (backend/cup.py, "skill"), scaled so the simulation's between-driver spread of
   positions gained and lost per green lap, adjusted the way the ratings are, matches the real
   one. Kept if rank (covered and all) stays within 1 SE of the base; otherwise measured traffic
   alone, and passing and defending are descriptive.
3. Noise: lap-to-lap noise with no lag (a fresh draw every lap), its size by track type set to
   the real position changes. Kept only if all-driver rank stays within 1 SE of the base and the
   winner log loss is no worse (mean change at or below zero).
4. Push: the balanced ladder, no risk term, without noise. Rank within 1 SE of the same setup
   without the ladder, and the strategy test: the timing rule (push 3, flat out for the last
   third of each stint) has to beat every fixed level by a place or more. The ladder ships
   either way; a timing rule that doesn't win is a known limit.

The scales (passing and defending, the noise) are found with 60-run probes; the setting they
give is then checked at 600 runs. Then 2026 is run once, at 600 runs, with the final setup:
ratings, form, the options' numbers and the tire rate all from 2025.

  python tools/final_nascar.py

Writes datasets/nascar/final_2025.json and datasets/nascar/backtest_2026_final.json.
"""

import argparse
import json
import multiprocessing
import os
import statistics
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import options_nascar as on                       # noqa: E402
bt, cal, derive = on.bt, on.cal, on.derive

RUNS = 600
PROBE_RUNS = 60
BASE = {"dnf": "wrecks", "caution_length": "data", "tire": 2025}
MEASURED = {"traffic": "measured_all"}
SKILL_PROBES = (0.05, 0.15, 0.4)                 # % of a lap per standard deviation
NOISE_PROBES = (0.5, 1.0, 2.0)                   # shares of the measured noise, with no lag
KINDS = ("oval", "road", "superspeedway")
OUT_2025 = os.path.join(derive.DATA, "final_2025.json")
OUT_2026 = os.path.join(derive.DATA, "backtest_2026_final.json")


def log(*parts):
    print(*parts, flush=True)


def within(change):
    """A change race by race that stays within one standard error (mean ≥ −SE)."""
    return change["mean"] >= -change["se"]


def paired(a, b, key):
    return bt.lead([b["races"][rid][key] - a["races"][rid][key] for rid in a["races"]])


def spread_value(result):
    """The simulation's spread of adjusted positions gained and lost per green lap (their mean), and the real one."""
    sim, real = result["passing_spread"]["sim"], result["passing_spread"]["real"]
    return (sim["gained"] + sim["lost"]) / 2, (real["gained"] + real["lost"]) / 2


def interpolate(points, target):
    """The x where a rising curve through points [(x, y)] reaches target (linear between the two around it)."""
    points = sorted(points)
    if target <= points[0][1]:
        return points[0][0]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if y0 <= target <= y1:
            return x0 + (x1 - x0) * (target - y0) / (y1 - y0) if y1 > y0 else x1
    return None


def restart_and_pit_share(ids):
    """The share of real position changes (counted as calibrate_nascar counts them) in the 5 laps after a restart and in green pit cycles."""
    _, _, _, laps, _, _ = derive.build()
    total = after_restart = pit_cycle = either = 0
    for rid in ids:
        rows = laps[rid]
        restarts = {int(r["lap"]) for r in rows if r["restart"] == "True"}
        stops = defaultdict(int)
        for r in rows:
            if r["pit_lap"] == "True" and r["green"] == "True":
                stops[int(r["lap"])] += 1
        by_car = defaultdict(dict)
        for r in rows:
            by_car[r["driver_id"]][int(r["lap"])] = r
        for history in by_car.values():
            for lap, r in history.items():
                before = history.get(lap - 1)
                if before and r["green"] == "True" and before["green"] == "True" and r["restart"] == "False" \
                        and r["pit_lap"] == "False" and before["pit_lap"] == "False":
                    gain = max(0, int(before["position"]) - int(r["position"]))
                    if not gain:
                        continue
                    near_restart = any(0 < lap - s <= 5 for s in restarts)
                    # a green pit cycle: three or more cars stop under green this lap or the one before
                    cycle = stops.get(lap, 0) + stops.get(lap - 1, 0) >= 3
                    total += gain
                    after_restart += gain * near_restart
                    pit_cycle += gain * cycle
                    either += gain * (near_restart or cycle)
    return {"position_changes": total, "after_restart_5_laps_pct": round(100 * after_restart / total, 1),
            "green_pit_cycles_pct": round(100 * pit_cycle / total, 1), "either_pct": round(100 * either / total, 1),
            "pit_cycle_rule": "3 or more cars stop under green on the lap or the lap before"}


def main():
    args = argparse.Namespace(season=2025, runs=RUNS, ratings="prev", k=None, pack=1.0)
    bt.setup(args)
    ids = bt.season_races(2025)
    report = {"runs": RUNS, "probe_runs": PROBE_RUNS, "base": BASE, "steps": {}}
    probe = argparse.Namespace(**vars(args))
    probe.runs = PROBE_RUNS

    with multiprocessing.Pool(initializer=bt.setup, initargs=(args,)) as pool:
        ev = lambda settings, how=args: bt.evaluate(how, ids, pool, settings)
        rows = {}

        log("== base");          base = ev(BASE); rows["base"] = on.row("base: wrecks + caution lengths + 2025 tire rate", BASE, base, None)
        measured_settings = {**BASE, **MEASURED}
        log("== measured");      measured = ev(measured_settings)
        rows["measured"] = on.row("measured traffic, all terms", measured_settings, measured, base)

        # 2. passing and defending as time: the scale that matches the real spread
        sim0, real_spread = spread_value(measured)
        points = [(0.0, sim0)]
        log("spread: real", real_spread, "sim at 0", sim0)
        skill = None if real_spread > sim0 else 0.0
        probes = list(SKILL_PROBES)
        while skill is None and probes:
            c = probes.pop(0)
            result = bt.evaluate(probe, ids, pool, {**measured_settings, "skill": c})
            points.append((c, spread_value(result)[0]))
            log("skill probe", c, points[-1][1])
            skill = interpolate(points, real_spread)
            if skill is None and not probes and c < 5:
                probes.append(c * 2.5)
        skill = round(skill, 4)
        skill_settings = {**measured_settings, "skill": skill}
        log("== skill", skill);  skilled = ev(skill_settings)
        rows["skill"] = on.row(f"measured traffic + passing and defending within 1.0 s ({skill}% a lap per SD)", skill_settings, skilled, base)
        checks2 = {s: paired(base, skilled, f"{s}_sim_rho") for s in ("covered", "all")}
        keep_skill = all(within(c) for c in checks2.values())
        traffic, traffic_result = (skill_settings, skilled) if keep_skill else (measured_settings, measured)
        report["steps"]["2_traffic"] = {"probes": points, "real_spread": real_spread, "skill": skill,
                                        "spread_at_skill": skilled["passing_spread"], "rank_vs_base": checks2,
                                        "rule": "covered and all-driver rank within 1 SE of the base", "kept": keep_skill}
        log("2 kept" if keep_skill else "2 dropped", checks2)

        # 3. noise with no lag, set to the real position changes by track type
        report["real"] = cal.real_side(bt.STATE, 2025, derive.build()[3])
        targets = {kind: report["real"][kind]["on_track_position_changes_per_race"] for kind in KINDS}
        curve = {kind: [(0.0, traffic_result["calibration"][kind]["on_track_position_changes_per_race"])] for kind in KINDS}
        shares = {}
        probes = list(NOISE_PROBES)
        while probes and len(shares) < len(KINDS):
            share = probes.pop(0)
            result = bt.evaluate(probe, ids, pool, {**traffic, "noise": share, "noise_lag1": 0.0})
            for kind in KINDS:
                curve[kind].append((share, result["calibration"][kind]["on_track_position_changes_per_race"]))
            log("noise probe", share, {k: curve[k][-1][1] for k in KINDS})
            for kind in KINDS:
                if kind not in shares:
                    found = interpolate(curve[kind], targets[kind])
                    if found is not None:
                        shares[kind] = round(found, 3)
            if not probes and len(shares) < len(KINDS) and share < 8:
                probes.append(share * 2)
        noise_settings = {**traffic, "noise": shares, "noise_lag1": 0.0}
        log("== noise", shares); noisy = ev(noise_settings)
        rows["noise"] = on.row("+ noise with no lag, by track type", noise_settings, noisy, base)
        rank3 = paired(base, noisy, "all_sim_rho")
        winner3 = bt.lead([noisy["races"][rid]["sim_winner_logloss"] - base["races"][rid]["sim_winner_logloss"] for rid in ids])
        keep_noise = within(rank3) and winner3["mean"] <= 0
        report["steps"]["3_noise"] = {"targets": targets, "curve": curve, "shares": shares, "all_rank_vs_base": rank3,
                                      "covered_rank_vs_base": paired(base, noisy, "covered_sim_rho"),
                                      "winner_logloss_change_vs_base": winner3,
                                      "rule": "all-driver rank within 1 SE of the base, winner log loss change at or below zero",
                                      "kept": keep_noise}
        if not keep_noise:
            report["steps"]["3_noise"]["real_position_changes"] = restart_and_pit_share(ids)
        log("3 kept" if keep_noise else "3 dropped", rank3, winner3)

        # 4. the balanced ladder, without noise, and the strategy test with the timing rule
        push_settings = {**traffic, "push": "balanced"}
        log("== push");          pushed = ev(push_settings)
        rows["push"] = on.row("+ balanced ladder", push_settings, pushed, base)
        checks4 = {s: paired(traffic_result, pushed, f"{s}_sim_rho") for s in ("covered", "all")}
        log("== strategy test")
        strategy = on.strategy_test(pool, ids, push_settings, runs=RUNS, levels=(0, 1, 2, 3, 4, 5, "timing"))
        overall = strategy["all"]
        fixed = {level: overall[f"push_{level}"] for level in range(1, 6)}
        timing_wins = all(overall["timing_rule"] <= place - 1 for place in fixed.values())
        report["steps"]["4_push"] = {"rank_vs_without_ladder": checks4, "rank_ok": all(within(c) for c in checks4.values()),
                                     "strategy_test": strategy, "timing_rule_wins": timing_wins,
                                     "rule": "rank within 1 SE of the setup without the ladder; the timing rule beats every fixed level by 1+ place"}
        log("4", checks4, "timing", overall["timing_rule"], fixed)

        final = {**push_settings, **({"noise": shares, "noise_lag1": 0.0} if keep_noise else {})}
        if keep_noise:
            log("== final");     done = ev(final)
            rows["final"] = on.row("final", final, done, base)
        else:
            done = pushed
            rows["final"] = {**rows["push"], "option": "final"}
        report["final_settings"] = final
        report["final_2025"] = {"summary": done["summary"], "calibration": done["calibration"], "finish_spread": done["finish_spread"],
                                "passing_spread": done["passing_spread"]}
        report["rows"] = rows
        with open(OUT_2025, "w", encoding="utf-8") as file:
            json.dump(report, file, indent=1)
        log("wrote", OUT_2025)

    # 2026, once: ratings, form, the options' numbers and the tire rate from 2025
    args26 = argparse.Namespace(season=2026, runs=RUNS, ratings="prev", k=None, pack=1.0)
    bt.setup(args26)
    ids26 = bt.season_races(2026)
    with multiprocessing.Pool(initializer=bt.setup, initargs=(args26,)) as pool:
        log("== 2026")
        result = bt.evaluate(args26, ids26, pool, final)
    result["note"] = "2026 run once with the final setup; an earlier 2026 run (the engine as it was) is in docs/RATINGS.md"
    with open(OUT_2026, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=1)
    log("wrote", OUT_2026)
    log(json.dumps(result["summary"]["overall"], indent=1))


if __name__ == "__main__":
    main()
