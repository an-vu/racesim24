""" Derives the NASCAR Cup drivers' ratings from the cleaned race data (tools/clean_nascar.py).

  python tools/derive_nascar.py            # diagnostics: the pace model, k, passing, the roster
  python tools/derive_nascar.py 2025       # ratings from 2025 only (for the backtest on 2026)
  python tools/derive_nascar.py 2026       # ratings from 2026 (shipped)

The steps, written down in docs/RATINGS.md:

1. Race pace. For every race that isn't on a superspeedway, each clean green-flag lap (see
   docs/DATA.md) as a share of the race's median clean lap is fitted with a term for each car
   plus tire age (laps since its last tire change), running in traffic (within 1.0 s of the
   car ahead) and the race's progress (fuel burning off, the track rubbering in). A car's
   race pace is its term against the field's average: below zero is quicker.
2. Team and driver. A team's pace in a race is the average of its cars'. A driver's gap is his
   pace against his teammates' in the same race. A single-car team can't be split: its
   driver's gap is zero and the car's pace is the team's.
3. A season rating. Team pace is the average over the season's oval races. The driver's gap is
   averaged over the races he had a teammate in and shrunk toward zero: gap * n / (n + k),
   with k = 20 in every season (K below; the RMSE by k is flat from 15 to 30, so it isn't tuned).
   A driver's pace for a coming season is his team's pace that season plus his gap, so a
   driver who changes teams takes his gap to the new team's pace. A team with no data is
   the field's average.
4. Road courses get their own rating the same way, shrunk toward the oval rating (there are
   four to six a season). Superspeedways have no pace rating: lap time there is the pack's.
5. Passing and defending from the laps: positions gained and lost between consecutive green
   laps (no stops, no restarts), per green lap, adjusted for pace and running position.
"""

import csv
import gzip
import json
import math
import os
import statistics
import sys
from collections import Counter, defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "datasets", "nascar")
MIN_CLEAN = 30                   # clean laps in a race for its pace to count
MIN_DRIVERS = 20                 # cars with a pace for the race's fit to count (the 2024 Chicago Street Race, run
                                 # in changing rain, has 2)
KS = (0, 1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60)   # the k values the report checks
K = 20                           # the shrinkage used, in every season


def read(name):
    path = os.path.join(DATA, name)
    opener = gzip.open if name.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def spearman(a, b):
    n = len(a)
    if n < 3:
        return float("nan")
    rank = lambda values: {i: r for r, i in enumerate(sorted(range(n), key=lambda i: values[i]))}
    ra, rb = rank(a), rank(b)
    return 1 - 6 * sum((ra[i] - rb[i]) ** 2 for i in range(n)) / (n * (n * n - 1))


def load():
    races = {row["race_id"]: row for row in read("races.csv")}
    results = read("results.csv")
    entry = {(row["race_id"], row["driver_id"]): row for row in results}
    laps = defaultdict(list)
    for row in read("laps.csv.gz"):
        laps[row["race_id"]].append(row)
    return races, results, entry, laps


def race_pace(race, rows):
    """
    One race's pace model: {driver: (pace, raw)} where pace is the driver's term from the fit
    (share of a lap against the field's average; below zero is quicker) and raw is his median
    clean lap against the field's median. Only drivers with MIN_CLEAN clean laps.
    """
    clean = [row for row in rows if row["clean"] == "True"]
    counts = Counter(row["driver_id"] for row in clean)
    clean = [row for row in clean if counts[row["driver_id"]] >= MIN_CLEAN]
    if not clean:
        return {}, {}
    median = statistics.median(float(row["seconds"]) for row in clean)
    laps = int(race["laps"] or max(int(row["lap"]) for row in rows))
    drivers = sorted({row["driver_id"] for row in clean})
    index = {driver: i for i, driver in enumerate(drivers)}
    y = np.array([float(row["seconds"]) / median - 1 for row in clean])
    x = np.array([[int(row["tire_age"]), row["traffic"] == "True", int(row["lap"]) / laps] for row in clean], dtype=float)
    who = np.array([index[row["driver_id"]] for row in clean])
    # within each driver, take out his own average (the fixed effects), and fit the rest
    def demean(values):
        sums = np.zeros((len(drivers),) + values.shape[1:])
        np.add.at(sums, who, values)
        means = sums / np.bincount(who, minlength=len(drivers)).reshape((-1,) + (1,) * (values.ndim - 1))
        return values - means[who], means
    y_dm, y_mean = demean(y)
    x_dm, x_mean = demean(x)
    beta, *_ = np.linalg.lstsq(x_dm, y_dm, rcond=None)
    effects = y_mean - x_mean @ beta
    effects -= effects.mean()
    raw = {}
    for driver in drivers:
        times = [float(row["seconds"]) for row in clean if row["driver_id"] == driver]
        raw[driver] = statistics.median(times) / median - 1
    raw_mean = statistics.mean(raw.values())
    return ({driver: float(effects[index[driver]]) for driver in drivers},
            {driver: raw[driver] - raw_mean for driver in drivers}, {"tire_age": float(beta[0]), "traffic": float(beta[1]),
                                                                       "progress": float(beta[2]), "median": median})


def team_split(paces, entry, race_id):
    """{driver: (team, gap or None)} for one race: the gap to his teammates' average pace, None alone in a team."""
    teams = defaultdict(list)
    for driver, pace in paces.items():
        teams[entry[(race_id, driver)]["team"]].append((driver, pace))
    out, team_pace = {}, {}
    for team, cars in teams.items():
        team_pace[team] = statistics.mean(pace for _, pace in cars)
        for driver, pace in cars:
            mates = [other for name, other in cars if name != driver]
            out[driver] = (team, pace - statistics.mean(mates) if mates else None)
    return out, team_pace


def season_rating(race_ids, per_race, entry, k, target_team=None):
    """
    Team pace (average over the races) and each driver's shrunk gap, from the races given.
    target_team: driver -> the team he drives for in the season being rated (else his most
    frequent team in these races). Returns {driver: {"pace", "team", "gap", "n"}} and the teams.
    """
    team_sum, gaps, teams_of = defaultdict(list), defaultdict(list), defaultdict(Counter)
    for race_id in race_ids:
        split, team_pace = per_race[race_id]["split"], per_race[race_id]["team_pace"]
        for team, pace in team_pace.items():
            team_sum[team].append(pace)
        for driver, (team, gap) in split.items():
            teams_of[driver][team] += 1
            if gap is not None:
                gaps[driver].append(gap)
    team_pace = {team: statistics.mean(values) for team, values in team_sum.items()}
    ratings = {}
    for driver in set(teams_of) | set(target_team or {}):
        n = len(gaps.get(driver, []))
        gap = statistics.mean(gaps[driver]) * n / (n + k) if n else 0.0
        team = (target_team or {}).get(driver) or teams_of[driver].most_common(1)[0][0]
        ratings[driver] = {"pace": team_pace.get(team, 0.0) + gap, "team": team, "gap": gap, "n": n,
                           "known_team": team in team_pace}
    return ratings, team_pace


def passing_check(races, laps, results):
    """Do lap-to-lap position changes on green laps reproduce the loop data's passes?"""
    gained, lost, green_laps = Counter(), Counter(), Counter()
    for race_id, rows in laps.items():
        by_car = defaultdict(dict)
        for row in rows:
            by_car[row["driver_id"]][int(row["lap"])] = row
        for driver, history in by_car.items():
            for lap, row in history.items():
                before = history.get(lap - 1)
                if not before or row["green"] != "True" or before["green"] != "True" or row["restart"] == "True" \
                        or row["pit_lap"] == "True" or before["pit_lap"] == "True":
                    continue
                change = int(before["position"]) - int(row["position"])
                green_laps[(race_id, driver)] += 1
                if change > 0:
                    gained[(race_id, driver)] += change
                elif change < 0:
                    lost[(race_id, driver)] -= change
    pairs = [(gained[(row["race_id"], row["driver_id"])], float(row["gf_passes"]), lost[(row["race_id"], row["driver_id"])],
              float(row["gf_times_passed"]), races[row["race_id"]]["track_type"])
             for row in results if row["gf_passes"] not in ("", "None")]
    corr = lambda a, b: float(np.corrcoef(a, b)[0, 1])
    summary = {"entries": len(pairs),
               "passes_r": corr([p[0] for p in pairs], [p[1] for p in pairs]),
               "times_passed_r": corr([p[2] for p in pairs], [p[3] for p in pairs]),
               "passes_ratio": sum(p[0] for p in pairs) / sum(p[1] for p in pairs),
               "times_passed_ratio": sum(p[2] for p in pairs) / sum(p[3] for p in pairs)}
    for kind in ("oval", "road", "superspeedway"):
        sub = [p for p in pairs if p[4] == kind]
        summary[f"passes_r_{kind}"] = corr([p[0] for p in sub], [p[1] for p in sub])
    return summary, gained, lost, green_laps


def entry_passing(races, laps, results, per_race):
    """
    Each start's passing and defending from the laps: positions gained and lost per green lap
    (consecutive green laps, no stops, no restarts), with its race pace and average running
    position, for the adjustment.
    """
    _, gained, lost, green = passing_check(races, laps, results)
    rows = []
    for row in results:
        key = (row["race_id"], row["driver_id"])
        race = per_race.get(row["race_id"])
        if not green[key] or not race or row["driver_id"] not in race["pace"] or row["avg_position"] in ("", "None"):
            continue
        rows.append({"race_id": row["race_id"], "driver": row["driver_id"], "laps": green[key],
                     "gained": gained[key] / green[key], "lost": lost[key] / green[key],
                     "pace": race["pace"][row["driver_id"]], "position": float(row["avg_position"])})
    return rows


def adjusted(rows, key):
    """
    A stat per green lap, adjusted for pace and running position: the residual of a fit
    stat ~ pace + running position (+ position squared), so a fast car or one running at the
    back isn't credited for what its speed or its place hands it. Returns {start: residual}.
    """
    x = np.array([[1.0, row["pace"], row["position"], row["position"] ** 2] for row in rows])
    y = np.array([row[key] for row in rows])
    w = np.sqrt(np.array([row["laps"] for row in rows], dtype=float))
    beta, *_ = np.linalg.lstsq(x * w[:, None], y * w, rcond=None)
    return {(row["race_id"], row["driver"]): float(y[i] - x[i] @ beta) for i, row in enumerate(rows)}


def ratings(race_ids, per_race, entry, passing_rows, k, target_team=None):
    """
    Everyone's ratings from the races given: oval pace (team + shrunk gap), road pace (the
    same from road courses, shrunk toward the oval), and passing and defending adjusted for
    pace and running position (shrunk toward zero). target_team: driver -> his team in the
    season being rated. Values are shares of a lap for pace (below zero quicker) and
    positions a green lap, against the average, for passing (more is better) and defending
    (more is better: fewer lost).
    """
    kinds = lambda kind: [rid for rid in race_ids if rid in per_race and per_race[rid]["type"] == kind]
    oval, _ = season_rating(kinds("oval"), per_race, entry, k, target_team)
    road, _ = season_rating(kinds("road"), per_race, entry, k, target_team)
    road_n = Counter(d for rid in kinds("road") for d in per_race[rid]["pace"])
    # passing and defending: each driver's positions gained (and lost) per green lap over the
    # races, against what his season pace and running position would give (a fit across the
    # drivers with 3+ starts), shrunk toward zero
    chosen = [row for row in passing_rows if row["race_id"] in set(race_ids)]
    per_driver = defaultdict(list)
    for row in chosen:
        per_driver[row["driver"]].append(row)
    fitted = [d for d, rows in per_driver.items() if len(rows) >= 3]
    passing, defending = {}, {}
    if len(fitted) > 10:
        x = np.array([[1.0, statistics.mean(r["pace"] for r in per_driver[d]), statistics.mean(r["position"] for r in per_driver[d])]
                      for d in fitted])
        for key, sign, out in (("gained", 1, passing), ("lost", -1, defending)):
            y = np.array([sign * sum(r[key] * r["laps"] for r in per_driver[d]) / sum(r["laps"] for r in per_driver[d]) for d in fitted])
            beta, *_ = np.linalg.lstsq(x, y, rcond=None)
            for i, d in enumerate(fitted):
                n = len(per_driver[d])
                out[d] = float(y[i] - x[i] @ beta) * n / (n + k)
    out = {}
    for driver, rating in oval.items():
        road_pace = road[driver]["pace"] if driver in road else rating["pace"]
        n_road = road_n.get(driver, 0)
        out[driver] = {"team": rating["team"], "known_team": rating["known_team"], "pace": rating["pace"], "gap": rating["gap"],
                       "n": rating["n"], "road_pace": rating["pace"] + (road_pace - rating["pace"]) * n_road / (n_road + k),
                       "passing": passing.get(driver, 0.0), "defending": defending.get(driver, 0.0)}
    return out


def build(argv=()):
    """Everything the ratings and the backtest need: the races, the per-race fits, the starts' passing rows."""
    races, results, entry, laps = load()
    per_race = {}
    for race_id, race in races.items():
        if race["track_type"] == "superspeedway":
            continue
        paces, raw, beta = race_pace(race, laps[race_id])
        if len(paces) >= MIN_DRIVERS:
            split, team_pace = team_split(paces, entry, race_id)
            per_race[race_id] = {"pace": paces, "raw": raw, "split": split, "team_pace": team_pace, "beta": beta,
                                 "type": race["track_type"]}
    passing_rows = entry_passing(races, laps, results, per_race)
    return races, results, entry, laps, per_race, passing_rows


def tune_k(season, races, per_race, entry):
    """
    The shrinkage, tuned inside one season: its first 18 races rate the drivers, and the
    oval races after them are predicted. Returns ({k: RMSE in % of a lap}, the best k).
    """
    ovals = sorted((rid for rid in per_race if races[rid]["season"] == str(season) and races[rid]["track_type"] == "oval"),
                   key=lambda rid: int(races[rid]["round"]))
    first = [rid for rid in per_race if races[rid]["season"] == str(season) and int(races[rid]["round"]) <= 18
             and races[rid]["track_type"] == "oval"]
    second = [rid for rid in ovals if int(races[rid]["round"]) > 18]
    tuning = {}
    for k in KS:
        first_half, team_pace = season_rating(first, per_race, entry, k)
        errors = []
        for rid in second:
            for driver, pace in per_race[rid]["pace"].items():
                team = entry[(rid, driver)]["team"]
                if driver in first_half or team in team_pace:
                    gap = first_half[driver]["gap"] if driver in first_half else 0.0
                    errors.append((team_pace.get(team, 0.0) + gap - pace) ** 2)
        tuning[k] = 100 * math.sqrt(statistics.mean(errors))
    return tuning, min(tuning, key=tuning.get)


def form_and_spread(season, races, per_race):
    """The field's pace spread and form on the day (a regular's race-to-race spread), from one season's ovals."""
    seasonal = defaultdict(list)
    for rid in per_race:
        if races[rid]["season"] == str(season) and races[rid]["track_type"] == "oval":
            for driver, pace in per_race[rid]["pace"].items():
                seasonal[driver].append(pace)
    regulars = {d: v for d, v in seasonal.items() if len(v) >= 10}
    ordered = sorted(statistics.mean(v) for v in regulars.values())
    return {"regulars": len(regulars), "pace_range_pct": round(100 * (ordered[-1] - ordered[0]), 3),
            "pace_p10_p90_pct": round(100 * (ordered[int(0.9 * len(ordered))] - ordered[int(0.1 * len(ordered))]), 3),
            "pace_sd_between_drivers_pct": round(100 * statistics.pstdev(ordered), 3),
            "form_sd_within_driver_pct": round(100 * statistics.median(statistics.pstdev(v) for v in regulars.values()), 3)}


def write_ratings(season, k=K):
    """datasets/nascar/ratings_<season>.csv: every driver's ratings from that season's races."""
    races, results, entry, laps, per_race, rows = build()
    ids = [rid for rid in races if races[rid]["season"] == str(season)]
    teams = Counter()
    for row in results:
        if row["race_id"] in set(ids):
            teams[(row["driver_id"], row["team"])] += 1
    target = {}
    for (driver, team), count in teams.most_common():
        target.setdefault(driver, team)
    rated = ratings(ids, per_race, entry, rows, k, target_team=target)
    names = {row["driver_id"]: row["driver"] for row in results}
    starts = Counter(row["driver_id"] for row in results if row["race_id"] in set(ids))
    path = os.path.join(DATA, f"ratings_{season}.csv")
    fields = ["driver_id", "driver", "team", "starts", "races_with_teammate", "pace_pct", "gap_pct", "road_pace_pct",
              "passing", "defending"]
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for driver in sorted(rated, key=lambda d: rated[d]["pace"]):
            r = rated[driver]
            writer.writerow({"driver_id": driver, "driver": names.get(driver, driver), "team": r["team"], "starts": starts[driver],
                             "races_with_teammate": r["n"], "pace_pct": round(100 * r["pace"], 4), "gap_pct": round(100 * r["gap"], 4),
                             "road_pace_pct": round(100 * r["road_pace"], 4), "passing": round(r["passing"], 5),
                             "defending": round(r["defending"], 5)})
    print(f"{len(rated)} drivers rated from {len(ids)} {season} races: {path}")


def main(argv):
    if argv:
        write_ratings(int(argv[0]), float(argv[1]) if len(argv) > 1 else K)
        return
    races, results, entry, laps = load()
    per_race, model_vs_raw, betas = {}, [], []
    for race_id, race in races.items():
        if race["track_type"] == "superspeedway":
            continue
        paces, raw, beta = race_pace(race, laps[race_id])
        if len(paces) < MIN_DRIVERS:
            continue
        split, team_pace = team_split(paces, entry, race_id)
        per_race[race_id] = {"pace": paces, "raw": raw, "split": split, "team_pace": team_pace, "beta": beta}
        drivers = sorted(paces)
        rho = spearman([paces[d] for d in drivers], [raw[d] for d in drivers])
        order_model = sorted(drivers, key=paces.get)
        order_raw = sorted(drivers, key=raw.get)
        moved = [abs(order_model.index(d) - order_raw.index(d)) for d in drivers]
        model_vs_raw.append({"race": race_id, "type": race["track_type"], "rho": rho, "moved_3": sum(m > 3 for m in moved),
                             "drivers": len(drivers), "max_move": max(moved)})
        betas.append(beta)
    by_season = lambda season, kind: sorted((rid for rid in per_race if races[rid]["season"] == str(season)
                                             and races[rid]["track_type"] == kind), key=lambda rid: int(races[rid]["round"]))
    report = {"pace_model": {
        "races_fitted": len(per_race),
        "spearman_model_vs_raw_median": round(statistics.mean(m["rho"] for m in model_vs_raw), 3),
        "drivers_moving_over_3_places_per_race": round(statistics.mean(m["moved_3"] for m in model_vs_raw), 1),
        "field_per_race": round(statistics.mean(m["drivers"] for m in model_vs_raw), 1),
        "tire_age_effect_per_10_laps_pct": round(100 * 10 * statistics.median(b["tire_age"] for b in betas), 3),
        "traffic_effect_pct": round(100 * statistics.median(b["traffic"] for b in betas), 3),
        "progress_effect_pct": round(100 * statistics.median(b["progress"] for b in betas), 3)}}

    # k, tuned inside 2025: the first 18 races rate the drivers, the oval races after predict
    first = [rid for rid in by_season(2025, "oval") if int(races[rid]["round"]) <= 18]
    second = [rid for rid in by_season(2025, "oval") if int(races[rid]["round"]) > 18]
    tuning = {}
    for k in KS:
        first_half, team_pace = season_rating(first, per_race, entry, k)
        errors = []
        for rid in second:
            for driver, pace in per_race[rid]["pace"].items():
                team = entry[(rid, driver)]["team"]
                if driver in first_half or team in team_pace:
                    gap = first_half[driver]["gap"] if driver in first_half else 0.0
                    errors.append((team_pace.get(team, 0.0) + gap - pace) ** 2)
        tuning[k] = 100 * math.sqrt(statistics.mean(errors))
    best_k = K
    report["k"] = {"rmse_pct_of_lap_by_k": {k: round(v, 4) for k, v in tuning.items()}, "lowest": min(tuning, key=tuning.get), "used": K,
                   "note": "2025 races 1-18 rate, 2025 oval races 19-36 are predicted (pace in % of a lap)"}
    # the same, inside each season, for the ratings it gives the season after (2024 rates 2025 in the tuning runs)
    report["by_season"] = {}
    for season in sorted({races[rid]["season"] for rid in races}):
        season_tuning, season_k = tune_k(season, races, per_race, entry)
        report["by_season"][season] = {"k": {"rmse_pct_of_lap_by_k": {k: round(v, 4) for k, v in season_tuning.items()}, "lowest": season_k, "used": K},
                                       "spread": form_and_spread(season, races, per_race)}

    # the field's spread and form on the day, from 2025 ovals (regulars: 10+ races with pace)
    ovals = by_season(2025, "oval")
    season = defaultdict(list)
    for rid in ovals:
        for driver, pace in per_race[rid]["pace"].items():
            season[driver].append(pace)
    regulars = {d: v for d, v in season.items() if len(v) >= 10}
    means = {d: statistics.mean(v) for d, v in regulars.items()}
    form = [statistics.pstdev(v) for v in regulars.values()]
    ordered = sorted(means.values())
    report["spread"] = {"regulars": len(regulars),
                        "pace_range_pct": round(100 * (ordered[-1] - ordered[0]), 3),
                        "pace_p10_p90_pct": round(100 * (ordered[int(0.9 * len(ordered))] - ordered[int(0.1 * len(ordered))]), 3),
                        "pace_sd_between_drivers_pct": round(100 * statistics.pstdev(ordered), 3),
                        "form_sd_within_driver_pct": round(100 * statistics.median(form), 3)}

    # oval against road: drivers moving more than 5 places
    oval_r, _ = season_rating(by_season(2025, "oval"), per_race, entry, best_k)
    road_r, _ = season_rating(by_season(2025, "road"), per_race, entry, best_k)
    both = [d for d in oval_r if d in road_r and regulars.get(d)]
    road_n = Counter(d for rid in by_season(2025, "road") for d in per_race[rid]["pace"])
    shrunk = {d: oval_r[d]["pace"] + (road_r[d]["pace"] - oval_r[d]["pace"]) * road_n[d] / (road_n[d] + best_k) for d in both}
    rank_o = {d: i for i, d in enumerate(sorted(both, key=lambda d: oval_r[d]["pace"]))}
    rank_raw = {d: i for i, d in enumerate(sorted(both, key=lambda d: road_r[d]["pace"]))}
    rank_s = {d: i for i, d in enumerate(sorted(both, key=shrunk.get))}
    report["road"] = {"drivers": len(both), "road_races_2025": len(by_season(2025, "road")),
                      "moving_over_5_places_unshrunk": sum(abs(rank_o[d] - rank_raw[d]) > 5 for d in both),
                      "moving_over_5_places_shrunk": sum(abs(rank_o[d] - rank_s[d]) > 5 for d in both)}

    # passing and defending from the laps
    check, gained, lost, green = passing_check(races, laps, results)
    report["passing_from_laps"] = {key: round(value, 3) if isinstance(value, float) else value for key, value in check.items()}

    # passing and defending adjusted for pace and running position: are they just pace again?
    for rid in per_race:
        per_race[rid]["type"] = races[rid]["track_type"]
    rows = entry_passing(races, laps, results, per_race)
    season_ids = [rid for rid in per_race if races[rid]["season"] == "2025"]
    rated = ratings(season_ids, per_race, entry, [r for r in rows if r["race_id"] in set(season_ids)], best_k)
    regs = [d for d in rated if d in regulars]
    raw_pass = defaultdict(list); raw_def = defaultdict(list)
    for r in rows:
        if r["race_id"] in set(season_ids):
            raw_pass[r["driver"]].append(r["gained"]); raw_def[r["driver"]].append(-r["lost"])
    corr = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 3)
    pace_of = [rated[d]["pace"] for d in regs]
    report["passing_defending_2025_regulars"] = {
        "drivers": len(regs),
        "raw_passing_vs_pace_r": corr([statistics.mean(raw_pass[d]) for d in regs], pace_of),
        "raw_defending_vs_pace_r": corr([statistics.mean(raw_def[d]) for d in regs], pace_of),
        "adjusted_passing_vs_pace_r": corr([rated[d]["passing"] for d in regs], pace_of),
        "adjusted_defending_vs_pace_r": corr([rated[d]["defending"] for d in regs], pace_of),
        "adjusted_passing_vs_defending_r": corr([rated[d]["passing"] for d in regs], [rated[d]["defending"] for d in regs]),
        "note": "pace below zero is quicker: a negative r means the stat is higher for quicker drivers"}

    # is what's left a skill? Residualise each driver's half-season stat on his season pace and
    # running position, then see whether his first half predicts his second
    def season_residuals(ids, key, sign):
        chosen = [r for r in rows if r["race_id"] in set(ids)]
        per_driver = defaultdict(list)
        for r in chosen:
            per_driver[r["driver"]].append(r)
        drivers = [d for d, rs in per_driver.items() if len(rs) >= 6]
        x = np.array([[1.0, statistics.mean(r["pace"] for r in per_driver[d]), statistics.mean(r["position"] for r in per_driver[d])]
                      for d in drivers])
        y = np.array([sign * sum(r[key] * r["laps"] for r in per_driver[d]) / sum(r["laps"] for r in per_driver[d]) for d in drivers])
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        return {d: float(y[i] - x[i] @ beta) for i, d in enumerate(drivers)}
    halves = ([rid for rid in season_ids if int(races[rid]["round"]) <= 18], [rid for rid in season_ids if int(races[rid]["round"]) > 18])
    for key, sign, name in (("gained", 1, "passing"), ("lost", -1, "defending")):
        a, b = season_residuals(halves[0], key, sign), season_residuals(halves[1], key, sign)
        both = [d for d in a if d in b]
        report["passing_defending_2025_regulars"][f"{name}_split_half_r"] = corr([a[d] for d in both], [b[d] for d in both])
        report["passing_defending_2025_regulars"][f"{name}_split_half_drivers"] = len(both)
    full_pace = [statistics.mean(season[d]) for d in regs]
    for key, sign, name in (("gained", 1, "passing"), ("lost", -1, "defending")):
        res = season_residuals(season_ids, key, sign)
        both = [d for d in regs if d in res]
        report["passing_defending_2025_regulars"][f"{name}_season_adjusted_vs_pace_r"] = corr([res[d] for d in both], [statistics.mean(season[d]) for d in both])
    pace_halves = []
    for half in halves:
        means = defaultdict(list)
        for rid in half:
            if per_race[rid]["type"] == "oval":
                for d, v in per_race[rid]["pace"].items():
                    means[d].append(v)
        pace_halves.append({d: statistics.mean(v) for d, v in means.items() if len(v) >= 6})
    both = [d for d in pace_halves[0] if d in pace_halves[1]]
    report["passing_defending_2025_regulars"]["pace_split_half_r"] = corr([pace_halves[0][d] for d in both], [pace_halves[1][d] for d in both])

    with open(os.path.join(DATA, "derivation_report.json"), "w", encoding="utf-8") as file:
        json.dump(report, file, indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
