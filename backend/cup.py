""" The NASCAR Cup model: the race engine's options for a Cup race, measured from real seasons.

The backtest (tools/backtest_nascar.py) tries them on real races and the app's NASCAR mode
races with the ones chosen. The numbers they use are measured from a season's cleaned tables
(datasets/nascar) by tools/engine_options.py.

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
  skill           with measured traffic: passing and defending as time, within SKILL_GAP of
                  the car ahead: the follower gains this share of a lap (in %) for each
                  standard deviation its passing is above the defending of the car ahead
  noise           a share of the measured lap-to-lap noise (1.0: all of it), as an AR(1)
                  process with the measured lag-1 correlation, on green laps; or a share for
                  each track type ({"oval": ..., "road": ..., "superspeedway": ...}), where
                  superspeedways share the oval's measured noise (there's no pace model there)
  noise_lag1      the noise's lag-1 correlation instead of the measured one (0: a fresh draw
                  every lap)
  push            "balanced": the push levels' pace set at each track so all five levels
                  take the same time over the race on evenly spread stops; "risk": the chance
                  of being the car that wrecks or spins rises with the push level (RISK);
                  "balanced_risk": both
  road            "shrunk" (the ratings as derived), "oval" (no road rating: the oval pace on
                  road courses) or "rolling" (the road rating also takes the season's road
                  races run before the race); the backtest reads this one
  tire            a season: the tires lose that season's measured pace with age, by track type
                  (falloff_for); the backtest reads this one
"""

import json
import math
import os
import random
import types
from collections import defaultdict

from backend.car import PUSH_LEVELS
from backend.modes import ENGINE_LAP

ENGINE_CRASH = 21 / 1001          # the engine's crash chance a lap (CRASH_CHANCE_IN_1000 = 20, rolled 0-1000)
GAP_BANDS = ((0.0, 0.25), (0.25, 0.5), (0.5, 1.0))   # real seconds to the car ahead (or behind)
RISK = {1: 0.6, 2: 0.8, 3: 1.0, 4: 1.25, 5: 1.5}    # "risk": the chance of being the car in a wreck or spin, by push level
KINDS = ("oval", "road", "superspeedway")
PASSING = (21.0, 2.5)             # the engine's passing: the field's middle, and its spread for one standard deviation
DEFENDING = (-13.0, 2.0)          # the engine's defending (more negative is harder to pass)
SKILL_MIDDLE = 0.5 - 0.02 * (PASSING[0] + DEFENDING[0])   # the engine's most dirty air for the field's middle
SKILL_GAP = 1.0                   # real seconds: closer than this, passing and defending count ("skill")


def passing_z(car):
    """A car's passing in standard deviations of the field (more is better)."""
    return (car.passing - PASSING[0]) / PASSING[1]


def defending_z(car):
    """A car's defending in standard deviations of the field (more is better: harder to pass)."""
    return (DEFENDING[0] - car.defending) / DEFENDING[1]


def standings(race):
    return sorted(race.cars, key=lambda car: car.total_race_time)


def retire(race, car, lap, why):
    """Takes a car out of the race: it's classified behind the running cars, by the laps it ran."""
    if len(race.cars) <= 1:
        return               # the last car running stays in: a race always has someone to take the flag
    race.cars.remove(car)
    race.retired.append({"car": car, "laps": lap, "cause": why})
    if hasattr(race, "on_retire"):
        race.on_retire(car, lap, why)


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
    skill = settings.get("skill", 0) / 100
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
                    if skill:      # within SKILL_GAP (the last band ends there)
                        delta[car] -= skill * (passing_z(car) - defending_z(ahead)) * lap
            for car, seconds in delta.items():
                car.update_time_for_dirty_air(seconds)
        race.calc_dirty_air = types.MethodType(traffic_effects, race)

    share = settings.get("noise", 0)
    if isinstance(share, dict):
        share = share.get(kind, 0)
    if share:
        sd = share * p["traffic"]["noise_sd_pct"] / 100
        rho = settings.get("noise_lag1", p["traffic"]["noise_lag1"])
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


def uninstall(race):
    """Takes the options off a Race again (the app's one race goes on to other modes)."""
    for name in ("end_stage", "deploy_safety_car", "maybe_crash", "calc_dirty_air", "advance_lap"):
        race.__dict__.pop(name, None)
    race.retired = []


def falloff_for(rate_pct_per_10_laps, tire_factor):
    """
    The falloff factor (race rules) that makes push 3's tires lose this much pace with age:
    % of a lap per 10 laps on the same tires.
    """
    return rate_pct_per_10_laps / 100 / 10 * ENGINE_LAP / (PUSH_LEVELS[3].falloff * tire_factor)


def balanced_ladder(levels, race_rules, laps, worn, fuel_threshold):
    """
    The push levels' pace for one race so all five take the same time over it, each on its own
    evenly spread stops (tires or fuel, whichever runs out first), against push 3's. Returns
    {level: pace in engine seconds a lap}.
    """
    tf, fuel_lap, pit = race_rules["tire_factor"], race_rules["fuel_per_lap"], race_rules["pit_time"]
    ff = race_rules.get("falloff_factor", 1.0)
    fuel_laps = math.floor((100 - fuel_threshold) / fuel_lap) if race_rules.get("refuel", True) else laps
    def cost(level):
        tire_laps = math.floor((100 - worn) / (levels[level].wear * tf))
        stint = max(1, min(tire_laps, fuel_laps))
        stints = math.ceil(laps / stint)
        each = [laps // stints + (1 if i < laps % stints else 0) for i in range(stints)]
        falloff = levels[level].falloff * tf * ff
        return sum(falloff * s * (s + 1) / 2 for s in each) + (stints - 1) * pit
    base = cost(3)
    return {level: (base - cost(level)) / laps for level in levels}


def ladder_levels(race_rules, laps, worn, fuel_threshold=5):
    """The push levels for one race on the balanced ladder (race rules' "push_levels")."""
    ladder = balanced_ladder(PUSH_LEVELS, race_rules, laps, worn, fuel_threshold)
    return {level: PUSH_LEVELS[level]._replace(pace=PUSH_LEVELS[3].pace + pace) for level, pace in ladder.items()}


# --- the app's NASCAR mode ------------------------------------------------------------------
#
# backend/cup_2026.json (tools/build_cup_model.py): the 2026 roster with each driver's ratings
# and the engine's numbers for them, the middle of the field, form on the day, the tire rate,
# the qualifying spread, the options' numbers measured on 2026, and the options chosen.

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cup_2026.json")
GRID_GAP = 0.2                    # engine seconds between grid slots
TRACK_KIND = {"daytona": "superspeedway", "cota": "road"}   # the app's Cup tracks that aren't ovals


def _load():
    try:
        with open(MODEL_PATH, encoding="utf-8") as file:
            return json.load(file)
    except OSError:
        return None


MODEL = _load()
ROSTER = {driver["name"]: driver for driver in (MODEL or {}).get("drivers", [])}


def kind_of(track):
    """A track as the Cup data types it: "oval", "road" or "superspeedway"."""
    return TRACK_KIND.get(track["id"], "oval" if track.get("series") == "Oval" else "road")


def numbers_of(driver, kind):
    """A roster driver's (base lap, passing, defending) for the engine at this kind of track."""
    return driver["road_lap"] if kind == "road" else driver["lap"], driver["engine_passing"], driver["engine_defending"]


def middle(kind):
    """The middle of the 2026 field: the players' car."""
    m = MODEL["middle"]
    return m["road_lap"] if kind == "road" else m["lap"], m["passing"], m["defending"]


def draw_field(count, kind, taken_numbers=()):
    """
    The AI drivers for a race: `count` of the 2026 regulars, drawn at random, none whose number
    a player has. Each: (name, number, base lap, passing, defending).
    """
    free = [d for d in MODEL["drivers"] if d["number"] not in set(taken_numbers)]
    return [(d["name"], d["number"], *numbers_of(d, kind)) for d in random.sample(free, min(count, len(free)))]


def form_on_the_day(lap):
    """An AI driver's base lap on race day: his rating plus a draw from the measured form."""
    return lap * (1 + random.gauss(0, MODEL["form_sd_pct"] / 100))


def add_rules(race_rules, kind, laps, worn):
    """The Cup model's rules on top of the mode's: the tires' measured loss of pace, and the push ladder if it's chosen."""
    race_rules = dict(race_rules)
    race_rules["falloff_factor"] = falloff_for(MODEL["tire_pct_per_10_laps"][kind], race_rules["tire_factor"])
    if MODEL["settings"].get("push") in ("balanced", "balanced_risk"):
        race_rules["push_levels"] = ladder_levels(race_rules, laps, worn)
    return race_rules


def qualify(race):
    """
    Sets the grid by qualifying: each car's lap that day plus the measured qualifying spread,
    quickest first, GRID_GAP apart.
    """
    sd = MODEL["qualifying"]["qualifying_sd_pct"] / 100
    times = {car: car.fast_lap_time * (1 + random.gauss(0, sd)) for car in race.cars}
    for slot, car in enumerate(sorted(race.cars, key=times.get)):
        car.total_race_time = GRID_GAP * slot
        car.last_race_time = car.total_race_time


def install_model(race, kind):
    """The chosen options on the app's race, with the 2026 numbers."""
    install(race, MODEL["settings"], MODEL["params"], kind)
