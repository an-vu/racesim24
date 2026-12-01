""" Module providing the Car class """

import math
import random
from collections import namedtuple
from backend.weather import CALM, PACE_SPREAD

# What each push level does to a car, every lap:
#   falloff: seconds added to the lap time per lap on the same tires (worn tires get slower)
#   wear:    tire life lost per lap, in percent
#   pace:    seconds added to (or taken off) every lap
# Tuned so every level is competitive, each with its own pit rhythm:
# push 1 makes 4 stops in a race and push 5 makes 8, and all five finish within a few seconds
# of each other when the stops are spread evenly.
PushLevel = namedtuple("PushLevel", ["falloff", "wear", "pace"])
PUSH_LEVELS = {
    1: PushLevel(falloff=0.020, wear=1.55, pace=0.25),
    2: PushLevel(falloff=0.023, wear=1.85, pace=0.15),
    3: PushLevel(falloff=0.026, wear=2.20, pace=0.00),
    4: PushLevel(falloff=0.030, wear=2.65, pace=-0.15),
    5: PushLevel(falloff=0.034, wear=3.20, pace=-0.32),
}
FUEL_PER_LAP = 1.6
PIT_STOP_TIME = 40
FORCED_PIT_PENALTY = 80

# Behind the safety car every lap is slow and the tires barely wear, and a pit stop costs
# less because everyone else is going slowly too
SC_LAP_LOSS = 9.0
SC_WEAR = 0.45
SC_PIT_TIME = 24

# Formula 1's tire compounds against the medium: seconds a lap (engine seconds, so about
# half a second a lap at Monza), how fast they wear, and how fast they lose pace as they wear
Compound = namedtuple("Compound", ["name", "pace", "wear", "falloff"])
COMPOUNDS = {
    "S": Compound("Soft", pace=-0.18, wear=1.65, falloff=1.5),
    "M": Compound("Medium", pace=0.0, wear=1.0, falloff=1.0),
    "H": Compound("Hard", pace=0.15, wear=0.68, falloff=0.7),
}
WORN = 10   # percent of tire left at which a car stops for new ones

# Wet and dry tires: the surfaces that want each (backend/weather.py), and what the wrong ones cost
WET_SURFACES = ("Wet", "Flooded", "Snowy", "Icy")
DRY_SURFACES = ("Dry", "Scorching")
DRY_ON_WET = 1.5          # dry tires on a wet track: this many seconds a lap for each second the weather costs everyone,
DRY_ON_WET_LEAST = 2.0    # and never less than this
WET_ON_DRY = 1.2          # wet tires on a dry track: seconds a lap,
WET_ON_DRY_WEAR = 1.8     # and they wear this much faster

class Car:
    """
    Car class representing a race car with attributes related to its performance, tire life, fuel, and race time.
    
    Attributes:
        name (str): The name of the car or driver.
        number (int): The car's number in the race.
        passing (int): The car's passing skill rating.
        defending (int): The car's defending skill rating.
        total_race_time (float): The total time spent on the race track.
        fast_lap_time (float): The car's fastest lap time.
        current_laptime_standing (float): The current lap time considering performance impacts.
        tire_life (float): The percentage of tire life remaining (100 = new tires, 0 = worn out).
        fuel_level (float): The fuel level percentage (100 = full tank, 0 = empty).
        push_tire (int): The current push level of the car, impacting tire and lap time performance.
        to_leader (float): The current time off the lead car.
    """

    def __init__(self, name, number, fast_lap_time, passing, defending, race_state, ai_or_player):
        """
        Initializes the Car object with the above attributes.

        Args:
            name (str): Name of the car or driver.
            number (int): Car's number in the race.
            fast_lap_time (float): Fastest lap time for the car.
            passing (int): Passing skill rating.
            defending (int): Defending skill rating.
            race_state (RaceState): The current state of the race.
        """

        self.name = name
        self.number = number
        self.passing = passing
        self.defending = defending
        self.total_race_time = 0
        self.last_lap_time = 0
        self.weather = CALM         # what the race-day weather does to this car (set by the race)
        self.caution = False        # running behind the safety car (set by the race)
        self.tire_care = 1.0        # how this car uses its tires up against the field's rate (an AI car's is drawn on the day)
        self.tire_age = 0           # laps run on the current set of tires
        self.time_in_pits = 0       # race time spent on pit stops so far
        self.last_sectors = None    # the last lap's three sector times
        self.best_sectors = [None, None, None]  # this car's best time in each sector
        self.best_lap_time = None   # fastest lap this car has driven
        self.pit_stops = 0          # stops made, forced ones included
        self.auto_strategy = False  # let the planner pick the push level (player cars)
        self.last_race_time = 0
        self.fast_lap_time = fast_lap_time
        self.current_laptime_standing = fast_lap_time
        self.tire_life = 100
        self.fuel_level = 100
        self.push_tire = 3
        # The race's rules (backend.modes.rules), in the engine's seconds: what a stop costs,
        # how fast the tires and fuel go, whether a stop fills the tank, and tire compounds
        self.pit_time = getattr(race_state, "pit_time", PIT_STOP_TIME)
        self.sc_pit_time = getattr(race_state, "sc_pit_time", SC_PIT_TIME)
        self.penalty_time = getattr(race_state, "penalty_time", FORCED_PIT_PENALTY)
        self.tire_factor = getattr(race_state, "tire_factor", 1.0)
        self.falloff_factor = getattr(race_state, "falloff_factor", 1.0)   # the tires' loss of pace, against the engine's own
        self.levels = getattr(race_state, "push_levels", None) or PUSH_LEVELS   # the push levels this race is run with
        self.fuel_per_lap = getattr(race_state, "fuel_per_lap", FUEL_PER_LAP)
        self.refuel = getattr(race_state, "refuel", True)
        self.compound = "M" if getattr(race_state, "compounds", False) is True else None
        self.compounds_used = [self.compound] if self.compound else []
        self.next_compound = None   # the compound a player asked for at the next stop (None: the team picks)
        self.tread = "dry"          # the kind of tire on the car: "dry" or "wet" (see wants)
        self.next_tread = None      # the kind a player picked for the next stop; None lets the track decide
        self.stint_start = 0        # race time at the last stop: where the driver in the car took over
        self.best_race_time = 0.0
        self.to_leader = self.best_race_time - self.total_race_time
        self.ai_or_player = ai_or_player


    def set_starting_pos(self, starting_gap):
        """
        Adds a set time to space the first lap of cars
        """
        self.total_race_time += starting_gap


    # ---- Wet and dry tires ----
    # A wet track wants wet-weather tires and a dry one dry tires. On the right ones a car loses
    # only what the weather costs everyone; on the wrong ones it loses a lot more.

    def wants(self):
        """The tires the track wants right now: "wet", "dry", or None where either will do (a damp or dusty track)."""
        surface = self.weather.surface
        return "wet" if surface in WET_SURFACES else "dry" if surface in DRY_SURFACES else None

    def wrong_tires(self):
        """Whether the car is on the wrong kind of tire for the track as it is."""
        return self.wants() not in (None, self.tread)

    def tread_loss(self):
        """Seconds a lap lost to being on the wrong kind of tire: dry tires on a wet track, or wet ones on a dry track."""
        if not self.wrong_tires():
            return 0.0
        return max(DRY_ON_WET_LEAST, DRY_ON_WET * self.weather.pace) if self.tread == "dry" else WET_ON_DRY

    def wear(self, level=None, compound=None):
        """Tire life lost a lap, in percent, at a push level (the current one) on a compound (the current one)."""
        wear = self.levels[level or self.push_tire].wear * self.weather.wear * self.tire_factor * self.tire_care
        if self.tread == "wet" and self.wrong_tires():
            wear *= WET_ON_DRY_WEAR                        # wet tires overheat on a dry track
        compound = compound or self.compound
        return wear * COMPOUNDS[compound].wear if compound else wear

    def falloff(self, level=None, compound=None):
        """Seconds a lap the tires lose each lap they get older, at a push level on a compound."""
        falloff = self.levels[level or self.push_tire].falloff * self.tire_factor * self.falloff_factor
        compound = compound or self.compound
        return falloff * COMPOUNDS[compound].falloff if compound else falloff

    def compound_pace(self, compound=None):
        """Seconds a lap the compound is quicker (less) or slower (more) than the medium."""
        compound = compound or self.compound
        return COMPOUNDS[compound].pace if compound else 0.0

    def choose_compound(self, laps_to_go, need_another=False):
        """
        The tires to fit at a stop: the quickest compound that lasts to the flag at push 3,
        or a medium if none does. With need_another (the race still needs the car to run a
        second compound) the stop that can be the last one fits a compound not yet used.

        Returns:
            str or None: "S", "M" or "H", or None in a race without compounds.
        """
        if not self.compound:
            return None
        lasts = {name: (100 - WORN) / self.wear(3, name) for name in COMPOUNDS}
        reaching = [name for name in COMPOUNDS if lasts[name] >= laps_to_go]
        if need_another:
            reaching = [name for name in reaching if name not in self.compounds_used]
        if reaching:
            return reaching[0]                      # COMPOUNDS goes softest first
        if need_another and "M" in self.compounds_used:
            return "H"
        return "M"

    def drive(self):
        """
        Updates the car's performance based on the current push level (push_tire).
        The push level impacts lap time, tire wear, and overall race time. Uses a mapping
        of push levels to appropriate performance actions.
        """

        level = self.levels.get(self.push_tire)
        if level:
            # Bad weather costs time every lap, a bit more or less each lap, and changes tire wear
            loss = self.weather.pace * random.uniform(1 - PACE_SPREAD, 1 + PACE_SPREAD) if self.weather.pace else 0
            loss += self.tread_loss()
            wear = self.wear()
            if self.caution:
                loss += SC_LAP_LOSS
                wear *= SC_WEAR
            self.update_drive(self.falloff(), wear, level.pace + self.compound_pace() + loss)

    def update_drive(self, lap_time_increase, tire_decrease, race_time_adjustment):
        """
        Helper function to update the car's lap time, tire life, fuel level, and race time.

        Args:
            lap_time_increase (float): The amount by which the lap time increases due to tire wear or performance adjustments.
            tire_decrease (float): The amount by which tire life decreases after each lap.
            race_time_adjustment (float): Adjustments to the race time due to racing conditions (positive or negative).
        """
        self.current_laptime_standing += lap_time_increase
        self.tire_life -= tire_decrease
        self.tire_age += 1
        self.fuel_level -= self.fuel_per_lap  # the same every lap
        self.last_race_time = self.total_race_time
        self.total_race_time += self.current_laptime_standing + race_time_adjustment
        self.last_lap_time = self.total_race_time - self.last_race_time
        if self.best_lap_time is None or self.last_lap_time < self.best_lap_time:
            self.best_lap_time = self.last_lap_time

    def update_time_for_dirty_air(self, dirty_air_update):
        """
        Updates the total race time when the car is affected by 'dirty air', which can reduce performance.

        Args:
            dirty_air_update (float): The time penalty added to the total race time due to 'dirty air' effect.
        """

        self.total_race_time += dirty_air_update

    def pit_stop(self, compound=None, tread=None):
        """
        A pit stop: new tires (of the compound given, in a race with compounds), a full tank
        where the rules allow refuelling, and the time a stop costs (less behind the safety car).

        Args:
            compound (str, optional): "S", "M" or "H". Without one the car keeps the compound
                it had, unless a player picked one for this stop.
            tread (str, optional): "wet" or "dry". Without one the car gets what a player picked
                for this stop, else what the track wants now.
        """
        self.tread = tread or self.next_tread or self.wants() or self.tread
        self.next_tread = None

        self.current_laptime_standing = self.fast_lap_time
        self.tire_life = 100
        self.tire_age = 0
        if self.refuel:
            self.fuel_level = 100
        if self.compound:
            self.compound = compound or self.next_compound or self.compound
            self.next_compound = None
            if self.compound not in self.compounds_used:
                self.compounds_used.append(self.compound)
        stop_time = self.sc_pit_time if self.caution else self.pit_time
        self.total_race_time += stop_time
        self.time_in_pits += stop_time
        self.pit_stops += 1
        self.stint_start = self.total_race_time

    def edit_push(self, push_level):
        """
        Adjusts the push level of the car, impacting tire wear, lap time, and race performance.

        Args:
            push_level (int): The new push level, ranging from 1 (conservative) to 5 (aggressive).
        """

        self.push_tire = push_level

    def force_pit(self, compound=None):
        """
        Checks for blown tire or no gas and forces a pit stop and applies a penalty.

        Args:
            compound (str, optional): The tires to fit, in a race with compounds.

        Returns:
            str or None: What went wrong ("blew a tire" or "ran out of fuel"), or None if nothing did.
        """

        if self.tire_life <= 0:
            reason = "blew a tire"
        elif self.fuel_level <= 0:
            reason = "ran out of fuel"
        else:
            return None

        self.pit_stop(compound)
        self.total_race_time += self.penalty_time
        return reason


    def laps_left(self):
        """
        How many more laps the car can run at its current push level before the tires
        or the fuel give out, and how long a full stint on fresh tires and fuel lasts.

        Returns:
            tuple: (laps left on these tires, laps left on this fuel, laps in a full stint)
        """
        wear = self.wear(self.push_tire if self.push_tire in self.levels else 3)
        laps = lambda amount, per_lap: max(0, int((amount - 1e-9) // per_lap))  # never quite to zero
        tire_laps = laps(self.tire_life, wear)
        fuel_laps = laps(self.fuel_level, self.fuel_per_lap)
        # without refuelling a stop is for tires only: the tank decides nothing
        stint_laps = min(laps(100, wear), laps(100, self.fuel_per_lap)) if self.refuel else laps(100, wear)
        return tire_laps, fuel_laps, stint_laps

    def time_to_finish(self, level, laps_to_go):
        """
        Estimates the time this car needs to finish the race at one push level: the laps
        left on its current tires and fuel, then evenly split stints with a stop before each.

        Args:
            level (int): Push level, 1 to 5.
            laps_to_go (int): Laps still to run, the coming one included.

        Returns:
            float: Estimated seconds to the flag.
        """
        push = self.levels[level]
        wear, falloff = self.wear(level), self.falloff(level)
        on_board = min(int((self.tire_life - 1e-9) // wear), int((self.fuel_level - 1e-9) // self.fuel_per_lap))
        full_stint = int((100 - 1e-9) // wear)
        if self.refuel:
            full_stint = min(full_stint, int((100 - 1e-9) // self.fuel_per_lap))

        def stint(start, laps):
            # lap i of a stint costs start + i * falloff + pace, plus the weather's average loss
            return laps * (start + push.pace + self.compound_pace() + self.weather.pace) + falloff * laps * (laps + 1) / 2

        if on_board >= laps_to_go:
            return stint(self.current_laptime_standing, laps_to_go)

        first = max(0, on_board)
        rest = laps_to_go - first
        stints = math.ceil(rest / full_stint)
        laps, extra = divmod(rest, stints)
        fresh = [laps + 1] * extra + [laps] * (stints - extra)
        return (stint(self.current_laptime_standing, first) + stints * self.pit_time
                + sum(stint(self.fast_lap_time, length) for length in fresh))

    def plan_push(self, laps_to_go, margin=5.0):
        """
        Picks the push level that should get the car to the flag soonest. Keeps the
        current level unless another one is at least `margin` seconds faster, so it
        doesn't flip back and forth (a 5 second margin raced best in simulations).

        Returns:
            int: The push level to drive at.
        """
        if laps_to_go <= 0:
            return self.push_tire
        times = {level: self.time_to_finish(level, laps_to_go) for level in self.levels}
        best = min(times, key=times.get)
        return best if times[self.push_tire] - times[best] > margin else self.push_tire

    def __str__(self):
        """
        Returns a string representation of the car, showing its number and name.
        
        Returns:
            str: The car's number and name in a formatted string.
        """

        return f'{self.number}\t{self.name}'
