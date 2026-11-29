""" The real drivers' profiles: who they drive for, where they're from, and their 2024 season.

The figures are in driver_profiles.json, built by tools/build_driver_profiles.py from the
Jolpica F1 API (Formula 1) and NASCAR's public data feeds (the Cup Series).
"""

import json
import os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_profiles.json"), encoding="utf-8") as _file:
    PROFILES = json.load(_file)


# The flag of each real driver's country, as an emoji
FLAGS = {"United States": "🇺🇸", "Netherlands": "🇳🇱", "United Kingdom": "🇬🇧", "Monaco": "🇲🇨", "Australia": "🇦🇺",
         "Spain": "🇪🇸", "Mexico": "🇲🇽", "France": "🇫🇷", "Germany": "🇩🇪", "Japan": "🇯🇵", "Canada": "🇨🇦"}
# Car numbers that belong to a real driver, so a player can't have them
REAL_NUMBERS = {profile["number"] for profile in PROFILES.values()}


def flag_and_age(name):
    """A real driver's flag and how old they were in the season their figures are from; (None, None) for a player."""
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
