""" The real drivers' profiles: who they drive for, where they're from, and their 2024 season.

The figures are in driver_profiles.json, built by tools/build_driver_profiles.py from the
Jolpica F1 API (Formula 1) and NASCAR's public data feeds (the Cup Series).
"""

import json
import os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "driver_profiles.json"), encoding="utf-8") as _file:
    PROFILES = json.load(_file)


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
