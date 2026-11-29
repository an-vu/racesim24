""" The real drivers' profiles: who they drive for, where they're from, and their 2024 season.

The figures are in driver_profiles.json, built by tools/build_driver_profiles.py from the
Jolpica F1 API (Formula 1) and NASCAR's public data feeds (the Cup Series).
"""

import json
import os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_profiles.json"), encoding="utf-8") as _file:
    PROFILES = json.load(_file)

# Each real driver's career as a timeline, newest first, through 2024: built by
# tools/build_driver_history.py from the Jolpica F1 API and NASCAR's feeds (see there)
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_history.json"), encoding="utf-8") as _file:
        HISTORY = json.load(_file)
except OSError:
    HISTORY = {}

# Each real driver's portrait, from Wikimedia Commons, with who took it and under what licence:
# built by tools/fetch_driver_portraits.py. The driver cards show the credit with the photo.
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_portraits.json"), encoding="utf-8") as _file:
        PORTRAITS = json.load(_file)
except OSError:
    PORTRAITS = {}


# A few drivers who never existed, from the films and the manga. Now and then one or two of
# them turn up in a Sandbox field (never in NASCAR or Formula 1, which keep to their own).
# "ratings" are for the race engine, on the real drivers' scale: fast lap time, passing, defending.
FICTIONAL = {
    "Dominic Toretto": {"number": 70, "from": "Fast & Furious", "team": "Toretto's Garage", "hometown": "Los Angeles, California",
                        "country": "United States", "age": 46, "line": "lives his life a quarter mile at a time",
                        "ratings": (30.5, 25.0, -10.0)},
    "Brian O'Conner": {"number": 34, "from": "Fast & Furious", "team": "The Racer's Edge", "hometown": "Barstow, California",
                       "country": "United States", "age": 33, "line": "still owes Dom a ten-second car",
                       "ratings": (30.503, 24.0, -11.0)},
    "Han Lue": {"number": 7, "from": "Fast & Furious", "team": "Han's Garage", "hometown": "Tokyo, Japan",
                "country": "South Korea", "age": 35, "line": "drifts with one hand and eats with the other",
                "ratings": (30.508, 26.0, -13.5)},
    "Lightning McQueen": {"number": 95, "from": "Cars", "team": "Rust-eze", "hometown": "Radiator Springs, Arizona",
                          "country": "United States", "age": 20, "line": "is speed. Ka-chow",
                          "ratings": (30.5, 24.5, -10.5)},
    "Ricky Bobby": {"number": 26, "from": "Talladega Nights", "team": "Dennit Racing", "hometown": "Charlotte, North Carolina",
                    "country": "United States", "age": 38, "line": "believes if you ain't first, you're last",
                    "ratings": (30.505, 23.0, -14.5)},
    "Cole Trickle": {"number": 46, "from": "Days of Thunder", "team": "City Chevrolet", "hometown": "Eagle Rock, California",
                     "country": "United States", "age": 27, "line": "came to Daytona to drop the hammer",
                     "ratings": (30.504, 25.5, -13.0)},
    "Takumi Fujiwara": {"number": 86, "from": "Initial D", "team": "Fujiwara Tofu Shop", "hometown": "Shibukawa, Japan",
                        "country": "Japan", "age": 18, "line": "has delivered tofu down Mount Akina every morning for five years",
                        "ratings": (30.502, 23.5, -9.5)},
}
FICTION_CHANCE = 0.4          # how often a Sandbox field has any of them in it

# The film drivers' careers on screen, for their cards' activity: (year, kind, title, what happened)
SCREEN_TIMELINE = {
    "Dominic Toretto": [(2001, "debut", "The Fast and the Furious", "Runs the Los Angeles street racing scene in his father's Charger"),
                        (2009, "season", "Fast & Furious", "Back in Los Angeles, racing Brian again"),
                        (2011, "win", "Fast Five", "The vault, dragged through the streets of Rio"),
                        (2015, "season", "Furious 7", "A Lykan HyperSport through the towers of Abu Dhabi"),
                        (2023, "season", "Fast X", "Still at the wheel")],
    "Brian O'Conner": [(2001, "debut", "The Fast and the Furious", "Undercover in the street scene; races Dom in an orange Supra"),
                       (2003, "win", "2 Fast 2 Furious", "Miami street races in a Nissan Skyline GT-R R34"),
                       (2009, "season", "Fast & Furious", "Back with Dom, on the right side of the law for once"),
                       (2015, "season", "Furious 7", "His last ride with the family")],
    "Han Lue": [(2006, "debut", "The Fast and the Furious: Tokyo Drift", "Teaches Sean to drift in Tokyo, in a VeilSide RX-7"),
                (2009, "season", "Fast & Furious", "Joins Dom's crew"),
                (2011, "win", "Fast Five", "The Rio job"),
                (2021, "season", "F9", "Back, and nobody saw it coming")],
    "Lightning McQueen": [(2006, "debut", "Cars", "A rookie tied for the Piston Cup; stops before the line to push The King home"),
                          (2011, "title", "Cars 2", "A four-time Piston Cup champion, racing the World Grand Prix"),
                          (2017, "season", "Cars 3", "A comeback against Jackson Storm; hands the wheel to Cruz Ramirez")],
    "Ricky Bobby": [(2006, "title", "Talladega Nights", "Rises to the top of NASCAR with Cal Naughton Jr.; if you ain't first, you're last"),
                    (2006, "season", "Talladega Nights", "A crash, a comeback, and a last-lap fight with Jean Girard at Talladega")],
    "Cole Trickle": [(1990, "debut", "Days of Thunder", "An open-wheel racer arrives in stock cars"),
                     (1990, "season", "Days of Thunder", "A rivalry with Rowdy Burns, then a crash at Daytona"),
                     (1990, "win", "Days of Thunder", "Comes back to win the Daytona 500")],
    "Takumi Fujiwara": [(1995, "debut", "Initial D", "Delivers tofu down Mount Akina every morning in his father's AE86"),
                        (1995, "win", "Initial D", "Beats the Akina SpeedStars' rivals on the downhill"),
                        (2001, "season", "Initial D: Project D", "Becomes Project D's downhill driver")],
}


# What the film drivers did on screen, for their cards (they have no real season)
SCREEN = {
    "Dominic Toretto": [("Films", "The Fast and the Furious (2001) to Fast X (2023)"), ("Car", "1970 Dodge Charger R/T"),
                        ("Known for", "Ruling the Los Angeles street racing scene"), ("Rule", "A quarter mile at a time")],
    "Brian O'Conner": [("Films", "The Fast and the Furious (2001) to Furious 7 (2015)"),
                       ("Cars", "Toyota Supra; Nissan Skyline GT-R R34 in 2 Fast 2 Furious"),
                       ("Known for", "Undercover cop turned street racer"), ("Debt", "Still owes Dom a ten-second car")],
    "Han Lue": [("Films", "Tokyo Drift (2006) and the Fast & Furious films around it"), ("Car", "Mazda RX-7 VeilSide"),
                ("Known for", "Teaching Sean Boswell to drift in Tokyo"), ("Style", "One hand on the wheel, the other in a snack bag")],
    "Lightning McQueen": [("Films", "Cars (2006), Cars 2 (2011), Cars 3 (2017)"), ("Car", "#95 Rust-eze stock car"),
                          ("Piston Cup", "Tied for the title as a rookie in Cars; four-time champion by Cars 2"),
                          ("Also raced", "The World Grand Prix, in Cars 2")],
    "Ricky Bobby": [("Film", "Talladega Nights: The Ballad of Ricky Bobby (2006)"), ("Car", "#26 Wonder Bread Chevrolet"),
                    ("Known for", "NASCAR's biggest star, a crash, and a comeback against Jean Girard"),
                    ("Motto", "If you ain't first, you're last")],
    "Cole Trickle": [("Film", "Days of Thunder (1990)"), ("Car", "#46 City Chevrolet"),
                     ("Big win", "The Daytona 500, in the film's finale, after coming back from a crash"),
                     ("Crew chief", "Harry Hogge")],
    "Takumi Fujiwara": [("Series", "Initial D (manga from 1995, anime from 1998)"), ("Car", "Toyota Sprinter Trueno AE86"),
                        ("Known for", "The downhill ace of Mount Akina, then Project D's downhill driver"),
                        ("Training", "Delivering tofu with a cup of water that mustn't spill")],
}


# The flag of each driver's country, as an emoji
FLAGS = {"United States": "🇺🇸", "Netherlands": "🇳🇱", "United Kingdom": "🇬🇧", "Monaco": "🇲🇨", "Australia": "🇦🇺",
         "Spain": "🇪🇸", "Mexico": "🇲🇽", "France": "🇫🇷", "Germany": "🇩🇪", "Japan": "🇯🇵", "Canada": "🇨🇦",
         "South Korea": "🇰🇷"}
# Car numbers that belong to a driver in the game, real or not, so a player can't have them
REAL_NUMBERS = {profile["number"] for profile in PROFILES.values()} | {driver["number"] for driver in FICTIONAL.values()}


def flag_and_age(name):
    """A driver's flag and age (a real driver's, in the season their figures are from); (None, None) for a player."""
    if name in FICTIONAL:
        return FLAGS.get(FICTIONAL[name]["country"]), FICTIONAL[name]["age"]
    profile = PROFILES.get(name)
    if not profile:
        return None, None
    return FLAGS.get(profile["country"]), profile["season"] - int(profile["born"][:4])


def profile_of(name):
    """A driver's profile, or None for someone made up (a player)."""
    return PROFILES.get(name)


def headline(name):
    """
    A driver's season in a line, for a tooltip: who they drive for and what they did.
    None for someone made up.
    """
    if name in FICTIONAL:
        made_up = FICTIONAL[name]
        return f"{made_up['team']} · {made_up['hometown']} · {made_up['from']}: {made_up['line']}"
    profile = PROFILES.get(name)
    if not profile:
        return None
    won = f"{profile['wins']} win{'' if profile['wins'] == 1 else 's'}"
    if profile["series"] == "Formula 1":
        season = f"{won}, {profile['podiums']} podiums, {profile['poles']} poles, {profile['points']:g} points"
    else:
        season = f"{won}, {profile['top5']} top fives, {profile['laps_led']:,} laps led, average finish {profile['avg_finish']}"
    home = profile.get("hometown") or profile["country"]
    series = "Formula 1" if profile["series"] == "Formula 1" else "the Cup Series"
    return f"{profile['team']} · {home} · {profile['season']}: P{profile['rank']} in {series}, {season}"
