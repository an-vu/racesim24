""" Cleans the raw NASCAR Cup data (tools/collect_nascar.py) into tables for the ratings and the backtest.

Reads data/raw/nascar/<season>/ and writes datasets/nascar/ (in the repository, so the ratings
can be rebuilt even if the feeds go away):

  races.csv      one row per points race: season, date, track, track type, laps, cautions
  results.csv    one row per car per race: start, finish, status, team, make, and NASCAR's
                 loop data (green-flag passes, times passed, quality passes, average running
                 position, driver rating...)
  laps.csv.gz    one row per car per lap: time, running position, flag, tire age (laps
                 since the last stop that changed tires), the gap to the car ahead, whether
                 it ran in traffic, and whether it's a clean green-flag lap (see CLEAN below)
  pits.csv       one row per pit stop
  cautions.csv   one row per caution: its laps, NASCAR's reason, whether it ended a stage, and
                 the cars race control named in it
  drivers.csv    one row per driver per season: starts, team, make, and how the season
                 compares with the one before (no starts then, a different team)
  coverage.json  what came in, what's missing, and how many races and drivers are usable

The rules are written down in docs/DATA.md; the constants below are the ones it describes.
Run it from the repository root:  python tools/clean_nascar.py
"""

import csv
import gzip
import io
import json
import os
import re
import statistics
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "nascar")
OUT = os.path.join(ROOT, "datasets", "nascar")
SEASONS = (2024, 2025, 2026)

# Track type. NASCAR marks its drafting tracks itself (restrictor_plate in the race list):
# Daytona, Talladega and Atlanta. Road and street courses are listed here; every other track is an oval.
ROAD = {75: "Autódromo Hermanos Rodríguez", 157: "Watkins Glen International", 99: "Sonoma Raceway",
        210: "Charlotte Motor Speedway Road Course", 214: "Circuit of The Americas", 218: "Chicago Street Race",
        221: "San Diego Street Course"}
GREEN, YELLOW = 1, 2              # the lap's flag in lap-times.json (8: before the start, 4: the last lap)
# CLEAN: a lap counts toward a driver's pace when it's run under green, it isn't lap 1 or
# the first green lap after a caution (restarts), it isn't a lap the car entered or left pit
# road on, and it's no slower than SLOW times the race's median clean lap (a car slowed by
# damage or a problem, or held up in a wreck that didn't bring out the caution).
SLOW = 1.10
MIN_STARTS = 10                   # starts in a season for a driver to count as a regular there
MIN_CLEAN_LAPS = 30               # clean laps in a race for that race's pace to count
TIRE_STOPS = {"FOUR_WHEEL_CHANGE", "TWO_WHEEL_CHANGE_RIGHT", "TWO_WHEEL_CHANGE_LEFT"}   # stops that fit new tires
TRAFFIC = 1.0                     # seconds: within this of the car ahead at the line, a lap is run in traffic


def load(season, race, feed):
    path = os.path.join(RAW, str(season), f"{race}_{feed}.json")
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError):
        return None


def track_type(race):
    if race.get("restrictor_plate"):
        return "superspeedway"
    return "road" if race["track_id"] in ROAD else "oval"


def write_csv(name, rows, fields, compress=False):
    path = os.path.join(OUT, name)
    with open(path, "wb") as raw:
        # no name or timestamp in the gzip header, so a rebuild of the same data is the same file
        binary = gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) if compress else raw
        with io.TextIOWrapper(binary, newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    races, results, laps, pits, cautions = [], [], [], [], []
    missing = defaultdict(list)
    for season in SEASONS:
        with open(os.path.join(RAW, str(season), "race_list_basic.json"), encoding="utf-8") as file:
            listing = [race for race in json.load(file) if race["race_type_id"] == 1 and race.get("winner_driver_id")]
        for number, race in enumerate(sorted(listing, key=lambda race: race["race_date"]), start=1):
            rid = race["race_id"]
            feeds = {feed: load(season, rid, feed) for feed in ("weekend-feed", "loopstats", "lap-times", "lap-notes", "live-pit-data")}
            for feed, data in feeds.items():
                if not data:
                    missing[feed].append(f"{season}/{rid}")
            weekend = (feeds["weekend-feed"] or {}).get("weekend_race", [{}])[0]
            if not weekend.get("results"):
                continue
            races.append({"season": season, "round": number, "race_id": rid, "date": race["race_date"][:10],
                          "name": race["race_name"], "track_id": race["track_id"], "track": race["track_name"],
                          "track_type": track_type(race), "scheduled_laps": race["scheduled_laps"],
                          "km": round(float(race["scheduled_distance"]) * 1.609344 / race["scheduled_laps"], 3)
                          if race.get("scheduled_distance") and race.get("scheduled_laps") else "",
                          "stage_1": race.get("stage_1_laps") or "", "stage_2": race.get("stage_2_laps") or "",
                          "laps": race.get("actual_laps") or weekend.get("actual_laps"),
                          "cars": sum(1 for result in weekend["results"] if result["finishing_status"] or result["laps_completed"]),
                          "cautions": race.get("number_of_cautions"), "caution_laps": race.get("number_of_caution_laps"),
                          "lead_changes": race.get("number_of_lead_changes")})
            for segment in weekend.get("caution_segments") or []:
                # "#91, 1, 19, 84 Incident Turn 1" names the cars; a stage end is "Competition",
                # or "... / Stage 1 Conclusion" when a wreck brought the caution out first
                comment = segment.get("comment") or ""
                named = re.match(r"#([\d,\s]+)", comment)
                cautions.append({"season": season, "race_id": rid, "start_lap": segment["start_lap"], "end_lap": segment["end_lap"],
                                 "laps": segment["end_lap"] - segment["start_lap"] + 1, "reason": segment.get("reason") or "",
                                 "stage_end": segment.get("reason") == "Competition" or bool(re.search(r"Stage \d+ Conclusion", comment)),
                                 "cars": " ".join(car.strip() for car in named.group(1).split(",") if car.strip()) if named else "",
                                 "comment": comment})
            loop = {line["driver_id"]: line for line in (feeds["loopstats"] or [{}])[0].get("drivers", [])}
            for result in weekend["results"]:
                if not result["finishing_status"] and not result["laps_completed"]:
                    continue             # listed but never started: failed to qualify, or withdrew
                stats = loop.get(result["driver_id"], {})
                results.append({
                    "season": season, "race_id": rid, "driver_id": result["driver_id"], "driver": result["driver_fullname"],
                    "car_number": result["car_number"], "team": result["team_name"], "owner": result["owner_fullname"],
                    "make": result["car_make"], "crew_chief": result["crew_chief_fullname"],
                    "qualifying_position": result.get("qualifying_position"), "qualifying_speed": result.get("qualifying_speed"),
                    "start": result["starting_position"], "finish": result["finishing_position"],
                    "status": result["finishing_status"], "laps_completed": result["laps_completed"],
                    "laps_led": result["laps_led"], "points": result["points_earned"],
                    "running_at_finish": result["finishing_status"] == "Running",
                    "gf_passes": stats.get("passes_gf"), "gf_times_passed": stats.get("passed_gf"),
                    "quality_passes": stats.get("quality_passes"), "fastest_laps": stats.get("fast_laps"),
                    "top15_laps": stats.get("top15_laps"), "loop_laps": stats.get("laps"),
                    "avg_position": stats.get("avg_ps"), "mid_position": stats.get("mid_ps"),
                    "closing_position": stats.get("closing_ps"), "driver_rating": stats.get("rating"),
                    "has_loop_data": bool(stats)})
            # pit stops, and the laps a car came in or went out on
            pit_laps = set()
            tire_stops = defaultdict(list)        # the laps each car got new tires on
            for stop in feeds["live-pit-data"] or []:
                number_str = str(stop.get("vehicle_number"))
                lap = stop.get("lap_count")
                pits.append({"season": season, "race_id": rid, "car_number": number_str, "driver": stop.get("driver_name"),
                             "lap": lap + 1 if lap is not None else None, "under_green": stop.get("pit_in_flag_status") == GREEN,
                             "box_seconds": stop.get("pit_stop_duration"), "in_travel": stop.get("in_travel_duration"),
                             "out_travel": stop.get("out_travel_duration"), "stop_type": stop.get("pit_stop_type"),
                             "positions": stop.get("positions_gained_lost")})
                if lap is not None:
                    # lap_count is the laps run before the stop: the stop is on the next lap
                    # (about 2.8 times a normal lap under green) and the lap after is slow too
                    pit_laps.update({(number_str, lap + 1), (number_str, lap + 2)})
                    if stop.get("pit_stop_type") in TIRE_STOPS:
                        tire_stops[number_str].append(lap + 1)
            # every lap, marked clean or not
            timing = feeds["lap-times"] or {}
            flag = {entry["LapsCompleted"]: entry["FlagState"] for entry in timing.get("flags", [])}
            restart = {lap for lap in flag if flag[lap] == GREEN and flag.get(lap - 1) not in (GREEN, None)}
            race_laps = []
            elapsed = {}                          # (car, lap): race time when the car finished that lap
            for car in timing.get("laps", []):
                number_str, total, stops = str(car["Number"]), 0.0, sorted(tire_stops[str(car["Number"])])
                for entry in car["Laps"]:
                    lap, seconds = entry["Lap"], entry["LapTime"]
                    if not lap or seconds is None:
                        continue
                    total += seconds
                    elapsed[(number_str, lap)] = total
                    last_stop = max([stop for stop in stops if stop < lap], default=0)
                    race_laps.append({"season": season, "race_id": rid, "driver_id": car["NASCARDriverID"],
                                      "car_number": number_str, "lap": lap, "seconds": seconds,
                                      "position": entry.get("RunningPos"), "flag": flag.get(lap),
                                      "green": flag.get(lap) == GREEN, "restart": lap in restart,
                                      "pit_lap": (number_str, lap) in pit_laps, "tire_age": lap - last_stop})
            # the gap to the car running one place ahead at the end of each lap (none for the leader)
            ahead = {(row["lap"], row["position"]): row["car_number"] for row in race_laps}
            for row in race_laps:
                other = ahead.get((row["lap"], (row["position"] or 0) - 1))
                gap = elapsed[(row["car_number"], row["lap"])] - elapsed[(other, row["lap"])] if other and (other, row["lap"]) in elapsed else None
                row["gap_ahead"] = round(gap, 3) if gap is not None and gap >= 0 else None
                row["traffic"] = row["gap_ahead"] is not None and row["gap_ahead"] <= TRAFFIC
            for row in race_laps:
                row["clean"] = row["green"] and row["lap"] > 1 and not row["restart"] and not row["pit_lap"]
            median = statistics.median(row["seconds"] for row in race_laps if row["clean"]) if any(row["clean"] for row in race_laps) else None
            for row in race_laps:
                row["clean"] = bool(median) and row["clean"] and row["seconds"] <= SLOW * median
            laps += race_laps

    # the drivers, season by season, and how each 2026 entry compares with 2025
    by_season = defaultdict(lambda: defaultdict(list))
    for row in results:
        by_season[row["season"]][row["driver_id"]].append(row)
    drivers = []
    regulars = {}
    for season in SEASONS:
        for driver_id, rows in by_season[season].items():
            team = Counter(row["team"] for row in rows).most_common(1)[0][0]
            drivers.append({"season": season, "driver_id": driver_id, "driver": rows[0]["driver"], "starts": len(rows),
                            "team": team, "make": Counter(row["make"] for row in rows).most_common(1)[0][0],
                            "teams": len({row["team"] for row in rows}), "regular": len(rows) >= MIN_STARTS})
            regulars[(season, driver_id)] = team
    for row in drivers:
        if row["season"] - 1 in SEASONS:
            before = [d for d in drivers if d["season"] == row["season"] - 1 and d["driver_id"] == row["driver_id"]]
            row["starts_prev"] = before[0]["starts"] if before else 0
            row["rookie"] = not before
            row["team_prev"] = before[0]["team"] if before else ""
            row["team_change"] = bool(before) and before[0]["team"] != row["team"]

    write_csv("races.csv", races, list(races[0]))
    write_csv("results.csv", results, list(results[0]))
    write_csv("laps.csv.gz", laps, list(laps[0]), compress=True)
    write_csv("pits.csv", pits, list(pits[0]))
    write_csv("cautions.csv", cautions, list(cautions[0]))
    fields = ["season", "driver_id", "driver", "starts", "regular", "team", "teams", "make", "starts_prev", "rookie", "team_prev", "team_change"]
    write_csv("drivers.csv", drivers, fields)

    # what's usable
    clean_by_race_driver = Counter((row["season"], row["race_id"], row["driver_id"]) for row in laps if row["clean"])
    coverage = {"races": {}, "missing_feeds": {feed: len(items) for feed, items in missing.items()},
                "missing_detail": dict(missing)}
    for season in SEASONS:
        season_races = [race for race in races if race["season"] == season]
        season_results = [row for row in results if row["season"] == season]
        entries_2026 = [row for row in season_results] if season == 2026 else []
        coverage["races"][season] = {
            "points_races": len(season_races),
            "by_track_type": dict(Counter(race["track_type"] for race in season_races)),
            "entries": len(season_results),
            "entries_with_loop_data": sum(row["has_loop_data"] for row in season_results),
            "entries_with_pace": sum(clean_by_race_driver[(season, row["race_id"], row["driver_id"])] >= MIN_CLEAN_LAPS
                                     for row in season_results),
            "drivers": len(by_season[season]),
            "regular_drivers": sum(1 for d in drivers if d["season"] == season and d["regular"]),
            "laps": sum(1 for row in laps if row["season"] == season),
            "clean_laps": sum(1 for row in laps if row["season"] == season and row["clean"]),
            "pit_stops": sum(1 for row in pits if row["season"] == season),
        }
    # each season against the one before: who has no data from it, too little, or another team
    for season in SEASONS[1:]:
        now = {d["driver_id"]: d for d in drivers if d["season"] == season}
        entries = [row for row in results if row["season"] == season]
        coverage[f"roster_{season}"] = {
            "drivers": len(now),
            "no_starts_the_season_before": sorted(d["driver"] for d in now.values() if d["rookie"]),
            "few_starts_the_season_before": sorted(f"{d['driver']} ({d['starts_prev']})" for d in now.values() if 0 < d["starts_prev"] < MIN_STARTS),
            "team_changes": sorted(f"{d['driver']}: {d['team_prev']} -> {d['team']}" for d in now.values() if d["team_change"]),
            "entries": len(entries),
            "entries_without_data": sum(now[row["driver_id"]]["rookie"] for row in entries),
            "entries_with_few_starts_before": sum(0 < now[row["driver_id"]]["starts_prev"] < MIN_STARTS for row in entries),
            "entries_by_team_changers": sum(now[row["driver_id"]]["team_change"] for row in entries),
        }
    with open(os.path.join(OUT, "coverage.json"), "w", encoding="utf-8") as file:
        json.dump(coverage, file, indent=1, ensure_ascii=False)
    print(json.dumps({key: value for key, value in coverage.items() if key != "missing_detail"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
