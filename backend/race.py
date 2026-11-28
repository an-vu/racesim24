""" Module that imports the Car and AI classed to run the races """

import random
from backend.car import FORCED_PIT_PENALTY
from backend.car_ai import AI

CRASH_CHANCE_IN_1000 = 20  # rolls of 0-20 out of 0-1000: about 2% per lap, 5 or 6 crashes a race
CAUTION_GAP_KEPT = 0.5  # a crash halves every gap in the field...
CAUTION_MIN_GAP = 0.5  # ...but cars never end up closer than half a second

class Race:
    """
    Represents a race with multiple cars, where the race progresses lap by lap.
    
    Attributes:
        lap (int): The current lap number of the race.
        cars (list): A list of Car and AI objects participating in the race.
        lap_count (int): The total number of laps in the race (default is 267).
        standings (list): A sorted list of cars based on their total race time.
    """

    def __init__(self):
        """
        Initializes the Race object with default values for lap, cars, lap_count, and standings.
        """

        self.lap = 1
        self.cars = []
        self.lap_map = None
        self.lap_count = 267
        self.standings = [] # sorted list of cars
        self.lap_data = {} # init dictionary for lap data
        self.starting_gaps = [i * 0.2 for i in range(16)]
        self.events = [] # race feed: crashes, pit stops, penalties
        self.track = None # track and weather, picked when the race is set up
        self.fastest_lap = None # the race's fastest lap: who, which lap, and the time

    def log_event(self, lap, text, kind, car=None):
        """
        Records something that happened in the race, for the dashboard's race feed.

        Args:
            lap (int): The lap it happened on.
            text (str): What happened, e.g. "CHA crashed".
            kind (str): "start", "crash", "pit" or "penalty".
            car (Car or AI, optional): The car involved, used to flag player cars.
        """
        self.events.append({
            "lap": lap,
            "text": text,
            "kind": kind,
            "car": car.number if car is not None else None,
            "player": car is not None and not isinstance(car, AI)
        })

    def add_car(self, car):
        """
        Adds a car to the race.

        Args:
            car (Car or AI): The car to be added to the race.
        """

        self.cars.append(car)
        random_number = random.choice(self.starting_gaps)
        car.set_starting_pos(random_number)
        self.starting_gaps.remove(random_number)


    def advance_lap(self):
        """
        Advances the race by one lap and updates the state of each car by calling their drive method.
        """
        self.lap += 1
        for car in self.cars:
            car.drive()
        

    def calc_dirty_air(self, force_dirty_air=False):
        """
        Calculates the effects of 'dirty air' on the cars. 'Dirty air' refers to reduced performance 
        due to aerodynamic turbulence when following closely behind another car. Cars affected by dirty 
        air have their total race time updated accordingly.
        
        The current implementation only penalizes cars that are close to another car based on race time.
        """
        sorted_cars = sorted(self.cars, key=lambda car: car.total_race_time)
        updates_needed = {}

        for i in range(1, len(sorted_cars)):
            car = sorted_cars[i]
            # Seconds this car is behind the car directly ahead of it
            gap_ahead = car.total_race_time - sorted_cars[i-1].total_race_time
            # If force_dirty_air is True, skip probability calculation and apply 100% dirty air
            if force_dirty_air:
                seconds_of_dirty_air = 40  # Maximum dirty air penalty applied
                # Apply dirty air penalty
                updates_needed[car.number] = seconds_of_dirty_air
                # print(f"Force Dirty air effect: {seconds_of_dirty_air} seconds applied to {car.name}")
            else:
                if gap_ahead <= 0.4:
                    updates_needed[car.number] = random.uniform(0, self.max_dirty_air(car, sorted_cars[i-1]))

                else:
                    updates_needed[car.number] = 0
                    # Cars are far apart, no dirty air effect
                    # print(f"No dirty air effect applied to {car.name}")

        for car_number, time in updates_needed.items():
            car = next(c for c in sorted_cars if c.number == car_number)
            car.update_time_for_dirty_air(time)



    @staticmethod
    def max_dirty_air(car, car_ahead):
        """
        The most time a car can lose in one lap stuck behind the car ahead.

        A good passer loses less, a good defender ahead costs more, and pushing
        harder than the car ahead helps get by.

        Returns:
            float: Seconds, between 0.05 and 0.8.
        """
        skill = car.passing + car_ahead.defending  # defending ratings are negative
        push_edge = car.push_tire - car_ahead.push_tire
        return min(0.8, max(0.05, 0.5 - 0.02 * skill - 0.08 * push_edge))

    def get_standings(self):
        """
        Returns the current race standings by sorting the cars based on their total race time.

        Returns:
            list: A sorted list of cars, with the leading car (shortest race time) first.
        """
        self.cars.sort(key=lambda car: car.total_race_time)
        return self.cars

    def update_ai_push(self):
        """
        Adjusts the push level of AI-controlled cars based on their strategy and race conditions.
        Each AI car runs the push level its strategy picked, and goes one level harder when it has
        tire life to spare or another car is within 0.4 seconds ahead or behind.
        """

        # Runs before the lap. strategy = [avg_lap_time_for_strat, stops, laps_per_stint, push_avalible, init_push_level]
        sorted_cars = sorted(self.cars, key=lambda car: car.total_race_time)
        last_slot = len(sorted_cars) - 1
        for slot, car in enumerate(sorted_cars):
            if not isinstance(car, AI):
                continue

            if car.check_pit_stop():  # Check if the AI car needs to pit
                self.log_event(self.lap, f"{car.name} pitted", "pit", car)

            base_push = car.strategy[4]
            push_available = car.strategy[3]
            push = base_push

            # Step up one level when there are spare tires to burn or when racing wheel to wheel
            if base_push < 5 and push_available > 0:
                close_ahead = slot > 0 and car.total_race_time - sorted_cars[slot - 1].total_race_time < 0.4
                close_behind = slot < last_slot and sorted_cars[slot + 1].total_race_time - car.total_race_time < 0.4
                if push_available > car.strategy[2] or close_ahead or close_behind:
                    push = base_push + 1

            car.edit_push(push)



    def get_best_time(self):
        """
        Iterates through the cars and returns the best current total time.
        """
        # Initialize a variable to store the car with the smallest total race time
        smallest_race_time = float('inf')  # Start with a large number so any race time will be smaller
        # Loop through all cars to find the one with the smallest total race time
        for car in self.cars:
            smallest_race_time = min(smallest_race_time, car.total_race_time)

        for car in self.cars:
            car.best_race_time = smallest_race_time
            car.to_leader = car.total_race_time - car.best_race_time

    def next_lap(self):
        """
        Advances the race by one lap, updating the AI push levels and recalculating dirty air effects.
        """
        lap_run = self.lap
        self.update_auto_strategy(lap_run)
        self.update_ai_push()
        self.advance_lap()
        self.record_fastest_lap(lap_run)
        self.calc_dirty_air()
        for car in self.cars:
            reason = car.force_pit()
            if reason:
                self.log_event(lap_run, f"{car.name} {reason}, {FORCED_PIT_PENALTY}s penalty", "penalty", car)
        self.maybe_crash(lap_run)
        self.get_best_time()
        self.map_helper()


    def update_auto_strategy(self, lap):
        """
        Lets the planner set the push level of every player car that has auto-strategy on,
        and logs each change for the race feed.

        Args:
            lap (int): The lap about to be run.
        """
        laps_to_go = self.lap_count - self.lap + 1
        for car in self.cars:
            if isinstance(car, AI) or not car.auto_strategy:
                continue
            level = car.plan_push(laps_to_go)
            if level != car.push_tire:
                car.edit_push(level)
                self.log_event(lap, f"{car.name} → push {level}", "strategy", car)

    def record_fastest_lap(self, lap):
        """
        Remembers the fastest lap of the race so far, for the purple time on the pit wall.

        Args:
            lap (int): The lap that was just run.
        """
        for car in self.cars:
            if self.fastest_lap is None or car.last_lap_time < self.fastest_lap["time"]:
                self.fastest_lap = {
                    "name": car.name,
                    "number": car.number,
                    "time": car.last_lap_time,
                    "lap": lap,
                    "player": not isinstance(car, AI)
                }

    def flag(self):
        """
        The flag being shown: "checkered" once the race is over, "yellow" on the lap
        after a crash, otherwise "green".
        """
        if self.is_finished():
            return "checkered"
        if any(event["kind"] == "crash" and event["lap"] == self.lap - 1 for event in self.events):
            return "yellow"
        return "green"

    def race_end(self):
        """
        Checks whether the race has reached its end based on the lap count.

        Returns:
            bool: True if the current lap is greater than or equal to the total lap count, False otherwise.
        """
        return self.lap >= self.lap_count

    def is_finished(self):
        """
        Checks whether every lap of the race has been run.

        Returns:
            bool: True once the final lap has been completed, False otherwise.
        """
        return self.lap > self.lap_count

    def map_helper(self):
        """
        Map Helper Function
        """
        standings = self.get_standings()

        for car in self.cars:
            if car.number in self.lap_data: # Check if the car's data exists
                # Update last lap time and append it to the lap times list
                last_lap_time_rounded = round(self.lap_data[car.number]["last_lap_time"], 2)
                self.lap_data[car.number]["lap_times"].append(last_lap_time_rounded)
                self.lap_data[car.number]["last_lap_time"] = round(car.last_lap_time, 2)
                self.lap_data[car.number]["total_time"] = round(car.total_race_time, 2)
                for i, car_posn in enumerate(standings):
                    if car_posn.number == car.number:
                        self.lap_data[car.number]["place"] = i + 1
            else:
                self.lap_data[car.number] = {
                    "last_lap_time" : round(car.last_lap_time, 2),
                    "lap_times" : [], # init lap times list
                    "total_time" : round(car.total_race_time, 2),
                    "place" : next(
                        (idx + 1 for idx, standing_car in enumerate(standings) if standing_car.number == car.number),
                        0
                    )
                }

    def crash(self):
        """
        When a crash happens the field closes up behind the caution: every gap to the car
        ahead is cut in half, down to a minimum of half a second. The order stays the same.
        """
        standings = self.get_standings()
        new_times = [standings[0].total_race_time] if standings else []  # Leader keeps their time

        for ahead, car in zip(standings, standings[1:]):
            gap = car.total_race_time - ahead.total_race_time
            new_times.append(new_times[-1] + max(CAUTION_MIN_GAP, gap * CAUTION_GAP_KEPT))

        for car, new_time in zip(standings, new_times):
            car.total_race_time = new_time

    def maybe_crash(self, lap=None):
        """
        Rolls for a crash (about 2% chance per lap). A crash halves the gaps in the field and
        drops the crashed car to last place, one second behind everyone else.

        Args:
            lap (int, optional): The lap to log the crash under. Defaults to the current lap.
        """
        if not self.cars:
            return

        is_crash = random.randint(0,1000)

        if is_crash <= CRASH_CHANCE_IN_1000:

            # Choose which car it happened to
            crashed_index = random.randint(0, len(self.cars) - 1)

            crashed_car = self.cars[crashed_index]
            self.log_event(self.lap if lap is None else lap, f"{crashed_car.name} crashed", "crash", crashed_car)
            # Call the crash method to reposition and tighten the pack
            self.crash()

            # Move the crashed car to last place, one second behind the rest of the field
            other_times = [car.total_race_time for car in self.cars if car is not crashed_car]
            crashed_car.total_race_time = max(other_times, default=crashed_car.total_race_time) + 1

            # Re-sort after adjustments
            self.get_standings()



def restart(race_instance):
    """
    Restarts the race by resetting the lap number, total race time, and other relevant attributes of the provided Race instance.
    
    Args:
        race_instance (Race): The race object to be restarted.
    """
    race_instance.lap = 1
    race_instance.cars = []
    race_instance.standings = []
    race_instance.lap_data = {} # init dictionary for lap data
    race_instance.events = []
    race_instance.track = None
    race_instance.fastest_lap = None
    race_instance.starting_gaps = [i * 0.2 for i in range(16)] # re init for reset
    print("Race has been reset.")

def race_end(state):
    """
    Determines if the race has ended by checking the race's lap count.

    Args:
        state (Race): The current state of the race.

    Returns:
        bool: True if the race has ended, False otherwise.
    """
    return state.race_end()
