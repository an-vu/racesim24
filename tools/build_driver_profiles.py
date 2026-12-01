""" Builds backend/driver_profiles.json: a profile of every real driver in RS24, from
their 2024 season.

Formula 1: the Jolpica F1 API (api.jolpi.ca, the open successor to the Ergast API): the
driver standings and every race result of 2024.
NASCAR Cup: NASCAR's public data feeds (cf.nascar.com): the 2024 race list, each points
race's results and loop data (passes, quality passes, driver rating), and the driver list.

Run it from the repository root:  python tools/build_driver_profiles.py [cache folder]
It keeps what it downloads in the cache folder, so a second run asks for nothing again.
"""

import json
import os
import statistics
import sys
import time
import urllib.request
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.names import F1_DRIVERS, REAL_DRIVERS  # noqa: E402

CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "driver_profiles.json")
SEASON = 2024
F1_RATINGS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datasets", "f1_car_info.csv")
COUNTRIES = {"Dutch": "Netherlands", "British": "United Kingdom", "Monegasque": "Monaco", "Australian": "Australia",
             "Spanish": "Spain", "Mexican": "Mexico", "French": "France", "German": "Germany", "Japanese": "Japan",
             "Canadian": "Canada"}
# What the feeds no longer carry (a driver who has since retired)
KNOWN = {"Martin Truex Jr.": {"born": "1980-06-29", "rookie_year": 2006}}
F1_API = "https://api.jolpi.ca/ergast/f1"
NASCAR = "https://cf.nascar.com"


def fetch(url, name):
    """A JSON document, from the cache if it's there."""
    path = os.path.join(CACHE, name)
    if not os.path.exists(path) or os.path.getsize(path) < 200:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            open(path, "wb").write(response.read())
        time.sleep(0.3)
    return json.load(open(path, encoding="utf-8"))


SPELLED = {"John H Nemechek": "John Hunter Nemechek"}     # how a feed spells a name: how RS24 does


def plain(name):
    """A name as the feeds might spell it: "Martin Truex Jr." and "Martin Truex Jr" are one driver."""
    name = name.replace(".", "").strip()
    return SPELLED.get(name, name)


def average(values):
    return round(statistics.mean(values), 1) if values else None


def formula_1():
    standings = fetch(f"{F1_API}/{SEASON}/driverStandings.json", "f1_standings.json")
    standings = standings["MRData"]["StandingsTable"]["StandingsLists"][0]["DriverStandings"]
    races = {}
    for offset in range(0, 600, 100):
        page = fetch(f"{F1_API}/{SEASON}/results.json?limit=100&offset={offset}", f"f1_results_{offset}.json")
        for race in page["MRData"]["RaceTable"]["Races"]:
            races.setdefault(race["round"], []).extend(race["Results"])
    wanted = {name: code for code, name in F1_DRIVERS.items()}
    profiles = {}
    for entry in standings:
        driver = entry["Driver"]
        name = f"{driver['givenName']} {driver['familyName']}"
        if name not in wanted:
            continue
        results = [result for rows in races.values() for result in rows if result["Driver"]["driverId"] == driver["driverId"]]
        grid = [int(result["grid"]) or 20 for result in results]              # 0 is a pit lane start
        finish = [int(result["position"]) for result in results]
        classified = [result for result in results if result["positionText"].isdigit()]
        profiles[name] = {
            # the number raced that season (the champion's 1 included), not the one they carry today
            "series": "Formula 1", "code": wanted[name],
            "number": int(Counter(result["number"] for result in results).most_common(1)[0][0]),
            "team": entry["Constructors"][-1]["name"], "country": COUNTRIES.get(driver["nationality"], driver["nationality"]),
            "born": driver["dateOfBirth"],
            "season": SEASON, "rank": int(entry["position"]), "points": float(entry["points"]), "starts": len(results),
            "wins": int(entry["wins"]), "podiums": sum(1 for place in finish if place <= 3),
            "poles": sum(1 for result in results if result["grid"] == "1"),
            "fastest_laps": sum(1 for result in results if result.get("FastestLap", {}).get("rank") == "1"),
            "avg_start": average(grid), "avg_finish": average(finish),
            "places_gained": average([(int(result["grid"]) or 20) - int(result["position"]) for result in classified]),
            "dnfs": len(results) - len(classified),
        }
    return profiles


def nascar_cup():
    races = [race for race in fetch(f"{NASCAR}/cacher/{SEASON}/1/race_list_basic.json", "cup_races.json") if race["race_type_id"] == 1]
    people = fetch(f"{NASCAR}/cacher/drivers.json", "cup_drivers.json")
    people = {person["Full_Name"]: person for person in (people["response"] if isinstance(people, dict) else people)
              if person["Driver_Series"] == "nascar-cup-series"}
    rows, loops = {}, {}
    for race in races:
        weekend = fetch(f"{NASCAR}/cacher/{SEASON}/1/{race['race_id']}/weekend-feed.json", f"cup/w_{race['race_id']}.json")
        for result in weekend["weekend_race"][0]["results"]:
            if result["finishing_position"] > 0:
                rows.setdefault(plain(result["driver_fullname"]), []).append(result)
        loop = fetch(f"{NASCAR}/loopstats/prod/{SEASON}/1/{race['race_id']}.json", f"cup/l_{race['race_id']}.json")
        ids = {result["driver_id"]: plain(result["driver_fullname"]) for result in weekend["weekend_race"][0]["results"]}
        for line in loop[0]["drivers"]:
            loops.setdefault(ids.get(line["driver_id"]), []).append(line)
    profiles = {}
    for code, name in REAL_DRIVERS.items():
        mine, laps = rows[plain(name)], loops.get(plain(name), [])
        person = people.get(name) or people.get(plain(name)) or {}
        last = max(mine, key=lambda result: result["race_id"])      # the finale: where they ended the season
        common = lambda key: Counter(result[key] for result in mine).most_common(1)[0][0]
        profiles[name] = {
            "series": "NASCAR Cup Series", "code": code, "number": int(common("car_number")),
            "team": common("team_name"), "car": common("car_make"), "crew_chief": common("crew_chief_fullname"),
            "hometown": common("driver_hometown"), "country": common("hometown_country"),
            "born": (person.get("DOB") or "")[:10] or None, "rookie_year": int(person.get("Rookie_Year_Series_1") or 0) or None,
            "season": SEASON, "rank": last["points_position"],
            "starts": len(mine), "wins": sum(1 for result in mine if result["finishing_position"] == 1),
            "top5": sum(1 for result in mine if result["finishing_position"] <= 5),
            "top10": sum(1 for result in mine if result["finishing_position"] <= 10),
            "poles": sum(1 for result in mine if result["starting_position"] == 1),
            "laps_led": sum(result["laps_led"] for result in mine),
            "avg_start": average([result["starting_position"] for result in mine if result["starting_position"] > 0]),
            "avg_finish": average([result["finishing_position"] for result in mine]),
            "dnfs": sum(1 for result in mine if result["finishing_status"] not in ("Running", "")),
            "passes": sum(line["passes_gf"] for line in laps), "times_passed": sum(line["passed_gf"] for line in laps),
            "quality_passes": sum(line["quality_passes"] for line in laps), "fastest_laps": sum(line["fast_laps"] for line in laps),
            "driver_rating": average([line["rating"] for line in laps]),
        }
    return profiles


def formula_1_ratings(profiles):
    """
    Writes datasets/f1_car_info.csv: the Formula 1 drivers' ratings for the race engine, on the scale
    the Cup drivers' file uses, worked out from their season:
      fast lap time  from the average grid position (best 30.500, worst 30.530)
      passing        from the average places gained from the grid to the flag (16 to 26)
      defending      from the average finish (-16.5 for the best, -9.5 for the worst: in the
                     engine a more negative defending is harder to pass)
    """
    drivers = {name: profile for name, profile in profiles.items() if profile["series"] == "Formula 1"}

    def scaled(key, low, high, reverse=False):
        values = [profile[key] for profile in drivers.values()]
        worst, best = (max(values), min(values)) if not reverse else (min(values), max(values))
        return {name: low + (high - low) * (profile[key] - best) / (worst - best) for name, profile in drivers.items()}

    pace = scaled("avg_start", 30.5, 30.53)
    passing = scaled("places_gained", 26.0, 16.0, reverse=True)
    defending = scaled("avg_finish", -16.5, -9.5)          # the best finisher defends hardest
    with open(F1_RATINGS, "w", encoding="utf-8") as file:
        file.write("name,number,fast lap time,passing,defending\n")
        for name, profile in sorted(drivers.items(), key=lambda item: item[1]["rank"]):
            file.write(f"{profile['code']},{profile['number']},{pace[name]:.3f},{passing[name]:.2f},{defending[name]:.2f}\n")


if __name__ == "__main__":
    profiles = {**nascar_cup(), **formula_1()}
    for name, facts in KNOWN.items():
        profiles[name].update({key: value for key, value in facts.items() if not profiles[name].get(key)})
    formula_1_ratings(profiles)
    json.dump(profiles, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(len(profiles), "profiles written to", OUT)
