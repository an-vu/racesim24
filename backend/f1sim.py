""" The Formula 1 model: the race engine's options for a Grand Prix, measured from real races.

The backtest (tools/backtest_f1.py) runs real Grands Prix with them; the app's Formula 1 mode
will race with the ones chosen. The numbers come from datasets/f1, rolled forward race by race
(each race uses only the races before it).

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

import random
import types

from backend.cup import retire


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
