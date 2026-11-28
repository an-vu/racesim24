""" Module providing the tracks a race can run at, and the weather on race day """

import random

# Each track's outline is an SVG path drawn in a 400 x 160 box, traced clockwise.
# Cars race counterclockwise, so a car further behind sits further along the path.
# "start" is the point closest to the start/finish line.
TRACKS = [
    {
        "id": "daytona",
        "name": "Daytona International Speedway",
        "location": "Daytona Beach, Florida",
        # Tri-oval: long backstretch on top, a dogleg in the frontstretch at the bottom
        "outline": "M 85 22 L 315 22 A 58 58 0 0 1 315 138 L 200 150 L 85 138 A 58 58 0 0 1 85 22 Z",
        "start": [200, 150],
        "temperature": (68, 88),
    },
    {
        "id": "indianapolis",
        "name": "Indianapolis Motor Speedway",
        "location": "Speedway, Indiana",
        # Rounded rectangle: two long straights, two short chutes, four flat corners
        "outline": "M 78 24 L 322 24 Q 368 24 370 58 L 370 102 Q 368 136 322 136 "
                   "L 78 136 Q 32 136 30 102 L 30 58 Q 32 24 78 24 Z",
        "start": [215, 136],
        "temperature": (58, 86),
    },
    {
        "id": "bristol",
        "name": "Bristol Motor Speedway",
        "location": "Bristol, Tennessee",
        # Short, round oval with steep banking
        "outline": "M 140 22 L 260 22 A 58 58 0 0 1 260 138 L 140 138 A 58 58 0 0 1 140 22 Z",
        "start": [200, 138],
        "temperature": (54, 84),
    },
    {
        "id": "martinsville",
        "name": "Martinsville Speedway",
        "location": "Ridgeway, Virginia",
        # Paperclip: long straights joined by tight, flat hairpins
        "outline": "M 70 48 L 330 48 A 32 32 0 0 1 330 112 L 70 112 A 32 32 0 0 1 70 48 Z",
        "start": [200, 112],
        "temperature": (52, 80),
    },
]

# Race-day conditions and how often each one comes up
CONDITIONS = [
    ("Sunny", 40),
    ("Partly Cloudy", 30),
    ("Cloudy", 18),
    ("Rain", 12),
]


TRACK_IDS = {track["id"] for track in TRACKS}


def pick_race_day(rng=random, track_id=None):
    """
    Picks a track and the weather for a new race.

    Args:
        rng: Source of randomness (anything with choice, choices and randint), for tests.
        track_id (str, optional): The track the players chose. Any track at random if None.

    Returns:
        dict: The track's id, name, location, outline and start point, plus a "weather"
              dict with the condition, temperature, day's high and low (Fahrenheit),
              and whether the track surface is dry or wet.
    """
    if track_id is None:
        track = rng.choice(TRACKS)
    else:
        track = next(t for t in TRACKS if t["id"] == track_id)
    condition = rng.choices([name for name, _ in CONDITIONS], weights=[weight for _, weight in CONDITIONS])[0]

    coolest, warmest = track["temperature"]
    if condition == "Rain":
        warmest -= 8  # rainy days run cooler
    high = rng.randint(coolest + 10, warmest)
    low = high - rng.randint(8, 14)
    temperature = rng.randint(low + 2, high)

    return {
        "id": track["id"],
        "name": track["name"],
        "location": track["location"],
        "outline": track["outline"],
        "start": track["start"],
        "weather": {
            "condition": condition,
            "temperature": temperature,
            "high": high,
            "low": low,
            "surface": "Wet" if condition == "Rain" else "Dry",
        },
    }
