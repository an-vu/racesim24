""" The leaderboard: how every AI driver has done over all the races run on this machine.

Each finished race is added to a small JSON file (data/leaderboard.json, kept out of the
repository): for every AI driver in it (the real ones, and the few from the films), where
they finished. The players aren't on it; their names change from race to race.
"""

import json
import os

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leaderboard.json")

# Points for a finishing place, first to sixteenth. A driver's points a race is the number to beat.
POINTS = (25, 18, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0)


def points_for(place):
    """The points a finishing place is worth (nothing below twelfth)."""
    return POINTS[place - 1] if 1 <= place <= len(POINTS) else 0


def load(path=None):
    """The record so far: {"races": how many, "drivers": {name: {races, wins, podiums, places, best, series}}}."""
    try:
        with open(path or PATH, encoding="utf-8") as file:
            board = json.load(file)
    except (OSError, ValueError):
        return {"races": 0, "drivers": {}}
    for line in board["drivers"].values():
        if "points" not in line:
            line["points"] = estimate(line)
    return board


def estimate(line):
    """
    The points for races recorded before there were points, worked out from what was kept:
    the wins score as wins, the other podiums as a second or a third, and the rest at the
    average place of what's left (a place between two others scores between them).
    """
    wins, podiums, races = line["wins"], line["podiums"], line["races"]
    others = podiums - wins                       # seconds and thirds
    rest = races - podiums
    points = wins * points_for(1) + others * (points_for(2) + points_for(3)) / 2
    if rest > 0:
        place = max(4.0, (line["places"] - wins - 2.5 * others) / rest)
        low = int(place)
        points += rest * (points_for(low) + (points_for(low + 1) - points_for(low)) * (place - low))
    return round(points, 1)


def record(finishers, path=None):
    """
    Adds a finished race to the record.

    Args:
        finishers (list of tuple): (name, series) of each real driver in finishing order, with
            None in a place a player took, so everyone keeps their real finishing place.
    """
    path = path or PATH
    board = load(path)
    # the order as it stood before this race, so the board can show who moved
    board["previous"] = [driver["name"] for driver in ranked(board)]
    board["races"] += 1
    for place, driver in enumerate(finishers, start=1):
        if driver is None:
            continue
        name, series = driver
        line = board["drivers"].setdefault(name, {"races": 0, "wins": 0, "podiums": 0, "places": 0, "best": place, "series": series})
        line["races"] += 1
        line["wins"] += place == 1
        line["podiums"] += place <= 3
        line["places"] += place
        line["best"] = min(line["best"], place)
        line["points"] = line.get("points", 0) + points_for(place)
        line.setdefault("finishes", []).append(place)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(board, file, ensure_ascii=False, indent=1)
    return board


def standings(path=None):
    """
    The leaderboard in order: most points a race first, the better average finish breaking a tie.

    Returns:
        dict: "races" run so far, "points" (what each finishing place is worth), and
              "drivers": a list of {name, series, races, wins, podiums, best, average (the
              average finishing place), points, per_race (points a race, the number to beat),
              moved (places up the board since the race before; None if new to it)}.
    """
    board = load(path)
    drivers = ranked(board)
    before = {name: rank for rank, name in enumerate(board.get("previous", []), start=1)}
    for rank, driver in enumerate(drivers, start=1):
        # places moved up (or, below zero, down) the board in the last race; None for a driver new to it
        driver["moved"] = before[driver["name"]] - rank if driver["name"] in before else None
    return {"races": board["races"], "points": list(POINTS), "drivers": drivers}


def ranked(board):
    """The drivers of a loaded record in leaderboard order, with their figures."""
    drivers = [{"name": name, "series": line["series"], "races": line["races"], "wins": line["wins"], "podiums": line["podiums"],
                "best": line["best"], "average": round(line["places"] / line["races"], 1), "points": round(line["points"], 1),
                "per_race": round(line["points"] / line["races"], 1)}
               for name, line in board["drivers"].items() if line["races"]]
    drivers.sort(key=lambda driver: (-driver["per_race"], driver["average"], -driver["wins"], driver["name"]))
    return drivers
