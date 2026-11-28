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
        self.tire_age = 0           # laps run on the current set of tires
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
        self.best_race_time = 0.0
        self.to_leader = self.best_race_time - self.total_race_time
        self.ai_or_player = ai_or_player


    def set_starting_pos(self, starting_gap):
        """
        Adds a set time to space the first lap of cars
        """
        self.total_race_time += starting_gap


    def drive(self):
        """
        Updates the car's performance based on the current push level (push_tire).
        The push level impacts lap time, tire wear, and overall race time. Uses a mapping
        of push levels to appropriate performance actions.
        """

        level = PUSH_LEVELS.get(self.push_tire)
        if level:
            # Bad weather costs time every lap, a bit more or less each lap, and changes tire wear
            loss = self.weather.pace * random.uniform(1 - PACE_SPREAD, 1 + PACE_SPREAD) if self.weather.pace else 0
            wear = level.wear * self.weather.wear
            if self.caution:
                loss += SC_LAP_LOSS
                wear *= SC_WEAR
            self.update_drive(level.falloff, wear, level.pace + loss)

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
        self.fuel_level -= FUEL_PER_LAP  # Constant fuel level decrease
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

    def pit_stop(self):
        """
        Simulates a pit stop for the car. Resets the car's tire life and fuel level to 100%.
        Also adds a fixed amount of time to the total race time for the pit stop.
        """

        self.current_laptime_standing = self.fast_lap_time
        self.tire_life = 100
        self.tire_age = 0
        self.fuel_level = 100
        self.total_race_time += SC_PIT_TIME if self.caution else PIT_STOP_TIME
        self.pit_stops += 1

    def edit_push(self, push_level):
        """
        Adjusts the push level of the car, impacting tire wear, lap time, and race performance.

        Args:
            push_level (int): The new push level, ranging from 1 (conservative) to 5 (aggressive).
        """

        self.push_tire = push_level

    def force_pit(self):
        """
        Checks for blown tire or no gas and forces a pit stop and applies a penalty.

        Returns:
            str or None: What went wrong ("blew a tire" or "ran out of fuel"), or None if nothing did.
        """

        if self.tire_life <= 0:
            reason = "blew a tire"
        elif self.fuel_level <= 0:
            reason = "ran out of fuel"
        else:
            return None

        self.pit_stop()
        self.total_race_time += FORCED_PIT_PENALTY
        return reason


    def laps_left(self):
        """
        How many more laps the car can run at its current push level before the tires
        or the fuel give out, and how long a full stint on fresh tires and fuel lasts.

        Returns:
            tuple: (laps left on these tires, laps left on this fuel, laps in a full stint)
        """
        wear = PUSH_LEVELS.get(self.push_tire, PUSH_LEVELS[3]).wear * self.weather.wear
        laps = lambda amount, per_lap: max(0, int((amount - 1e-9) // per_lap))  # never quite to zero
        tire_laps = laps(self.tire_life, wear)
        fuel_laps = laps(self.fuel_level, FUEL_PER_LAP)
        stint_laps = min(laps(100, wear), laps(100, FUEL_PER_LAP))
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
        push = PUSH_LEVELS[level]
        wear = push.wear * self.weather.wear
        on_board = min(int((self.tire_life - 1e-9) // wear), int((self.fuel_level - 1e-9) // FUEL_PER_LAP))
        full_stint = min(int((100 - 1e-9) // wear), int((100 - 1e-9) // FUEL_PER_LAP))

        def stint(start, laps):
            # lap i of a stint costs start + i * falloff + pace, plus the weather's average loss
            return laps * (start + push.pace + self.weather.pace) + push.falloff * laps * (laps + 1) / 2

        if on_board >= laps_to_go:
            return stint(self.current_laptime_standing, laps_to_go)

        first = max(0, on_board)
        rest = laps_to_go - first
        stints = math.ceil(rest / full_stint)
        laps, extra = divmod(rest, stints)
        fresh = [laps + 1] * extra + [laps] * (stints - extra)
        return (stint(self.current_laptime_standing, first) + stints * PIT_STOP_TIME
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
        times = {level: self.time_to_finish(level, laps_to_go) for level in PUSH_LEVELS}
        best = min(times, key=times.get)
        return best if times[self.push_tire] - times[best] > margin else self.push_tire

    def __str__(self):
        """
        Returns a string representation of the car, showing its number and name.
        
        Returns:
            str: The car's number and name in a formatted string.
        """

        return f'{self.number}\t{self.name}'
