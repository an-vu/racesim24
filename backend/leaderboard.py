""" The leaderboard: how every AI driver has done over all the races run on this machine.

Each finished race is added to a small JSON file (data/leaderboard.json, kept out of the
repository): for every AI driver in it (the real ones, and the few from the films), where
they finished. The two players keep a record of their own beside it, under "players": each is
a saved driver (name, number, age, country, team, picture) and how they've done, kept by the
player's id, "p1" or "p2", so a renamed player keeps their record.
"""

import json
import os
from datetime import datetime

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leaderboard.json")

# Points for a finishing place, first to sixteenth (a driver's points a race; the Champion award).
POINTS = (25, 18, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0)
HISTORY = 100        # the races kept for a card's activity, newest first

# The rating the board ranks by, as racing sims rate drivers: every race is a head-to-head between
# each pair of drivers in it (the players too), and a driver gains for finishing ahead of one rated
# higher and loses for finishing behind one rated lower, more the bigger the surprise. Everyone
# starts at START_RATING; beating an even field of any size is worth about RATING_K / 2. (At 64 the
# last fifteen races or so outweighed everything before them, and five good races could top the
# board; at 32 it still follows form without forgetting.)
START_RATING = 1500
RATING_K = 32


def remember(line, place, figures, race):
    """Adds one race to a driver's or player's history: when and where, and how it went."""
    if not race:
        return
    entry = {"date": race.get("date") or datetime.now().isoformat(timespec="minutes"), "track": race.get("track"),
             "mode": race.get("mode"), "laps": race.get("laps"), "field": race.get("field"), "place": place, "race_no": race.get("number"),
             "led": figures.get("led", 0), "fastest": bool(figures.get("fastest")), "gained": figures.get("gained", 0)}
    if race.get("name"):                 # the race's title, and which running of that event it was
        entry["name"], entry["running"] = race["name"], race.get("running", 1)
    line["history"] = ([entry] + line.get("history", []))[:HISTORY]


def event_key(track, name):
    """An event is a title at a track: the same title somewhere else is another event."""
    return f"{track}|{name}"


def running(track, name, path=None):
    """Which running of an event its next race will be: 1 for a title never run at that track."""
    return load(path).get("events", {}).get(event_key(track, name), 0) + 1


def race_key(entry):
    """Which race a history entry belongs to: its number, or for an entry from before races were
    numbered, its date, track and kind of race."""
    if entry.get("race_no"):
        return f"race {entry['race_no']}"
    return f"{entry.get('date')}|{entry.get('track')}|{entry.get('mode')}"


def rate_new_races(board):
    """
    Brings the ratings up to date: every race in the drivers' and players' histories that hasn't
    been rated yet, oldest first. A rated race is remembered (board["rated"]), so it counts once
    even after it has dropped out of a history. Changes the board in place; returns it.
    """
    first = "rated" not in board         # a record rated for the first time
    done = set(board.get("rated", []))
    races = {}
    lines = [("driver", name, line) for name, line in board["drivers"].items()] + \
            [("player", player_id, line) for player_id, line in (board.get("players") or {}).items()]
    for kind, who, line in lines:
        for entry in line.get("history", []):
            key = race_key(entry)
            if key in done or not entry.get("place") or not entry.get("date"):
                continue
            race = races.setdefault(key, {"date": entry["date"], "no": entry.get("race_no") or 0, "field": []})
            race["field"].append((line, entry["place"]))
    for key, race in sorted(races.items(), key=lambda item: (item[1]["date"], item[1]["no"])):
        rate_race(race["field"])
        done.add(key)
    board["rated"] = sorted(done)
    if first:
        # the board was in another order before there were ratings: start from this one, so nobody
        # shows as moved until the next race
        board["previous"] = [driver["name"] for driver in ranked(board)]
    return board


def rate_race(field):
    """One race's ratings: field is (line, finishing place) for each driver and player in it."""
    if len(field) < 2:
        return
    rating = lambda line: line.get("rating", START_RATING)
    changes = []
    for line, place in field:
        score = 0.0
        for other, other_place in field:
            if other is line:
                continue
            expected = 1 / (1 + 10 ** ((rating(other) - rating(line)) / 400))
            score += (1.0 if place < other_place else 0.5 if place == other_place else 0.0) - expected
        changes.append(RATING_K * score / (len(field) - 1))
    for (line, _), change in zip(field, changes):
        line["rating"] = round(rating(line) + change, 2)
        line["rated"] = line.get("rated", 0) + 1
        line["peak"] = max(line.get("peak", START_RATING), line["rating"])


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


PLAYER_IDS = ("p1", "p2")
PROFILE = ("name", "number", "age", "flag", "team", "picture")      # what's on a player's card


def save(board, path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(board, file, ensure_ascii=False, indent=1)


def new_record():
    return {"races": 0, "wins": 0, "podiums": 0, "places": 0, "best": None, "points": 0, "finishes": []}


def players(path=None, make=None):
    """
    The two players, "p1" and "p2": {id: {name, number, age, flag, team, picture, and their
    record}}, and a hometown ("home": {place, coords}) where one was set in the file. A player who isn't there yet is made by make(id, the others so far), a dict of
    their card, and saved, so the same two come back every time.
    """
    board = load(path)
    kept = board.setdefault("players", {})
    missing = [player_id for player_id in PLAYER_IDS if not (kept.get(player_id) or {}).get("name")]
    if missing and make:
        for player_id in missing:
            kept[player_id] = {**new_record(), **(kept.get(player_id) or {}), **make(player_id, kept)}
        save(board, path)
    return {player_id: kept[player_id] for player_id in PLAYER_IDS if player_id in kept}


def update_player(player_id, card, path=None):
    """Saves what was changed on a player's card (any of PROFILE); their record stays. Returns the player."""
    board = load(path)
    line = board.setdefault("players", {}).setdefault(player_id, new_record())
    keep_home(line, card)
    line.update({key: card[key] for key in PROFILE if card.get(key) is not None})
    save(board, path)
    return line


def keep_home(line, card):
    """A saved player's hometown ({place, coords}) is in their country: a new country drops it."""
    if card.get("flag") and card["flag"] != line.get("flag"):
        line.pop("home", None)


def player_named(name, board):
    """The id and line of the player going by this name now, or (None, None)."""
    for player_id, line in (board.get("players") or {}).items():
        if line.get("name") == name:
            return player_id, line
    return None, None


def record_players(finishes, path=None, race=None):
    """
    Adds the players' finishes to their own record, kept apart from the drivers' leaderboard
    and by the player's id, so it follows them through a change of name.

    Args:
        finishes (list of tuple): (place, player id, details) for each player car; details is a
            dict of their card as raced (name, number, flag, age, team, picture) and the race's
            figures led, fastest and gained.
    """
    board = load(path)
    race = {**(race or {}), "number": board["races"]}      # the race record() has just counted
    if race.get("name"):                 # record() has counted this running already
        race = {**race, "running": board.get("events", {}).get(event_key(race.get("track"), race["name"]), 1)}
    for place, player_id, details in finishes:
        line = board.setdefault("players", {}).setdefault(player_id, new_record())
        line["races"] += 1
        line["wins"] += place == 1
        line["podiums"] += place <= 3
        line["places"] += place
        line["best"] = place if line.get("best") is None else min(line["best"], place)
        line["points"] += points_for(place)
        line["finishes"].append(place)
        for key in ("led", "gained"):
            line[key] = line.get(key, 0) + details.get(key, 0)
        line["fastest"] = line.get("fastest", 0) + bool(details.get("fastest"))
        keep_home(line, details)
        line.update({key: details[key] for key in PROFILE if details.get(key) is not None})
        remember(line, place, details, race)
    save(board, path)


def career(name, path=None):
    """
    Someone's record in RS24, for their card: a driver's from the leaderboard (with their
    rank on it), or a player's from theirs. None if they haven't finished a race.
    """
    board = rate_new_races(load(path))
    line = board["drivers"].get(name) or player_named(name, board)[1]
    if not line or not line.get("races"):
        return None
    drivers = ranked(board)
    ranks = [driver["name"] for driver in drivers]
    # a player's place is where their rating would put them among the drivers, as the board shows it
    as_player = next((player for player in players_on_board(board, drivers) if player["name"] == name), None) if name not in ranks else None
    return {"races": line["races"], "wins": line["wins"], "podiums": line["podiums"], "best": line["best"],
            "average": round(line["places"] / line["races"], 1), "points": round(line["points"], 1),
            "per_race": round(line["points"] / line["races"], 1),
            "rank": ranks.index(name) + 1 if name in ranks else as_player["rank"] if as_player else None,
            "of": len(ranks) + (1 if as_player else 0), "led": line.get("led", 0), "fastest": line.get("fastest", 0), "gained": line.get("gained", 0),
            "last": line.get("finishes", [])[-5:], "player": name not in board["drivers"], "history": line.get("history", []),
            "rating": round(line.get("rating", START_RATING)), "rated": line.get("rated", 0),
            "peak": round(line.get("peak", START_RATING))}


def rate(path=None):
    """Rates the races finished since the last time and saves the record (after both record() and record_players())."""
    path = path or PATH
    board = rate_new_races(load(path))
    save(board, path)
    return board


def track_record(short, path=None):
    """
    Every finished race at one track (by its short name, as the histories keep it), rebuilt from
    the drivers' and the players' histories: newest first, each with its winner, podium and
    fastest lap; how often each driver has won there; and each player's record there.
    """
    board = load(path)
    races = {}

    def add(name, entry, player_id=None):
        if entry.get("track") != short or not entry.get("date"):
            return
        race = races.setdefault((entry["date"], entry.get("mode")), {
            "date": entry["date"], "mode": entry.get("mode"), "laps": entry.get("laps"), "field": entry.get("field"),
            "name": entry.get("name"), "running": entry.get("running"), "winner": None, "winner_player": None, "podium": [], "fastest": None})
        place = entry.get("place")
        if place == 1:
            race["winner"], race["winner_player"] = name, player_id
        if place and place <= 3:
            race["podium"].append((place, name))
        if entry.get("fastest"):
            race["fastest"] = name

    for name, line in board["drivers"].items():
        for entry in line.get("history", []):
            add(name, entry)
    players = {}
    for player_id, line in board.get("players", {}).items():
        name = line.get("name") or player_id
        places = [entry["place"] for entry in line.get("history", []) if entry.get("track") == short and entry.get("place")]
        for entry in line.get("history", []):
            add(name, entry, player_id)
        if places:
            players[player_id] = {"name": name, "picture": line.get("picture"), "races": len(places), "wins": places.count(1),
                                  "best": min(places), "average": round(sum(places) / len(places), 1)}
    ordered = sorted(races.values(), key=lambda race: race["date"], reverse=True)
    for race in ordered:
        race["podium"] = [name for _, name in sorted(race["podium"])]
    wins = {}
    for race in ordered:
        if race["winner"]:
            wins[race["winner"]] = wins.get(race["winner"], 0) + 1
    most = sorted(wins.items(), key=lambda item: -item[1])
    return {"races": len(ordered), "winners": ordered, "most_wins": [{"name": name, "wins": count} for name, count in most[:5]],
            "players": players}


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
    rate_new_races(board)            # the order before this race is by the ratings so far
    board["previous"] = [driver["name"] for driver in ranked(board)]
    board["races"] += 1
    race = {**(race or {}), "number": board["races"]}      # the race's number, which tells its entries apart
    if race.get("name"):
        # the event has been run once more; everyone's history says which running this was
        events = board.setdefault("events", {})
        key = event_key(race.get("track"), race["name"])
        events[key] = events.get(key, 0) + 1
        race = {**race, "running": events[key]}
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
    save(board, path)
    return board


def standings(path=None):
    """
    The leaderboard in order: the highest rating first (see rate_race), points a race breaking a tie.

    Returns:
        dict: "races" run so far, "points" (what each finishing place is worth), and
              "drivers": a list of {name, series, races, wins, podiums, best, average (the
              average finishing place), points, per_race (points a race), rating, rated (the
              races rated), peak (the best rating reached), provisional (fewer than MIN_RACES rated),
              moved (places up the board since the race before; None if new to it)}.
    """
    board = rate_new_races(load(path))
    drivers = ranked(board)
    before = {name: rank for rank, name in enumerate(board.get("previous", []), start=1)}
    for rank, driver in enumerate(drivers, start=1):
        # places moved up (or, below zero, down) the board in the last race; None for a driver new to it
        driver["moved"] = before[driver["name"]] - rank if driver["name"] in before else None
    return {"races": board["races"], "points": list(POINTS), "drivers": drivers, "awards": awards(board, drivers),
            "players": players_on_board(board, drivers)}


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
    give("All-time MVP", mvp, f"{mvp['per_race']} points a race")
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


def players_on_board(board, drivers):
    """
    The two saved players, measured as the drivers are: their own record (every race they've
    finished as that player) and the place on the board it would earn, by the board's rules.
    They aren't on the board itself, so no driver moves for them.

    Returns:
        list of dict: {id, slot (1 or 2), name, races, wins, podiums, average, per_race,
        provisional, rank, picture}, for each player with a finished race.
    """
    key = lambda line: (line["provisional"], -line["rating"], -line["per_race"], line["average"], -line["wins"])
    out = []
    for player_id, line in sorted((board.get("players") or {}).items()):
        if not line.get("races"):
            continue
        mine = {"id": player_id, "slot": int(player_id[1:]) if player_id[1:].isdigit() else None, "name": line.get("name") or player_id,
                "races": line["races"], "wins": line["wins"], "podiums": line["podiums"],
                "average": round(line["places"] / line["races"], 1), "per_race": round(line["points"] / line["races"], 1),
                "rating": round(line.get("rating", START_RATING)), "rated": line.get("rated", 0),
                "provisional": line.get("rated", 0) < MIN_RACES, "picture": line.get("picture")}
        mine["rank"] = 1 + sum(1 for driver in drivers if key(driver) < key(mine))
        out.append(mine)
    return out


def ranked(board):
    """
    The drivers of a loaded record in leaderboard order, with their figures: the highest rating
    first, but a driver with fewer than MIN_RACES rated races ("provisional") goes below everyone
    who has that many, so one or two lucky races can't top the board.
    """
    drivers = [{"name": name, "series": line["series"], "races": line["races"], "wins": line["wins"], "podiums": line["podiums"],
                "best": line["best"], "average": round(line["places"] / line["races"], 1), "points": round(line["points"], 1),
                "per_race": round(line["points"] / line["races"], 1), "rating": round(line.get("rating", START_RATING)),
                "rated": line.get("rated", 0), "peak": round(line.get("peak", START_RATING)),
                "provisional": line.get("rated", 0) < MIN_RACES}
               for name, line in board["drivers"].items() if line["races"]]
    drivers.sort(key=lambda driver: (driver["provisional"], -driver["rating"], -driver["per_race"], driver["average"],
                                     -driver["wins"], driver["name"]))
    return drivers
