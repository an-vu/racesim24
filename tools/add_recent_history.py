""" Brings each real driver's timeline (backend/driver_history.json) up to the 2026 season.

tools/build_driver_history.py wrote the first drivers' careers through 2024. This adds the
seasons since, for every driver with a 2026 card, from data already here:

- Formula 1, from Jolpica's database dump (data/raw/f1/dump, tools/collect_f1.py) and the
  cleaned races in datasets/f1: every win, each move to a new team (a team renamed, like Sauber
  to Audi, isn't a move), each season's end (a title, or the place in the championship), and the
  first race, podium and pole. A driver who has no timeline yet gets his whole career this way;
  the others get 2025 and 2026. 2026 reads "so far" until its last race is in.
- NASCAR Cup, from datasets/nascar: every win, each move to a new team and each season's end
  (wins, top fives, laps led: the data has no final standings) for 2025 and 2026, and 2024 too
  for a driver who has no timeline yet.

Run it again any time: it replaces what it added before (anything after a driver's kept entries).

  python tools/add_recent_history.py
"""

import csv
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "backend", "driver_history.json")
DUMP = os.path.join(ROOT, "data", "raw", "f1", "dump", "csv")
F1_DATA = os.path.join(ROOT, "datasets", "f1")
CUP_DATA = os.path.join(ROOT, "datasets", "nascar")
KEPT_THROUGH = "2024-12-31"           # build_driver_history.py's timelines end with 2024
F1_SEASON_RACES = {2026: 23}          # rounds on the 2026 calendar, to tell a finished season
# Cup champions since build_driver_history.py's list (the cleaned seasons have no standings);
# 2026's isn't known here yet
CUP_CHAMPIONS = {"2025": "Kyle Larson"}
# NASCAR's feed gives the 2025 YellaWood 500 the date Nov 17 (race_date); it ran as scheduled, Oct 19
CUP_DATES = {"5580": "2025-10-19"}
# a team that changed its name, not a driver changing teams
RENAMED = {("Toro Rosso", "AlphaTauri"), ("AlphaTauri", "RB F1 Team"), ("Force India", "Racing Point"),
           ("Racing Point", "Aston Martin"), ("Renault", "Alpine F1 Team"), ("Sauber", "Alfa Romeo"),
           ("Alfa Romeo", "Sauber"), ("Sauber", "Audi"), ("Lotus F1", "Renault"), ("Marussia", "Manor Marussia")}


def rows(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as file:
        return list(csv.DictReader(file))


def plural(count, word):
    return f"{count:,} {word}" if count == 1 else f"{count:,} {word}s"


def ordinal_place(value):
    return f"P{value}"


# ---------------------------------------------------------------- Formula 1

def f1_races():
    """Every Grand Prix each driver started, from the dump and the newer races in datasets/f1:
    {jolpica driver id: [(date, race name, team, grid, finish)]} oldest first, and the poles."""
    drivers = {r["id"]: r["reference"] for r in rows(DUMP, "formula_one_driver.csv")}
    teams = {r["id"]: r["name"] for r in rows(DUMP, "formula_one_team.csv")}
    seats = {r["id"]: (drivers[r["driver_id"]], teams[r["team_id"]]) for r in rows(DUMP, "formula_one_teamdriver.csv")}
    rounds = {r["id"]: (r["date"], r["name"]) for r in rows(DUMP, "formula_one_round.csv") if r["is_cancelled"] != "t"}
    entries = {r["id"]: (r["round_id"], r["team_driver_id"]) for r in rows(DUMP, "formula_one_roundentry.csv")}
    sessions = {r["id"]: (r["round_id"], r["type"]) for r in rows(DUMP, "formula_one_session.csv")}
    started, poles = defaultdict(dict), defaultdict(dict)
    qualifying_best = {}
    for r in rows(DUMP, "formula_one_sessionentry.csv"):
        round_id, kind = sessions[r["session_id"]]
        if round_id not in rounds or r["round_entry_id"] not in entries:
            continue
        driver, team = seats[entries[r["round_entry_id"]][1]]
        date, name = rounds[round_id]
        if kind == "R":
            finish = int(r["position"]) if r["position"] else None
            started[driver][date] = (date, name, team, int(r["grid"]) if r["grid"] else None, finish)
        elif kind in ("QB", "Q3", "QO", "QA") and r["position"] == "1":
            # the pole: the overall qualifying order where the dump has one, else the last part's
            if kind == "QB" or round_id not in qualifying_best:
                qualifying_best[round_id] = (driver, date, name, team)
    for driver, date, name, team in qualifying_best.values():
        poles[driver][date] = (date, name, team)
    # the races the dump doesn't have yet
    names = {r["race_id"]: (r["date"], r["name"]) for r in rows(F1_DATA, "races.csv")}
    quali = {(r["race_id"], r["driver_id"]): r["position"] for r in rows(F1_DATA, "qualifying.csv")}
    for r in rows(F1_DATA, "results.csv"):
        date, name = names[r["race_id"]]
        if date not in started[r["driver_id"]]:
            finish = int(r["finish"]) if r["finish"] and r["classified"] == "True" else None
            started[r["driver_id"]][date] = (date, name, r["team"], int(r["grid"]) if r["grid"] else None, finish)
            if quali.get((r["race_id"], r["driver_id"])) == "1":
                poles[r["driver_id"]][date] = (date, name, r["team"])
    return ({d: sorted(v.values()) for d, v in started.items()}, {d: sorted(v.values()) for d, v in poles.items()})


def f1_standings():
    """Each season's final championship from the dump, and 2026's as Jolpica gives it today:
    {year: {driver id: (place, points, wins)}}, with the round each season's table is after."""
    drivers = {r["id"]: r["reference"] for r in rows(DUMP, "formula_one_driver.csv")}
    latest = {}
    for r in rows(DUMP, "formula_one_driverchampionship.csv"):
        if not r["position"]:
            continue                  # not eligible for the championship
        key = (int(r["year"]), drivers[r["driver_id"]])
        step = (int(r["round_number"] or 0), int(r["session_number"] or 0))
        if key not in latest or step > latest[key][0]:
            latest[key] = (step, int(r["position"]), float(r["points"]), int(r["win_count"]))
    table, after = defaultdict(dict), {}
    for (year, driver), (step, place, points, wins) in latest.items():
        table[year][driver] = (place, points, wins)
        after[year] = max(after.get(year, 0), step[0])
    path = os.path.join(ROOT, "data", "raw", "f1", "2026", "driver_standings.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            listing = json.load(file)["MRData"]["StandingsTable"]
        table[2026] = {row["Driver"]["driverId"]: (int(row["position"]), float(row["points"]), int(row["wins"]))
                       for row in listing["StandingsLists"][0]["DriverStandings"]}
        after[2026] = int(listing["StandingsLists"][0]["round"])
    return table, after


def points_text(points):
    return f"{points:g} points" if points != 1 else "1 point"


def f1_timeline(driver, races, poles, standings, after, since):
    """A driver's Formula 1 moments from `since` (a date) on, newest first."""
    out = []
    previous = None
    podium = win = pole = False
    for date, name, team, grid, finish in races:
        new = date > since
        if previous is None:
            if new:
                out.append({"date": date, "kind": "debut", "title": "Formula 1 debut", "text": f"{name}, for {team}"})
        elif team != previous and (previous, team) not in RENAMED and new:
            out.append({"date": date, "kind": "team", "title": f"Joined {team}", "text": f"First race for them: the {name}"})
        previous = team
        if finish == 1:
            if new:
                start = "" if grid is None else ", from the pit lane" if grid == 0 else f", from P{grid} on the grid"
                out.append({"date": date, "kind": "win", "title": f"Won the {name}" if win else f"First win: the {name}",
                            "text": f"{team}{start}"})
            win = True
        if finish is not None and finish <= 3:
            if not podium and new and finish > 1:
                out.append({"date": date, "kind": "podium", "title": "First podium", "text": f"P{finish} at the {name}"})
            podium = True
    for date, name, team in poles.get(driver, []):
        if not pole and date > since:
            out.append({"date": date, "kind": "pole", "title": "First pole position", "text": f"{name}, {team}"})
        pole = True
    seasons = sorted({date[:4] for date, *_ in races})
    for year in map(int, seasons):
        last = max(date for date, *_ in races if date.startswith(str(year)))
        if last <= since or driver not in standings.get(year, {}):
            continue
        place, points, wins = standings[year][driver]
        unfinished = year in F1_SEASON_RACES and after.get(year, 0) < F1_SEASON_RACES[year]
        text = f"{points_text(points)}, {plural(wins, 'win')}"
        if place == 1 and not unfinished:
            out.append({"date": last, "kind": "title", "title": f"World Champion, {year}", "text": text})
        else:
            so_far = " so far" if unfinished else ""
            out.append({"date": last, "kind": "season", "title": f"{year}: P{place} in the championship{so_far}", "text": text})
    return out


# ---------------------------------------------------------------- NASCAR Cup

def cup_timeline(name_of, driver_id, races, results, seasons, since):
    """A Cup driver's moments after `since`, from the cleaned seasons. `seasons` holds each
    driver's season: his main team, and whether he was a regular."""
    out = []
    mine = sorted((races[r["race_id"]]["date"], r) for r in results if r["driver_id"] == driver_id)
    moved = set()
    for date, r in mine:
        race = races[r["race_id"]]
        name = race["name"].replace("DAYTONA", "Daytona").strip()
        season = seasons.get((race["season"], driver_id))
        last = seasons.get((str(int(race["season"]) - 1), driver_id))
        # a move: a new main team from one season to the next, from his first race for them
        if (season and last and season["team"] != last["team"] and r["team"] == season["team"]
                and race["season"] not in moved and date > since):
            moved.add(race["season"])
            out.append({"date": date, "kind": "team", "title": f"Joined {r['team']}", "text": f"First race for them: the {name}"})
        if r["finish"] == "1" and date > since:
            out.append({"date": date, "kind": "win", "title": f"Won the {name}", "text": race["track"]})
    for season in sorted({races[r["race_id"]]["season"] for _, r in mine}):
        rows_in = [r for _, r in mine if races[r["race_id"]]["season"] == season]
        last = max(races[r["race_id"]]["date"] for r in rows_in)
        if last <= since or seasons.get((season, driver_id), {}).get("regular") != "True":
            continue
        # the season ends with its championship race (the last date can be a feed's mistake)
        finale = [races[r["race_id"]] for r in rows_in if "Championship" in races[r["race_id"]]["name"]]
        last = finale[0]["date"] if finale else last
        if CUP_CHAMPIONS.get(season) == name_of and finale:
            out.append({"date": last, "kind": "title", "title": f"Cup Series champion, {season}",
                        "text": f"Won the title at {finale[0]['track']}"})
        wins = sum(r["finish"] == "1" for r in rows_in)
        top5 = sum(int(r["finish"]) <= 5 for r in rows_in)
        led = sum(int(r["laps_led"] or 0) for r in rows_in)
        out.append({"date": last, "kind": "season", "title": f"{season} season",
                    "text": f"{plural(wins, 'win')}, {plural(top5, 'top five')}, {led:,} laps led"})
    return out


def main():
    with open(OUT, encoding="utf-8") as file:
        history = json.load(file)
    # what build_driver_history.py wrote stays; what this tool added before goes
    history = {name: [e for e in moments if e["date"] <= KEPT_THROUGH] for name, moments in history.items()}
    history = {name: moments for name, moments in history.items() if moments}
    with open(os.path.join(ROOT, "backend", "f1_2026.json"), encoding="utf-8") as file:
        f1 = json.load(file)
    with open(os.path.join(ROOT, "backend", "cup_2026.json"), encoding="utf-8") as file:
        cup = json.load(file)

    races, poles = f1_races()
    standings, after = f1_standings()
    # every driver with a 2026 card, the ones who left the field during the season too
    ids = {r["driver"]: r["driver_id"] for r in rows(F1_DATA, "drivers.csv") if r["season"] == "2026"}
    for name in f1["profiles"]:
        since = KEPT_THROUGH if name in history else "0000"
        added = f1_timeline(ids[name], races.get(ids[name], []), poles, standings, after, since)
        history[name] = sorted(history.get(name, []) + added, key=lambda e: e["date"], reverse=True)

    cup_races = {r["race_id"]: {**r, "date": CUP_DATES.get(r["race_id"], r["date"])} for r in rows(CUP_DATA, "races.csv")}
    results = rows(CUP_DATA, "results.csv")
    seasons = {(r["season"], r["driver_id"]): r for r in rows(CUP_DATA, "drivers.csv")}
    for d in cup["drivers"]:
        since = KEPT_THROUGH if d["name"] in history else "2023-12-31"
        added = cup_timeline(d["name"], d["driver_id"], cup_races, results, seasons, since)
        history[d["name"]] = sorted(history.get(d["name"], []) + added, key=lambda e: e["date"], reverse=True)

    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=1, ensure_ascii=False)
    print(len(history), "timelines,", sum(e["date"] > KEPT_THROUGH for v in history.values() for e in v), "moments after 2024")


if __name__ == "__main__":
    main()
