""" Race modes: what kind of race it is, where that kind of racing goes, and how long it runs.

Sandbox is the open one: any track, and as many laps as the player picks. NASCAR and Formula 1 count by
laps too, but the number comes from a distance: a Cup race is a set number of miles (or, at
the short tracks, a set number of laps), and a Grand Prix is the fewest laps that cover 305
km. Where a real race is run at a track, its real lap count is used. An endurance race runs to
the clock: six hours, turned into laps at the track, starting in the afternoon so it ends at night.
"""

import math
from backend.car import FUEL_PER_LAP, PUSH_LEVELS
from backend.tracks import MADE_UP

SANDBOX_LAPS = 60             # a Sandbox race, unless the player picks another length
SANDBOX_CHOICES = (30, 60, 100, 267)   # the lengths on offer; 267 is 400 miles at a 1.5-mile oval, where RS24 started
CUP_MILES = 400
GRAND_PRIX_KM = 305
KM_PER_MILE = 1.609344

# The real races' lap counts
CUP_LAPS = {"daytona": 200, "indianapolis": 160, "bristol": 500, "martinsville": 500, "cota": 68}
GRAND_PRIX_LAPS = {"monaco": 78, "silverstone": 52, "spa": 44, "monza": 53, "suzuka": 53, "interlagos": 71,
                   "nurburgring": 60, "cota": 56, "singapore": 62, "lasvegas": 50, "baku": 51, "zandvoort": 72,
                   "yasmarina": 58, "bahrain": 57, "albertpark": 58, "shanghai": 56, "jeddah": 50, "miami": 57,
                   "montreal": 70, "barcelona": 66, "redbullring": 71, "hungaroring": 70, "mexicocity": 71, "lusail": 57,
                   "imola": 63}

# id: name, the tracks it races at (None for every track; the made-up tracks are raced in every
# mode, over the mode's distance), the distance in words (shown when
# no track is picked yet), the rules in words, and the unit its track lengths are given in
# (None: miles at ovals, km elsewhere)
MODES = {
    "sandbox": {"name": "Sandbox", "tracks": None, "distance": "Any track", "rules": f"{SANDBOX_LAPS} laps", "unit": None},
    "f1": {"name": "Formula 1", "tracks": list(GRAND_PRIX_LAPS) + list(MADE_UP), "distance": f"{GRAND_PRIX_KM} km",
           "rules": "two tire compounds, no refuelling", "unit": "km"},
    "endurance": {"name": "Endurance", "distance": "Hypercars and GT cars", "rules": "6 hours into the night · driver stints",
                  "tracks": ["daytona", "indianapolis", "silverstone", "spa", "monza", "suzuka", "interlagos", "nurburgring", "cota"] + list(MADE_UP),
                  "unit": None},
    "nascar": {"name": "NASCAR", "tracks": list(CUP_LAPS) + list(MADE_UP), "distance": f"{CUP_MILES} miles",
               "rules": "stages, fuel and tires", "unit": "mi"},
}


def race_laps(mode, track, asked=None):
    """
    How many laps a race of this kind runs at a track.

    Args:
        mode (str): A key of MODES.
        track (dict): The track, with its "id" and its "km" (the length of a lap).
        asked (int, optional): The length the player picked. It only counts in Sandbox, and
            only if it's a whole number from 10 to 500.

    Returns:
        int: The real race's lap count where there is one, otherwise the mode's distance
             divided by the lap: 400 miles for NASCAR, the first lap past 305 km for Formula 1.
    """
    if mode == "nascar":
        return CUP_LAPS.get(track["id"]) or round(CUP_MILES * KM_PER_MILE / track["km"])
    if mode == "f1":
        return GRAND_PRIX_LAPS.get(track["id"]) or math.ceil(GRAND_PRIX_KM / track["km"])
    if mode == "endurance":
        return endurance_laps(track)
    if mode == "sandbox" and isinstance(asked, int) and not isinstance(asked, bool) and 10 <= asked <= 500:
        return asked
    return SANDBOX_LAPS


# How a lap compares with the track's own ("lap" in backend.tracks): a stock car is slower
# than a Formula 1 car round a circuit and a Formula 1 car quicker round an oval; the sports
# cars of an endurance race sit in between. Sandbox races each track at its own pace.
ENGINE_LAP = 30.5             # the lap the race engine's numbers were tuned around, in seconds
LAP_FACTOR = {"nascar": {"oval": 1.0, "circuit": 1.33}, "f1": {"oval": 0.8, "circuit": 1.0},
              "endurance": {"oval": 1.0, "circuit": 1.17}, "sandbox": {"oval": 1.0, "circuit": 1.0}}


def lap_seconds(mode, track):
    """A lap of the track at race pace, in seconds, for the cars of this mode."""
    kind = "oval" if track["series"] == "Oval" else "circuit"
    return round(track["lap"] * LAP_FACTOR[mode][kind], 1)


def lap_length(mode, track):
    """A track's lap length in words, in the unit the mode uses: "2.5 mi" or "5.793 km"."""
    unit = MODES[mode]["unit"] or ("mi" if track["series"] == "Oval" else "km")
    if unit == "mi":
        return f"{track['km'] / KM_PER_MILE:.3f}".rstrip("0").rstrip(".") + " mi"
    return f"{track['km']:.3f} km"


def setup_modes(tracks):
    """
    The modes in the shape the home screen uses.

    Returns:
        dict: By mode id: name, tracks (ids, or None for all), distance and rules in words,
              and for every track that mode races at, its "laps" and "length" there.
    """
    return {
        key: {
            "name": mode["name"], "tracks": mode["tracks"], "distance": mode["distance"], "rules": mode["rules"],
            "at": {track["id"]: {"laps": race_laps(key, track), "length": lap_length(key, track)}
                   for track in tracks if mode["tracks"] is None or track["id"] in mode["tracks"]},
        }
        for key, mode in MODES.items()
    }


# What a pit stop costs, in real seconds: the time lost driving through the pit lane and
# standing in the box. A Formula 1 stop is tires only; a Cup stop is tires and fuel; an
# endurance stop is fuel, tires and a driver change. Behind the safety car a stop costs
# SC_PIT_SHARE of that, and a forced one (a blown tire, an empty tank) PENALTY_SHARE of it on top.
PIT_LOSS = {"f1": 22, "nascar": 36, "endurance": 65, "sandbox": 30}
SC_PIT_SHARE = 0.6
PENALTY_SHARE = 2.0
# How far a set of tires and a tank of fuel go at push level 3, in km. A Formula 1 car's
# figure is for the medium tire, and it carries its whole race's fuel from the start.
# Sandbox keeps the engine's own: about 45 laps a set and 62 a tank, whatever the track.
TIRE_KM = {"f1": 200, "nascar": 190, "endurance": 400}
FUEL_KM = {"nascar": 137, "endurance": 170}
FUEL_MARGIN = 2   # percent of the tank a Formula 1 car has left at the flag


def rules(mode, track, laps, scale):
    """
    The rules of a race of this kind at this track, in the engine's seconds (scale: real
    seconds to one of the engine's).

    Returns:
        dict: pit_time, sc_pit_time and penalty_time (what a stop costs under green, behind
              the safety car, and on top for a forced one), tire_factor (how much faster than
              the engine's own a set wears a lap), fuel_per_lap (percent of a tank a lap),
              refuel (whether a stop fills the tank), and compounds (whether there are tire
              compounds and the rule to use two of them).
    """
    pit = PIT_LOSS[mode] / scale
    race_rules = {"pit_time": pit, "sc_pit_time": pit * SC_PIT_SHARE, "penalty_time": pit * PENALTY_SHARE,
                  "tire_factor": 1.0, "fuel_per_lap": FUEL_PER_LAP, "refuel": True, "compounds": False}
    if mode in TIRE_KM:
        race_rules["tire_factor"] = 100 / PUSH_LEVELS[3].wear * track["km"] / TIRE_KM[mode]
    if mode in FUEL_KM:
        race_rules["fuel_per_lap"] = 100 * track["km"] / FUEL_KM[mode]
    if mode == "f1":
        race_rules.update(refuel=False, fuel_per_lap=(100 - FUEL_MARGIN) / laps, compounds=True)
    race_rules["stages"] = stage_ends(mode, track, laps)
    return race_rules


# NASCAR races run in three stages. The first two end with a caution, and the top ten at
# that moment score stage points: 10 for the stage winner down to 1 for tenth. These are the
# real races' stage lengths; elsewhere a stage ends at about 30% and 60% of the distance.
CUP_STAGES = {"daytona": (65, 130), "indianapolis": (50, 100), "bristol": (125, 250), "martinsville": (130, 260),
              "cota": (15, 30)}
STAGE_POINTS = (10, 9, 8, 7, 6, 5, 4, 3, 2, 1)
STAGE_CAUTION_LAPS = 3


def stage_ends(mode, track, laps):
    """The laps the first two stages end on in a NASCAR race (empty in every other mode)."""
    if mode != "nascar":
        return []
    ends = CUP_STAGES.get(track["id"]) if laps == CUP_LAPS.get(track["id"]) else None
    return list(ends or (round(laps * 0.3), round(laps * 0.6)))


# An endurance race runs to the clock: this many hours, turned into laps at the track, and it
# starts in the afternoon so it ends after dark (minutes after midnight, from and to)
ENDURANCE_HOURS = 6
ENDURANCE_START = (14 * 60 + 30, 16 * 60 + 30)


def endurance_laps(track):
    """How many laps an endurance race runs at a track: as many as fit in ENDURANCE_HOURS."""
    return round(ENDURANCE_HOURS * 3600 / lap_seconds("endurance", track))
