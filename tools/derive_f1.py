""" Derives the Formula 1 drivers' ratings from datasets/f1 (tools/clean_f1.py).

  python tools/derive_f1.py          # the fits, the tuning on 2025, reliability: datasets/f1/derivation_report.json
                                     # and each driver's ratings after the last race: datasets/f1/ratings_now.csv

Every rating is rolling: for a race, it uses only the races before it.

1. Race pace. In every usable race (not wet, enough clean laps), each clean lap as a share of
   the race's median clean lap is fitted with a term for each car plus tire age, the race's
   progress (fuel burning off), the compound against the medium (2023 on) and running within
   1.0 s of the car ahead. A car's race pace is its term against the field's average (below
   zero is quicker).
2. Team pace. A team's pace in a race is its cars' average. Its rating is the current season's
   races before the one being rated, with last season's pace as a prior worth M pseudo-races.
   The prior is last season's team pace times BETA: the measured carry-over from one season to
   the next (the regression of a team's season pace on its last one), one for normal years and
   one for a rules change (2022, the only one before 2026, sets 2026's: it shrinks hard toward
   the field's average). Teams are followed through their names (LINEAGE). M is tuned on 2025.
3. Driver gap. A driver's pace against his team's average in the same race, over every race
   since 2021, each weighted by exp(-races ago / TAU) and shrunk toward zero: sum(w g) /
   (sum(w) + K). TAU is tuned on 2025; K is fixed.
4. Qualifying. The one-lap gap to the teammate in the deepest session both set a time in,
   against their average, the same rolling way (its own TAU, tuned on 2025).
5. Tire saving (2023 on, where the compounds are known). In each stint of 8+ clean laps, the
   lap time's slope with tire age; against the teammate's on the same compound in the same race,
   the same rolling way. Below zero is better (the tires fall off more slowly).
6. Passing and defending. Positions gained and lost per green lap (consecutive green laps, no
   stops, no restarts), against what pace and running position give (a fit in each season),
   the same rolling way.

Reliability: each measure's season averages in the odd and the even races, correlated across
the season's regulars (split-half). And each one's correlation with pace (the driver gap).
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
DATA = os.path.join(ROOT, "datasets", "f1")
MIN_CLEAN = 10                   # clean laps for a car's race pace
MIN_CARS = 10                    # cars with a pace for a race's fit
TRAFFIC_GAP = 1.0                # seconds to the car ahead
STINT = 8                        # clean laps in a stint for its tire slope
QUALI_CLIP = 0.02                # a qualifying gap past 2% is a crash or no lap, not pace
RULE_CHANGES = {2022, 2026}
# a team through its names (its current one)
LINEAGE = {"Racing Point": "Aston Martin", "Renault": "Alpine F1 Team", "Alfa Romeo": "Audi", "Sauber": "Audi",
           "AlphaTauri": "RB F1 Team"}
TUNE = 2025
K = 5                            # pseudo-races at zero for every rolling driver measure
TAUS = (5, 10, 20, 40, 80, 1e9)  # races; 1e9: no decay
MS = (0.5, 1, 2, 4, 8)           # pseudo-races for a team's prior
COMPOUNDS = ("SOFT", "MEDIUM", "HARD")


def read(name):
    path = os.path.join(DATA, name)
    opener = gzip.open if name.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def team_of(name):
    return LINEAGE.get(name, name)


def load():
    races = {r["race_id"]: r for r in read("races.csv")}
    order = sorted(races)                                    # race ids sort by season, then round
    results = read("results.csv")
    laps = defaultdict(list)
    for row in read("laps.csv.gz"):
        laps[row["race_id"]].append(row)
    quali = defaultdict(list)
    for q in read("qualifying.csv"):
        quali[q["race_id"]].append(q)
    teams = {(r["race_id"], r["driver_id"]): team_of(r["team"]) for r in results}
    return races, order, results, laps, quali, teams


# --- 1. race pace ---------------------------------------------------------------------------------

def gaps_ahead(rows):
    """Each car's gap to the car one place ahead at the end of each lap (same lap count), in seconds."""
    by_lap = defaultdict(dict)
    for r in rows:
        if r["race_time"] and r["position"]:
            by_lap[int(r["lap"])][int(r["position"])] = (r["driver_id"], float(r["race_time"]))
    out = {}
    for lap, places in by_lap.items():
        for pos, (driver, t) in places.items():
            ahead = places.get(pos - 1)
            out[(driver, lap)] = t - ahead[1] if ahead else 99.0
    return out


def race_pace(race, rows):
    """{driver: pace} (share of a lap, centred) and the fitted effects, or None."""
    clean = [r for r in rows if r["clean"] == "True"]
    count = Counter(r["driver_id"] for r in clean)
    clean = [r for r in clean if count[r["driver_id"]] >= MIN_CLEAN]
    if len({r["driver_id"] for r in clean}) < MIN_CARS:
        return None
    median = statistics.median(float(r["seconds"]) for r in clean)
    laps = int(race["laps"])
    gap = gaps_ahead(rows)
    compounds = any(r["compound"] for r in clean)
    X, y, car = [], [], []
    for r in clean:
        row = [int(r["tire_age"]), int(r["lap"]) / laps, float(0 < gap.get((r["driver_id"], int(r["lap"])), 99) < TRAFFIC_GAP)]
        if compounds:
            row += [float(r["compound"] == "SOFT"), float(r["compound"] == "HARD")]
        X.append(row)
        y.append(float(r["seconds"]) / median - 1)
        car.append(r["driver_id"])
    X, y = np.array(X), np.array(y)
    cars = sorted(set(car))
    idx = np.array([cars.index(c) for c in car])
    def demean(v):
        sums = np.zeros((len(cars),) + v.shape[1:])
        np.add.at(sums, idx, v)
        n = np.bincount(idx, minlength=len(cars)).reshape((-1,) + (1,) * (v.ndim - 1))
        return v - (sums / n)[idx]
    with np.errstate(all="ignore"):
        beta, *_ = np.linalg.lstsq(demean(X), demean(y), rcond=None)
        resid = y - X @ beta
    terms = {c: float(resid[idx == i].mean()) for i, c in enumerate(cars)}
    spread = {c: float(resid[idx == i].std()) for i, c in enumerate(cars)}     # what's left lap to lap
    mean = statistics.mean(terms.values())
    names = ["tire_age", "progress", "traffic"] + (["soft", "hard"] if compounds else [])
    return {c: t - mean for c, t in terms.items()}, dict(zip(names, (float(b) for b in beta))), spread


# --- per-race measures ------------------------------------------------------------------------------

def team_split(paces, teams, race_id):
    """{team: team pace}, {driver: gap to his team's average} (two-car teams with both paced)."""
    by = defaultdict(list)
    for d, p in paces.items():
        by[teams[(race_id, d)]].append((d, p))
    team_pace = {t: statistics.mean(p for _, p in cars) for t, cars in by.items()}
    gaps = {d: p - team_pace[t] for t, cars in by.items() if len(cars) > 1 for d, p in cars}
    return team_pace, gaps


def quali_gaps(rows, teams, race_id):
    """{driver: one-lap gap to his team's average} from the deepest session both cars set a time in."""
    by = defaultdict(list)
    for q in rows:
        by[teams.get((race_id, q["driver_id"])) or team_of(q["team"])].append(q)
    out = {}
    for cars in by.values():
        if len(cars) != 2:
            continue
        for session in ("q3", "q2", "q1"):
            times = [float(c[session]) if c[session] else None for c in cars]
            if all(times):
                avg = sum(times) / 2
                if abs(times[0] - times[1]) / avg <= QUALI_CLIP:
                    for c, t in zip(cars, times):
                        out[c["driver_id"]] = t / avg - 1
                break
    return out


def tire_gaps(rows, teams, race_id):
    """{driver: tire falloff slope against his team's average, % of a lap per lap of tire age}, 2023 on."""
    clean = [r for r in rows if r["clean"] == "True" and r["compound"] in COMPOUNDS]
    if not clean:
        return {}
    median = statistics.median(float(r["seconds"]) for r in clean)
    stints = defaultdict(list)
    for r in sorted(clean, key=lambda r: (r["driver_id"], int(r["lap"]))):
        # a stint: same car and compound, the tire age counting up from the stop
        stints[(r["driver_id"], r["compound"], int(r["lap"]) - int(r["tire_age"]))].append(r)
    slopes = defaultdict(lambda: defaultdict(list))
    for (driver, compound, _), laps in stints.items():
        if len(laps) < STINT:
            continue
        age = np.array([int(r["tire_age"]) for r in laps], dtype=float)
        if age.std() == 0:
            continue
        y = np.array([float(r["seconds"]) / median - 1 for r in laps])
        slopes[driver][compound].append((float(np.polyfit(age, y, 1)[0]), len(laps)))
    by_team = defaultdict(list)
    for driver in slopes:
        by_team[teams[(race_id, driver)]].append(driver)
    out = {}
    for cars in by_team.values():
        if len(cars) != 2:
            continue
        a, b = cars
        diffs = []
        for compound in COMPOUNDS:
            if slopes[a][compound] and slopes[b][compound]:
                sa = sum(s * n for s, n in slopes[a][compound]) / sum(n for _, n in slopes[a][compound])
                sb = sum(s * n for s, n in slopes[b][compound]) / sum(n for _, n in slopes[b][compound])
                diffs.append(100 * (sa - sb))
        if diffs:
            d = statistics.mean(diffs) / 2
            out[a], out[b] = d, -d
    return out


def against_teammate(values, teams, race_id):
    """{driver: value against his team's average} for two-car teams with both values."""
    by = defaultdict(list)
    for d, v in values.items():
        by[teams[(race_id, d)]].append((d, v))
    return {d: v - statistics.mean(x for _, x in cars) for cars in by.values() if len(cars) == 2 for d, v in cars}


def lap_one(rows, results, race_id):
    """Each starter's grid slot and place after lap 1 (pit-lane starts and lap-1 retirements left out)."""
    after = {r["driver_id"]: int(r["position"]) for r in rows if r["lap"] == "1" and r["position"]}
    return {r["driver_id"]: (int(r["grid"]), after[r["driver_id"]]) for r in results
            if r["race_id"] == race_id and r["pit_lane_start"] == "False" and r["driver_id"] in after}


def traffic_fit(order, races, laps, series, last_season):
    """
    The traffic effects in Formula 1, fitted the NASCAR way (tools/engine_options.py) on the usable
    races through last_season: each clean lap against tire age, progress, the compound and a term for
    each gap band to the car ahead (split by whether it's slower or quicker on the race's pace) and to
    the car behind, within each driver in each race. Values in % of a lap.
    """
    bands = ((0.0, 0.25), (0.25, 0.5), (0.5, 1.0))
    X, Y, groups = [], [], []
    for rid in order:
        if int(races[rid]["season"]) > last_season or rid not in series["pace"]:
            continue
        pace = series["pace"][rid]
        rows = laps[rid]
        gap = gaps_ahead(rows)
        by_lap = defaultdict(dict)
        for r in rows:
            if r["position"]:
                by_lap[int(r["lap"])][int(r["position"])] = r
        clean = [r for r in rows if r["clean"] == "True" and r["driver_id"] in pace]
        median = statistics.median(float(r["seconds"]) for r in clean)
        n = int(races[rid]["laps"])
        for r in clean:
            lap, pos = int(r["lap"]), int(r["position"])
            ahead, behind = by_lap[lap].get(pos - 1), by_lap[lap].get(pos + 1)
            gap_ahead = gap.get((r["driver_id"], lap), 99.0)
            gap_behind = gap.get((behind["driver_id"], lap), 99.0) if behind else 99.0
            slower = bool(ahead) and pace.get(ahead["driver_id"], -1) > pace[r["driver_id"]]
            row = [int(r["tire_age"]), lap / n, float(r["compound"] == "SOFT"), float(r["compound"] == "HARD")]
            row += [float(slower and a <= gap_ahead < b) for a, b in bands]
            row += [float(not slower and a <= gap_ahead < b) for a, b in bands]
            row += [float(a <= gap_behind < b) for a, b in bands]
            X.append(row)
            Y.append(float(r["seconds"]) / median - 1)
            groups.append((rid, r["driver_id"]))
    X, Y = np.array(X), np.array(Y)
    index = {g: i for i, g in enumerate(sorted(set(groups)))}
    gi = np.array([index[g] for g in groups])
    def demean(v):
        sums = np.zeros((len(index),) + v.shape[1:])
        np.add.at(sums, gi, v)
        counts = np.bincount(gi, minlength=len(index)).reshape((-1,) + (1,) * (v.ndim - 1))
        return v - (sums / counts)[gi]
    with np.errstate(all="ignore"):
        beta, *_ = np.linalg.lstsq(demean(X), demean(Y), rcond=None)
        resid = demean(Y) - demean(X) @ beta
        se = np.sqrt(np.diag(resid.var() * np.linalg.inv(demean(X).T @ demean(X))))
    pct = lambda i: round(100 * float(beta[i]), 4)
    return {"laps": len(Y), "through": last_season, "follow_slower_pct": [pct(4 + i) for i in range(3)],
            "follow_faster_pct": [pct(7 + i) for i in range(3)], "car_behind_pct": [pct(10 + i) for i in range(3)],
            "se_pct": [round(100 * float(x), 4) for x in se[4:]]}


def passing_rows(rows, paces):
    """Each start's positions gained and lost per green lap, its pace and average running position."""
    by_car = defaultdict(dict)
    for r in rows:
        by_car[r["driver_id"]][int(r["lap"])] = r
    out = {}
    for driver, history in by_car.items():
        if driver not in paces:
            continue
        gained = lost = green = 0
        for lap, r in history.items():
            before = history.get(lap - 1)
            if not before or r["track"] != "green" or before["track"] != "green" or r["pit_in"] == "True" \
                    or r["pit_out"] == "True" or before["pit_in"] == "True" or not r["position"] or not before["position"]:
                continue
            change = int(before["position"]) - int(r["position"])
            green += 1
            gained += max(0, change)
            lost += max(0, -change)
        positions = [int(r["position"]) for r in history.values() if r["position"]]
        if green >= 10 and positions:
            out[driver] = {"laps": green, "gained": gained / green, "lost": lost / green, "pace": paces[driver],
                           "position": statistics.mean(positions)}
    return out


def adjust(starts):
    """Per start, gained and lost per green lap against a fit on pace and running position (positions²): {key: (gained, lost)}."""
    keys = list(starts)
    if len(keys) < 30:
        return {}
    x = np.array([[1.0, starts[k]["pace"], starts[k]["position"], starts[k]["position"] ** 2] for k in keys])
    w = np.sqrt([starts[k]["laps"] for k in keys])
    out = {}
    for col in ("gained", "lost"):
        y = np.array([starts[k][col] for k in keys])
        beta, *_ = np.linalg.lstsq(x * w[:, None], y * w, rcond=None)
        for i, k in enumerate(keys):
            out.setdefault(k, {})[col] = float(y[i] - x[i] @ beta)
    return {k: (v["gained"], -v["lost"]) for k, v in out.items()}


# --- rolling ratings -----------------------------------------------------------------------------

def rolling(series, order, tau, k=K):
    """
    series: {race_id: {driver: value}}. For each race, every driver's recency-weighted, shrunk
    mean of the races before it: {race_id: {driver: (rating, weight)}}.
    """
    position = {rid: i for i, rid in enumerate(order)}
    history = defaultdict(list)          # driver -> [(race index, value)]
    out = {}
    for rid in order:
        i = position[rid]
        ratings = {}
        for driver, values in history.items():
            weights = [math.exp(-(i - j) / tau) for j, _ in values]
            total = sum(weights)
            ratings[driver] = (sum(w * v for w, (_, v) in zip(weights, values)) / (total + k), total)
        out[rid] = ratings
        for driver, value in series.get(rid, {}).items():
            history[driver].append((i, value))
    return out


def team_ratings(team_series, order, races, m, beta):
    """
    For each race, each team's rating: this season's races before it, plus last season's pace times
    beta (normal or rules change) worth m pseudo-races. {race_id: {team: rating}}.
    """
    season_of = {rid: int(races[rid]["season"]) for rid in order}
    season_mean = defaultdict(lambda: defaultdict(list))
    for rid, teams in team_series.items():
        for team, pace in teams.items():
            season_mean[season_of[rid]][team].append(pace)
    season_mean = {s: {t: statistics.mean(v) for t, v in teams.items()} for s, teams in season_mean.items()}
    out, current = {}, defaultdict(list)
    last_season = None
    for rid in order:
        season = season_of[rid]
        if season != last_season:
            current = defaultdict(list)
            last_season = season
        b = beta["change"] if season in RULE_CHANGES else beta["normal"]
        prior = {t: b * p for t, p in season_mean.get(season - 1, {}).items()}
        teams = set(prior) | set(current) | set(team_series.get(rid, {}))
        out[rid] = {t: (m * prior.get(t, 0.0) + sum(current[t])) / (m + len(current[t])) for t in teams}
        for team, pace in team_series.get(rid, {}).items():
            current[team].append(pace)
    return out, season_mean


def carry_over(season_mean, pairs):
    """The regression (through zero) of a team's season pace on its last season's, over the season pairs."""
    xs, ys = [], []
    for a, b in pairs:
        for team, pace in season_mean.get(b, {}).items():
            if team in season_mean.get(a, {}):
                xs.append(season_mean[a][team])
                ys.append(pace)
    return sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs), len(xs)


def rmse(predicted, actual, order, season):
    """Root mean square error of a rolling rating against the race's own value, over a season's races (drivers rated)."""
    errors = [(predicted[rid][d][0] if isinstance(predicted[rid].get(d), tuple) else predicted[rid][d]) - v
              for rid in order if rid[:4] == str(season) for d, v in actual.get(rid, {}).items() if d in predicted[rid]]
    return math.sqrt(statistics.mean(e * e for e in errors)) if errors else float("nan"), len(errors)


def reliability(series, order, season, regulars, against=None):
    """Split-half (odd and even races of the season) correlation across regulars, and the correlation with `against`."""
    ids = [rid for rid in order if rid[:4] == str(season) and rid in series]
    halves = [defaultdict(list), defaultdict(list)]
    for i, rid in enumerate(ids):
        for d, v in series[rid].items():
            halves[i % 2][d].append(v)
    both = [d for d in regulars if len(halves[0][d]) >= 4 and len(halves[1][d]) >= 4]
    if len(both) < 8:
        return None
    a = [statistics.mean(halves[0][d]) for d in both]
    b = [statistics.mean(halves[1][d]) for d in both]
    out = {"drivers": len(both), "split_half_r": round(float(np.corrcoef(a, b)[0, 1]), 3)}
    if against:
        season_mean = lambda s: {d: statistics.mean(s[rid][d] for rid in ids if d in s.get(rid, {})) for d in both
                                 if any(d in s.get(rid, {}) for rid in ids)}
        mine, theirs = season_mean(series), season_mean(against)
        common = [d for d in both if d in mine and d in theirs]
        out["r_with_pace"] = round(float(np.corrcoef([mine[d] for d in common], [theirs[d] for d in common])[0, 1]), 3)
    return out


STATE_LAPS = {}


def year_to_year(series, order, drivers, names, last):
    """Each regular's season average against his next season's, for each pair of seasons through `last`."""
    regs = defaultdict(set)
    for x in drivers:
        if x["regular"] == "True":
            regs[int(x["season"])].add(x["driver_id"])
    def means(name, season):
        vals = defaultdict(list)
        for rid in order:
            if rid[:4] == str(season) and rid in series[name]:
                for d, v in series[name][rid].items():
                    vals[d].append(v)
        return {d: statistics.mean(v) for d, v in vals.items() if len(v) >= 8}
    out = {}
    for name in names:
        pairs = {}
        for a in range(2021, last):
            ma, mb = means(name, a), means(name, a + 1)
            both = [d for d in ma if d in mb and d in regs[a] and d in regs[a + 1]]
            if len(both) >= 8:
                pairs[f"{a}->{a + 1}"] = round(float(np.corrcoef([ma[d] for d in both], [mb[d] for d in both])[0, 1]), 3)
        out[name] = pairs
    return out


def build():
    """Every race's measures: (races, order, teams, series) where series holds per-race {driver: value} by measure."""
    races, order, results, laps, quali, teams = load()
    series = {k: {} for k in ("pace", "team", "gap", "quali", "tire", "passing", "defending", "consistency", "starts")}
    starts_raw = defaultdict(dict)
    effects = {}
    starts_by_season = defaultdict(dict)
    for rid in order:
        race = races[rid]
        q = quali_gaps(quali.get(rid, []), teams, rid)
        if q:
            series["quali"][rid] = q
        for d, (grid, place) in lap_one(laps[rid], results, rid).items():
            starts_raw[race["season"]][(rid, d)] = (grid, place)
        if race["usable"] != "True":
            continue
        fit = race_pace(race, laps[rid])
        if not fit:
            continue
        paces, effects[rid], spread = fit
        series["pace"][rid] = paces
        c = against_teammate(spread, teams, rid)
        if c:
            series["consistency"][rid] = {d: 100 * v for d, v in c.items()}
        series["team"][rid], series["gap"][rid] = team_split(paces, teams, rid)
        t = tire_gaps(laps[rid], teams, rid)
        if t:
            series["tire"][rid] = t
        for d, row in passing_rows(laps[rid], paces).items():
            starts_by_season[race["season"]][(rid, d)] = row
    # starts: places gained on lap 1 against what the grid slot gives (a fit in each season: slot and slot squared)
    for season, starts in starts_raw.items():
        keys = list(starts)
        x = np.array([[1.0, g, g * g] for g, _ in (starts[k] for k in keys)])
        y = np.array([g - p for g, p in (starts[k] for k in keys)], dtype=float)
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        for i, (rid, d) in enumerate(keys):
            series["starts"].setdefault(rid, {})[d] = float(y[i] - x[i] @ beta)
    for season, starts in starts_by_season.items():
        for (rid, d), (g, l) in adjust(starts).items():
            series["passing"].setdefault(rid, {})[d] = g
            series["defending"].setdefault(rid, {})[d] = l
    STATE_LAPS["laps"] = laps
    return races, order, teams, series, effects


def tune(series, order, races):
    """M for teams, TAU for each driver measure, on 2025: {name: (best, table)}."""
    out = {}
    # the carry-over from one season to the next, normal years and the 2022 rules change
    _, season_mean = team_ratings(series["team"], order, races, 1, {"normal": 1, "change": 1})
    normal, n_normal = carry_over(season_mean, [(2022, 2023), (2023, 2024), (2024, 2025)])
    change, n_change = carry_over(season_mean, [(2021, 2022)])
    beta = {"normal": round(normal, 3), "change": round(change, 3)}
    table = {}
    for m in MS:
        teams_rolling, _ = team_ratings(series["team"], order, races, m, beta)
        table[m] = rmse(teams_rolling, series["team"], order, TUNE)
    best_m = min(table, key=lambda m: table[m][0])
    out["team"] = {"beta": beta, "pairs": {"normal": n_normal, "change": n_change}, "m": best_m,
                   "rmse_by_m": {str(m): round(100 * v[0], 4) for m, v in table.items()}}
    for name in ("gap", "quali", "tire", "passing", "defending"):
        table = {tau: rmse(rolling(series[name], order, tau), series[name], order, TUNE) for tau in TAUS}
        best = min(table, key=lambda t: table[t][0])
        out[name] = {"tau": best, "rmse_by_tau": {("none" if t >= 1e9 else str(t)): round(v[0], 5) for t, v in table.items()},
                     "races_scored": table[best][1]}
    return out


def main():
    races, order, teams, series, effects = build()
    tuned = tune(series, order, races)
    drivers = read("drivers.csv")
    report = {"races_with_pace": len(series["pace"]), "tuning": tuned, "reliability": {}}
    eff = defaultdict(list)
    for rid, e in effects.items():
        for k, v in e.items():
            eff[(races[rid]["season"], k)].append(v)
    report["pace_effects_median_pct"] = {f"{s} {k}": round(100 * statistics.median(v) * (10 if k == "tire_age" else 1), 3)
                                         for (s, k), v in sorted(eff.items())}
    report["traffic"] = traffic_fit(order, races, STATE_LAPS["laps"], series, 2025)
    report["year_to_year"] = year_to_year(series, order, drivers, ("gap", "quali", "tire", "passing", "defending", "starts", "consistency"), 2025)
    for season in (2024, 2025):
        regs = {d["driver_id"] for d in drivers if d["season"] == str(season) and d["regular"] == "True"}
        block = {}
        for name in ("gap", "quali", "tire", "passing", "defending", "starts", "consistency"):
            block[name] = reliability(series[name], order, season, regs, None if name == "gap" else series["gap"])
        report["reliability"][season] = block
    # each driver's ratings after the last race, for the app (and the backtest's season-start view)
    taus = {name: tuned[name]["tau"] for name in ("gap", "quali", "tire", "passing", "defending")}
    final = order + ["999999"]
    rolled = {name: rolling(series[name], final, taus[name])["999999"] for name in taus}
    teams_now, _ = team_ratings(series["team"], final, {**races, "999999": {"season": races[order[-1]]["season"]}},
                                tuned["team"]["m"], tuned["team"]["beta"])
    latest = {}
    for rid in order:
        for (r, d), t in teams.items():
            if r == rid:
                latest[d] = t
    rows = []
    for d in sorted(latest):
        team = latest[d]
        row = {"driver_id": d, "team": team, "team_pace_pct": round(100 * teams_now["999999"].get(team, 0.0), 4)}
        for name in taus:
            value, weight = rolled[name].get(d, (0.0, 0.0))
            row[name] = round((100 if name in ("gap", "quali") else 1) * value, 5)
            row[f"{name}_weight"] = round(weight, 2)
        row["pace_pct"] = round(row["team_pace_pct"] + row["gap"], 4)
        rows.append(row)
    with open(os.path.join(DATA, "ratings_now.csv"), "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with open(os.path.join(DATA, "derivation_report.json"), "w", encoding="utf-8") as file:
        json.dump(report, file, indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    sys.exit(main())
