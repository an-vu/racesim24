""" The leaderboard: how every AI driver has done over all the races run on this machine.

Each finished race is added to a small JSON file (data/leaderboard.json, kept out of the
repository): for every AI driver in it (the real ones, and the few from the films), where
they finished. The players aren't on it; their names change from race to race.
"""

import json
import os
from datetime import datetime

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leaderboard.json")

# Points for a finishing place, first to sixteenth. A driver's points a race is the number to beat.
POINTS = (25, 18, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0)
HISTORY = 100        # the races kept for a card's activity, newest first


def remember(line, place, figures, race):
    """Adds one race to a driver's or player's history: when and where, and how it went."""
    if not race:
        return
    entry = {"date": race.get("date") or datetime.now().isoformat(timespec="minutes"), "track": race.get("track"),
             "mode": race.get("mode"), "laps": race.get("laps"), "field": race.get("field"), "place": place,
             "led": figures.get("led", 0), "fastest": bool(figures.get("fastest")), "gained": figures.get("gained", 0)}
    line["history"] = ([entry] + line.get("history", []))[:HISTORY]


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


def record_players(players, path=None, race=None):
    """
    Adds the players' finishes to their own record, kept apart from the drivers' leaderboard
    and by name: a name used again carries its record on.

    Args:
        players (list of tuple): (place, name, details) for each player car; details is a dict
            of number, flag, age and team, and the race's figures led, fastest and gained.
    """
    path = path or PATH
    board = load(path)
    for place, name, details in players:
        line = board.setdefault("players", {}).setdefault(name, {"races": 0, "wins": 0, "podiums": 0, "places": 0,
                                                                  "best": place, "points": 0, "finishes": []})
        line["races"] += 1
        line["wins"] += place == 1
        line["podiums"] += place <= 3
        line["places"] += place
        line["best"] = min(line["best"], place)
        line["points"] += points_for(place)
        line["finishes"].append(place)
        for key in ("led", "gained"):
            line[key] = line.get(key, 0) + details.get(key, 0)
        line["fastest"] = line.get("fastest", 0) + bool(details.get("fastest"))
        line.update({key: details[key] for key in ("number", "flag", "age", "team", "picture") if details.get(key) is not None})
        remember(line, place, details, race)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(board, file, ensure_ascii=False, indent=1)


def career(name, path=None):
    """
    Someone's record in the game, for their card: a driver's from the leaderboard (with their
    rank on it), or a player's from theirs. None if they haven't finished a race.
    """
    board = load(path)
    line = board["drivers"].get(name) or board.get("players", {}).get(name)
    if not line or not line.get("races"):
        return None
    ranks = [driver["name"] for driver in ranked(board)]
    return {"races": line["races"], "wins": line["wins"], "podiums": line["podiums"], "best": line["best"],
            "average": round(line["places"] / line["races"], 1), "points": round(line["points"], 1),
            "per_race": round(line["points"] / line["races"], 1), "rank": ranks.index(name) + 1 if name in ranks else None,
            "of": len(ranks), "led": line.get("led", 0), "fastest": line.get("fastest", 0), "gained": line.get("gained", 0),
            "last": line.get("finishes", [])[-5:], "player": name not in board["drivers"], "history": line.get("history", [])}


def record(finishers, path=None, race=None):
    """
    Adds a finished race to the record.

    Args:
        finishers (list of tuple): (name, series) of each real driver in finishing order, with
            None in a place a player took, so everyone keeps their real finishing place. A third
            item, a dict, adds the race's other figures for that driver: "led" (laps led),
            "fastest" (True for the race's fastest lap) and "gained" (places gained from the grid).
    """
    path = path or PATH
    board = load(path)
    # the order as it stood before this race, so the board can show who moved
    board["previous"] = [driver["name"] for driver in ranked(board)]
    board["races"] += 1
    for place, driver in enumerate(finishers, start=1):
        if driver is None:
            continue
        name, series = driver[:2]
        extra = driver[2] if len(driver) > 2 else {}
        line = board["drivers"].setdefault(name, {"races": 0, "wins": 0, "podiums": 0, "places": 0, "best": place, "series": series})
        line["races"] += 1
        line["wins"] += place == 1
        line["podiums"] += place <= 3
        line["places"] += place
        line["best"] = min(line["best"], place)
        line["points"] = line.get("points", 0) + points_for(place)
        line.setdefault("finishes", []).append(place)
        # kept from 29 Nov 2026 on, so they count the races since then
        line["led"] = line.get("led", 0) + extra.get("led", 0)
        line["fastest"] = line.get("fastest", 0) + bool(extra.get("fastest"))
        line["gained"] = line.get("gained", 0) + extra.get("gained", 0)
        remember(line, place, extra, race)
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
    return {"races": board["races"], "points": list(POINTS), "drivers": drivers, "awards": awards(board, drivers)}


MIN_RACES = 3        # an average, a rate or a run of form counts from this many races
SERIES_NAMES = {"Formula 1": "Formula 1", "NASCAR Cup Series": "Cup Series"}


def awards(board, drivers):
    """
    The all-time awards, the way the finished screen gives a race's: who has been best over
    every race on this machine, and at what. Rates and averages only count drivers with at
    least MIN_RACES races (all of them, while nobody has that many yet).

    Returns:
        list of dict: {title, who, detail} for each award there's someone for.
    """
    if not drivers:
        return []
    lines = board["drivers"]
    regulars = [driver for driver in drivers if driver["races"] >= MIN_RACES] or drivers
    found = []
    give = lambda title, driver, detail: found.append({"title": title, "who": driver["name"], "detail": detail})
    plural = lambda count, word: f"{count:g} {word}{'' if count == 1 else 's'}"

    mvp = max(regulars, key=lambda driver: (driver["per_race"], -driver["average"]))
    give("All-time MVP", mvp, f"{mvp['per_race']} points a race over {plural(mvp['races'], 'race')}")
    winner = max(drivers, key=lambda driver: (driver["wins"], -driver["races"]))
    if winner["wins"]:
        give("Winningest", winner, f"{plural(winner['wins'], 'win')} in {plural(winner['races'], 'race')}")
    podiums = max(drivers, key=lambda driver: (driver["podiums"], -driver["races"]))
    if podiums["podiums"]:
        give("Podium Machine", podiums, f"{plural(podiums['podiums'], 'podium')} in {plural(podiums['races'], 'race')} ({round(100 * podiums['podiums'] / podiums['races'])}%)")
    steady = min(regulars, key=lambda driver: (driver["average"], -driver["races"]))
    give("Mr. Consistent", steady, f"averages P{steady['average']} over {plural(steady['races'], 'race')}")
    iron = max(drivers, key=lambda driver: (driver["races"], driver["per_race"]))
    give("Iron Man", iron, f"{plural(iron['races'], 'race')} of {board['races']}")

    # form: the last three finishes
    recent = [(driver, lines[driver["name"]].get("finishes", [])[-MIN_RACES:]) for driver in drivers]
    recent = [(driver, last) for driver, last in recent if len(last) == MIN_RACES]
    if len(recent) >= 2:
        hot = min(recent, key=lambda pair: (sum(pair[1]), pair[0]["average"]))
        cold = max(recent, key=lambda pair: (sum(pair[1]), -pair[0]["average"]))
        give("In Form", hot[0], "last three: " + ", ".join(f"P{place}" for place in hot[1]))
        if cold[0] is not hot[0]:
            give("Ice Cold", cold[0], "last three: " + ", ".join(f"P{place}" for place in cold[1]))

    # what's been kept since the race figures were added
    for key, title, words in (("led", "Lap Leader", "laps led"), ("fastest", "Fastest Hands", "fastest laps"),
                              ("gained", "Hard Charger", "places gained")):
        best = max(drivers, key=lambda driver: (lines[driver["name"]].get(key, 0), -driver["races"]))
        if lines[best["name"]].get(key, 0) > 0:
            amount = lines[best["name"]][key]
            give(title, best, f"{amount:,} {words}" if amount != 1 else f"1 {words.replace('laps', 'lap').replace('places', 'place')}")

    winless = [driver for driver in regulars if not driver["wins"]]
    if winless:
        waiting = max(winless, key=lambda driver: (driver["races"], driver["average"]))
        give("Still Waiting", waiting, f"{plural(waiting['races'], 'race')}, no win yet (best P{waiting['best']})")

    # the series against each other, points a race, when both have raced
    by_series = {}
    for driver in drivers:
        name = SERIES_NAMES.get(driver["series"])
        if name:
            points, races = by_series.get(name, (0, 0))
            by_series[name] = (points + lines[driver["name"]]["points"], races + driver["races"])
    if len(by_series) == 2 and all(races >= MIN_RACES for _, races in by_series.values()):
        rates = {name: points / races for name, (points, races) in by_series.items()}
        top, other = sorted(rates, key=rates.get, reverse=True)
        found.append({"title": "Series War", "who": f"{top} drivers", "detail": f"{rates[top]:.1f} points a race, {other} {rates[other]:.1f}"})

    climber = max((driver for driver in drivers if driver.get("moved")), key=lambda driver: driver["moved"], default=None)
    if climber and climber["moved"] > 0:
        give("Climber", climber, f"up {plural(climber['moved'], 'place')} on the board after the last race")
    return found


def ranked(board):
    """The drivers of a loaded record in leaderboard order, with their figures."""
    drivers = [{"name": name, "series": line["series"], "races": line["races"], "wins": line["wins"], "podiums": line["podiums"],
                "best": line["best"], "average": round(line["places"] / line["races"], 1), "points": round(line["points"], 1),
                "per_race": round(line["points"] / line["races"], 1)}
               for name, line in board["drivers"].items() if line["races"]]
    drivers.sort(key=lambda driver: (-driver["per_race"], driver["average"], -driver["wins"], driver["name"]))
    return drivers
