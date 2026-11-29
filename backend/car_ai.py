"""Module providing the AI car class based upon the Car class"""

import math
import random
from backend import car

class AI(car.Car):
    """
    AI class representing a car controlled by an algorithm.
    Inherits from the 'Car' class and adds strategic race decision-making functionality.

    Attributes:
        strategy (list): List of calculated strategy values for the AI's race plan.
    """

    def __init__(self, name, number, fast_lap_time, passing, defending, race_state, ai_or_player):
        """
        Initializes the AI object with car attributes and selects a race strategy.

        Args:
            name (str): Name of the car or driver.
            number (int): Car's number in the race.
            fast_lap_time (float): Car's fastest lap time.
            passing (int): The car's passing skill rating.
            defending (int): The car's defending skill rating.
            race_state (RaceState): The current state of the race, containing lap count and other relevant details.
        
        Attributes:
            strategy (list): The chosen race strategy based on lap count and performance metrics.
        """

        super().__init__(name, number, fast_lap_time, passing, defending, race_state, ai_or_player)
        self.tire_life_threshold = car.WORN  # Tire life (percent) below which the AI pits
        self.fuel_threshold = 5  # Fuel level (percent) below which the AI pits
        if self.compound:
            # the teams split their starts: most on mediums, some on softs, a few on hards
            self.compound = random.choices(list(car.COMPOUNDS), weights=(3, 5, 2))[0]
            self.compounds_used = [self.compound]
        self.strategy = self.choose_strat(race_state.lap_count)
        self.push_level = self.strategy[-1]  # Get the push level from the strategy
        self.push_tire = self.push_level  # Drive at the strategy's push level from lap one


    def calc_strat(self, laps_to_go, laps_able_to_go_on_tires, base_lap_time, tire_falloff, wear_percent, init_push_level):
        """
        Calculates the race strategy based on remaining laps, tire wear, and other factors.

        Args:
            laps_to_go (int): The number of laps remaining in the race.
            laps_able_to_go_on_tires (int): The number of laps the car can drive before needing to change tires.
            base_lap_time (float): The base time it takes the car to complete a lap under normal conditions.
            tire_falloff (float): The rate at which tire performance declines per lap.
            wear_percent (float): The percentage of tire wear per lap.
            init_push_level (int): The initial aggressiveness or "push" level for the stint.

        Returns:
            list: A list containing the following strategy details:
                - avg_lap_time_for_strat (float): The average lap time for this strategy.
                - stops (int): The number of pit stops required for this strategy.
                - laps_per_stint (int): The number of laps driven per stint between pit stops.
                - push_available (float): The remaining ability to "push" during the race based on tire wear.
                - init_push_level (int): The initial push level for this strategy.
        """

        stops = laps_to_go // laps_able_to_go_on_tires
        stints = stops + 1
        laps_per_stint = laps_to_go // stints
        stints_with_x_lap = laps_to_go - (laps_per_stint * stints)
        fall_off_to_add = (tire_falloff * laps_per_stint) * stints_with_x_lap
        init_lap_time_to_add = base_lap_time * stints_with_x_lap
        total_pit_time = self.pit_time * stops
        total_track_time = (laps_per_stint * base_lap_time) * stints + (sum(range(laps_per_stint-1)) * tire_falloff) * stints + fall_off_to_add + init_lap_time_to_add + total_pit_time
        avg_lap_time_for_strat = total_track_time / laps_to_go
        push_avalible = (100 - (laps_per_stint * wear_percent)) / wear_percent
        return [avg_lap_time_for_strat, stops, laps_per_stint, push_avalible, init_push_level]

    def choose_strat(self, laps_to_go):
        """
        Chooses the optimal race strategy from a set of predefined strategies based on the remaining laps.

        Args:
            laps_to_go (int): The number of laps remaining in the race.

        Returns:
            list: The selected strategy that balances lap time and pit stop frequency.
        """

        # One candidate strategy per push level, using the same numbers the cars drive with
        fuel_laps = math.floor((100 - self.fuel_threshold) / self.fuel_per_lap) if self.refuel else laps_to_go
        strats = []
        for push, level in car.PUSH_LEVELS.items():
            tire_laps = math.floor((100 - self.tire_life_threshold) / self.wear(push))
            laps_able = max(1, min(tire_laps, fuel_laps))
            strats.append(self.calc_strat(laps_to_go, laps_able, 30.5 + level.pace + self.compound_pace(),
                                          self.falloff(push), self.wear(push), push))
        strats.sort(key=lambda x: x[0])
        random_number = random.randint(1,100)
        if strats[1][0] - strats[0][0] < 2:
            if random_number < 70:
                return strats[0]
            else:
                return strats[1]
        elif strats[1][0] - strats[0][0] < 5:
            if random_number < 86:
                return strats[0]
            else:
                return strats[1]
        else:
            return strats[0]

    def check_pit_stop(self, laps_to_go=None, need_another=False):
        """
        Pits when the tires or the fuel are nearly gone; behind the safety car, when a cheap
        stop for half-worn tires (or for the second compound the rules ask for) will help;
        and with a few laps left, to run the second compound if it still hasn't.

        Args:
            laps_to_go (int, optional): Laps still to run, the coming one included.
            need_another (bool): The rules still need this car to run a second compound.

        Returns:
            bool: True if the car pitted.
        """
        low_fuel = self.refuel and self.fuel_level < self.fuel_threshold
        due = self.tire_life < self.tire_life_threshold or low_fuel
        if laps_to_go is not None and not due:
            # a stop that has to come anyway costs less now: take it if what's on the car won't reach the flag
            tire_laps, fuel_laps, _ = self.laps_left()
            short = min(tire_laps, fuel_laps if self.refuel else tire_laps) < laps_to_go
            cheap = self.caution and laps_to_go > 8 and (need_another or (short and self.tire_life < 60))
            last_chance = need_another and laps_to_go <= max(3, (100 - car.WORN) / self.wear(3, "S") * 0.6)
            due = cheap or last_chance
        if not due:
            return False
        self.pit_stop(self.choose_compound(laps_to_go or 0, need_another))
        if laps_to_go:
            self.strategy = self.choose_strat(laps_to_go)   # a new plan for the tires now on the car
        return True

    def race_lap(self):
        """
        Simulates a lap for the AI car, adjusting tire life and fuel, then checks if a pit stop is needed.
        """
        # Simulate tire wear and fuel consumption based on push level
        # non-functional, commented out for now
        # self.adjust_tire_life(self.push_level)  # Adjust tire life based on push level
        # self.adjust_fuel_level(self.push_level)  # Adjust fuel level based on push level

        # Check if the car needs to enter the pit
        self.check_pit_stop()
