"""Module providing the AI car class based upon the Car class"""

import math
import random
from backend import car

TIRE_CARE = (0.86, 1.14)     # how much easier or harder on its tires a car can be than the field
TIRE_CARE_SPREAD = 0.06      # the spread of it across the field (one standard deviation)
PLAN_MARGIN = 3              # percent of tire a planned stint keeps in hand, above the worn mark
PLAN_STOP_RISK = 0.4         # what a stop costs a plan beyond its time, as a share of it: the place lost in traffic, the risk
PLAN_SPREAD = 0.2            # how far off the quickest plan teams still go, as a share of a stop's cost
PLAN_MOVES = (-3, -2, -2, -1, -1, 0, 0, 1, 1, 2, 3)   # laps a stop is moved: early (an undercut) or late
SC_STOP_WITHIN = 8           # behind the safety car, a planned stop this many laps away or fewer is taken now
SC_STOP_SHARE = 0.6          # ... or one in a stint this far run
SC_STOP_FROM = 0.4           # but never on tires that have done less of their stint than this (or under four laps)
# The kinds of race whose AI cars plan their stops without compounds to choose from: even stints,
# each at the push level that suits it. NASCAR isn't one of them: its numbers were set against
# the real 2026 season with the cars stopping when the tires or the tank ran low.
PLANNED_MODES = ("sandbox", "endurance")
MOST_STOPS = 60              # a plan never has more stops than this (a long race on a small tank)
PUSH_CAPS = ((3, 2), (4, 3), (5, 5))   # without compounds: the hardest level a driver plans to run at, and how many drivers of ten
TREAD_REACTION = 0.7         # on the wrong kind of tire after the weather turns: the chance, each lap, a team calls the car in
TREAD_LAPS = 3               # but not with this few laps left: the stop costs more than the tires give back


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
        self.stints = None       # a race with compounds: the plan from here, [laps, compound, push level] a stint
        self.stops_seen = 0      # the stops the plan knows of (a forced one isn't one of them)
        self.push_cap = None     # the hardest push level this driver plans around (None: any)
        if self.compound or getattr(race_state, "mode", None) in PLANNED_MODES:
            # How the car treats its tires today: a little easier or harder than the field (so two
            # cars on the same compound don't wear out on the same lap), then the team's plan for
            # the race: the compounds, how many stops, and the lap for each
            self.weather = getattr(race_state, "weather", None) or self.weather
            self.tire_care = min(TIRE_CARE[1], max(TIRE_CARE[0], random.gauss(1, TIRE_CARE_SPREAD)))
            if not self.compound:
                # and how hard the driver likes to run: not everyone plans a race flat out, so
                # the field isn't all on the same push level
                self.push_cap = random.choices([cap for cap, _ in PUSH_CAPS], weights=[share for _, share in PUSH_CAPS])[0]
            self.plan_stints(race_state.lap_count)
        else:
            self.strategy = self.choose_strat(race_state.lap_count)
        self.push_level = self.strategy[-1]  # Get the push level from the strategy
        self.push_tire = self.push_level  # Drive at the strategy's push level from lap one

    # ---- The team's plan: a race with tire compounds (Formula 1), or one of PLANNED_MODES ----
    # Every way to split the laps into one to four stints on the three compounds is costed with
    # the numbers the cars drive with (the pace and wear of each push level, what each compound
    # gives and loses, what a stop costs), each stint at the push level that makes it quickest
    # while the tires last. The team takes one of the quick ones: usually the quickest, often one
    # a few seconds slower (one stop against two, a soft last stint against a safe hard one), so
    # the field splits. Each stop is then moved a few laps early (an undercut) or late.

    def stint_push(self, laps, compound):
        """The push level that runs a stint of `laps` on `compound` quickest with the tires lasting: (seconds over the base, level), or None."""
        budget = 100 - self.tire_life_threshold - PLAN_MARGIN
        best = None
        if self.refuel and laps * self.fuel_per_lap > 100 - self.fuel_threshold:
            return None                                     # the tank doesn't last that long
        for push, level in self.levels.items():
            if self.wear(push, compound) * laps > budget or (self.push_cap and push > max(self.push_cap, min(self.levels))):
                continue
            time = laps * (level.pace + self.compound_pace(compound)) + self.falloff(push, compound) * laps * (laps - 1) / 2
            if best is None or time < best[0]:
                best = (time, push)
        return best

    def plan_stints(self, laps_to_go, first=None, need_another=True):
        """
        Plans the rest of the race and sets the stint about to be run.

        Args:
            laps_to_go (int): Laps still to run.
            first (str, optional): The compound already on the car, when the plan starts on worn-in
                tires it didn't choose (after a forced stop). Otherwise the first stint's is chosen too.
            need_another (bool): The rules still want a second compound from this car.
        """
        # without compounds there's one kind of tire, so one plan for each number of stops
        names = list(car.COMPOUNDS) if self.compound else [None]
        need_another = need_another and bool(self.compound)
        used = set(self.compounds_used) if first is None and self.stints is not None else set()
        if first:
            used = set(self.compounds_used)
        shortest = max(3, round(laps_to_go * 0.08)) if self.compound else 3
        plans = []
        sequences = [[name] for name in ([first] if first else names)]
        for stops in range(4 if self.compound else MOST_STOPS):
            if not self.compound and len(plans) >= 3:
                break                                       # more stops than the first few that work only cost more
            for sequence in sequences:
                if need_another and len(used | set(sequence)) < 2:
                    continue
                # the laps shared out by how long each compound lasts
                lasting = [1 / car.COMPOUNDS[name].wear if name else 1 for name in sequence]
                laps = [max(1, round(laps_to_go * share / sum(lasting))) for share in lasting]
                laps[laps.index(max(laps))] += laps_to_go - sum(laps)
                if min(laps) < min(shortest, laps_to_go):
                    continue
                pushes = [self.stint_push(count, name) for count, name in zip(laps, sequence)]
                if any(push is None for push in pushes):
                    continue
                plans.append((sum(push[0] for push in pushes) + stops * self.pit_time * (1 + PLAN_STOP_RISK), laps, sequence, [push[1] for push in pushes]))
            sequences = [sequence + [name] for sequence in sequences for name in names]
        if not plans:
            # nothing fits (the weather is eating the tires): run what's on the car as before
            self.stints = [[laps_to_go, first or self.compound, 3]]
            self.strategy = self.choose_strat(laps_to_go)
            self.stops_seen = self.pit_stops
            return
        # first how many stops (each number's quickest plan against the others'), then which
        # compounds for that many: the quicker, the likelier, a stop's cost setting the scale
        spread = PLAN_SPREAD * self.pit_time
        odds = lambda times: [math.exp(-(time - min(times)) / spread) for time in times]
        by_stops = {}
        for plan in plans:
            by_stops.setdefault(len(plan[1]), []).append(plan)
        counts = list(by_stops)
        chosen = by_stops[random.choices(counts, weights=odds([min(plan[0] for plan in by_stops[count]) for count in counts]))[0]]
        _, laps, sequence, pushes = random.choices(chosen, weights=odds([plan[0] for plan in chosen]))[0]
        laps = list(laps)
        # each stop a few laps early or late, where both stints still work
        for stop in range(len(laps) - 1):
            move = random.choice(PLAN_MOVES)
            earlier, later = laps[stop] + move, laps[stop + 1] - move
            if min(earlier, later) < shortest:
                continue
            fits = self.stint_push(earlier, sequence[stop]), self.stint_push(later, sequence[stop + 1])
            if all(fits):
                laps[stop], laps[stop + 1] = earlier, later
                pushes[stop], pushes[stop + 1] = fits[0][1], fits[1][1]
        self.stints = [list(stint) for stint in zip(laps, sequence, pushes)]
        if sequence[0] and first is None and self.tire_age == 0 and self.pit_stops == 0:
            self.compound = sequence[0]                    # on the grid: the plan picks the tires it starts on
            self.compounds_used = [self.compound]
        self.stops_seen = self.pit_stops
        self.set_stint()

    def set_stint(self, laps_to_go=None):
        """
        The strategy for the stint being run, as the race reads it: its laps, the push level, and
        the laps of tire to spare (what a fight may spend). Looked at again every lap: a car that
        has used its tires faster than planned backs off a level or two to reach its stop.
        """
        laps, compound, push = self.stints[0]
        left = max(1, laps - self.tire_age) if len(self.stints) > 1 or laps_to_go is None else max(1, laps_to_go)
        tire = (self.tire_life if compound == self.compound else 100) - self.tire_life_threshold
        while push > min(self.levels) and self.wear(push, compound) * left > tire:
            push -= 1
        wear = self.wear(push, compound)
        self.strategy = [0, len(self.stints) - 1, laps, (tire - left * wear) / wear, push]

    def check_planned_stop(self, laps_to_go, need_another):
        """
        A race with compounds: stops on the lap the plan has, or behind the safety car when a stop
        is coming anyway, or when the tires have gone sooner than planned. Worn tires near the end
        stay on if they reach the flag and a stop would cost more than it gains.

        Returns:
            bool: True if the car pitted.
        """
        if self.pit_stops != self.stops_seen:
            # a stop the plan didn't make (a blown tire): plan again from the tires now on the car
            self.plan_stints(laps_to_go, first=self.compound, need_another=need_another)
        self.set_stint(laps_to_go)
        wear = self.wear(self.strategy[4])
        more = len(self.stints) > 1                         # the plan has another stop to make
        planned = more and self.tire_age >= self.stints[0][0]
        # where a stop fills the tank, the fuel has to last too
        fuel_reaches = not self.refuel or self.fuel_level - self.fuel_per_lap * laps_to_go > 0.5
        reaches = self.tire_life - wear * laps_to_go > 0.5 and fuel_reaches
        due = planned or (self.refuel and not fuel_reaches and self.fuel_level - self.fuel_per_lap <= max(0.5, self.fuel_threshold - self.fuel_per_lap))
        if not due and self.tire_life < self.tire_life_threshold:
            # sooner than planned: stop, unless these reach the flag and fresh ones wouldn't win back the stop
            gain = laps_to_go * (self.current_laptime_standing - self.fast_lap_time)
            due = more or need_another or not reaches or gain > self.pit_time
        if not due and self.tire_life - wear <= 0.5:
            due = not reaches                               # they won't last another lap, and the race isn't over
        if not due and self.caution and laps_to_go > 8:
            # a cheap stop behind the safety car, when one is coming before long anyway (well into
            # the stint, or the planned lap near), or the tires won't see the flag
            well_in = more and self.tire_age >= max(4, SC_STOP_FROM * self.stints[0][0]) \
                and (self.stints[0][0] - self.tire_age <= SC_STOP_WITHIN or self.tire_age >= SC_STOP_SHARE * self.stints[0][0])
            due = well_in or (not more and not reaches and self.tire_life < 60) \
                or (not more and need_another and self.tire_age >= SC_STOP_WITHIN)
        if not due and need_another and not more:
            due = laps_to_go <= max(3, (100 - car.WORN) / self.wear(3, "S") * 0.6)   # the last chance to run the second compound
        if not due:
            return False
        # the plan's next stint, stretched or shortened to the laps left (the stop came early or
        # late); if it can't be run that way, or there was no stop left in the plan, a new plan
        rest = [list(stint) for stint in self.stints[1:]]
        if rest:
            rest[0][0] += laps_to_go - sum(stint[0] for stint in rest)
            fits = [self.stint_push(stint[0], stint[1]) if stint[0] >= 1 else None for stint in rest]
            still_legal = not need_another or len(set(self.compounds_used) | {stint[1] for stint in rest}) >= 2
            if all(fits) and still_legal:
                for stint, fit in zip(rest, fits):
                    stint[2] = fit[1]
                self.stints = rest
                self.pit_stop(rest[0][1])
                self.stops_seen = self.pit_stops
                self.set_stint(laps_to_go)
                return True
        self.stints = []
        self.plan_stints(laps_to_go, need_another=need_another)
        self.pit_stop(self.stints[0][1])
        self.stops_seen = self.pit_stops
        self.set_stint(laps_to_go)
        return True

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
        for push, level in self.levels.items():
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
        if laps_to_go is not None and laps_to_go > TREAD_LAPS and self.wrong_tires() and random.random() < TREAD_REACTION:
            # the weather turned: in for the other kind of tire (the plan is made again from there)
            self.pit_stop(self.choose_compound(laps_to_go, need_another))
            if self.stints is None:
                self.strategy = self.choose_strat(laps_to_go)
            return True
        if self.stints is not None and laps_to_go is not None:
            return self.check_planned_stop(laps_to_go, need_another)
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

