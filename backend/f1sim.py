""" The Formula 1 model: the race engine's options for a Grand Prix, measured from real races.

The backtest (tools/backtest_f1.py) runs real Grands Prix with them, and the app's Formula 1
mode races with them (backend/f1_2026.json, below). The numbers come from datasets/f1, rolled
forward race by race (each race uses only the races before it).

  rates  {"sc": safety cars per green lap, "vsc": virtual safety cars per green lap,
          "sc_lengths": [laps], "vsc_lengths": [laps], "dnf": retirements per car per lap,
          "crash_share": the share of retirements that are crashes}

- Safety car: the engine's own (the field closes up behind it, stops cost less), for a length
  drawn from the real ones.
- Virtual safety car: every car slows by the same amount for the length drawn, so the gaps
  stay as they are; stops cost less, as under the safety car.
- Retirements: each car can retire on any lap at the rolled-forward rate; a crash share of them
  are crashes, the rest mechanical. They're independent of the safety cars, whose rates are
  measured on their own.
"""

import json
import os
import random
import types

from backend.cup import falloff_for, retire


def install(race, rates):
    """Patches one Race with the rates. race.retired collects the cars that retire."""
    race.retired = []
    race.neutral = None                                   # "sc" or "vsc" while one is out
    rng = random

    squeeze = race.squeeze_field
    def squeeze_unless_virtual(self):
        if self.neutral != "vsc":                         # a virtual safety car keeps the gaps
            squeeze()
    race.squeeze_field = types.MethodType(squeeze_unless_virtual, race)

    count_down = race.count_down_safety_car
    def count_down_and_clear(self, lap):
        if self.neutral == "vsc":
            # race control's words for a virtual one: it ends, then the track is green
            self.safety_car -= 1
            if self.safety_car == 1:
                self.control(lap, "VIRTUAL SAFETY CAR ENDING", "sc_in")
            elif self.safety_car == 0:
                self.set_caution(False)
                self.control(lap, "TRACK CLEAR · GREEN FLAG", "green")
        else:
            count_down(lap)
        if self.safety_car <= 0:
            self.neutral = None
    race.count_down_safety_car = types.MethodType(count_down_and_clear, race)

    def neutralize(self, lap, kind, laps, car=None):
        self.neutral = kind
        self.safety_car = max(self.safety_car, laps)
        self.set_caution(True)
        self.control(lap, "SAFETY CAR DEPLOYED" if kind == "sc" else "VIRTUAL SAFETY CAR DEPLOYED", "sc_out", car)

    def incidents(self, lap=None):
        lap = self.lap if lap is None else lap
        for car in list(self.cars):
            if rng.random() < rates["dnf"]:
                retire(self, car, lap, "crash" if rng.random() < rates["crash_share"] else "mechanical")
        if self.safety_car > 0 or len(self.cars) < 2:
            return
        roll = rng.random()
        if roll < rates["sc"]:
            neutralize(self, lap, "sc", rng.choice(rates["sc_lengths"]))
        elif roll < rates["sc"] + rates["vsc"]:
            neutralize(self, lap, "vsc", rng.choice(rates["vsc_lengths"]))
    race.maybe_crash = types.MethodType(incidents, race)


def uninstall(race):
    """Takes the patches off a Race again (the app's one race goes on to other modes)."""
    for name in ("squeeze_field", "count_down_safety_car", "maybe_crash"):
        race.__dict__.pop(name, None)
    race.neutral = None


# --- the app's Formula 1 mode -----------------------------------------------------------------
#
# backend/f1_2026.json (tools/build_f1_model.py): the field of the last Grand Prix with each
# driver's race pace and one-lap pace after it, the middle of the field, form on the day, the
# tire rate, each circuit's pit loss, the safety car and retirement rates, the qualifying
# spread, and a 2026 card for every driver.

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1_2026.json")
GRID_GAP = 0.2                    # engine seconds between grid slots


def _load():
    try:
        with open(MODEL_PATH, encoding="utf-8") as file:
            return json.load(file)
    except OSError:
        return None


MODEL = _load()
ROSTER = {driver["name"]: driver for driver in (MODEL or {}).get("drivers", [])}


def numbers_of(driver):
    """A roster driver's (base lap, passing, defending) for the engine."""
    return driver["lap"], driver["engine_passing"], driver["engine_defending"]


def middle():
    """The middle of the 2026 field: the players' car unless they drive as a real driver."""
    m = MODEL["middle"]
    return m["lap"], m["passing"], m["defending"]


def draw_field(count, taken_numbers=(), skip=()):
    """
    The AI drivers for a Grand Prix: `count` of the last race's field, drawn at random, none
    whose number a player has or who a player drives as. Each: (name, number, base lap, passing, defending).
    """
    free = [d for d in MODEL["drivers"] if d["number"] not in set(taken_numbers) and d["name"] not in set(skip)]
    return [(d["name"], d["number"], *numbers_of(d)) for d in random.sample(free, min(count, len(free)))]


def form_on_the_day(lap):
    """An AI driver's base lap on race day: his rating plus a draw from the measured form."""
    return lap * (1 + random.gauss(0, MODEL["form_sd_pct"] / 100))


def add_rules(race_rules, track_id, scale):
    """The model's rules on top of the mode's: the circuit's measured pit loss and the tires' measured loss of pace."""
    race_rules = dict(race_rules)
    pit = MODEL["pit_loss_s"].get(track_id, MODEL["pit_loss_field_s"]) / scale
    share = race_rules["sc_pit_time"] / race_rules["pit_time"], race_rules["penalty_time"] / race_rules["pit_time"]
    race_rules.update(pit_time=pit, sc_pit_time=pit * share[0], penalty_time=pit * share[1])
    race_rules["falloff_factor"] = falloff_for(MODEL["tire_pct_per_10_laps"], race_rules["tire_factor"])
    return race_rules


def one_lap_shift(car):
    """How much quicker (less) or slower over one lap than in the race a car is, as a share of a lap: his qualifying gap against his race gap."""
    driver = ROSTER.get(getattr(car, "drive_as", None) or car.name)
    m = MODEL["middle"]
    return ((driver["one_lap_pct"] - driver["pace_pct"]) if driver else (m["one_lap_pct"] - m["pace_pct"])) / 100


def qualify(race):
    """
    Sets the grid by qualifying: each car's lap that day, moved by its one-lap gap against its
    race gap, plus the measured qualifying spread; quickest first, GRID_GAP apart.
    """
    sd = MODEL["qualifying"]["qualifying_sd_pct"] / 100
    times = {car: car.fast_lap_time * (1 + one_lap_shift(car)) * (1 + random.gauss(0, sd)) for car in race.cars}
    for slot, car in enumerate(sorted(race.cars, key=times.get)):
        car.total_race_time = GRID_GAP * slot
        car.last_race_time = car.total_race_time


def install_model(race):
    """The 2026 rates on the app's race: safety cars, virtual safety cars and retirements."""
    install(race, MODEL["rates"])
