""" Race modes: what kind of race it is, where that kind of racing goes, and how long it runs.

Sandbox is the open one: any track, and as many laps as the player picks. NASCAR and Formula 1 count by
laps too, but the number comes from a distance: a Cup race is a set number of miles (or, at
the short tracks, a set number of laps), and a Grand Prix is the fewest laps that cover 305
km. Where a real race is run at a track, its real lap count is used. Endurance races run to
the clock in real life; that part isn't built yet, so it runs to Sandbox's length for now.
"""

import math

SANDBOX_LAPS = 60             # a Sandbox race, unless the player picks another length
SANDBOX_CHOICES = (30, 60, 100, 267)   # the lengths on offer; 267 is 400 miles at a 1.5-mile oval, where the game started
CUP_MILES = 400
GRAND_PRIX_KM = 305
KM_PER_MILE = 1.609344

# The real races' lap counts
CUP_LAPS = {"daytona": 200, "indianapolis": 160, "bristol": 500, "martinsville": 500, "cota": 68}
GRAND_PRIX_LAPS = {"monaco": 78, "silverstone": 52, "spa": 44, "monza": 53, "suzuka": 53, "interlagos": 71,
                   "nurburgring": 60, "cota": 56, "singapore": 62, "lasvegas": 50, "baku": 51, "zandvoort": 72}

# id: name, the tracks it races at (None for every track), the distance in words (shown when
# no track is picked yet), the rules in words, and the unit its track lengths are given in
# (None: miles at ovals, km elsewhere)
MODES = {
    "sandbox": {"name": "Sandbox", "tracks": None, "distance": "Any track", "rules": f"{SANDBOX_LAPS} laps", "unit": None},
    "nascar": {"name": "NASCAR", "tracks": list(CUP_LAPS), "distance": f"{CUP_MILES} miles",
               "rules": "stages, fuel and tires", "unit": "mi"},
    "f1": {"name": "Formula 1", "tracks": list(GRAND_PRIX_LAPS), "distance": f"{GRAND_PRIX_KM} km",
           "rules": "two tire compounds, no refuelling", "unit": "km"},
    "endurance": {"name": "Endurance", "distance": "Hypercars and GT cars", "rules": "6 hours into the night · driver stints",
                  "tracks": ["daytona", "indianapolis", "silverstone", "spa", "monza", "suzuka", "interlagos", "nurburgring", "cota"],
                  "unit": None},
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
    kind = "oval" if track["series"] in ("Oval", "Figure 8") else "circuit"
    return round(track["lap"] * LAP_FACTOR[mode][kind], 1)


def lap_length(mode, track):
    """A track's lap length in words, in the unit the mode uses: "2.5 mi" or "5.793 km"."""
    unit = MODES[mode]["unit"] or ("mi" if track["series"] in ("Oval", "Figure 8") else "km")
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
