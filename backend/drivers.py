""" The real drivers' profiles: who they drive for, where they're from, and their 2024 season.

The figures are in driver_profiles.json, built by tools/build_driver_profiles.py from the
Jolpica F1 API (Formula 1) and NASCAR's public data feeds (the Cup Series). The 2026 Cup
regulars it doesn't have get their 2026 season instead, from the Cup model (backend/cup.py),
and every Formula 1 driver's card is his 2026 season, from the Formula 1 model (backend/f1sim.py).
"""

import json
import os
from datetime import date

from backend.cup import MODEL as CUP_MODEL
from backend.f1sim import MODEL as F1_MODEL

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_profiles.json"), encoding="utf-8") as _file:
    PROFILES = json.load(_file)

# Each real driver's career as a timeline, newest first, through 2024: built by
# tools/build_driver_history.py from the Jolpica F1 API and NASCAR's feeds (see there)
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_history.json"), encoding="utf-8") as _file:
        HISTORY = json.load(_file)
except OSError:
    HISTORY = {}

# Where each driver is from, as a point on the globe, and the middle of every country (for a
# player, who has a flag): built by tools/build_driver_places.py
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_places.json"), encoding="utf-8") as _file:
        PLACES = json.load(_file)
except OSError:
    PLACES = {"drivers": {}, "countries": {}}


# The legends: Formula 1 world champions from every era, with their whole careers from the
# Jolpica F1 API and their portraits from Wikimedia Commons (backend/legends.json). Now and then
# one or two of them turn up in a Formula 1 or Sandbox field, as guests.
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "legends.json"), encoding="utf-8") as _file:
        LEGENDS = json.load(_file)
except OSError:
    LEGENDS = {}
LEGEND_CHANCE = 0.5           # how often a Formula 1 or Sandbox field has a legend or two in it


def place_of(name, flag=None):
    """Where a driver is from: {"place": words, "coords": [lat, lon]}, a player's country's middle by their flag, or None."""
    if name in PLACES["drivers"]:
        return PLACES["drivers"][name]
    if name in LEGENDS and LEGENDS[name].get("coords"):
        return {"place": LEGENDS[name]["birthplace"], "coords": LEGENDS[name]["coords"]}
    if flag and len(flag) == 2:
        code = "".join(chr(ord(letter) - 0x1F1E6 + 65) for letter in flag)
        coords = PLACES["countries"].get(code)
        if coords:
            return {"place": None, "coords": coords}
    return None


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
                        "ratings": (30.512, 23.0, -11.0)},     # toned down: he topped the board off two races
    "Brian O'Conner": {"number": 34, "from": "Fast & Furious", "team": "The Racer's Edge", "hometown": "Barstow, California",
                       "country": "United States", "age": 33, "line": "still owes Dom a ten-second car",
                       "ratings": (30.503, 24.0, -11.0)},
    # no race number on screen: 13, for the 13B rotary in his RX-7 (Sonny Hayes has the 7 his film gave him)
    "Han Lue": {"number": 13, "from": "Fast & Furious", "team": "Han's Garage", "hometown": "Tokyo, Japan",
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
    # Brad Pitt's driver in F1 (2025); the film doesn't say where he's from, so he has no hometown
    "Sonny Hayes": {"number": 7, "from": "F1", "team": "APXGP", "country": "United States", "age": 55,
                    "line": "came back thirty years after his crash for one last shot at Formula 1",
                    "ratings": (30.507, 25.0, -13.5)},
}
FICTION_CHANCE = 0.4          # how often a Sandbox field has any of them in it

# The film drivers' careers on screen, for their cards' activity, oldest first: (year, kind,
# what happened, the film and how). Only what the films show: a race is a "win" only when
# they won it on screen.
SCREEN_TIMELINE = {
    "Dominic Toretto": [
        (2001, "debut", "Rules the Los Angeles street racing scene", "The Fast and the Furious · in his father's 1970 Charger"),
        (2001, "win", "Wins the opening street race", "The Fast and the Furious · beats Brian, who had bet his car"),
        (2001, "race", "A quarter mile against Brian", "The Fast and the Furious · Charger against Supra to the railroad tracks, then a crash into a truck"),
        (2006, "race", "Turns up in Tokyo", "Tokyo Drift · challenges Sean Boswell to a race, for Han"),
        (2009, "race", "Races Brian for a place in Braga's crew", "Fast & Furious · back in Los Angeles after Letty is thought dead"),
        (2009, "season", "Caught after the run through the tunnels", "Fast & Furious · sentenced to 25 years to life; the team breaks him off the prison bus"),
        (2011, "win", "The vault through Rio", "Fast Five · two Chargers drag a bank vault through the streets"),
        (2013, "race", "Races Letty through London", "Fast & Furious 6 · she doesn't remember him"),
        (2013, "season", "Catches Letty in mid-air", "Fast & Furious 6 · on a Spanish highway, a tank behind them"),
        (2015, "race", "Through the towers of Abu Dhabi", "Furious 7 · a Lykan HyperSport from one Etihad Tower to the next"),
        (2015, "season", "One last ride with Brian", "Furious 7 · side by side, then separate roads"),
        (2017, "win", "Wins the Havana mile", "The Fate of the Furious · in a burning old Chevy, crossing the line backwards"),
        (2017, "season", "Turns on his family", "The Fate of the Furious · forced by Cipher; it ends with a submarine on the ice"),
        (2021, "season", "His brother Jakob comes back", "F9 · and the stock car crash that killed their father"),
        (2023, "race", "A bomb rolling through Rome", "Fast X · the start of the fight with Dante Reyes")],
    "Brian O'Conner": [
        (2001, "debut", "Undercover in Los Angeles", "The Fast and the Furious · loses his first street race to Dom, and his Eclipse"),
        (2001, "season", "Owes Dom a ten-second car", "The Fast and the Furious · hands him the Supra's keys and lets him go"),
        (2003, "win", "Wins the opening race in Miami", "2 Fast 2 Furious · in a Nissan Skyline GT-R R34, over the open bridge"),
        (2003, "season", "Teams up with Roman Pearce", "2 Fast 2 Furious · ends with a Camaro jumped onto Carter Verone's yacht"),
        (2009, "race", "Races Dom for a place in Braga's crew", "Fast & Furious · back with the FBI"),
        (2011, "win", "The vault through Rio", "Fast Five · alongside Dom"),
        (2013, "season", "London, a tank and a runway", "Fast & Furious 6"),
        (2015, "season", "Hangs up the keys", "Furious 7 · leaves for a quiet life with Mia and their kids")],
    "Han Lue": [
        (2006, "debut", "Teaches Sean Boswell to drift", "Tokyo Drift · in his VeilSide RX-7"),
        (2006, "season", "The crash in Tokyo", "Tokyo Drift · his RX-7 is hit at an intersection"),
        (2009, "season", "With Dom in the Dominican Republic", "Fast & Furious · the fuel tanker heist"),
        (2011, "win", "The vault through Rio", "Fast Five"),
        (2013, "season", "Loses Gisele", "Fast & Furious 6 · she saves him in the runway chase"),
        (2021, "season", "Alive after all", "F9 · justice for Han"),
        (2023, "race", "With the family in Rome", "Fast X")],
    "Lightning McQueen": [
        (2006, "debut", "A three-way tie at the Dinoco 400", "Cars · a rookie level with The King and Chick Hicks"),
        (2006, "season", "Stuck in Radiator Springs", "Cars · paving the road and learning from Doc Hudson"),
        (2006, "race", "Gives up the Piston Cup", "Cars · stops short of the line to push The King home"),
        (2011, "race", "Races the World Grand Prix", "Cars 2 · against Francesco Bernoulli in Japan, Italy and London"),
        (2011, "title", "Four-time Piston Cup champion", "Cars 2"),
        (2017, "season", "A huge crash", "Cars 3 · chasing Jackson Storm"),
        (2017, "win", "The Florida 500", "Cars 3 · hands the car to Cruz Ramirez mid-race, and they share the win")],
    "Ricky Bobby": [
        (2006, "debut", "From the pit crew to the driver's seat", "Talladega Nights · when the team's driver walks off mid-race"),
        (2006, "title", "NASCAR's biggest star", "Talladega Nights · shake and bake with Cal Naughton Jr."),
        (2006, "season", "A crash, and the fear that follows", "Talladega Nights · against Jean Girard"),
        (2006, "race", "The run to the line at Talladega", "Talladega Nights · beats Jean Girard on foot; both are disqualified and Cal wins")],
    "Cole Trickle": [
        (1990, "debut", "From open wheel to stock cars", "Days of Thunder · Tim Daland signs him, Harry Hogge builds his car"),
        (1990, "win", "Starts winning", "Days of Thunder · once Harry teaches him to save his tires"),
        (1990, "season", "A crash with Rowdy Burns", "Days of Thunder · both of them end up in hospital"),
        (1990, "win", "The Daytona 500", "Days of Thunder · gets past Russ Wheeler on the last lap")],
    "Takumi Fujiwara": [
        (1995, "debut", "Tofu deliveries down Mount Akina", "Initial D · every morning, in his father's AE86"),
        (1995, "win", "Beats Keisuke Takahashi", "Initial D · the Red Suns' FD RX-7, downhill on Akina"),
        (1995, "win", "Beats Takeshi Nakazato", "Initial D · the Night Kids' R32 GT-R"),
        (1995, "win", "Beats Ryosuke Takahashi", "Initial D · the White Comet of Akagi, on Akina"),
        (1995, "season", "The engine blows", "Initial D · his father puts a racing engine in the AE86"),
        (2001, "team", "Project D's downhill driver", "Initial D · Ryosuke Takahashi's team, unbeaten on the downhill")],
    "Sonny Hayes": [
        (1993, "season", "A huge crash ends a promising career", "F1 · at the Spanish Grand Prix"),
        (2025, "win", "The 24 Hours of Daytona", "F1 · wins as a hired gun, then gets the call"),
        (2025, "team", "Back in Formula 1 with APXGP", "F1 · his old teammate Ruben Cervantes brings him back"),
        (2025, "win", "The Abu Dhabi Grand Prix", "F1 · the season's last race")],
}


# What the film drivers did on screen, for their cards (they have no real season)
SCREEN = {
    "Dominic Toretto": [("On screen", "The Fast and the Furious (2001) to Fast X (2023)"), ("Car", "1970 Dodge Charger R/T"),
                        ("Signature win", "The Havana mile, crossing the line backwards"),
                        ("Family", "Mia, Letty, Brian, and his brother Jakob"), ("Rule", "A quarter mile at a time")],
    "Brian O'Conner": [("On screen", "The Fast and the Furious (2001) to Furious 7 (2015)"),
                       ("Cars", "Toyota Supra; Nissan Skyline GT-R R34 in 2 Fast 2 Furious"),
                       ("Known for", "Undercover cop turned street racer"), ("Debt", "Still owes Dom a ten-second car")],
    "Han Lue": [("On screen", "Tokyo Drift (2006) and the Fast & Furious films around it"), ("Car", "Mazda RX-7 VeilSide"),
                ("Known for", "Teaching Sean Boswell to drift in Tokyo"), ("Style", "One hand on the wheel, the other in a snack bag")],
    "Lightning McQueen": [("On screen", "Cars (2006), Cars 2 (2011), Cars 3 (2017)"), ("Car", "#95 Rust-eze stock car"),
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
    "Sonny Hayes": [("Film", "F1 (2025)"), ("Car", "#7 APXGP"), ("Team boss", "Ruben Cervantes"),
                    ("Teammate", "Joshua Pearce, the rookie"), ("Big win", "The Abu Dhabi Grand Prix, in the film's finale")],
}


# The flag of each driver's country, as an emoji
FLAGS = {"United States": "🇺🇸", "Netherlands": "🇳🇱", "United Kingdom": "🇬🇧", "Monaco": "🇲🇨", "Australia": "🇦🇺",
         "Spain": "🇪🇸", "Mexico": "🇲🇽", "France": "🇫🇷", "Germany": "🇩🇪", "Japan": "🇯🇵", "Canada": "🇨🇦",
         "South Korea": "🇰🇷", "Brazil": "🇧🇷", "Austria": "🇦🇹", "Argentina": "🇦🇷", "Finland": "🇫🇮",
         "New Zealand": "🇳🇿", "Thailand": "🇹🇭", "Italy": "🇮🇹"}
# Car numbers that belong to a driver in RS24, real or not, so a player can't have them (the
# legends' aren't among them: they're guests, and sit out a race where their number is taken)
REAL_NUMBERS = {profile["number"] for profile in PROFILES.values()} | {driver["number"] for driver in FICTIONAL.values()}

# The rest of the 2026 Cup roster, after the numbers above: their cards come from the 2026 data,
# and their numbers aren't kept from the players (a NASCAR field leaves out a driver whose
# number a player has)
PROFILES.update({name: profile for name, profile in ((CUP_MODEL or {}).get("profiles") or {}).items() if name not in PROFILES})
# Every Formula 1 card is the 2026 season, after the numbers above (the 2024 grid's): the 2026
# field's numbers aren't kept from the players either (a Grand Prix leaves out a driver whose
# number a player has). Every driver who started a 2026 Grand Prix has one.
if F1_MODEL:
    PROFILES.update(F1_MODEL["profiles"])


def flag_and_age(name):
    """A driver's flag and age (a real driver's, in the season their figures are from); (None, None) for a player."""
    if name in FICTIONAL:
        return FLAGS.get(FICTIONAL[name]["country"]), FICTIONAL[name]["age"]
    if name in LEGENDS:
        # a legend's age today; none for one who has died (their card gives their years instead)
        legend = LEGENDS[name]
        born = date.fromisoformat(legend["born"])
        today = date.today()
        age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        return FLAGS.get(legend["country"]), None if legend.get("died") else age
    profile = PROFILES.get(name)
    if not profile:
        return None, None
    born = profile.get("born")
    if not born:
        return FLAGS.get(profile["country"]), None
    # their age in the season their figures are from
    return FLAGS.get(profile["country"]), profile["season"] - int(born[:4])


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
        return f"{made_up['team']} · {made_up.get('hometown') or made_up['country']} · {made_up['from']}: {made_up['line']}"
    if name in LEGENDS:
        legend = LEGENDS[name]
        titles = f"{legend['titles']}× World Champion" if legend["titles"] > 1 else "World Champion"
        return (f"{legend['team']} · {legend['birthplace']} · Formula 1, {legend['seasons'][0]}–{legend['seasons'][1]}: "
                f"{titles}, {legend['wins']} wins, {legend['poles']} poles")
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
    place = f"P{profile['rank']} in {series}" if profile.get("rank") else f"in {series}"
    return f"{profile['team']} · {home} · {profile['season']}: {place}, {season}"
