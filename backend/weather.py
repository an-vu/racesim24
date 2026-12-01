""" Module providing race-day weather: the conditions, what each one does to the racing, and the odds """

from collections import namedtuple

# What the weather does every lap:
#   pace:    seconds added to every car's lap. Each car loses a bit more or less than that,
#            lap to lap (PACE_SPREAD), so bad weather shuffles the field.
#   wear:    tire wear multiplier. Cold and wet roads are gentle on tires; heat and sand eat them.
#   crash:   crash chance multiplier
#   surface: what the track is like
Effect = namedtuple("Effect", ["pace", "wear", "crash", "surface"])
EFFECTS = {
    "Sunny":         Effect(pace=0.0, wear=1.00, crash=1.00, surface="Dry"),
    "Partly Cloudy": Effect(pace=0.0, wear=1.00, crash=1.00, surface="Dry"),
    "Cloudy":        Effect(pace=0.0, wear=1.00, crash=1.00, surface="Dry"),
    "Rain":          Effect(pace=1.2, wear=0.92, crash=1.40, surface="Wet"),
    "Fog":           Effect(pace=0.9, wear=1.00, crash=1.60, surface="Damp"),
    "Thunderstorm":  Effect(pace=1.8, wear=0.90, crash=1.70, surface="Wet"),
    "Downpour":      Effect(pace=2.4, wear=0.88, crash=1.80, surface="Flooded"),
    "Hail":          Effect(pace=2.0, wear=1.10, crash=1.80, surface="Wet"),
    "Typhoon":       Effect(pace=3.6, wear=0.85, crash=2.40, surface="Flooded"),
    "Snow":          Effect(pace=3.0, wear=0.75, crash=2.00, surface="Snowy"),
    "Blizzard":      Effect(pace=4.8, wear=0.70, crash=2.60, surface="Icy"),
    "Sandstorm":     Effect(pace=2.2, wear=1.30, crash=1.60, surface="Sandy"),
    "Heatwave":      Effect(pace=0.7, wear=1.35, crash=1.15, surface="Scorching"),
}
CALM = EFFECTS["Sunny"]

# How much of a dry track's grip each surface has, in percent, for the pit wall's readout
GRIP = {"Dry": 100, "Scorching": 92, "Damp": 85, "Sandy": 72, "Wet": 68, "Flooded": 48, "Snowy": 38, "Icy": 22}
PACE_SPREAD = 0.4

# Weather any track can get, and how often
EVERYDAY = [("Sunny", 24), ("Partly Cloudy", 18), ("Cloudy", 12), ("Rain", 10)]
# The rest only come up where a track's climate allows them (each track's "extremes")
EXTREME = sorted(set(EFFECTS) - {name for name, _ in EVERYDAY})


def odds(track):
    """
    The weather a track can get and how often: the everyday kinds, plus its own extremes.

    Args:
        track (dict): A track from backend.tracks, with an "extremes" dict of condition -> weight.

    Returns:
        list: (condition, weight) pairs.
    """
    return EVERYDAY + sorted(track.get("extremes", {}).items())


def temperatures(condition, coolest, warmest, rng):
    """
    The day's high and low and the temperature at the start, in Fahrenheit, for a condition
    at a track whose usual highs run from coolest to warmest. Snow brings the cold with it,
    a heatwave goes past the track's usual warmest, and wet days run cooler.

    Returns:
        tuple: (temperature, high, low)
    """
    if condition == "Blizzard":
        high = rng.randint(14, 26)
    elif condition == "Snow":
        high = rng.randint(26, 35)
    elif condition == "Heatwave":
        high = warmest + rng.randint(6, 14)
    else:
        cooler = {"Rain": 8, "Thunderstorm": 6, "Downpour": 8, "Hail": 12, "Typhoon": 4, "Fog": 10}.get(condition, 0)
        warmest -= cooler
        high = rng.randint(min(coolest + 10, warmest), warmest)
    low = high - rng.randint(8, 14)
    temperature = rng.randint(low + 2, high)
    return temperature, high, low


# Wind (mph) and humidity (%) ranges for each kind of weather
AIR = {
    "Sunny":         ((2, 10), (30, 55)),
    "Partly Cloudy": ((4, 12), (40, 65)),
    "Cloudy":        ((5, 14), (55, 75)),
    "Rain":          ((8, 18), (80, 95)),
    "Fog":           ((0, 4), (95, 100)),
    "Thunderstorm":  ((15, 35), (80, 95)),
    "Downpour":      ((12, 25), (92, 100)),
    "Hail":          ((18, 40), (70, 90)),
    "Typhoon":       ((45, 80), (90, 100)),
    "Snow":          ((6, 18), (75, 92)),
    "Blizzard":      ((30, 55), (80, 95)),
    "Sandstorm":     ((25, 50), (8, 22)),
    "Heatwave":      ((2, 9), (15, 40)),
}


def air(condition, rng):
    """
    The wind and humidity on race day for a kind of weather.

    Returns:
        dict: wind (mph), humidity (%), and wind_from: the compass bearing the wind blows
              from, in degrees (0 is north, 90 east).
    """
    wind, humidity = AIR.get(condition, AIR["Sunny"])
    return {"wind": rng.randint(*wind), "humidity": rng.randint(*humidity), "wind_from": rng.randrange(0, 360, 5)}


def day_of(condition, track, rng):
    """A race day's weather of one kind at a track: its temperatures, wind, humidity and effects."""
    temperature, high, low = temperatures(condition, *track["temperature"], rng)
    return {"condition": condition, "temperature": temperature, "high": high, "low": low,
            **air(condition, rng), **describe(condition)}


def describe(condition):
    """
    The weather's effects in the shape the dashboard uses.

    Returns:
        dict: pace (seconds a lap), wear and crash (multipliers), surface, grip (how much of
              a dry track's grip that surface has, in %), and whether it's extreme.
    """
    effect = EFFECTS[condition]
    return {"pace": effect.pace, "wear": effect.wear, "crash": effect.crash,
            "surface": effect.surface, "grip": GRIP[effect.surface], "extreme": condition in EXTREME}


# How the weather moves on during a race: each kind and what it can turn into next, one
# step at a time (sun clouds over, rain builds into a storm, fog lifts, rain turns to snow)
NEXT = {
    "Sunny":         ["Partly Cloudy", "Heatwave", "Sandstorm"],
    "Partly Cloudy": ["Sunny", "Cloudy", "Sandstorm"],
    "Cloudy":        ["Partly Cloudy", "Rain", "Fog", "Snow"],
    "Rain":          ["Cloudy", "Downpour", "Thunderstorm", "Hail", "Snow"],
    "Downpour":      ["Rain", "Thunderstorm", "Typhoon"],
    "Thunderstorm":  ["Rain", "Downpour", "Hail"],
    "Hail":          ["Thunderstorm", "Rain"],
    "Typhoon":       ["Downpour"],
    "Fog":           ["Cloudy", "Partly Cloudy"],
    "Snow":          ["Cloudy", "Blizzard", "Rain"],
    "Blizzard":      ["Snow"],
    "Sandstorm":     ["Partly Cloudy", "Sunny", "Heatwave"],
    "Heatwave":      ["Sunny", "Sandstorm"],
}
CHANGE_CHANCE = 0.55      # share of races where the weather moves on at least once
WARNING_LAPS = 10         # race control's heads-up before a change


def forecast(track, condition, lap_count, rng):
    """
    How the weather will change during a race: none, or one to three steps, each at least
    30 laps after the last, only to kinds the track's climate allows.

    Returns:
        list: {"lap", "condition"} for each change, in order. The change comes after that lap.
    """
    allowed = {name for name, _ in odds(track)}
    changes = []
    if rng.random() >= CHANGE_CHANCE:
        return changes
    lap = rng.randint(30, 90)
    for _ in range(rng.choices([1, 2, 3], weights=[45, 35, 20])[0]):
        options = [name for name in NEXT.get(condition, []) if name in allowed]
        if not options or lap > lap_count - 15:
            break
        condition = rng.choice(options)
        changes.append({"lap": lap, "condition": condition})
        lap += rng.randint(30, 80)
    return changes
