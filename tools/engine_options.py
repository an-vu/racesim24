""" Options for RS24's race engine, tried in the NASCAR backtest before any goes into the app.

Each option patches one Race in the backtest (tools/backtest_nascar.py); the app's engine
(backend/) doesn't change until an option is chosen. The numbers the options use are measured
from the tuning season (2025) by measure(), from the cleaned tables in datasets/nascar.

An option is a dict of settings (missing keys: the engine as it is):

  dnf             "crash_retires": the engine's crash (about 2% a lap), and the crashed car
                  retires with one chance, the same at every track (set so crash retirements
                  match the season's), plus mechanical failures;
                  "wrecks": by track type, wrecks and other cautions at the season's rates
                  per green lap; a wreck collects the car and the cars right behind it, as
                  many as race control named in the season's wrecks; each car in it retires
                  with the chance that matches the season's crash retirements, the rest drop to
                  the back; a spin drops one car to the back; mechanical failures retire cars
                  without a caution
  caution_length  "data": each caution's laps behind the pace car drawn from the season's,
                  by track type, stage breaks and other cautions apart
  traffic         "measured": a follower loses time only behind a slower car, by the gap, as
                  measured (the "follow_slower" terms); "measured_all": that, plus the measured
                  gain behind a faster car and with a car close behind; "measured_defender":
                  "measured" plus the same cost to the car ahead (a defender cost the data
                  doesn't show); "measured_skill": "measured", scaled by the engine's own
                  passing, defending and push edge the way its dirty air is (SKILL_MIDDLE is
                  the field's middle), so those ratings still count; "none": no traffic effect
  noise           a share of the measured lap-to-lap noise (1.0: all of it), as an AR(1)
                  process with the measured lag-1 correlation, on green laps; or a share for
                  each track type ({"oval": ..., "road": ..., "superspeedway": ...}), where
                  superspeedways share the oval's measured noise (there's no pace model there)
  push            "balanced": the push levels' pace set at each track so all five levels
                  take the same time over the race on evenly spread stops; "risk": the chance
                  of being the car that wrecks or spins rises with the push level (RISK);
                  "balanced_risk": both
  road            "shrunk" (the ratings as derived), "oval" (no road rating: the oval pace on
                  road courses) or "rolling" (the road rating also takes the season's road
                  races run before the race); the backtest reads this one
"""

import csv
import math
import os
import random
import statistics
import types
from collections import Counter, defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "datasets", "nascar")

CRASH = {"Accident", "DVP"}       # finishing statuses that are crash retirements (DVP: damaged vehicle policy)
ENGINE_CRASH = 21 / 1001          # the engine's crash chance a lap (CRASH_CHANCE_IN_1000 = 20, rolled 0-1000)
GAP_BANDS = ((0.0, 0.25), (0.25, 0.5), (0.5, 1.0))   # real seconds to the car ahead (or behind)
RISK = {1: 0.6, 2: 0.8, 3: 1.0, 4: 1.25, 5: 1.5}    # "risk": the chance of being the car in a wreck or spin, by push level
KINDS = ("oval", "road", "superspeedway")
SKILL_MIDDLE = 0.5 - 0.02 * (21.0 - 13.0)            # the engine's most dirty air for the field's middle (passing 21, defending -13)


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


# --- the patches ---------------------------------------------------------------------------

def standings(race):
    return sorted(race.cars, key=lambda car: car.total_race_time)


def retire(race, car, lap, why):
    """Takes a car out of the race: it's classified behind the running cars, by the laps it ran."""
    race.cars.remove(car)
    race.retired.append({"car": car, "laps": lap, "cause": why})


def to_the_back(race, cars):
    """Cars that wrecked or spun and carry on: to the back of the field, in their order."""
    others = [car.total_race_time for car in race.cars if car not in cars]
    last = max(others, default=0.0)
    for i, car in enumerate(cars, start=1):
        car.total_race_time = last + i


def caution(race, lap, laps, car=None):
    """Brings out the caution for `laps` laps behind the pace car (or keeps it out that long)."""
    already = race.safety_car > 0
    race.safety_car = max(race.safety_car, laps)
    race.set_caution(True)
    if not already:
        race.control(lap, "CAUTION", "sc_out", car)


def weighted_pick(cars, rng, risk):
    if not risk:
        return rng.choice(cars)
    return rng.choices(cars, weights=[RISK.get(car.push_tire, 1.0) for car in cars])[0]


def install(race, settings, params, kind):
    """Patches one Race with the settings. race.retired collects the cars that retire."""
    race.retired = []
    p = params[kind]
    rng = random   # the backtest seeds the module's generator for every run
    risk = settings.get("push") in ("risk", "balanced_risk")
    lengths = settings.get("caution_length") == "data"
    other_length = (lambda: rng.choice(p["other_lengths"])) if lengths else (lambda: rng.randint(3, 5))

    if lengths:
        end_stage = race.end_stage
        def staged(self, lap):
            before = self.safety_car
            end_stage(lap)
            self.safety_car = max(before, rng.choice(p["stage_lengths"]))
        race.end_stage = types.MethodType(staged, race)
        deploy = race.deploy_safety_car
        def deploy_for(self, lap, car):
            deploy(lap, car)
            self.safety_car = max(self.safety_car, other_length())
        race.deploy_safety_car = types.MethodType(deploy_for, race)

    dnf = settings.get("dnf")
    if dnf == "crash_retires":
        a = params["all"]
        def crash_retires(self, lap=None):
            lap = self.lap if lap is None else lap
            for car in list(self.cars):
                if rng.random() < a["mechanical_per_car_lap"]:
                    retire(self, car, lap, "mechanical")
            if not self.cars or rng.random() >= ENGINE_CRASH * self.weather.crash:
                return
            car = weighted_pick(self.cars, rng, risk)
            self.log_event(lap, f"{car.name} crashed", "crash", car)
            self.deploy_safety_car(lap, car)
            if rng.random() < a["crash_retire_per_engine_crash"]:
                retire(self, car, lap, "crash")
            else:
                to_the_back(self, [car])
        race.maybe_crash = types.MethodType(crash_retires, race)
    elif dnf == "wrecks":
        def wrecks(self, lap=None):
            lap = self.lap if lap is None else lap
            for car in list(self.cars):
                if rng.random() < p["mechanical_per_car_lap"]:
                    retire(self, car, lap, "mechanical")
            if self.safety_car > 0 or len(self.cars) < 2:
                return
            roll = rng.random() / self.weather.crash
            if roll < p["wreck_per_green_lap"]:
                order = standings(self)
                first = weighted_pick(order, rng, risk)
                size = rng.choice(p["wreck_sizes"])
                start = order.index(first)
                involved = order[start:start + size]
                self.log_event(lap, f"{first.name} crashed", "crash", first)
                caution(self, lap, other_length(), first)
                staying = []
                for car in involved:
                    if rng.random() < p["retire_in_wreck"]:
                        retire(self, car, lap, "crash")
                    else:
                        staying.append(car)
                to_the_back(self, staying)
            elif roll < p["wreck_per_green_lap"] + p["other_per_green_lap"]:
                spun = None
                if rng.random() < p["spin_share"]:
                    spun = weighted_pick(standings(self), rng, risk)
                    to_the_back(self, [spun])
                caution(self, lap, other_length(), spun)
        race.maybe_crash = types.MethodType(wrecks, race)

    traffic = settings.get("traffic")
    if traffic:
        fit = p["traffic"]
        scale = race.scale
        def band(gap):
            for i, (a, b) in enumerate(GAP_BANDS):
                if a <= gap < b:
                    return i
            return None
        def traffic_effects(self, force_dirty_air=False):
            order = standings(self)
            delta = defaultdict(float)
            if traffic != "none":
                for ahead, car in zip(order, order[1:]):
                    i = band((car.total_race_time - ahead.total_race_time) * scale)
                    if i is None:
                        continue
                    slower = ahead.fast_lap_time > car.fast_lap_time
                    lap = car.current_laptime_standing
                    if slower:
                        cost = max(0.0, fit["follow_slower_pct"][i]) / 100 * lap
                        if traffic == "measured_skill":
                            cost *= self.max_dirty_air(car, ahead) / SKILL_MIDDLE
                        delta[car] += cost
                        if traffic == "measured_defender":
                            delta[ahead] += cost
                    if traffic == "measured_all":
                        if not slower:
                            delta[car] += fit["follow_faster_pct"][i] / 100 * lap
                        delta[ahead] += fit["car_behind_pct"][i] / 100 * ahead.current_laptime_standing
            for car, seconds in delta.items():
                car.update_time_for_dirty_air(seconds)
        race.calc_dirty_air = types.MethodType(traffic_effects, race)

    share = settings.get("noise", 0)
    if isinstance(share, dict):
        share = share.get(kind, 0)
    if share:
        sd = share * p["traffic"]["noise_sd_pct"] / 100
        rho = p["traffic"]["noise_lag1"]
        innovation = sd * math.sqrt(1 - rho * rho)
        advance = race.advance_lap
        def noisy(self):
            caution_lap = self.safety_car > 0
            advance()
            if caution_lap:
                return
            for car in self.cars:
                state = getattr(car, "_lap_noise", None)
                state = rng.gauss(0, sd) if state is None else rho * state + rng.gauss(0, innovation)
                car._lap_noise = state
                extra = state * car.current_laptime_standing
                car.total_race_time += extra
                car.last_lap_time += extra
        race.advance_lap = types.MethodType(noisy, race)


def balanced_ladder(levels, race_rules, laps, worn, fuel_threshold):
    """
    The push levels' pace for one race so all five take the same time over it, each on its own
    evenly spread stops (tires or fuel, whichever runs out first), against push 3's. Returns
    {level: pace in engine seconds a lap}.
    """
    tf, fuel_lap, pit = race_rules["tire_factor"], race_rules["fuel_per_lap"], race_rules["pit_time"]
    fuel_laps = math.floor((100 - fuel_threshold) / fuel_lap) if race_rules.get("refuel", True) else laps
    def cost(level):
        tire_laps = math.floor((100 - worn) / (levels[level].wear * tf))
        stint = max(1, min(tire_laps, fuel_laps))
        stints = math.ceil(laps / stint)
        each = [laps // stints + (1 if i < laps % stints else 0) for i in range(stints)]
        falloff = levels[level].falloff * tf
        return sum(falloff * s * (s + 1) / 2 for s in each) + (stints - 1) * pit
    base = cost(3)
    return {level: (base - cost(level)) / laps for level in levels}
