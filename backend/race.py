""" Module that imports the Car and AI classed to run the races """

import math
import random
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from backend.car import FORCED_PIT_PENALTY, FUEL_PER_LAP, PIT_STOP_TIME, SC_PIT_TIME
from backend.modes import STAGE_CAUTION_LAPS, STAGE_POINTS
from backend.car_ai import AI
from backend.names import surname
from backend.drivers import profile_of
from backend.highlights import stories as highlight_stories, feed_posts as highlight_posts
from backend.race_names import running_text
from backend.radio_team import ODD_CHANCE, ODD_EVENTS, ROLE_NAMES, TEAM_ROLES
from backend.feed import (BOOTH, BOOTH_LINES, BOOTH_PER_LAP, FEED_CHANCE, POSTERS, POSTS, POSTS_PER_LAP, PRE_RACE,
                          AFTER_BOOTH, AFTER_POSTS, AFTERMATH, DRIVER_REPLIES, DRIVER_REPLY_SHARE, LATE_BOOTH, LATE_POSTS,
                          LATE_REPLY_CHANCE, REPLIES, REPLY_CHANCE, ARGUE_CHANCE, ARGUE_LENGTH, ARGUERS, ARGUMENT)
from backend.radio import _pick
from backend.radio import (CHANCE, TRACK_LINES, WEATHER_TALK, WEATHER_WORDS, messages_this_lap, radio_exchange,
                           radio_line, weather_change, winner_line)
from backend import phenomena
from backend import weather as weather_rules
from backend.tracks import TRACKS
from backend.weather import CALM, EFFECTS, WARNING_LAPS


# The weather the forecast can bring: the wet kind (the teams reach for rain tires), and the calm
# kind, which clears whatever was there; and what's clearing, in a word
WET = {"Rain", "Downpour", "Thunderstorm", "Typhoon", "Hail"}
CALM_SKIES = {"Sunny", "Partly Cloudy", "Cloudy"}
CLEARING_WORDS = {"Rain": "rain", "Downpour": "rain", "Thunderstorm": "storm", "Typhoon": "typhoon", "Hail": "hail",
                  "Snow": "snow", "Blizzard": "blizzard", "Fog": "fog", "Sandstorm": "sandstorm", "Heatwave": "heat"}
# The day's moments the feed marks as the track's clock passes them (hours, local time)
DAY_MARKS = ((18.5, "golden"), (19.75, "dusk"), (0.0, "midnight"), (6.0, "dawn"))
# Big cities the feed checks the time in, for whoever's watching at a silly hour
WORLD = (("New York", "America/New_York"), ("Los Angeles", "America/Los_Angeles"), ("London", "Europe/London"),
         ("Paris", "Europe/Paris"), ("Dubai", "Asia/Dubai"), ("Tokyo", "Asia/Tokyo"), ("Sydney", "Australia/Sydney"),
         ("São Paulo", "America/Sao_Paulo"), ("Ho Chi Minh City", "Asia/Ho_Chi_Minh"))
# A country's time zone, for the drivers' hometowns (the United States, Canada and Australia go by longitude)
COUNTRY_ZONES = {"NL": "Europe/Amsterdam", "GB": "Europe/London", "MC": "Europe/Monaco", "ES": "Europe/Madrid",
                 "MX": "America/Mexico_City", "DE": "Europe/Berlin", "JP": "Asia/Tokyo", "FR": "Europe/Paris",
                 "KR": "Asia/Seoul", "VN": "Asia/Ho_Chi_Minh", "IT": "Europe/Rome", "BE": "Europe/Brussels",
                 "BR": "America/Sao_Paulo", "TH": "Asia/Bangkok", "FI": "Europe/Helsinki", "DK": "Europe/Copenhagen",
                 "CN": "Asia/Shanghai", "NZ": "Pacific/Auckland", "AR": "America/Argentina/Buenos_Aires"}


def clock_words(moment):
    """A time as the feed says it: "3:14 am"."""
    return f"{(moment.hour % 12) or 12}:{moment.minute:02d} {'am' if moment.hour < 12 else 'pm'}"


def home_zone(home, flag):
    """The time zone of a driver's hometown ({place, coords}) in their country (by flag); None if unknown."""
    if not flag or len(flag) != 2:
        return None
    code = "".join(chr(ord(letter) - 0x1F1E6 + 65) for letter in flag)
    lon = (home or {}).get("coords", [0, None])[1]
    if code == "US" and lon is not None:
        return ("America/New_York" if lon > -86.5 else "America/Chicago" if lon > -101 else
                "America/Denver" if lon > -114 else "America/Los_Angeles")
    if code == "CA" and lon is not None:
        return "America/Toronto" if lon > -90 else "America/Winnipeg" if lon > -102 else "America/Edmonton" if lon > -120 else "America/Vancouver"
    if code == "AU" and lon is not None:
        return "Australia/Perth" if lon < 129 else "Australia/Adelaide" if lon < 141 else "Australia/Melbourne"
    return COUNTRY_ZONES.get(code)

CRASH_CHANCE_IN_1000 = 20  # rolls of 0-20 out of 0-1000: about 2% per lap, 5 or 6 crashes a race
# A crash brings out the safety car for a few laps. Behind it the field closes up: every lap
# each gap shrinks to SC_SQUEEZE of itself, but never under SC_MIN_GAP, and the order stays.
SAFETY_CAR_LAPS = (3, 5)
SC_SQUEEZE = 0.45
SC_MIN_GAP = 0.6
# Race control's other notices, rolled each lap on the radio's dice (they don't change the race)
TRACK_LIMITS_CHANCE = 0.012
INCIDENT_CHANCE = 0.015
# Each lap splits into three sectors, roughly these shares of the lap. A car's sectors vary
# a little lap to lap (more in bad weather), so sector bests move around like real timing.
SECTOR_SHARES = (0.33, 0.35, 0.32)
SECTOR_SPREAD = 0.01
# Winning margins, in seconds, that get the winner talking about them. Half of all races are
# won by under 0.75 s; about one in ten by under 0.3 s, and one in ten by 3 s or more.
PHOTO_FINISH = 0.3
RUNAWAY_WIN = 3.0

# Team radio: what counts as a windy day, a runaway leader, and tires on their last legs
WINDY = 22            # mph
LONELY_LEAD = 8.0     # seconds
BATTLE_LAPS = 5        # how many laps back the battle widget looks to see if a gap is closing
BATTLE_STEADY = 0.05   # a gap changing by less than this a lap, in seconds, counts as holding
TEAM_TIRES = 12        # percent of tire left when the crew chief starts shouting
TEAM_FUEL_LAPS = 5     # laps of fuel left when the crew chief starts shouting
TEAM_CLOSE_LAPS = 6    # the team talks about a car you'll catch, or that will catch you, within this many laps
TEAM_CLOSE_GAP = 0.3   # but not one that's already alongside (seconds)
LONELY_GAP = 5.0       # seconds clear ahead and behind before the strategist says to save the tires
FINAL_CALL = 5         # laps to go when the boss makes the last call
RECENT_POSTERS = 6     # a post isn't by any of the last this-many posters, when someone else has something to say
# How many likes a post gets, from and to, by who posted it
LIKES = {"star": (20_000, 900_000), "driver": (8_000, 300_000), "brand": (2_000, 90_000), "media": (400, 40_000),
         "fan": (9, 9_000)}
WORN_TIRES = 15       # percent
# The clock for what's said (the feed, the radio, race control): real seconds from the green
# flag, negative before it. Things said on a lap are spread through that lap, in order.
PRE_RACE_TALK = (-25 * 60, -60)   # the build-up: from 25 minutes before the start to a minute before
AFTER_TALK = 40 * 60              # the finished screen's first reactions: within 40 minutes of the flag
LATE_TALK = (45, 240)             # and then one every this many seconds
# The sky in words, for the feed (see Race.day_fields)
SKY = {"Sunny": "sunshine", "Partly Cloudy": "sun and cloud", "Cloudy": "grey skies", "Rain": "rain", "Fog": "fog",
       "Thunderstorm": "thunderstorms", "Downpour": "pouring rain", "Hail": "hail", "Typhoon": "typhoon winds",
       "Snow": "snow", "Blizzard": "a blizzard", "Sandstorm": "blowing sand", "Heatwave": "blazing sun"}
# Nothing quotes the race's length if something did in the last this-many things in the feed
LAPS_EVERY = 12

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
        self.retired = []       # NASCAR: cars out of the race ({"car", "laps", "cause"}), classified behind the running ones
        self.lap_map = None
        self.lap_count = 267
        self.mode = "sandbox" # the kind of race (see backend.modes)
        # The engine's arithmetic is tuned around a 30.5 second lap. A real lap at this track
        # is `scale` times that, and every time shown or spoken is in real seconds: see real().
        self.scale = 1.0
        # The race's rules (see backend.modes.rules): what a stop costs in the engine's seconds,
        # how fast tires and fuel go, refuelling, and tire compounds. Cars take them on when made.
        self.set_rules({})
        self.standings = [] # sorted list of cars
        self.starting_gaps = [i * 0.2 for i in range(16)]
        self.events = [] # race feed: crashes, pit stops, penalties
        self.track = None # track and weather, picked when the race is set up
        self.weather = CALM # what the weather does to the racing (see backend.weather)
        self.fastest_lap = None # the race's fastest lap: who, which lap, and the time
        self.radio_rng = random.Random() # team radio has its own dice, apart from the race's
        self.radio_said = Counter() # how often each radio line has been said this race (see radio.MOST_TIMES)
        self.team_calls = set() # the team's once-a-stint calls already made: (call, car, stops so far)
        self.feed = [] # the commentary booth and the internet on the race (see backend.feed)
        self.feed_said = Counter() # how often each feed line has been used this race
        self.lead_changes = 0 # how many times the lead has changed hands
        self.laps_led = Counter() # how many laps each car has led, by car number
        self.aftermath = [] # what's said after the flag, for the finished screen (see wrap_up)
        self.after_fields = {} # the race's story in words, for what is said later (see later_reaction)
        self.awards = [] # the race's awards, for the finished screen (see give_awards)
        self.highlights = [] # the race's story, a few lines from each outlet, for the finished screen (backend/highlights.py)
        self.recorded = False # whether this race has been added to the leaderboard
        self.odd_seen = set() # the odd events (radio_team.ODD_EVENTS) that have happened this race
        self.phenomena = [] # what the sky and the ground will do this race, and on which laps (backend/phenomena.py)
        self.winner_quote = None # what the winner said crossing the line, for the podium
        self.trace = [] # every car's gap to the leader after each lap, for the race trace chart
        self.stints = {} # each car's stints, by car number: [first lap, last lap, compound, stops before it, tire left], for the tire chart
        self.snapshots = {} # the race as it stood at each lap, for going back through them (kept by routes)
        self.best_sectors = [None, None, None] # the race's best time in each sector: time and car
        self.safety_car = 0 # laps the safety car is still out for
        self.under_review = [] # incidents race control is looking at: (lap to answer, cars)
        self.reset_clock()
        self.fight_queue = [] # the rest of an argument on the finished screen, still to come one comment at a time

    def reset_clock(self):
        """The clock for what's said goes back to the build-up before the start."""
        self.talk_window = PRE_RACE_TALK   # the stretch of race time being talked about now
        self.talk_last = None              # the time of the last thing said
        self.clock_rng = random.Random()   # its own dice, so timing what's said never changes the race

    def stamp(self):
        """
        A time for something said now, on the race clock (real seconds from the green flag,
        negative before it): later than the last thing said, and inside the stretch of the race
        being talked about (the lap just run, the build-up, or the time after the flag).
        """
        start, end = self.talk_window
        last = start if self.talk_last is None else max(self.talk_last, start)
        at = max(last, last + self.clock_rng.uniform(0.15, 0.45) * (end - last))
        self.talk_last = at
        return round(at, 1)

    def leader_clock(self):
        """The leader's race time, in real seconds: the race clock."""
        return self.real(min((car.total_race_time for car in self.cars), default=0))

    def said_when(self):
        """When something was said, for a feed item: the race clock, and the weather then."""
        weather = (self.track or {}).get("weather", {})
        return {"at": self.stamp(), "sky": weather.get("condition"), "temp": weather.get("temperature")}

    def log_event(self, lap, text, kind, car=None, **extra):
        """
        Records something that happened in the race, for the dashboard's race feed.

        Args:
            lap (int): The lap it happened on.
            text (str): What happened, e.g. "CHA crashed".
            kind (str): "start", "weather", "control", "crash", "pit", "penalty", "strategy" or "radio".
            car (Car or AI, optional): The car involved, used to flag player cars.
            **extra: More fields for the event, e.g. a radio message's speaker and mood.
        """
        self.events.append({
            "lap": lap,
            "text": text,
            "kind": kind,
            "car": car.number if car is not None else None,
            "player": car is not None and not isinstance(car, AI),
            "at": self.stamp(),
            **extra
        })

    def set_rules(self, rules):
        """Sets the race's rules (backend.modes.rules); anything left out is the engine's own."""
        self.pit_time = rules.get("pit_time", PIT_STOP_TIME)
        self.sc_pit_time = rules.get("sc_pit_time", SC_PIT_TIME)
        self.penalty_time = rules.get("penalty_time", FORCED_PIT_PENALTY)
        self.tire_factor = rules.get("tire_factor", 1.0)
        self.falloff_factor = rules.get("falloff_factor", 1.0)   # NASCAR: set so the tires lose the season's measured pace
        self.push_levels = rules.get("push_levels")              # NASCAR: the balanced ladder (None: the engine's own)
        self.fuel_per_lap = rules.get("fuel_per_lap", FUEL_PER_LAP)
        self.refuel = rules.get("refuel", True)
        self.compounds = rules.get("compounds", False)
        self.wet_seen = False   # the track has been wet at some point: the two-compound rule is off
        self.stages = list(rules.get("stages", []))   # NASCAR: the laps the first two stages end on
        self.stage_points = Counter()                  # stage points scored, by car number
        self.stage_winners = []                        # each stage ended so far: stage, lap, number, name

    def stage_now(self, lap=None):
        """The stage a lap is in (1, 2, or 3 for the final stage), and the lap it ends on; (None, None) without stages."""
        if not self.stages:
            return None, None
        lap = self.lap if lap is None else lap
        for number, end in enumerate(self.stages, start=1):
            if lap <= end:
                return number, end
        return len(self.stages) + 1, self.lap_count

    def end_stage(self, lap):
        """
        A NASCAR stage ends: the top ten score stage points (10 down to 1), race control says
        who won it, and the field goes under caution for the stage break.
        """
        stage = self.stages.index(lap) + 1
        order = sorted(self.cars, key=lambda car: car.total_race_time)
        for car, points in zip(order, STAGE_POINTS):
            self.stage_points[car.number] += points
        winner = order[0]
        self.stage_winners.append({"stage": stage, "lap": lap, "number": winner.number, "name": winner.name})
        self.control(lap, f"END OF STAGE {stage} · {self.tag(winner)} WINS THE STAGE", "stage", winner)
        already_out = self.safety_car > 0
        self.safety_car = max(self.safety_car, STAGE_CAUTION_LAPS)
        self.set_caution(True)
        if not already_out:
            self.control(lap, "CAUTION · STAGE BREAK", "sc_out")

    def needs_compound(self, car):
        """Whether the rules still need this car to run a second compound: a dry race with compounds."""
        return bool(self.compounds and car.compound and not self.wet_seen and len(set(car.compounds_used)) < 2)

    def check_compounds(self, lap):
        """
        At the flag in a race with compounds: a car that ran one compound only, in a race that
        stayed dry, gets a time penalty (penalty_time), the way a forced stop does.
        """
        for car in self.cars:
            if self.needs_compound(car):
                car.total_race_time += self.penalty_time
                car.compound_penalty = True
                self.log_event(lap, f"{car.name} ran one compound only, {round(self.real(self.penalty_time))}s penalty",
                               "penalty", car, compound=True)
                self.control(lap, f"{self.tag(car)} · ONE TIRE COMPOUND ONLY · {round(self.real(self.penalty_time))}S PENALTY",
                             "penalty", car)

    def set_track(self, track):
        """
        Sets the track and race-day weather, and lets the weather work on every car.

        Args:
            track (dict): From backend.tracks.pick_race_day.
        """
        self.track = track
        self.weather = EFFECTS.get(track["weather"]["condition"], CALM) if track else CALM
        self.wet_seen = self.wet_seen or self.weather.surface not in ("Dry", "Scorching")
        for car in self.cars:
            car.weather = self.weather

    def upcoming_weather(self):
        """The weather changes still to come: {"lap", "condition"}, the change after that lap."""
        return [change for change in (self.track or {}).get("forecast", []) if change["lap"] >= self.lap - 1]

    def update_weather(self, lap):
        """
        Moves the weather on when the forecast says so, after a heads-up from race control
        WARNING_LAPS laps before.

        Args:
            lap (int): The lap just run.
        """
        dry = {"Sunny", "Partly Cloudy", "Cloudy", "Heatwave"}
        for change in (self.track or {}).get("forecast", []):
            if change["lap"] - lap == WARNING_LAPS:
                clearing = change["condition"] in dry and self.track["weather"]["condition"] not in dry
                text = f"CLEARING IN {WARNING_LAPS} LAPS" if clearing else f"{change['condition'].upper()} EXPECTED IN {WARNING_LAPS} LAPS"
                self.log_event(lap, text, "weather", code="forecast",
                               condition=change["condition"], was=self.track["weather"]["condition"])
            elif change["lap"] == lap:
                self.set_weather(change["condition"], lap)

    def set_weather(self, condition, lap):
        """
        Changes the weather mid-race: the racing effects switch over, and the temperature,
        wind, and humidity follow the new conditions.
        """
        weather = self.track["weather"]
        was = weather["condition"]
        place = next((track for track in TRACKS if track["id"] == self.track["id"]), None)
        coolest, warmest = place["temperature"] if place else (60, 80)
        temperature, high, low = weather_rules.temperatures(condition, coolest, warmest, random)
        weather.update(condition=condition, temperature=temperature, high=high, low=low,
                       **weather_rules.air(condition, random), **weather_rules.describe(condition))
        self.weather = EFFECTS.get(condition, CALM)
        self.wet_seen = self.wet_seen or self.weather.surface not in ("Dry", "Scorching")
        for car in self.cars:
            car.weather = self.weather
        self.log_event(lap, f"{condition.upper()} · TRACK {weather['surface'].upper()}", "weather", code="change",
                       condition=condition, was=was)

    def add_car(self, car):
        """
        Adds a car to the race.

        Args:
            car (Car or AI): The car to be added to the race.
        """

        self.cars.append(car)
        car.weather = self.weather
        car.tread = car.wants() or "dry"     # on the grid: the tires the track wants
        car.caution = self.safety_car > 0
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

            if car.check_pit_stop(self.lap_count - self.lap + 1, self.needs_compound(car)):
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

    def update_phenomena(self, lap):
        """
        What the sky and the ground do on the lap just run (backend/phenomena.py): race control
        says when each begins and ends (an eclipse a few laps ahead, too), and a driver says
        something on the radio. An earthquake puts the field behind the safety car while the
        track is checked; the worst of an extreme makes the weather slower and riskier.
        """
        for item in self.phenomena:
            kind = item["kind"]
            begins, over = phenomena.NOTICES[kind]
            words = {"magnitude": item.get("magnitude"), "NAME": (item.get("name") or "").upper()}
            if kind == "eclipse" and item["from"] - lap == phenomena.WARNING_LAPS:
                self.control(lap, phenomena.WARNING.format(laps=phenomena.WARNING_LAPS), "sky_warning")
            if lap == item["from"]:
                self.log_event(lap, begins.format(**words), "control", code="sky", sky=kind,
                               magnitude=item.get("magnitude"), surge=item.get("name"))
                if kind == "earthquake" and self.lap_count - lap > 6:
                    self.inspect_track(lap)
                if kind == "surge":
                    self.worsen_weather(True)
                if len(self.cars) > 1:
                    car = self.radio_rng.choice(self.cars)
                    rival = self.radio_rng.choice([other for other in self.cars if other is not car])
                    pick = radio_line(f"sky:{kind}", self.radio_rng, self.radio_said, name=car.name, rival=rival.name)
                    if pick:
                        self.log_event(lap, pick[1], "radio", car, speaker=car.name, mood=pick[0])
            if over and lap == (item["from"] + 1 if kind == "earthquake" else item["to"]):
                self.control(lap, over.format(**words), "sky_over")
                if kind == "surge":
                    self.worsen_weather(False)

    def sky_now(self):
        """What's in the sky or under the track right now, for the page: each with how much of it there is, 0 to 1."""
        lap = self.lap - 1
        return [{**item, "amount": phenomena.amount(item, lap)} for item in self.phenomena if item["from"] <= lap <= item["to"]]

    def inspect_track(self, lap):
        """The safety car, for a few laps, while the track is checked after an earthquake."""
        # Formula 1's model tells a safety car from a virtual one: a virtual one that's out becomes the real thing
        virtual = getattr(self, "neutral", None) == "vsc"
        already = self.safety_car > 0 and not virtual
        self.safety_car = max(self.safety_car, random.randint(*phenomena.INSPECTION_LAPS))
        if self.mode == "f1" and getattr(self, "neutral", 0) in (None, "vsc"):
            self.neutral = "sc"
        self.set_caution(True)
        if not already:
            self.control(lap, "SAFETY CAR DEPLOYED", "sc_out")

    def worsen_weather(self, on):
        """The worst of an extreme: slower and easier to crash in than the weather it comes out of, until it eases."""
        usual = EFFECTS.get(((self.track or {}).get("weather") or {}).get("condition"), CALM)
        self.weather = usual._replace(pace=usual.pace * phenomena.SURGE_PACE, crash=usual.crash * phenomena.SURGE_CRASH) if on else usual
        for car in self.cars:
            car.weather = self.weather

    def next_lap(self):
        """
        Advances the race by one lap, updating the AI push levels and recalculating dirty air effects.
        """
        lap_run = self.lap
        order_before = [car.number for car in sorted(self.cars, key=lambda car: car.total_race_time)]
        fastest_before = self.fastest_lap
        events_before = len(self.events)
        caution = self.safety_car > 0
        lap_start = self.leader_clock()
        self.talk_window = (lap_start, lap_start + self.real(30.5))   # until the lap is run, roughly a lap
        self.update_auto_strategy(lap_run)
        self.update_ai_push()
        self.advance_lap()
        self.record_fastest_lap(lap_run)
        self.record_sectors()
        if caution:
            self.squeeze_field()   # nobody races behind the safety car; the field closes up
        else:
            self.calc_dirty_air()
        for car in self.cars:
            reason = car.force_pit(car.choose_compound(self.lap_count - lap_run, self.needs_compound(car)))
            if reason:
                self.log_event(lap_run, f"{car.name} {reason}, {round(self.real(car.penalty_time))}s penalty", "penalty", car)
        if self.is_finished():
            self.check_compounds(lap_run)
        if caution:
            self.count_down_safety_car(lap_run)
        self.maybe_crash(lap_run)
        self.update_weather(lap_run)
        self.update_phenomena(lap_run)
        self.race_control(lap_run)
        self.get_best_time()
        self.talk_window = (lap_start, max(lap_start, self.leader_clock()))
        if lap_run in self.stages:
            self.end_stage(lap_run)
        self.record_trace(lap_run)
        self.team_radio(lap_run, order_before, fastest_before, events_before)
        self.broadcast(lap_run, order_before, fastest_before, events_before)


    def record_trace(self, lap):
        """
        Notes the leader's race time and every car's gap to the leader after a lap (lap 0
        is the starting grid), for the race trace chart.

        Args:
            lap (int): The lap just run.
        """
        leader = min((car.total_race_time for car in self.cars), default=0)
        self.trace.append({"lap": lap, "leader": round(leader, 2),
                           "gaps": {car.number: round(car.total_race_time - leader, 2) for car in self.cars}})
        if lap > 0 and self.cars:
            self.laps_led[min(self.cars, key=lambda car: car.total_race_time).number] += 1
        # each car's stints: a stop (made between laps) starts a new one on the lap after it
        for car in self.cars if lap > 0 else []:
            stints = self.stints.setdefault(car.number, [])
            if not stints or car.pit_stops != stints[-1][3]:
                stints.append([lap, lap, car.compound, car.pit_stops, car.tire_life])
            else:
                stints[-1][1], stints[-1][4] = lap, car.tire_life

    def real(self, seconds):
        """Engine seconds as real ones at this track: what goes on screen and into anything said."""
        return seconds * self.scale

    def lap_text(self, seconds):
        """A lap time as racing writes it, in real seconds: 31.280, or 1:23.280 past the minute."""
        seconds = self.real(seconds)
        return f"{seconds:.3f}" if seconds < 60 else f"{int(seconds // 60)}:{seconds % 60:06.3f}"

    def grid(self):
        """Where each car started: {car number: place on the grid}, from the gaps before lap 1."""
        if not self.trace:
            return {}
        gaps = self.trace[0]["gaps"]
        return {number: place + 1 for place, number in enumerate(sorted(gaps, key=gaps.get))}

    def local_time(self, seconds=0):
        """
        The time at the track (today's date, in the track's own time zone) so many engine
        seconds into the race; None for a track without a zone.
        """
        track = self.track or {}
        try:
            zone = ZoneInfo(track["zone"])
        except (KeyError, ValueError, OSError):
            return None
        midnight = datetime.now(zone).replace(hour=0, minute=0, second=0, microsecond=0)
        return midnight + timedelta(minutes=track.get("start_time", 14 * 60), seconds=self.real(seconds))

    def clock_moments(self, before, after, sky):
        """
        The moments of the day the track's clock passed on the lap just run, each said once:
        the golden hour on a sunny evening, sunset, midnight and sunrise (DAY_MARKS).

        Args:
            before, after (float): The leader's engine seconds before and after the lap.
            sky (str): The weather's condition.
        """
        start = (self.track or {}).get("start_time")
        if start is None:
            return []
        hour = lambda seconds: (start + self.real(seconds) / 60) / 60
        then, now = hour(before), hour(after)
        passed = []
        for mark, moment in DAY_MARKS:
            # the mark today or tomorrow (a long race can run past midnight)
            if any(then < mark + day <= now for day in (0, 24, 48)):
                if moment == "golden" and (sky not in ("Sunny", "Partly Cloudy", "Heatwave") or (self.track or {}).get("night")):
                    continue
                passed.append(moment)
        return passed

    def world_fields(self, seconds, home=None, flag=None):
        """
        The time elsewhere, for the feed. "owl": a big city where it's the middle of the night
        right now (and "owltime" there), if there's one; "hometime", "home" and "homepart" for
        the leader's hometown when it's in another time zone. Empty without a zone.
        """
        here = self.local_time(seconds)
        if here is None:
            return {}
        fields = {}
        offset = here.utcoffset()
        night = [(city, here.astimezone(ZoneInfo(zone))) for city, zone in WORLD
                 if here.astimezone(ZoneInfo(zone)).utcoffset() != offset and here.astimezone(ZoneInfo(zone)).hour < 5]
        if night:
            city, there = min(night, key=lambda item: abs(item[1].hour + item[1].minute / 60 - 3))   # the one nearest 3 am
            fields.update(owl=city, owltime=clock_words(there))
        zone = home_zone(home, flag)
        if zone and home and home.get("place"):
            there = here.astimezone(ZoneInfo(zone))
            if there.utcoffset() != offset:
                part = "late" if there.hour >= 23 or there.hour < 6 else "early" if there.hour < 10 else "day"
                fields.update(home=home["place"].split(",")[0], hometime=clock_words(there), homepart=part)
        return fields

    def day_fields(self, seconds=0):
        """
        The day, in words for the feed: the town, the sky, the local time and the part of
        the day, the humidity, and the day's high and low.

        Args:
            seconds (float): Engine seconds since the start (the leader's race time), for the clock.
        """
        track = self.track or {}
        air = track.get("weather", {})
        minutes = (track.get("start_time", 14 * 60) + self.real(seconds) / 60) % (24 * 60)
        hour = int(minutes // 60)
        dark = hour >= 20 or hour < 6
        daypart = "night" if dark else "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
        sky = SKY.get(air.get("condition"), "sunshine")
        if dark and sky in ("sunshine", "blazing sun"):
            sky = "clear skies"
        clock = f"{(hour % 12) or 12}:{int(minutes % 60):02d} {'am' if hour < 12 else 'pm'}"
        return {"city": track.get("location", "town").split(",")[0], "sky": sky, "Sky": sky[0].upper() + sky[1:],
                "time": clock, "daypart": daypart, "Daypart": daypart.capitalize(), "humid": air.get("humidity", 50),
                "high": air.get("high", 75), "low": air.get("low", 60)}

    def pre_race(self):
        """
        Before the start (lap 0): a few things in the feed building the race up, with the
        day's real details (the track, the laps, the weather, who's on pole, the players),
        and a few calls on the radio from the grid: two drivers, and each player's crew
        chief, strategist or spotter.
        """
        if len(self.cars) < 2:
            return
        rng = self.radio_rng
        order = sorted(self.cars, key=lambda car: car.total_race_time)
        players = [car for car in self.cars if not isinstance(car, AI)]
        weather = (self.track or {}).get("weather", {})
        fields = {"leader": surname(order[0].name), "rival": surname(order[1].name), "driver": surname(order[0].name),
                  "track": (self.track or {}).get("short", "the track"), "laps": self.lap_count, "lap": 0, "togo": self.lap_count,
                  "place": 1, "temp": weather.get("temperature", 70), "wind": weather.get("wind", 5),
                  "grip": weather.get("grip", 100), "surface": weather.get("surface", "Dry").lower(), "gap": "0.2",
                  "best": "--", "bestby": surname(order[0].name),
                  "p1": surname(players[0].name) if players else "the rookie",
                  "p2": surname(players[-1].name) if players else "the other rookie", **self.day_fields()}
        event = (self.track or {}).get("event")
        if event:
            # the race has a title: the booth says which race this is before anything else
            self.post("booth", "event", 0, {**fields, "event": event["title"], "EVENT": event["title"].upper(),
                                              "running": running_text(event.get("running", 1))})
        self.post("booth", "pre", 0, fields)
        for _ in range(rng.randint(*PRE_RACE) - 1):
            self.post("social", "pre", 0, fields)

        for car in rng.sample(self.cars, 2):
            rival = rng.choice([other for other in self.cars if other is not car])
            pick = radio_line("pre_race", rng, self.radio_said, name=car.name, rival=rival.name)
            if pick:
                self.log_event(0, pick[1], "radio", car, speaker=car.name, mood=pick[0])
        calls = ["team_grid_chief", "team_grid_strategist", "team_grid_spotter"]
        rng.shuffle(calls)
        for car, situation in zip(players, calls):
            pick = radio_line(situation, rng, self.radio_said, **{**fields, "driver": surname(car.name)})
            if pick:
                role = TEAM_ROLES[situation]
                self.log_event(0, pick[1], "radio", car, speaker=f"{car.name}'s {ROLE_NAMES[role]}", mood=pick[0],
                               engineer=True, role=role)
        self.talk_window = (0, 0)   # what comes next is at the green flag

    def wrap_up(self):
        """
        What's said once the flag has fallen, for the finished screen: the race in numbers,
        the booth's verdict, the boss to each player about where they finished, a beaten
        driver on the radio, and the internet. Between AFTERMATH[0] and AFTERMATH[1] things,
        all of them about this race.
        """
        rng = self.radio_rng
        # every car, as classified: a car out of the race behind the running ones (a player
        # whose car retired still hears from their boss)
        order = self.classified()
        running = sorted(self.cars, key=lambda car: car.total_race_time)
        if len(running) < 3 or self.aftermath:
            return
        started = self.grid()
        finished = {car.number: place + 1 for place, car in enumerate(order)}
        mover = max(running, key=lambda car: started.get(car.number, finished[car.number]) - finished[car.number])
        gained = started.get(mover.number, finished[mover.number]) - finished[mover.number]
        crashes = sum(1 for event in self.events if event["kind"] == "crash")
        cautions = sum(1 for event in self.events if event["kind"] == "control" and event.get("code") == "sc_out")
        count = lambda number, word: f"{number} {word}{'' if number == 1 else 's' if not word.endswith('h') else 'es'}"
        best = self.fastest_lap or {}
        margin = self.real(order[1].total_race_time - order[0].total_race_time)
        fields = {"winner": surname(order[0].name), "second": surname(order[1].name), "third": surname(order[2].name),
                  "margin": f"{margin:.2f}" if margin < 10 else f"{margin:.1f}", "laps": self.lap_count,
                  "track": (self.track or {}).get("short", "the track"), "changes": count(self.lead_changes, "lead change"),
                  "crashes": count(crashes, "crash") if crashes else "No crashes", "best": self.lap_text(best.get("time", 0)),
                  "bestby": surname(best["name"]) if best.get("name") else surname(order[0].name),
                  "mover": surname(mover.name), "gained": gained}
        players = sorted((car for car in order if not isinstance(car, AI)), key=lambda car: car.ai_or_player)
        for slot, car in enumerate(players[:2] + [order[-1]] * (2 - len(players[:2])), start=1):
            fields[f"p{slot}"], fields[f"p{slot}place"] = surname(car.name), finished[car.number]
        self.after_fields = fields
        self.give_awards(order, started, finished)
        self.highlights = highlight_stories(self, order, started, finished, rng)
        items = []
        stat = lambda label, value: items.append({"kind": "stat", "label": label, "text": str(value)})
        stat("Winning margin", f"{fields['margin']}s")
        stat("Lead changes", self.lead_changes)
        if best:
            stat("Fastest lap", f"{fields['best']} · {fields['bestby']}")
        if gained > 0:
            stat("Most places gained", f"{fields['mover']} +{gained}")
        stat("Crashes", crashes)
        stat("Safety cars", cautions)

        def said(source, pool, who_of):
            pick = _pick(pool, rng, self.feed_said, lambda item: ("after", item[1]))
            if pick:
                self.feed_said[("late", pick[1])] += 1          # so it isn't said again later (see later_reaction)
                items.append({**who_of(pick[0]), "kind": source, "text": pick[1].format(**fields)})
        booth = lambda voice: {"who": BOOTH[voice], "voice": voice}
        account = lambda key: dict(zip(("who", "handle", "group"), POSTERS[key]))

        said("booth", [line for line in AFTER_BOOTH if line[0] == "lead"], booth)
        # the boss, to each player: how the finish compares with the start
        for car in sorted((car for car in order if not isinstance(car, AI)), key=lambda car: car.ai_or_player):
            place, start = finished[car.number], started.get(car.number, finished[car.number])
            mood = "great" if place <= 3 or start - place >= 4 else "bad" if place - start >= 4 or place >= len(order) - 2 else "fine"
            pick = radio_line(f"team_result_{mood}", rng, self.radio_said, driver=surname(car.name), place=place, start=start)
            if pick:
                items.append({"kind": "radio", "who": f"{car.name}'s team boss", "role": "boss", "mood": pick[0], "text": pick[1],
                              "slot": car.ai_or_player})
        # the driver who came second, on the radio
        loser = radio_line("finish_loss", rng, self.radio_said, name=order[1].name, rival=order[0].name, place=2)
        if loser:
            items.append({"kind": "radio", "who": order[1].name, "mood": loser[0], "text": loser[1]})
        # then the booth and the internet, turn about, up to the count for this race
        target = min(AFTERMATH[1], max(len(items) + 3, rng.randint(*AFTERMATH)))     # always a few posts
        others = [line for line in AFTER_BOOTH if line[0] != "lead"]
        while len(items) < target:
            before = len(items)
            said("social", AFTER_POSTS, account)
            if len(items) < target and len(items) % 3 == 0:
                said("booth", others, booth)
            if len(items) == before:
                break
        # the highlights are the Feed's own: the reports, the press conference and the debriefs go in
        # among the rest, a couple of posts apart
        said_from = next((index for index, item in enumerate(items) if item["kind"] != "stat"), len(items))
        for index, post in enumerate(highlight_posts(self.highlights)):
            items.insert(min(len(items), said_from + 1 + index * 3), post)
        finish = self.leader_clock()
        self.talk_window = (finish, finish + AFTER_TALK)
        for item in items:
            if item["kind"] != "stat":
                item.update(self.said_when())
        self.aftermath = items

    def give_awards(self, order, started, finished):
        """
        The race's awards, each worked out from what happened: who was best all round, who
        gained the most, who led the most, who finished strongest, and a few nobody wants.

        Args:
            order (list): The cars in finishing order.
            started, finished (dict): Each car number's place on the grid and at the flag.
        """
        from backend.leaderboard import points_for
        gain = lambda car: started.get(car.number, finished[car.number]) - finished[car.number]
        led = lambda car: self.laps_led.get(car.number, 0)
        best = self.fastest_lap or {}
        places = lambda count: f"{count} place{'' if count == 1 else 's'}"
        awards = []
        give = lambda title, car, detail: awards.append({"title": title, "who": car.name, "number": car.number, "detail": detail,
                                                         "slot": None if isinstance(car, AI) else car.ai_or_player})

        # Driver of the Day: the result, the places made up, the laps led and the fastest lap, all in one score
        score = lambda car: (points_for(finished[car.number]) + 2 * max(0, gain(car)) + 10 * led(car) / max(1, self.lap_count)
                             + (3 if best.get("number") == car.number else 0))
        star = max(order, key=score)
        give("Driver of the Day", star, f"P{finished[star.number]} from P{started.get(star.number, finished[star.number])}"
             + (f", led {led(star)} laps" if led(star) else ""))
        charger = max(order, key=gain)
        if gain(charger) > 0:
            give("Hard Charger", charger, f"gained {places(gain(charger))}")
        leader = max(order, key=led)
        if led(leader):
            give("Lap Leader", leader, f"led {led(leader)} of {self.lap_count} laps" + ("" if leader is order[0] else ", and didn't win"))
        if best.get("number") in finished:
            quickest = next(car for car in order if car.number == best["number"])
            give("Fastest Lap", quickest, f"{self.lap_text(best['time'])} on lap {best['lap']}")
        # The Closer: who made up the most over the last ten laps
        if len(self.trace) > 11:
            gaps = self.trace[-11]["gaps"]
            then = {number: place + 1 for place, number in enumerate(sorted(gaps, key=gaps.get))}
            late = lambda car: then.get(car.number, finished[car.number]) - finished[car.number]
            closer = max(order, key=late)
            if late(closer) > 0:
                give("The Closer", closer, f"gained {places(late(closer))} in the last ten laps")
        saver = min(order[:len(order) // 2], key=lambda car: (car.pit_stops, finished[car.number]))
        give("Easy on the Car", saver, f"P{finished[saver.number]} on {saver.pit_stops} stop{'' if saver.pit_stops == 1 else 's'}")
        rookies = [car for car in order if not isinstance(car, AI)]
        if rookies:
            give("Rookie of the Race", rookies[0], f"the best of the newcomers, P{finished[rookies[0].number]}")
        slider = min(order, key=gain)
        if gain(slider) < 0:
            give("Wrong Way", slider, f"lost {places(-gain(slider))}")
        crashed = [event["car"] for event in self.events if event["kind"] == "crash"]
        if crashed:
            worst = max(set(crashed), key=crashed.count)
            wrecker = next((car for car in order if car.number == worst), None)
            if wrecker:
                give("Body Shop's Favorite", wrecker, f"{crashed.count(worst)} crash{'' if crashed.count(worst) == 1 else 'es'}")
        # last: out of the race on its lap, or a time behind the winner (an out car's time stops early)
        spoon = order[-1]
        out_lap = next((out["laps"] for out in self.retired if out["car"] is spoon), None)
        give("Wooden Spoon", spoon, f"last, out on lap {out_lap}" if out_lap
             else f"last, {self.real(spoon.total_race_time - order[0].total_race_time):.1f}s behind")
        self.awards = awards

    def later_reaction(self):
        """
        One more thing said after the flag, for a finished screen that's still open: a post
        or a line from the booth that hasn't been used, or somebody answering the last post
        (sometimes a driver it named). It's added to the aftermath.

        Returns:
            dict or None: The new item, or None once everything has been said.
        """
        if not self.aftermath or not self.after_fields:
            return None
        rng = self.radio_rng
        fields = {**self.after_fields, "leader": self.after_fields["winner"], "rival": self.after_fields["second"]}
        unsaid = lambda pool, key: [item for item in pool if not self.feed_said[("late", key(item))]]

        def use(key):
            self.feed_said[("late", key)] += 1

        # (a post with an account to answer: the highlights' reports have none)
        last = next((item for item in reversed(self.aftermath) if item["kind"] == "social" and item.get("handle")), None)

        def answer():
            """Somebody answering the last post: a driver it named, or another account. None if nobody has anything left."""
            if not last or self.aftermath[-1].get("reply_to"):
                return None                      # one answer at a time
            named = [car for car in self.cars if surname(car.name) in last["text"] and car.name != last["who"]]
            lines = unsaid(DRIVER_REPLIES, lambda text: text)

            def driver_answers():
                car, text = rng.choice(named), rng.choice(lines)
                use(text)
                return {"kind": "social", "who": car.name, "handle": f"{surname(car.name).replace(' ', '')}{car.number}",
                        "group": "driver", "text": text.format(to=last["handle"]), "reply_to": last["handle"]}

            if named and lines and rng.random() < DRIVER_REPLY_SHARE:
                return driver_answers()
            answers = [line for line in unsaid(REPLIES[last["group"] if last["group"] != "driver" else "star"], lambda line: line[1])
                       if POSTERS[line[0]][1] != last["handle"]]
            if not answers:
                # nobody else has anything left: a driver it named still can (so "nothing left" really is nothing)
                return driver_answers() if named and lines else None
            who, text = rng.choice(answers)
            use(text)
            name, handle, group = POSTERS[who]
            return {"kind": "social", "who": name, "handle": handle, "group": group,
                    "text": text.format(**{**fields, "to": last["handle"]}), "reply_to": last["handle"]}

        def fresh():
            """A new post, or now and then a line from the booth (its sign-off only once it has nothing else)."""
            pools = [("social", unsaid(LATE_POSTS + AFTER_POSTS, lambda line: line[1])),
                     ("booth", unsaid(LATE_BOOTH + AFTER_BOOTH, lambda line: line[1]))]
            pools = [(kind, pool) for kind, pool in pools if pool]
            if not pools:
                return None
            kind, pool = pools[0] if len(pools) == 1 or rng.random() < 0.78 else pools[1]
            who, text = rng.choice([line for line in pool if "That's all from" not in line[1]] or pool)
            use(text)
            if kind == "booth":
                return {"kind": "booth", "who": BOOTH[who], "voice": who, "text": text.format(**fields)}
            name, handle, group = POSTERS[who]
            return {"kind": "social", "who": name, "handle": handle, "group": group, "text": text.format(**fields)}

        # a fight going on under a post comes first, a comment at a time; otherwise an answer now
        # and then, or something new; when there's nothing new left, one last answer
        if self.fight_queue:
            item = self.fight_queue.pop(0)
        else:
            item = (answer() if rng.random() < LATE_REPLY_CHANCE else None) or fresh() or answer()
            if item is None:
                return None
            if item["kind"] == "social" and not item.get("reply_to") and rng.random() < 2 * ARGUE_CHANCE:
                voice = next((key for key, account in POSTERS.items() if account[1] == item["handle"]), None)
                self.fight_queue = self.fight(voice, item["handle"], item["group"], item["text"], fields, after=True)
        item["late"] = True
        last = self.talk_last if self.talk_last is not None else self.leader_clock()
        self.talk_window = (last, last + 2 * self.clock_rng.uniform(*LATE_TALK))
        item.update(self.said_when())
        self.aftermath.append(item)
        return item

    def post(self, source, key, lap, fields):
        """
        Adds one thing to the feed: a line from the booth ("booth") or a post ("social") for a
        moment, with the details filled in. False if everything for that moment has been said.
        """
        rng = self.radio_rng
        table = BOOTH_LINES if source == "booth" else POSTS
        if key not in table:
            return False
        # variety: nobody speaks twice running, and a post isn't by any of the last few posters
        kind = "booth" if source == "booth" else "social"
        lately = [item["voice"] for item in self.feed if item["kind"] == kind][-(1 if source == "booth" else RECENT_POSTERS):]
        pool = table[key]
        if any(item.get("laps") for item in self.feed[-LAPS_EVERY:]):
            pool = [item for item in pool if "{laps}" not in item[1]] or pool
        fresh = [item for item in pool if item[0] not in lately]
        if source == "booth" and fresh:
            # and the booth shares the microphone: besides the lead, whoever has spoken least goes next
            heard = Counter(item["voice"] for item in self.feed if item["kind"] == "booth")
            least = min(heard[item[0]] for item in fresh)
            fresh = [item for item in fresh if item[0] == "lead" or heard[item[0]] <= least]
        said = lambda item: (source, item[1])
        pick = (fresh and _pick(fresh, rng, self.feed_said, said)) or _pick(pool, rng, self.feed_said, said)
        if not pick:
            return False
        who, text = pick
        if source == "booth":
            self.feed.append({"lap": lap, "kind": "booth", "who": BOOTH[who], "voice": who, "text": text.format(**fields),
                              **self.said_when()})
            if "{laps}" in text:
                self.feed[-1]["laps"] = True
        else:
            name, handle, group = POSTERS[who]
            low, high = LIKES[group]
            likes = int(low * (high / low) ** rng.random())
            self.feed.append({"lap": lap, "kind": "social", "who": name, "voice": who, "handle": handle, "group": group,
                              "text": text.format(**fields), "likes": likes, "reposts": int(likes * rng.uniform(0.04, 0.3)),
                              **self.said_when()})
            if "{laps}" in text:
                self.feed[-1]["laps"] = True
            if rng.random() < ARGUE_CHANCE:
                for comment in self.fight(who, handle, group, self.feed[-1]["text"], fields):
                    self.feed.append({"lap": lap, **comment, **self.said_when()})
            else:
                self.reply(who, handle, group, lap, fields, REPLY_CHANCE)
        return True

    def reply(self, to, handle, group, lap, fields, chance):
        """
        Maybe somebody answers a post: agreeing, arguing or talking smack, by what kind of
        account they're answering. Sometimes it's a driver the post named. The answer can
        draw one of its own, half as often.

        Args:
            to (str): Who is being answered: a key of feed.POSTERS, or "car:<number>" for a driver.
            handle (str), group (str): That account's handle and kind.
        """
        rng = self.radio_rng
        if rng.random() >= chance:
            return
        post = self.feed[-1]
        named = [car for car in self.cars if surname(car.name) in post["text"] and f"car:{car.number}" != to]
        said = lambda item: ("reply", item if isinstance(item, str) else item[1])
        text = named and rng.random() < DRIVER_REPLY_SHARE and _pick(DRIVER_REPLIES, rng, self.feed_said, said)
        if text:
            car = rng.choice(named)
            who, name, own_group = f"car:{car.number}", car.name, "driver"
            own_handle = f"{surname(car.name).replace(' ', '')}{car.number}"
        else:
            pick = _pick([item for item in REPLIES[group] if item[0] != to], rng, self.feed_said, said)
            if not pick:
                return
            who, text = pick
            name, own_handle, own_group = POSTERS[who]
        low, high = LIKES[own_group]
        likes = int(low * (high / low) ** rng.random() / 4) + 1
        self.feed.append({"lap": lap, "kind": "social", "who": name, "voice": who, "handle": own_handle, "group": own_group,
                          "text": text.format(**{**fields, "to": handle}), "likes": likes,
                          "reposts": int(likes * rng.uniform(0, 0.1)), "reply_to": handle, **self.said_when()})
        # a driver is answered the way a celebrity is
        self.reply(who, own_handle, "star" if own_group == "driver" else own_group, lap, fields, chance / 2)

    def fight(self, poster, handle, group, text, fields, after=False):
        """
        An argument under a post: three to five comments of back and forth (feed.ARGUMENT).
        Somebody says the post is wrong; the poster hits back if it's a person or a brand
        (a station or the timing screen doesn't), or somebody else does; then they go at it,
        somebody piles in (sometimes a driver the post named), and someone gets the last word.

        Args:
            poster (str): The post's account, a key of feed.POSTERS.
            handle (str), group (str): Its handle and kind.
            text (str): What the post said, to find the drivers it named.
            fields (dict): The race in words, for the lines.
            after (bool): For the finished screen: there, each line is used once, counted
                apart from the race's.

        Returns:
            list of dict: The comments in order, each with who said it and who it answers.
        """
        rng = self.radio_rng
        account = lambda key: {"who": POSTERS[key][0], "voice": key, "handle": POSTERS[key][1], "group": POSTERS[key][2]}
        named = [car for car in self.cars if surname(car.name) in text]
        fighters = [key for key in ARGUERS if POSTERS[key][1] != handle]
        if len(fighters) < 3:
            return []
        first = account(rng.choice(fighters))
        second = account(poster) if poster in POSTERS and group in ("fan", "star", "brand") \
            else account(rng.choice([key for key in fighters if key != first["voice"]]))
        length = rng.randint(*ARGUE_LENGTH)
        comments, answering = [], handle
        for turn in range(length):
            if turn == 0:
                speaker, kind = first, "open"
            elif length >= 4 and turn == length - 2 and rng.random() < 0.6:
                # somebody piles in before the last word: now and then the driver the post named
                if named and rng.random() < 0.4:
                    car = rng.choice(named)
                    speaker, kind = {"who": car.name, "voice": f"car:{car.number}", "group": "driver",
                                     "handle": f"{surname(car.name).replace(' ', '')}{car.number}"}, "driver"
                else:
                    speaker = account(rng.choice([key for key in fighters if key not in (first["voice"], second["voice"])]))
                    kind = "pile"
            else:
                speaker = second if turn % 2 else first
                kind = "end" if turn == length - 1 and rng.random() < 0.6 else "back"
            if speaker["handle"] == answering:
                speaker = first if speaker is second else second
            if after:
                unsaid = [line for line in ARGUMENT[kind] if not self.feed_said[("late-argue", line)]]
                line = rng.choice(unsaid) if unsaid else None
                if line:
                    self.feed_said[("late-argue", line)] += 1
            else:
                line = _pick(ARGUMENT[kind], rng, self.feed_said, lambda line: ("argue", line))
            if not line:
                break
            low, high = LIKES[speaker["group"]]
            likes = int(low * (high / low) ** rng.random() / 3) + 1
            comments.append({"kind": "social", **speaker, "text": line.format(**{**fields, "to": answering}), "likes": likes,
                             "reposts": int(likes * rng.uniform(0, 0.12)), "reply_to": answering, "thread": handle})
            answering = speaker["handle"]
        return comments

    def broadcast(self, lap, order_before, fastest_before, events_before):
        """
        The feed for the lap just run: what the commentary booth says and what the internet
        posts (backend.feed). Both go by what really happened on the lap (the start, the lead
        changing, crashes, the safety car, stops, the weather, the night, odd things on the
        track, the closing laps, the finish), each moment with its own chance, a couple of
        lines a lap at most. Like the radio, nothing repeats until everything that fits has
        been said. It's for show and never changes the race.

        Args:
            lap (int): The lap just run.
            order_before (list of int): Car numbers in race order before the lap.
            fastest_before (dict or None): The fastest lap before this lap.
            events_before (int): How many events there were before this lap.
        """
        if len(self.cars) < 2:
            return
        rng = self.radio_rng
        cars = {car.number: car for car in self.classified()}
        order = [car.number for car in sorted(self.cars, key=lambda car: car.total_race_time)]
        last = lambda number: surname(cars[number].name)
        to_go = self.lap_count - lap
        air = (self.track or {}).get("weather", {})
        best = self.fastest_lap or {}
        common = {"leader": last(order[0]), "driver": last(order[0]), "rival": last(order[1]), "place": 1,
                  "track": (self.track or {}).get("short", "the track"), "togo": to_go, "lap": lap, "laps": self.lap_count,
                  # the details: the weather's numbers, the gap at the front, the lap to beat
                  "temp": air.get("temperature", 70), "wind": air.get("wind", 5), "grip": air.get("grip", 100),
                  "surface": air.get("surface", "Dry").lower(),
                  "gap": f"{self.real(cars[order[1]].total_race_time - cars[order[0]].total_race_time):.1f}",
                  "best": self.lap_text(best.get("time", 30.5)),
                  "bestby": surname(best["name"]) if best.get("name") else last(order[0]),
                  # what a stop costs here, in whole seconds: under green, behind the safety car, and the penalty
                  "pit": round(self.real(self.pit_time)), "scpit": round(self.real(self.sc_pit_time)),
                  "penalty": round(self.real(self.penalty_time)), **self.day_fields(cars[order[0]].total_race_time)}
        moments = []
        add = lambda key, **fields: moments.append((key, {**common, **fields}))

        if lap == 1:
            add("start")
        if to_go == 0:
            add("finish")
        elif to_go in (10, 5, 3, 2):
            add("final")
        if lap == self.lap_count // 2:
            add("halfway")

        odd = {event["notice"] for event in ODD_EVENTS}
        stopped = set()
        for event in self.events[events_before:]:
            if event["kind"] == "control":
                if event.get("code") == "stage":
                    stage = next(entry for entry in self.stage_winners if entry["lap"] == event["lap"])
                    add("stage_end", driver=last(stage["number"]), stage=stage["stage"])
                elif event.get("code") == "sc_out" and "STAGE" not in event["text"]:
                    add("safety_car")
                elif event.get("code") == "green":
                    add("restart")
                elif event.get("code") == "sky":
                    # the sky or the ground did something: the booth and the Feed say so
                    add(event["sky"], magnitude=event.get("magnitude"), surge=event.get("surge"))
                elif event["text"] in odd:
                    add("odd")
            elif event["kind"] == "weather" and event.get("code") == "change":
                add("arrival")
            elif event["kind"] == "weather" and event.get("code") == "forecast":
                # race control's warning: what's coming and, at the leader's pace, how many minutes off
                lap_time = cars[order[0]].last_lap_time or 30.5
                mins = max(1, round(WARNING_LAPS * self.real(lap_time) / 60))
                coming, was = event.get("condition"), event.get("was")
                if coming in CALM_SKIES and was not in CALM_SKIES:
                    add("clearing", mins=mins, wasword=CLEARING_WORDS.get(was, "weather"))
                else:
                    words = WEATHER_WORDS.get(coming, (coming or "a change").lower())
                    add("forecast_wet" if coming in WET else "forecast", mins=mins, coming=words, Coming=words[0].upper() + words[1:])
            number = event["car"]
            if number not in cars:
                continue
            if event["kind"] == "crash":
                stopped.add(number)
                add("crash", driver=last(number))
            elif event["kind"] == "penalty" and not event.get("compound"):   # a forced stop, not the compound rule
                stopped.add(number)
                add("blunder", driver=last(number))
            elif event["kind"] == "pit":
                stopped.add(number)
                # the cameras follow the players and the front of the field into the pits
                place = order_before.index(number) + 1 if number in order_before else order.index(number) + 1
                if event["player"] or place <= 3:
                    add("pit", driver=last(number), place=place)

        if lap > 1 and order_before and order_before[0] != order[0]:
            self.lead_changes += 1
        if lap > 1 and order_before and order_before[0] != order[0] and to_go > 0:
            add("lead_change", rival=last(order_before[0]))
            if not isinstance(cars[order[0]], AI):
                add("player_lead", driver=last(order[0]))
        fastest = self.fastest_lap
        if fastest_before and fastest and fastest["time"] < fastest_before["time"]:
            add("fastest_lap", driver=last(fastest["number"]))
        climbers = [(order_before.index(number) - place, number) for place, number in enumerate(order)
                    if number in order_before and number not in stopped]
        if lap > 1 and climbers and max(climbers)[0] >= 3:
            _, number = max(climbers)
            add("big_gain", driver=last(number), place=order.index(number) + 1)
        close = [(order[i], order[i - 1]) for i in range(1, min(len(order), 7))
                 if cars[order[i]].total_race_time - cars[order[i - 1]].total_race_time < 0.4
                 and not {order[i], order[i - 1]} & stopped]
        if close and self.safety_car == 0 and lap > 2:
            chaser, chased = rng.choice(close)
            add("battle", driver=last(chaser), rival=last(chased))

        condition = (self.track or {}).get("weather", {}).get("condition")
        weather = WEATHER_TALK.get(condition, ("fair", ()))[0]
        add("dry" if weather == "fair" else weather)
        if self.track and "start_time" in self.track:
            hour = (self.track["start_time"] + self.real(cars[order[0]].total_race_time) / 60) / 60 % 24
            if hour >= 20.5 or hour < 5.5:
                add("night")
        if 1 < lap and 1 < to_go:   # not on the first or last lap: these lines count laps, and "1 laps" isn't English
            add("fair")
        # the track's clock: the moments of the day it passed on this lap, and the time elsewhere
        if len(self.trace) >= 2 and 0 < to_go:
            for moment in self.clock_moments(self.trace[-2]["leader"], self.trace[-1]["leader"], condition):
                add(moment)
        if 1 < lap and 0 < to_go:
            leader = cars[order[0]]
            world = self.world_fields(leader.total_race_time, getattr(leader, "home", None), getattr(leader, "flag", None))
            if "owl" in world:
                add("world_clock", **world)
            if world.get("homepart") in ("late", "early"):
                add(f"home_{world['homepart']}", **world)
        season = profile_of(cars[order[0]].name)
        if season and season.get("rank") and 0 < to_go:
            # who the leader really is: their team, where they're from, and their 2024 (the 2026
            # cards have no championship place, and the lines are about 2024)
            formula_1 = season["series"] == "Formula 1"
            add("profile", team=season["team"], home=season.get("hometown") or season["country"], wins=season["wins"],
                rank=season["rank"], series="Formula 1" if formula_1 else "the Cup Series", finish=season["avg_finish"],
                led=f"{season['podiums']} podiums" if formula_1 else f"{season['laps_led']:,} laps led")

        priority = list(FEED_CHANCE)
        moments.sort(key=lambda moment: priority.index(moment[0]))
        for source, table, most in (("booth", BOOTH_LINES, BOOTH_PER_LAP), ("social", POSTS, POSTS_PER_LAP)):
            said = 0
            for key, fields in moments:
                if said >= most:
                    break
                if key in table and rng.random() < FEED_CHANCE[key]:
                    said += self.post(source, key, lap, {"p1": "", "p2": "", **fields})
        if to_go == 0:
            self.wrap_up()

    def pit_loss(self):
        """The seconds a pit stop costs right now: less while the safety car is out."""
        return self.sc_pit_time if self.safety_car > 0 else self.pit_time

    def battles(self):
        """
        Each player car's fight on track: the car right ahead and the car right behind, the
        gap to each, and which way that gap has been going.

        Returns:
            list of dict: One per player car, in car number order: "number", "slot" (player
                1 or 2), "name" (surname), "position", and "ahead" and "behind", each None
                (nobody there) or a dict with the rival's
                "number", "name" (surname), "gap" in seconds, "rate" (seconds a lap the gap
                has changed by lately, negative when it is shrinking; None before there are
                laps to go on), "laps" until the two meet at that rate (None unless the gap
                is shrinking), and "state":
                    ahead:  "catching", "dropping" or "holding"
                    behind: "threat", "clear" or "holding"
                    either: "caution" while the safety car has the field bunched up
        """
        order = sorted(self.cars, key=lambda car: car.total_race_time)
        history = self.trace[-(BATTLE_LAPS + 1):]

        def fight(car, rival, words):
            gap = abs(rival.total_race_time - car.total_race_time)
            # how far apart the two were after each of the last few laps (below zero while
            # they were the other way round), and the usual change from one lap to the next
            # (the middle one, so a single pit stop doesn't swing it)
            side = 1 if rival.total_race_time >= car.total_race_time else -1
            apart = [side * (entry["gaps"][rival.number] - entry["gaps"][car.number]) for entry in history
                     if car.number in entry["gaps"] and rival.number in entry["gaps"]]
            steps = sorted(b - a for a, b in zip(apart, apart[1:]))
            rate = steps[len(steps) // 2] if len(steps) >= 2 else None
            closing, opening = words
            if self.safety_car > 0:
                state = "caution"
            elif rate is None or abs(rate) < BATTLE_STEADY:
                state = "holding"
            else:
                state = closing if rate < 0 else opening
            laps = math.ceil(round(gap / -rate, 2)) if state == closing else None
            return {"number": rival.number, "name": surname(rival.name), "gap": round(gap, 2),
                    "rate": None if rate is None else round(rate, 2), "laps": laps, "state": state}

        fights = []
        for place, car in enumerate(order):
            if isinstance(car, AI):
                continue
            fights.append({
                "number": car.number,
                "slot": car.ai_or_player,
                "name": surname(car.name),
                "position": place + 1,
                "ahead": fight(car, order[place - 1], ("catching", "dropping")) if place > 0 else None,
                "behind": fight(car, order[place + 1], ("threat", "clear")) if place + 1 < len(order) else None,
            })
        return sorted(fights, key=lambda entry: entry["number"])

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

    def team_radio(self, lap, order_before, fastest_before, events_before):
        """
        Drivers get on the radio about what just happened: crashes and who caused them,
        blown tires, lead changes, overtakes, close battles, fastest laps, big moves, pit
        stops, strategy calls (with the player's race engineer), the safety car and the
        restart, the final laps, the weather (what it's doing, the heads-up before it turns,
        and the lap it does), the wind, the sunset, the night, the track they're at, worn
        tires, a lonely lead, running last, the finish, and plain trash talk. The most
        important moments go first, each with its own chance, up to a limit rolled each lap;
        an exchange counts as one call. No line comes up twice in a race until every line
        that fits has been said. The finish always gets its say.

        Args:
            lap (int): The lap just run.
            order_before (list of int): Car numbers in race order before the lap.
            fastest_before (dict or None): The fastest lap before this lap.
            events_before (int): How many events there were before this lap.
        """
        if len(self.cars) < 2:
            return
        rng = self.radio_rng
        cars = {car.number: car for car in self.classified()}
        order_after = [car.number for car in sorted(self.cars, key=lambda car: car.total_race_time)]
        name = lambda number: cars[number].name if number in cars else None
        other = lambda number: name(rng.choice([n for n in order_after if n != number]))

        def ahead_of(number, order):
            place = order.index(number)
            return order[place - 1] if place > 0 else None

        # (chance key, "line" or "exchange", situation, speakers {role: car number}, fields)
        moments = []
        line = lambda key, number, situation=None, **fields: moments.append(
            (key, "line", situation or key, {"a": number}, fields))
        talk = lambda key, a, b, **fields: moments.append(
            (key, "exchange", key, {"a": a, "b": b}, {"a": name(a), "b": name(b), **fields}))

        # The rest of a player's team: the crew chief, spotter, strategist or boss, to that driver
        team = lambda key, number, **fields: moments.append(
            (key, "team", key, {"a": number}, {"driver": surname(name(number)), **fields}))

        def first_time(call, number):
            """True the first time a call comes up for a car in its stint (or in the race, for a call made once)."""
            mark = (call, number, cars[number].pit_stops if call in ("window", "box", "tires", "fuel") else None)
            if mark in self.team_calls:
                return False
            self.team_calls.add(mark)
            return True

        players = [number for number in order_after if not isinstance(cars[number], AI)]
        crashed, pitted = set(), set()   # losing places to a pit stop is nothing to shout about
        for event in self.events[events_before:]:
            if event["kind"] == "control" and event.get("code") == "stage":
                stage = next(entry for entry in self.stage_winners if entry["lap"] == event["lap"])
                for number in players:
                    place = order_after.index(number) + 1
                    points = STAGE_POINTS[place - 1] if place <= len(STAGE_POINTS) else 0
                    team("team_stage", number, stage=stage["stage"], place=place, points=points)
            if event["kind"] == "control" and event.get("code") == "sc_out":
                line("safety_car", rng.choice(order_after))
                if players:
                    team("team_sc", rng.choice(players), loss=round(self.real(self.sc_pit_time)))
            elif event["kind"] == "control" and event.get("code") == "green":
                speaker = rng.choice(order_after)
                line("restart", speaker, rival=other(speaker))
            elif event["kind"] == "weather" and event.get("code") in ("forecast", "change"):
                # The weather is about to turn (race control's heads-up) or just has
                turning = weather_change(event["condition"], event["was"])
                if turning:
                    stage = "forecast" if event["code"] == "forecast" else "arrival"
                    speaker = rng.choice(order_after)
                    line(stage, speaker, f"{stage}_{turning}", rival=other(speaker))
                    if stage == "forecast" and players and turning != "cloud":
                        player = rng.choice(players)
                        talk("clearing_talk" if turning == "clear" else "forecast_talk", player, player,
                             weather=WEATHER_WORDS.get(event["condition"]))
                    grip = weather_rules.describe(event["condition"])
                    if stage == "arrival" and players and grip["grip"] < 90:
                        team("team_wet", rng.choice(players), grip=grip["grip"], lost=100 - grip["grip"],
                             surface=grip["surface"].lower())
            number = event["car"]
            if number not in cars:
                continue
            if event["kind"] == "crash":
                crashed.add(number)
                if event["player"]:
                    team("team_crash", number)
                rival = ahead_of(number, order_before)
                line("crash", number, rival=name(rival))
                if rival is not None:
                    talk("crash_blame", number, rival)
                line("crash_reaction", rng.choice([n for n in order_after if n != number]), victim=name(number))
            elif event["kind"] == "penalty" and not event.get("compound"):
                pitted.add(number)
                if event["player"]:
                    team("team_blunder", number)
                line("penalty", number, "blew a tire" if "blew a tire" in event["text"] else "ran out of fuel")
            elif event["kind"] == "pit":
                pitted.add(number)
                if event["player"]:
                    talk("pit_talk", number, number)
                    line("player_pit", number)
                else:
                    line("ai_pit", number, rival=other(number))
            elif event["kind"] == "strategy" and event["player"]:
                talk("strategy_talk", number, rng.choice([n for n in order_after if n != number]))

        quiet = crashed | pitted

        # What each player's team has to say about their car: the stop that's due, tires and
        # fuel running out, the car they're catching or being caught by, and how the boss
        # feels about the lap
        fights = {fight["number"]: fight for fight in self.battles()}
        to_go = self.lap_count - lap
        for number in players:
            car, place = cars[number], order_after.index(number) + 1
            if lap == 1:
                team("team_start", number)
            if lap == self.lap_count // 2 and first_time("halfway", number):
                team("team_halfway", number, place=place)
            if to_go == FINAL_CALL and first_time("final", number):
                team("team_final", number, place=place, togo=to_go)
            if number in quiet:
                continue
            window = self.pit_window(car)
            tire_laps, fuel_laps, _ = car.laps_left()
            if car.tire_life < TEAM_TIRES and first_time("tires", number):
                team("team_tires", number, tires=max(1, round(car.tire_life)), laps=max(2, tire_laps))
            elif fuel_laps <= TEAM_FUEL_LAPS < to_go and first_time("fuel", number):
                team("team_fuel", number, laps=max(2, fuel_laps))
            elif self.needs_compound(car) and 2 < to_go <= max(12, self.lap_count // 4) and first_time("compound", number):
                team("team_compound", number, laps=to_go)
            elif window["ideal"] is not None and lap >= window["ideal"] and first_time("box", number):
                team("team_box", number)
            elif window["open"] is not None and lap >= window["open"] and first_time("window", number):
                team("team_window", number)

            if number in order_before:
                moved = order_before.index(number) - place + 1
                if place == 1 and order_before[0] != number:
                    team("team_lead", number)
                elif moved >= 3:
                    team("team_praise", number, places=moved, place=place)
                elif moved <= -3:
                    team("team_angry", number, places=-moved, place=place)
            fight = fights.get(number) or {}
            ahead, behind = fight.get("ahead"), fight.get("behind")
            near = lambda rival: 2 <= rival["laps"] <= TEAM_CLOSE_LAPS and rival["gap"] >= TEAM_CLOSE_GAP
            if ahead and ahead["state"] == "catching" and near(ahead):
                team("team_push", number, rival=ahead["name"], gap=f"{self.real(ahead['gap']):.1f}", laps=ahead["laps"])
            if behind and behind["state"] == "threat" and near(behind):
                team("team_defend", number, rival=behind["name"], gap=f"{self.real(behind['gap']):.1f}", laps=behind["laps"])
            if lap > 5 and self.safety_car == 0 and behind and behind["gap"] > LONELY_GAP and (not ahead or ahead["gap"] > LONELY_GAP):
                team("team_save", number)

        if order_before and order_before[0] != order_after[0]:
            new, old = order_after[0], order_before[0]
            line("new_leader", new, rival=name(old))
            if old not in pitted:
                talk("lead_change", new, old)
                line("lost_lead", old, rival=name(new))

        fastest = self.fastest_lap
        if fastest_before and fastest and fastest["time"] < fastest_before["time"]:
            line("fastest_lap", fastest["number"])

        overtakes = []
        falls, climbs = [], []   # (places, car) for everyone who moved three places or more
        for number in order_after:
            if number in quiet or number not in order_before:
                continue
            moved = order_before.index(number) - order_after.index(number)
            if moved <= -3:
                falls.append((-moved, number))
            elif moved >= 3:
                climbs.append((moved, number))
            # cars this one got past on track (not by them pitting or crashing)
            if moved > 0:
                for passed in order_before[order_before.index(number) - moved:order_before.index(number)]:
                    if passed not in quiet and passed in order_after and order_after.index(passed) > order_after.index(number):
                        overtakes.append((number, passed))
        if overtakes:
            talk("overtake", *rng.choice(overtakes))
        # One call for the lap's biggest faller and one for its biggest climber (in wild
        # weather half the field moves three places a lap)
        for key, movers in (("big_loss", falls), ("big_gain", climbs)):
            if movers:
                places, number = max(movers, key=lambda mover: (mover[0], rng.random()))
                line(key, number, places=places)

        close = [(order_after[i], order_after[i - 1]) for i in range(1, len(order_after))
                 if cars[order_after[i]].total_race_time - cars[order_after[i - 1]].total_race_time < 0.4
                 and not {order_after[i], order_after[i - 1]} & quiet]
        if close:
            talk("battle", *rng.choice(close))

        if 0 <= self.lap_count - lap < 10:
            line("final_laps", rng.choice(order_after))

        # The weather: what it's doing, in the lines for exactly that weather
        weather = (self.track or {}).get("weather", {})
        moment, pools = WEATHER_TALK.get(weather.get("condition"), (None, ()))
        if moment:
            speaker = rng.choice(order_after)
            line(moment, speaker, pools, rival=other(speaker))
        if moment in ("rain", "storm", "snow", "fog", "sand"):
            pair = rng.randrange(1, len(order_after))
            talk("weather_banter", order_after[pair], order_after[pair - 1])
        if weather.get("wind", 0) >= WINDY and moment not in ("storm", "sand"):
            speaker = rng.choice(order_after)
            line("wind", speaker, rival=other(speaker))

        # The time of day, and the place
        night = False
        if self.track and "start_time" in self.track:
            # local time at the track: the start time plus the leader's time on track
            hour = (self.track["start_time"] + self.real(cars[order_after[0]].total_race_time) / 60) / 60 % 24
            night = hour >= 20.5 or hour < 5.5
            if night or 18 <= hour < 19.5:
                speaker = rng.choice(order_after)
                line("night" if night else "sunset", speaker, rival=other(speaker))
        if (self.track or {}).get("id") in TRACK_LINES:
            speaker = rng.choice(order_after)
            line("track", speaker, f"track:{self.track['id']}", rival=other(speaker))

        # Now and then something odd happens: race control notes it and a driver has a word.
        # It never changes the race. Things that belong to this track come up more often.
        if lap > 3 and to_go > 3 and self.safety_car == 0 and not crashed and rng.random() < ODD_CHANCE:
            here = (self.track or {}).get("id")
            fits = [index for index, event in enumerate(ODD_EVENTS) if index not in self.odd_seen
                    and ("tracks" not in event or here in event["tracks"]) and (night or not event.get("night"))]
            if fits:
                index = rng.choices(fits, weights=[3 if "tracks" in ODD_EVENTS[i] else 1 for i in fits])[0]
                self.odd_seen.add(index)
                self.control(lap, ODD_EVENTS[index]["notice"], "noted")
                speaker = rng.choice(order_after)
                line("odd_event", speaker, f"odd:{index}", rival=other(speaker))

        # How the race is going for somebody: tires nearly gone, miles ahead, or last
        worn = [number for number in order_after if cars[number].tire_life < WORN_TIRES and number not in quiet]
        if worn:
            speaker = rng.choice(worn)
            line("tire_worry", speaker, rival=other(speaker))
        if lap > 5 and self.safety_car == 0:
            leader, second, last = order_after[0], order_after[1], order_after[-1]
            if cars[second].total_race_time - cars[leader].total_race_time >= LONELY_LEAD and leader not in quiet:
                line("lonely", leader, rival=name(second))
            if last not in quiet:
                line("last_place", last, rival=name(order_after[-2]))

        pair = rng.randrange(1, len(order_after))
        talk("beef", order_after[pair], order_after[pair - 1])
        speaker = rng.choice(order_after)
        line("chatter", speaker, rival=other(speaker))

        def say(kind, situation, speakers, fields):
            """Puts a line or an exchange on the radio. False if there was nothing left to say."""
            if kind == "line":
                pick = radio_line(situation, rng, self.radio_said, name=name(speakers["a"]), **fields)
                if pick:
                    self.log_event(lap, pick[1], "radio", cars[speakers["a"]], speaker=name(speakers["a"]), mood=pick[0])
                return bool(pick)
            if kind == "team":
                pick = radio_line(situation, rng, self.radio_said, **fields)
                if pick:
                    car, role = cars[speakers["a"]], TEAM_ROLES[situation]
                    self.log_event(lap, pick[1], "radio", car, speaker=f"{car.name}'s {ROLE_NAMES[role]}", mood=pick[0],
                                   engineer=True, role=role)
                return bool(pick)
            lines = radio_exchange(situation, rng, self.radio_said, **fields)
            for role, mood, text in lines:
                if role == "eng":
                    car = cars[speakers["a"]]
                    self.log_event(lap, text, "radio", car, speaker=f"{car.name}'s engineer", mood=mood, engineer=True)
                else:
                    car = cars[speakers[role]]
                    self.log_event(lap, text, "radio", car, speaker=car.name, mood=mood)
            return bool(lines)

        priority = list(CHANCE)
        moments.sort(key=lambda moment: priority.index(moment[0]))
        limit = messages_this_lap(rng, crash=bool(crashed))
        said = 0
        for key, kind, situation, speakers, fields in moments:
            if said >= limit:
                break
            if rng.random() < CHANCE[key]:
                said += say(kind, situation, speakers, fields)

        # The finish always gets its say: the winner, then each player who didn't win.
        # The winner's line often fits the kind of win it was.
        if self.is_finished():
            winner, second = order_after[0], order_after[1]
            margin = cars[second].total_race_time - cars[winner].total_race_time
            fits = [key for key, applies in (
                ("photo", margin < PHOTO_FINISH),
                ("runaway", margin >= RUNAWAY_WIN),
                ("last_lap", bool(order_before) and order_before[0] != winner),
                ("safety_car", self.safety_car > 0),
                ("night", night),
                (moment, moment is not None),
            ) if applies]
            mood, text = winner_line(rng, fits, rival=name(second), margin=f"{self.real(margin):.1f}",
                                     track=(self.track or {}).get("short"))
            self.log_event(lap, text, "radio", cars[winner], speaker=name(winner), mood=mood)
            self.winner_quote = text
            for number in order_after[1:]:
                if not isinstance(cars[number], AI):
                    say("line", "finish_loss", {"a": number},
                        {"place": order_after.index(number) + 1, "rival": name(winner)})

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

    def pit_window(self, car):
        """
        When the car should make its next stop, at its current push level. The window opens
        at the earliest lap that still needs no extra stop and closes when the tires or fuel
        give out; the ideal lap splits what's left into even stints. Also how many places a
        stop right now would cost: the cars less than a pit stop behind would get by (a stop
        is cheaper behind the safety car).

        Laps are race laps: the stop comes after that lap ("open" can be the lap just run,
        meaning now).

        Returns:
            dict: stops still needed, open / ideal / close laps for the next one (None when
                  no stop is needed), the laps of the stops after it, the car's place now,
                  and its place if it stopped right now.
        """
        laps_to_go = max(0, self.lap_count - self.lap + 1)
        tire_laps, fuel_laps, stint = car.laps_left()
        on_board = min(tire_laps, fuel_laps)
        others = [other.total_race_time for other in self.cars if other is not car]
        place = 1 + sum(1 for time in others if time < car.total_race_time)
        stop = car.sc_pit_time if car.caution else car.pit_time   # cheaper behind the safety car
        passed_by = sum(1 for time in others if car.total_race_time <= time < car.total_race_time + stop)
        window = {"stops": 0, "open": None, "ideal": None, "close": None, "later": [],
                  "place": place, "place_if_stop": place + passed_by}
        if on_board >= laps_to_go or stint <= 0:
            return window
        stops = math.ceil((laps_to_go - on_board) / stint)
        earliest = max(0, laps_to_go - stops * stint)
        ideal = min(on_board, max(earliest, round(laps_to_go / (stops + 1))))
        later = [ideal + round(k * (laps_to_go - ideal) / stops) for k in range(1, stops)]
        lap_after = lambda laps: self.lap - 1 + laps
        window.update(stops=stops, open=lap_after(earliest), ideal=lap_after(ideal), close=lap_after(on_board),
                      later=[lap_after(laps) for laps in later])
        return window

    def record_sectors(self):
        """
        Splits every car's last lap into three sector times, and keeps each car's best and
        the race's best in each sector, for the sector colors on the timing screens.
        """
        spread = SECTOR_SPREAD + 0.003 * self.weather.pace
        for car in self.cars:
            if not car.last_lap_time:
                continue
            raw = [share * (1 + random.gauss(0, spread)) for share in SECTOR_SHARES]
            first = round(car.last_lap_time * raw[0] / sum(raw), 3)
            second = round(car.last_lap_time * raw[1] / sum(raw), 3)
            car.last_sectors = [first, second, round(car.last_lap_time - first - second, 3)]
            for i, time in enumerate(car.last_sectors):
                if car.best_sectors[i] is None or time < car.best_sectors[i]:
                    car.best_sectors[i] = time
                if self.best_sectors[i] is None or time < self.best_sectors[i]["time"]:
                    self.best_sectors[i] = {"time": time, "number": car.number}

    def flag(self):
        """
        The flag being shown: "checkered" once the race is over, "sc" while the safety car is
        out, otherwise "green".
        """
        if self.is_finished():
            return "checkered"
        if self.safety_car > 0:
            return "sc"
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


    def on_retire(self, car, lap, why):
        """A car is out of the race (backend/cup.py): race control says so."""
        self.control(lap, f"{self.tag(car)} OUT OF THE RACE: {'ACCIDENT DAMAGE' if why == 'crash' else 'MECHANICAL'}", "incident", car)

    def classified(self):
        """Every car in race order: the running cars by time, then the retired ones, most laps run first."""
        running = sorted(self.cars, key=lambda car: car.total_race_time)
        return running + [out["car"] for out in sorted(self.retired, key=lambda out: -out["laps"])]

    def control(self, lap, text, code, car=None):
        """
        Logs a race control notice for the dashboard, e.g. "SAFETY CAR DEPLOYED".

        Args:
            code (str): What kind: "sc_out", "sc_in", "green", "incident", "limits", "noted" or "nfa".
        """
        self.log_event(lap, text, "control", car, code=code)

    @staticmethod
    def tag(car):
        """A car as race control writes it: CAR 22 (MOSS)."""
        return f"CAR {car.number} ({surname(car.name).upper()})"

    def set_caution(self, on):
        """Puts every car behind the safety car, or lets them race again."""
        for car in self.cars:
            car.caution = on

    def deploy_safety_car(self, lap, crashed_car):
        """
        Sends the safety car out after a crash, for a few laps (or longer, if it's already out).

        Args:
            lap (int): The lap the crash happened on.
            crashed_car (Car or AI): The car that crashed.
        """
        already_out = self.safety_car > 0
        self.safety_car = max(self.safety_car, random.randint(*SAFETY_CAR_LAPS))
        self.set_caution(True)
        self.control(lap, f"INCIDENT · {self.tag(crashed_car)} · SECTOR {random.randint(1, 3)}", "incident", crashed_car)
        if not already_out:
            self.control(lap, "SAFETY CAR DEPLOYED", "sc_out")

    def squeeze_field(self):
        """
        Behind the safety car the field closes up: every gap to the car ahead shrinks to
        SC_SQUEEZE of itself, down to SC_MIN_GAP. The order stays the same.
        """
        standings = self.get_standings()
        new_times = [standings[0].total_race_time] if standings else []  # the leader keeps their time
        for ahead, car in zip(standings, standings[1:]):
            gap = car.total_race_time - ahead.total_race_time
            new_times.append(new_times[-1] + max(SC_MIN_GAP, gap * SC_SQUEEZE))
        for car, new_time in zip(standings, new_times):
            car.total_race_time = new_time

    def count_down_safety_car(self, lap):
        """One lap fewer behind the safety car; it comes in, and the race goes green again."""
        self.safety_car -= 1
        if self.safety_car == 1:
            self.control(lap, "SAFETY CAR IN THIS LAP", "sc_in")
        elif self.safety_car == 0:
            self.set_caution(False)
            self.control(lap, "TRACK CLEAR · GREEN FLAG", "green")

    def race_control(self, lap):
        """
        Race control's other notices: track limits, and close moments it notes and then
        lets go. They're for show, rolled on the radio's dice, so they never change the race.
        """
        rng = self.radio_rng
        due = [(cars, when) for cars, when in self.under_review if when <= lap]
        for cars, _ in due:
            self.control(lap, f"{' AND '.join(self.tag(car) for car in cars)} · NO FURTHER INVESTIGATION", "nfa")
        self.under_review = [(cars, when) for cars, when in self.under_review if when > lap]
        if self.safety_car > 0 or len(self.cars) < 2:
            return
        if rng.random() < TRACK_LIMITS_CHANCE:
            car = rng.choice(self.cars)
            self.control(lap, f"TRACK LIMITS · {self.tag(car)} · TURN {rng.randint(1, 16)} · LAP TIME DELETED", "limits", car)
        standings = sorted(self.cars, key=lambda car: car.total_race_time)
        close = [(ahead, car) for ahead, car in zip(standings, standings[1:])
                 if car.total_race_time - ahead.total_race_time < 0.15]
        if close and rng.random() < INCIDENT_CHANCE:
            pair = rng.choice(close)
            self.control(lap, f"{self.tag(pair[0])} AND {self.tag(pair[1])} · INCIDENT NOTED", "noted")
            self.under_review.append((pair, lap + rng.randint(2, 4)))

    def maybe_crash(self, lap=None):
        """
        Rolls for a crash (about 2% chance per lap, more in bad weather). A crash brings out the
        safety car and drops the crashed car to last place, one second behind everyone else.

        Args:
            lap (int, optional): The lap to log the crash under. Defaults to the current lap.
        """
        if not self.cars:
            return

        is_crash = random.randint(0,1000)

        if is_crash <= CRASH_CHANCE_IN_1000 * self.weather.crash:

            # Choose which car it happened to
            crashed_index = random.randint(0, len(self.cars) - 1)

            crashed_car = self.cars[crashed_index]
            self.log_event(self.lap if lap is None else lap, f"{crashed_car.name} crashed", "crash", crashed_car)
            self.deploy_safety_car(self.lap if lap is None else lap, crashed_car)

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
    race_instance.retired = []
    race_instance.standings = []
    race_instance.events = []
    race_instance.track = None
    race_instance.weather = CALM
    race_instance.fastest_lap = None
    race_instance.winner_quote = None
    race_instance.radio_said = Counter()
    race_instance.team_calls = set()
    race_instance.feed = []
    race_instance.feed_said = Counter()
    race_instance.lead_changes = 0
    race_instance.laps_led = Counter()
    race_instance.aftermath = []
    race_instance.snapshots = {}
    race_instance.after_fields = {}
    race_instance.awards = []
    race_instance.highlights = []
    race_instance.recorded = False
    race_instance.odd_seen = set()
    race_instance.phenomena = []
    race_instance.trace = []
    race_instance.stints = {}
    race_instance.best_sectors = [None, None, None]
    race_instance.safety_car = 0
    race_instance.lap_count = 267
    race_instance.mode = "sandbox"
    race_instance.scale = 1.0
    race_instance.set_rules({})   # also clears the stages and their points
    race_instance.under_review = []
    race_instance.reset_clock()
    race_instance.fight_queue = []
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
