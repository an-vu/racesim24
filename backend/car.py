""" Module providing the Car class """

from collections import namedtuple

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
        self.best_lap_time = None   # fastest lap this car has driven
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
            self.update_drive(level.falloff, level.wear, level.pace)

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
        self.fuel_level = 100
        self.total_race_time += PIT_STOP_TIME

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


    def __str__(self):
        """
        Returns a string representation of the car, showing its number and name.
        
        Returns:
            str: The car's number and name in a formatted string.
        """

        return f'{self.number}\t{self.name}'
