""" Builds backend/driver_history.json: each real driver's career as a timeline, for the
Activity on their driver card, through the 2024 season (the season their first profiles are from).
tools/add_recent_history.py then adds 2025 and 2026.

Formula 1, from the Jolpica F1 API (api.jolpi.ca): every race result of a driver's career and
their place in each season's championship: the debut, each move to a new team, the first
podium, the first pole, every win, and each season's end (a title, or where they finished).
NASCAR Cup, from NASCAR's public data feeds (cf.nascar.com): each season's race list, which
names every race's winner and pole sitter, or each race's results where it doesn't (the feeds go back to 2015): the first pole, every win,
each championship (the titles are listed below), and the 2024 season's end. The first Cup race
and first Cup win come from the driver's Wikipedia infobox, for the years before the feeds.

Run it from the repository root:  python tools/build_driver_history.py [cache folder]
It keeps what it downloads in the cache folder, so a second run asks for nothing again.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.drivers import PROFILES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", ".cache")
OUT = os.path.join(ROOT, "backend", "driver_history.json")
LAST_SEASON = 2024
F1_API = "https://api.jolpi.ca/ergast/f1"
NASCAR = "https://cf.nascar.com"
AGENT = {"User-Agent": "Mozilla/5.0"}
# Cup champions among RS24's drivers, by season (the race lists don't say)
CUP_CHAMPIONS = {2012: "Brad Keselowski", 2017: "Martin Truex Jr.", 2018: "Joey Logano", 2020: "Chase Elliott",
                 2021: "Kyle Larson", 2022: "Joey Logano", 2023: "Ryan Blaney", 2024: "Joey Logano"}
SPELLED = {"John H Nemechek": "John Hunter Nemechek", "Martin Truex Jr": "Martin Truex Jr."}
WIKI_TITLES = {"Christopher Bell": "Christopher Bell (racing driver)"}
WIKI_AGENT = {"User-Agent": "driver-history-build/1.0 (python-urllib)"}


def fetch(url, name, pause=0.35):
    """A JSON document, from the cache if it's there."""
    path = os.path.join(CACHE, name)
    if not os.path.exists(path) or os.path.getsize(path) < 50:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for wait in (0, 10, 30, 60):
            time.sleep(wait)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as response:
                    open(path, "wb").write(response.read())
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or wait == 60:
                    raise
        time.sleep(pause)
    return json.load(open(path, encoding="utf-8"))


def infobox(name):
    """A Cup driver's first Cup race and first Cup win from their Wikipedia infobox: (year, race, track) each, or None."""
    title = WIKI_TITLES.get(name, name)
    query = urllib.parse.urlencode({"action": "parse", "page": title, "prop": "wikitext", "section": 0, "format": "json",
                                    "redirects": 1})
    path = os.path.join(CACHE, f"wiki_{re.sub(r'[^a-z]+', '_', title.lower())}.json")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        for wait in (0, 10, 30, 60, 120):          # Wikipedia says "too many requests" to a quick run: wait and try again
            time.sleep(wait)
            try:
                with urllib.request.urlopen(urllib.request.Request(f"https://en.wikipedia.org/w/api.php?{query}",
                                                                   headers=WIKI_AGENT), timeout=30) as response:
                    open(path, "wb").write(response.read())
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or wait == 120:
                    raise
        time.sleep(2)
    text = json.load(open(path, encoding="utf-8")).get("parse", {}).get("wikitext", {}).get("*", "")
    found = {}
    for key in ("cup_first_race", "cup_first_win"):
        line = re.search(rf"\|\s*{key}\s*=\s*(.+)", text)
        if not line:
            continue
        # "[[2005 NASCAR Nextel Cup Series|2005]] [[2005 Banquet 400|Banquet 400]] ([[Kansas Speedway|Kansas]])"
        links = [link.split("|")[-1] for link in re.findall(r"\[\[([^\]]+)\]\]", line.group(1))]
        year = re.search(r"(19|20)\d\d", line.group(1))
        if year and len(links) >= 3:
            found[key] = (int(year.group(0)), links[1], links[2])
    return found


def event(date, kind, title, text, year_only=False):
    return {"date": date[:10], "kind": kind, "title": title, "text": text, **({"year_only": True} if year_only else {})}


def ordinal(number):
    return f"P{number}"


def formula_1(names):
    """Each Formula 1 driver's timeline."""
    standings = fetch(f"{F1_API}/{LAST_SEASON}/driverStandings.json", "f1_standings_2024.json")
    ids = {f"{row['Driver']['givenName']} {row['Driver']['familyName']}": row["Driver"]["driverId"]
           for row in standings["MRData"]["StandingsTable"]["StandingsLists"][0]["DriverStandings"]}
    history = {}
    for name in names:
        driver_id = ids.get(name)
        if not driver_id:
            print(f"{name}: not in the 2024 standings", file=sys.stderr)
            continue
        races = []
        for offset in range(0, 1000, 100):
            page = fetch(f"{F1_API}/drivers/{driver_id}/results.json?limit=100&offset={offset}",
                         f"f1_{driver_id}_results_{offset}.json")
            batch = page["MRData"]["RaceTable"]["Races"]
            races += batch
            if offset + 100 >= int(page["MRData"]["total"]):
                break
        races = [race for race in races if int(race["season"]) <= LAST_SEASON]
        races.sort(key=lambda race: race["date"])
        events, team, podium, pole, won = [], None, False, False, False
        for number, race in enumerate(races):
            result = race["Results"][0]
            constructor = result["Constructor"]["name"]
            place = result["positionText"]
            grid = int(result["grid"])
            where = race["Circuit"]["Location"]["locality"]
            if number == 0:
                events.append(event(race["date"], "debut", "Formula 1 debut", f"{race['raceName']} in {where}, for {constructor}"))
            elif constructor != team:
                events.append(event(race["date"], "team", f"Joined {constructor}", f"First race for them: the {race['raceName']}"))
            team = constructor
            if grid == 1 and not pole:
                pole = True
                events.append(event(race["date"], "pole", "First pole position", f"{race['raceName']}, {constructor}"))
            if place == "1":
                start = "from pole" if grid == 1 else f"from {ordinal(grid)} on the grid" if grid else "from the pit lane"
                events.append(event(race["date"], "win", "First win" if not won else f"Won the {race['raceName']}",
                                    f"{race['raceName']}, {constructor}, {start}" if not won else f"{constructor}, {start}"))
                won = podium = True
            elif place in ("2", "3") and not podium:
                podium = True
                events.append(event(race["date"], "podium", "First podium", f"{ordinal(int(place))} at the {race['raceName']}"))
        # each season's end: the last race the driver ran that season
        last_race = {}
        for race in races:
            last_race[race["season"]] = race["date"]
        for season in sorted(last_race):
            # the API gives a driver's standing one season at a time
            page = fetch(f"{F1_API}/{season}/drivers/{driver_id}/driverStandings.json", f"f1_{driver_id}_standings_{season}.json")
            tables = page["MRData"]["StandingsTable"]["StandingsLists"]
            if not tables:
                continue
            row = tables[0]["DriverStandings"][0]
            wins = int(row["wins"])
            summary = f"{float(row['points']):g} points, {wins} win{'' if wins == 1 else 's'}"
            if row.get("position") == "1":
                events.append(event(last_race[season], "title", f"World Champion, {season}", summary))
            elif row.get("position"):
                events.append(event(last_race[season], "season", f"{season}: {ordinal(int(row['position']))} in the championship", summary))
        history[name] = sorted(events, key=lambda item: item["date"], reverse=True)
        print(f"{name}: {len(races)} races, {len(events)} moments")
    return history


def cup(names):
    """Each Cup driver's timeline."""
    people = fetch(f"{NASCAR}/cacher/drivers.json", "nascar_drivers.json")
    rows = people.get("response", people) if isinstance(people, dict) else people
    id_of = {}
    for row in rows:
        full = (row.get("Full_Name") or f"{row.get('First_Name', '')} {row.get('Last_Name', '')}").replace(".", "").strip()
        full = SPELLED.get(full, full)
        for name in names:
            if name.replace(".", "") == full.replace(".", "") or name == full:
                id_of[row["Nascar_Driver_ID"]] = name
    season = fetch(f"{NASCAR}/cacher/{LAST_SEASON}/1/race_list_basic.json", f"nascar_races_{LAST_SEASON}.json")
    opener = sorted((race for race in season if race.get("race_type_id") == 1), key=lambda race: race["race_date"])[0]
    feed = fetch(f"{NASCAR}/cacher/{LAST_SEASON}/1/{opener['race_id']}/weekend-feed.json", "nascar_opener_feed.json")
    for row in feed["weekend_race"][0]["results"]:
        full = SPELLED.get(row["driver_fullname"].strip(), row["driver_fullname"].strip())
        for name in names:
            if name.replace(".", "") == full.replace(".", ""):
                id_of[row["driver_id"]] = name
    missing = [name for name in names if name not in id_of.values()]
    if missing:
        print(f"no NASCAR id for: {', '.join(missing)}", file=sys.stderr)
    first_year = min(PROFILES[name].get("rookie_year") or LAST_SEASON for name in names)
    feed_years = set()
    events = {name: [] for name in names}
    won, poled = set(), set()
    for year in range(first_year, LAST_SEASON + 1):
        try:
            races = fetch(f"{NASCAR}/cacher/{year}/1/race_list_basic.json", f"nascar_races_{year}.json")
        except Exception as error:      # an old season the feeds don't have
            print(f"{year}: no race list ({error})", file=sys.stderr)
            continue
        feed_years.add(year)
        season_races = sorted((race for race in races if race.get("race_type_id") == 1), key=lambda race: race["race_date"])
        for race in season_races:
            if not race.get("winner_driver_id"):
                # the season's list doesn't say (before 2020, and some of 2022): the race's own results do
                try:
                    results = fetch(f"{NASCAR}/cacher/{year}/1/{race['race_id']}/weekend-feed.json",
                                    f"nascar_feed_{year}_{race['race_id']}.json")["weekend_race"][0]["results"]
                except Exception:
                    continue
                race["winner_driver_id"] = next((row["driver_id"] for row in results if row["finishing_position"] == 1), None)
                if not race.get("pole_winner_driver_id"):
                    race["pole_winner_driver_id"] = next((row["driver_id"] for row in results if row["starting_position"] == 1), None)
        points_races = [race for race in season_races if race.get("winner_driver_id")]
        for race in points_races:
            winner = id_of.get(race["winner_driver_id"])
            if winner:
                first = winner not in won
                won.add(winner)
                events[winner].append(event(race["race_date"], "win", "First Cup win" if first else f"Won the {race['race_name']}",
                                            f"{race['race_name']} at {race['track_name']}" if first else race["track_name"]))
            sitter = id_of.get(race.get("pole_winner_driver_id"))
            if sitter and sitter not in poled:
                poled.add(sitter)
                events[sitter].append(event(race["race_date"], "pole", "First Cup pole", f"{race['race_name']} at {race['track_name']}"))
        champion = CUP_CHAMPIONS.get(year)
        if champion in events and season_races:
            events[champion].append(event(season_races[-1]["race_date"], "title", f"Cup Series champion, {year}",
                                          f"Won the title at {season_races[-1]['track_name']}"))
    # titles from before the feeds: the year is all there is
    for year, champion in CUP_CHAMPIONS.items():
        if year not in feed_years and champion in events:
            events[champion].append(event(f"{year}-11-20", "title", f"Cup Series champion, {year}", "Won the Cup Series title",
                                          year_only=True))
    history = {}
    for name in names:
        profile = PROFILES[name]
        timeline = events[name]
        firsts = infobox(name)
        if "cup_first_race" in firsts:
            year, race, track = firsts["cup_first_race"]
            timeline.append(event(f"{year}-01-01", "debut", "Cup Series debut", f"{race} at {track}", year_only=True))
        elif profile.get("rookie_year"):
            timeline.append(event(f"{profile['rookie_year']}-01-01", "debut", f"Cup Series rookie season, {profile['rookie_year']}",
                                  "The first full season in the Cup Series", year_only=True))
        if "cup_first_win" in firsts and firsts["cup_first_win"][0] < min(feed_years, default=LAST_SEASON + 1):
            # the first win came before the feeds: it goes in, and the feeds' earliest win is just a win
            year, race, track = firsts["cup_first_win"]
            for item in timeline:
                if item["title"] == "First Cup win":
                    item["title"], item["text"] = f"Won the {item['text'].split(' at ')[0]}", item["text"].split(" at ")[-1]
            timeline.append(event(f"{year}-01-02", "win", "First Cup win", f"{race} at {track}", year_only=True))
        if CUP_CHAMPIONS.get(LAST_SEASON) != name:
            wins = profile["wins"]
            timeline.append(event(f"{LAST_SEASON}-11-10", "season", f"{LAST_SEASON}: {ordinal(profile['rank'])} in the standings",
                                  f"{wins} win{'' if wins == 1 else 's'}, {profile['top5']} top fives, {profile['laps_led']:,} laps led"))
        history[name] = sorted(timeline, key=lambda item: item["date"], reverse=True)
        print(f"{name}: {len(history[name])} moments")
    return history


def main():
    f1 = [name for name, profile in PROFILES.items() if profile["series"] == "Formula 1"]
    nascar = [name for name, profile in PROFILES.items() if profile["series"] != "Formula 1"]
    history = {**formula_1(f1), **cup(nascar)}
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{len(history)} drivers, {sum(map(len, history.values()))} moments")


if __name__ == "__main__":
    main()
