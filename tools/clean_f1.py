""" Cleans the Formula 1 data (data/raw/f1, tools/collect_f1.py) into datasets/f1/.

Every Grand Prix of 2021 to 2026 to date: the Jolpica dump, and Jolpica's API for the races
newer than the dump. Sprint races are left out. Writes:

  races.csv      one row per race: season, round, name, circuit, date, laps, cars, where its data
                 came from, the laps under the safety car, the virtual safety car and red flags,
                 whether it was wet, and whether it's usable (not wet, 10+ cars with 10+ clean laps)
  results.csv    one row per car: the real starting grid (penalties included; a pit-lane start is
                 the back of the grid), finishing place, status and its cause (crash, mechanical,
                 disqualified, did not start), laps, points
  qualifying.csv each car's best lap in Q1, Q2 and Q3, and its qualifying place
  laps.csv.gz    one row per car per lap: position at the end of the lap, lap time, race time so
                 far, pit in-lap and out-lap, the track's state (green, sc, vsc, red, restart),
                 the tire compound and its age (2023 on), wet, and whether the lap is clean
                 (for pace: green, not lap 1, not an in- or out-lap, not wet, not a stray)
  pits.csv       every pit stop: lap, stop number, time in the pit lane
  drivers.csv    one row per driver per season: team, starts, regular, teammates, rookie, team change
  flags.csv      each race's neutralized laps both ways (race control, and from lap times), for the
                 check between them
  coverage.json  what came in and what's missing

The track's state. Jolpica has no flag data, so it's taken two ways:
  - from race control (OpenF1, 2023 on): the safety car from "SAFETY CAR DEPLOYED" to "SAFETY
    CAR IN THIS LAP", the virtual safety car from "VIRTUAL SAFETY CAR DEPLOYED" (or "VSC
    DEPLOYED") to its "ENDING", red flags on the lap they're shown. OpenF1 numbers these laps one
    lower than Jolpica's lap times run (OPENF1_LAP: the field slows on the lap after "DEPLOYED"
    and is back to pace two laps after "IN THIS LAP"), so they're moved up a lap;
  - from the lap times (every season): a leader's lap is neutralized when the field's median
    lap time is NEUTRAL x the race's green pace around it (runs a lap apart are one); a run is a
    safety car when it closes the field up (CLOSE_UP) or reaches safety car speed (SC_PACE),
    otherwise a virtual safety car; a red flag is a lap with a stoppage in it (RED x the pace).
    Each runs a lap longer than the slow laps, since the lap a period ends in is often still slow.
Race control is used where there is one, the lap times elsewhere; flags.csv keeps both. A race
control period that runs on past three laps at green pace (a message that never came, like a
safety car's "IN THIS LAP" after a red flag) ends where the green laps start (trimmed in
coverage.json). A car's
lap takes the state of the race time it was run in, so a lapped car's laps are judged by when
they were run, not by their number. The lap after a safety car is a restart.

Wet: from the tire compounds (OpenF1, 2023 on), a lap on intermediates or wets is wet, and a race
is wet when a fifth of its laps are. Before 2023 there are no compounds: see coverage.json.

  python tools/clean_f1.py
"""

import csv
import datetime
import glob
import gzip
import io
import json
import os
import statistics
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "f1")
DUMP = os.path.join(RAW, "dump", "csv")
OUT = os.path.join(ROOT, "datasets", "f1")
SEASONS = range(2021, 2027)
NEUTRAL = 1.15                    # a leader's lap this much slower than the green pace around it is neutralized
RED = 2.0                         # a lap with a stoppage in it
CLOSE_UP = 0.5                    # a safety car closes the field: the gap back to tenth at least halves
SC_PACE = 1.4                     # or its laps are this much slower than green (a virtual safety car's are about 1.26)
OPENF1_LAP = 1                    # OpenF1's lap numbers for race control run this many below Jolpica's
STRAY = 1.5                       # a green lap this much slower than the race's green pace isn't pace (damage, a spin)
WET_SHARE = 0.2                   # a race is wet when this share of its laps are on intermediates or wets
USABLE = (10, 10)                 # a usable race: not wet, and this many cars with this many clean laps
CAUSE = {0: None, 1: None, 10: "crash", 11: "mechanical", 20: "disqualified", 30: "did not start"}
GREEN = 1.05                      # a leader's lap within this of the green pace is racing again
CRASH_WORDS = ("accident", "collision", "spun", "damage", "debris", "puncture")
csv.field_size_limit(10_000_000)


def seconds(text):
    """'00:01:16.29' or '1:16.290' or '76.29' as seconds; None for nothing."""
    if not text:
        return None
    parts = text.split(":")
    return round(sum(float(part) * 60 ** i for i, part in enumerate(reversed(parts))), 3)


def read(table):
    with open(os.path.join(DUMP, f"formula_one_{table}.csv"), encoding="utf-8") as file:
        return list(csv.DictReader(file))


def cause_of(code, text):
    """
    A status as a retirement cause. The text decides crashes; from 2023 Jolpica writes most
    retirements as a plain "Retired", which is "unknown" here, not mechanical.
    """
    if code in (0, 1):
        return None
    if any(word in (text or "").lower() for word in CRASH_WORDS):
        return "crash"
    if (text or "").strip() == "Retired":
        return "unknown"
    return CAUSE.get(code, "mechanical")


def code_of(text):
    """An API status in words as the dump's status code."""
    text = text or ""
    if text == "Finished":
        return 0
    if text.startswith("+") or text in ("Lapped", "Not classified"):
        return 1
    if text == "Disqualified":
        return 20
    if text in ("Withdrew", "Did not start"):
        return 30
    return 10 if any(word in text.lower() for word in CRASH_WORDS) else 11


# --- the races, from the dump and the API ------------------------------------------------------

def from_dump():
    seasons = {s["id"]: int(s["year"]) for s in read("season")}
    rounds = {r["id"]: r for r in read("round") if seasons[r["season_id"]] in SEASONS and r["is_cancelled"] != "t" and r["number"]}
    circuits = {c["id"]: c for c in read("circuit")}
    sessions = {s["id"]: s for s in read("session") if s["round_id"] in rounds and s["type"] in ("R", "Q1", "Q2", "Q3")}
    entries_round = {e["id"]: e for e in read("roundentry") if e["round_id"] in rounds}
    team_drivers = {t["id"]: t for t in read("teamdriver")}
    drivers = {d["id"]: d for d in read("driver")}
    teams = {t["id"]: t for t in read("team")}
    entries = {e["id"]: e for e in read("sessionentry") if e["session_id"] in sessions}
    laps_by_entry = defaultdict(list)
    lap_number = {}
    for lap in read("lap"):
        if lap["session_entry_id"] in entries:
            lap_number[lap["id"]] = lap["number"]
            if lap["number"] and lap["is_deleted"] != "t":
                laps_by_entry[lap["session_entry_id"]].append(lap)
            elif sessions[entries[lap["session_entry_id"]]["session_id"]]["type"] != "R" and lap["is_deleted"] != "t":
                laps_by_entry[lap["session_entry_id"]].append(lap)
    stops_by_entry = defaultdict(list)
    for stop in read("pitstop"):
        if stop["session_entry_id"] in entries:
            stops_by_entry[stop["session_entry_id"]].append(stop)
    races = {}
    for rid, r in rounds.items():
        season, number = seasons[r["season_id"]], int(r["number"])
        race_session = next((s for s in sessions.values() if s["round_id"] == rid and s["type"] == "R"), None)
        if not race_session:
            continue
        race_id = f"{season}{number:02d}"
        circuit = circuits[r["circuit_id"]]
        race = {"race_id": race_id, "season": season, "round": number, "name": r["name"], "circuit": circuit["reference"],
                "locality": circuit["locality"], "country": circuit["country"], "date": r["date"], "source": "dump",
                "results": [], "qualifying": {}, "laps": [], "pits": []}
        for e in entries.values():
            session = sessions[e["session_id"]]
            if session["round_id"] != rid:
                continue
            entry = entries_round[e["round_entry_id"]]
            td = team_drivers[entry["team_driver_id"]]
            driver = drivers[td["driver_id"]]
            who = {"driver_id": driver["reference"], "code": driver["abbreviation"], "driver": f"{driver['forename']} {driver['surname']}",
                   "number": entry["car_number"], "team": teams[td["team_id"]]["name"], "nationality": driver["nationality"],
                   "dob": driver["date_of_birth"]}
            if session["type"] == "R":
                code = int(e["status"]) if e["status"] else None
                race["results"].append({**who, "grid": int(e["grid"]) if e["grid"] else None, "finish": int(e["position"]) if e["position"] else None,
                                        "classified": e["is_classified"] == "t", "status_code": code, "status": e["detail"],
                                        "laps_completed": int(e["laps_completed"] or 0), "points": float(e["points"] or 0)})
                for lap in laps_by_entry[e["id"]]:
                    race["laps"].append({"driver_id": who["driver_id"], "lap": int(lap["number"]), "position": int(lap["position"]) if lap["position"] else None,
                                         "seconds": seconds(lap["time"])})
                for stop in stops_by_entry[e["id"]]:
                    race["pits"].append({"driver_id": who["driver_id"], "stop": int(stop["number"]), "lap": int(lap_number.get(stop["lap_id"]) or 0),
                                         "duration": seconds(stop["duration"])})
            else:
                best = min((seconds(lap["time"]) for lap in laps_by_entry[e["id"]] if lap["time"]), default=None)
                q = race["qualifying"].setdefault(who["driver_id"], {**who, "q1": None, "q2": None, "q3": None, "position": None})
                q[session["type"].lower()] = best
                # the qualifying place is the one from the last session the car took part in (Q3, else Q2, else Q1)
                if e["position"]:
                    q.setdefault("_places", {})[session["type"]] = int(e["position"])
                    q["position"] = next(q["_places"][k] for k in ("Q3", "Q2", "Q1") if k in q["_places"])
        if race["laps"]:
            races[race_id] = race
    return races


def from_api():
    """The races collected from Jolpica's API (newer than the dump)."""
    races = {}
    for folder in sorted(glob.glob(os.path.join(RAW, "20[0-9][0-9]", "[0-9][0-9]"))):
        pages = lambda kind: [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(folder, f"{kind}_*.json")),
                                                                                    key=lambda p: int(p.rsplit("_", 1)[1][:-5]))]
        laps_pages, result_pages = pages("laps"), pages("results")
        if not laps_pages or not result_pages:
            continue
        info = result_pages[0]["MRData"]["RaceTable"]["Races"][0]
        race_id = f"{info['season']}{int(info['round']):02d}"
        circuit = info["Circuit"]
        race = {"race_id": race_id, "season": int(info["season"]), "round": int(info["round"]), "name": info["raceName"],
                "circuit": circuit["circuitId"], "locality": circuit["Location"]["locality"], "country": circuit["Location"]["country"],
                "date": info["date"], "source": "api", "results": [], "qualifying": {}, "laps": [], "pits": []}
        for page in result_pages:
            for row in page["MRData"]["RaceTable"]["Races"][0]["Results"]:
                d = row["Driver"]
                code = code_of(row["status"])
                race["results"].append({"driver_id": d["driverId"], "code": d.get("code"), "driver": f"{d['givenName']} {d['familyName']}",
                                        "number": row["number"], "team": row["Constructor"]["name"], "nationality": d.get("nationality"),
                                        "dob": d.get("dateOfBirth"), "grid": int(row["grid"]), "finish": int(row["position"]),
                                        "classified": row["positionText"].isdigit(), "status_code": code, "status": row["status"],
                                        "laps_completed": int(row["laps"]), "points": float(row["points"])})
        for page in laps_pages:
            for lap in page["MRData"]["RaceTable"]["Races"][0]["Laps"]:
                for t in lap["Timings"]:
                    race["laps"].append({"driver_id": t["driverId"], "lap": int(lap["number"]), "position": int(t["position"]), "seconds": seconds(t["time"])})
        for page in pages("pitstops"):
            for races_ in page["MRData"]["RaceTable"]["Races"]:
                for stop in races_.get("PitStops", []):
                    race["pits"].append({"driver_id": stop["driverId"], "stop": int(stop["stop"]), "lap": int(stop["lap"]), "duration": seconds(stop["duration"])})
        for page in pages("qualifying"):
            for races_ in page["MRData"]["RaceTable"]["Races"]:
                for row in races_.get("QualifyingResults", []):
                    race["qualifying"][row["Driver"]["driverId"]] = {"driver_id": row["Driver"]["driverId"], "team": row["Constructor"]["name"],
                                                                     "q1": seconds(row.get("Q1")), "q2": seconds(row.get("Q2")),
                                                                     "q3": seconds(row.get("Q3")), "position": int(row["position"])}
        races[race_id] = race
    return races


# --- the track's state ---------------------------------------------------------------------------

def leader_clock(race):
    """Each car's race time at the end of each lap, and the leader's: (cars {driver: {lap: time}}, [leader's end of lap L])."""
    cars = defaultdict(dict)
    for driver, rows in group(race["laps"]).items():
        total = 0.0
        for row in sorted(rows, key=lambda r: r["lap"]):
            if row["seconds"] is None:
                break
            total += row["seconds"]
            cars[driver][row["lap"]] = total
    laps = max(row["lap"] for row in race["laps"])
    leader = [0.0] + [min(times[lap] for times in cars.values() if lap in times) for lap in range(1, laps + 1)]
    return cars, leader


def group(rows):
    out = defaultdict(list)
    for row in rows:
        out[row["driver_id"]].append(row)
    return out


def from_race_control(messages, laps):
    """Race control's periods: [(state, first leader lap, last leader lap)], on Jolpica's lap numbers."""
    periods, open_sc, open_vsc = [], None, None
    for m in sorted((m for m in messages if m.get("lap_number")), key=lambda m: m["date"]):
        text, lap = m["message"].upper(), min(laps, m["lap_number"] + OPENF1_LAP)
        if m.get("category") == "SafetyCar":
            if "VIRTUAL" in text or text.startswith("VSC"):
                if "DEPLOYED" in text and open_vsc is None:
                    open_vsc = lap
                elif "ENDING" in text and open_vsc is not None:
                    periods.append(("vsc", open_vsc, lap))
                    open_vsc = None
            elif "DEPLOYED" in text and open_sc is None:
                open_sc = lap
            elif "IN THIS LAP" in text and open_sc is not None:
                periods.append(("sc", open_sc, lap))
                open_sc = None
        elif m.get("flag") == "RED":
            if open_sc is not None:
                periods.append(("sc", open_sc, lap))
                open_sc = None
            if open_vsc is not None:
                periods.append(("vsc", open_vsc, lap))
                open_vsc = None
            periods.append(("red", lap, lap))
    if open_sc is not None:
        periods.append(("sc", open_sc, laps))
    if open_vsc is not None:
        periods.append(("vsc", open_vsc, laps))
    return periods


def from_lap_times(race, cars, leader):
    """The periods the lap times show: neutralized leader laps, safety car or virtual, and red flags."""
    laps = len(leader) - 1
    medians = {}
    for lap in range(2, laps + 1):
        start, end = leader[lap - 1], leader[lap]
        # every car's lap that ended during the leader's lap (pit laps too: under a safety car most cars stop)
        times = [row["seconds"] for row in race["laps"]
                 if row["lap"] > 1 and row["seconds"] and start < cars[row["driver_id"]].get(row["lap"], -1) <= end]
        if len(times) >= 5:
            medians[lap] = statistics.median(times)
    if not medians:
        return [], {}
    pace = statistics.median(medians.values())
    green = {lap: m for lap, m in medians.items() if m < pace * 1.10}
    ratio = {}
    for lap, m in medians.items():
        around = [green[k] for k in range(lap - 7, lap + 8) if k in green and k != lap] or [pace]
        ratio[lap] = m / statistics.median(around)
    neutral = sorted(lap for lap, r in ratio.items() if r >= NEUTRAL)
    periods, run = [], []
    for lap in neutral + [None]:
        if run and (lap is None or lap > run[-1] + 2):          # a lap apart is still the same period
            first, last = run[0], run[-1]
            if any(ratio[k] >= RED for k in run):
                periods.append(("red", first, last))
            else:
                slow = max(ratio.get(k, 0) for k in range(first, last + 1))
                periods.append(("sc" if closes_up(cars, leader, first, last) or slow >= SC_PACE else "vsc", first, last))
            run = []
        if lap is not None:
            run.append(lap)
    # a lap's margin after each: the lap a period ends in is often still slow
    return [(state, first, min(laps, last + 1)) for state, first, last in periods], ratio


def trim(periods, ratio):
    """Race control's periods, each ended before a run of three laps at green pace (a missing end message)."""
    out, cut = [], 0
    for state, first, last in periods:
        end = last
        for lap in range(first + 2, last - 1):
            if all(0 < ratio.get(k, 0) < GREEN for k in (lap, lap + 1, lap + 2)):
                end = lap - 1
                cut += 1
                break
        out.append((state, first, end))
    return out, cut


def closes_up(cars, leader, first, last):
    """Does the field close up over these laps (the gap from the leader back to tenth at least halves)?"""
    def gap(lap):
        times = sorted(t[lap] for t in cars.values() if lap in t)
        return times[min(9, len(times) - 1)] - times[0] if len(times) > 1 else 0
    before, after = gap(max(1, first - 1)), gap(min(last, len(leader) - 1))
    return before > 0 and after <= before * CLOSE_UP


def state_of_laps(race, cars, leader, periods):
    """Each car's lap's state, by the race time it was run in: red, sc, vsc, restart (the lap after a safety car) or green."""
    windows = []
    for state, first, last in periods:
        windows.append((state, leader[max(0, first - 1)], leader[min(last, len(leader) - 1)]))
        if state in ("sc", "red") and last + 1 < len(leader):
            windows.append(("restart", leader[last], leader[last + 1]))
    rank = {"red": 0, "sc": 1, "vsc": 2, "restart": 3}
    out = {}
    for row in race["laps"]:
        end = cars[row["driver_id"]].get(row["lap"])
        if end is None:
            continue
        start = end - (row["seconds"] or 0)
        hits = [state for state, a, b in windows if start < b and end > a]
        out[(row["driver_id"], row["lap"])] = min(hits, key=rank.get) if hits else "green"
    return out


# --- OpenF1: race control and tire stints, 2023 on ------------------------------------------------

def openf1_sessions():
    """{(season, race date): (race control messages, stints, drivers)} for the races OpenF1 has."""
    out = {}
    for path in glob.glob(os.path.join(RAW, "openf1", "20*_races.json")):
        season = int(os.path.basename(path)[:4])
        for s in json.load(open(path, encoding="utf-8")) or []:
            key = s["session_key"]
            files = [os.path.join(RAW, "openf1", str(season), f"{key}_{kind}.json") for kind in ("race_control", "stints", "drivers")]
            if not all(os.path.exists(f) for f in files):
                continue
            data = [json.load(open(f, encoding="utf-8")) for f in files]
            data = [d if isinstance(d, list) else [] for d in data]
            out[(season, s["date_start"][:10])] = data
    return out


def match_openf1(race, sessions):
    """A race's OpenF1 data, by its date (a day either side: OpenF1 dates are UTC)."""
    day = datetime.date.fromisoformat(race["date"])
    for delta in (0, 1, -1):
        found = sessions.get((race["season"], (day + datetime.timedelta(days=delta)).isoformat()))
        if found:
            return found
    return None


# --- writing ------------------------------------------------------------------------------------

def write(name, rows, fields):
    path = os.path.join(OUT, name)
    if name.endswith(".gz"):
        raw = open(path, "wb")
        file = io.TextIOWrapper(gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0), encoding="utf-8", newline="")
    else:
        file = open(path, "w", encoding="utf-8", newline="")
    writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    file.close()
    if name.endswith(".gz"):
        raw.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    races = from_dump()
    races.update({rid: race for rid, race in from_api().items() if rid not in races})
    sessions = openf1_sessions()
    race_rows, result_rows, quali_rows, lap_rows, pit_rows, flag_rows = [], [], [], [], [], []
    check = Counter()
    trimmed = 0
    for rid in sorted(races):
        race = races[rid]
        results = race["results"]
        n = len(results)
        cars, leader = leader_clock(race)
        laps = len(leader) - 1
        pit_in = {(p["driver_id"], p["lap"]) for p in race["pits"]}
        pit_out = {(d, lap + 1) for d, lap in pit_in}
        inferred, ratio = from_lap_times(race, cars, leader)
        f1data = match_openf1(race, sessions)
        official = from_race_control(f1data[0], laps) if f1data else None
        if official is not None:
            official, cut = trim(official, ratio)
            trimmed += cut
        periods = official if official is not None else inferred
        state = state_of_laps(race, cars, leader, periods)
        # the two ways, leader lap by leader lap, where both exist
        by_lap = lambda ps: {lap: s for s, a, b in ps for lap in range(a, b + 1)}
        lap_official, lap_inferred = by_lap(official or []), by_lap(inferred)
        for lap in range(1, laps + 1):
            flag_rows.append({"race_id": rid, "lap": lap, "race_control": lap_official.get(lap, "green") if official is not None else "",
                              "lap_times": lap_inferred.get(lap, "green"), "pace_ratio": round(ratio.get(lap, 0), 3) or ""})
            if official is not None:
                check[(lap_official.get(lap, "green"), lap_inferred.get(lap, "green"))] += 1
        # tire compounds and wet laps (OpenF1)
        compound = {}
        if f1data:
            number_of = {str(r["number"]): r["driver_id"] for r in results}
            for stint in f1data[1]:
                driver = number_of.get(str(stint.get("driver_number")))
                if not driver or not stint.get("lap_start"):
                    continue
                for lap in range(stint["lap_start"], (stint.get("lap_end") or laps) + 1):
                    compound[(driver, lap)] = (stint.get("compound"), (stint.get("tyre_age_at_start") or 0) + lap - stint["lap_start"])
        wet_laps = sum(1 for (c, _) in compound.values() if c in ("INTERMEDIATE", "WET"))
        wet_share = wet_laps / len(compound) if compound else None
        green = [row["seconds"] for row in race["laps"] if row["seconds"] and row["lap"] > 1 and state.get((row["driver_id"], row["lap"])) == "green"
                 and (row["driver_id"], row["lap"]) not in pit_in | pit_out]
        pace = statistics.median(green) if green else None
        last_stop = {}
        for row in sorted(race["laps"], key=lambda r: (r["driver_id"], r["lap"])):
            key = (row["driver_id"], row["lap"])
            if key in pit_in:
                last_stop[row["driver_id"]] = row["lap"]
            tire, age = compound.get(key, (None, None))
            if age is None:
                age = row["lap"] - last_stop.get(row["driver_id"], 0) - (1 if key in pit_in else 0)
            wet = tire in ("INTERMEDIATE", "WET") if tire else None
            track = state.get(key, "green")
            clean = (track == "green" and row["lap"] > 1 and key not in pit_in and key not in pit_out and not wet
                     and row["seconds"] is not None and pace is not None and row["seconds"] < STRAY * pace)
            lap_rows.append({"race_id": rid, **{k: row[k] for k in ("driver_id", "lap", "position", "seconds")},
                             "race_time": round(cars[row["driver_id"]].get(row["lap"], 0), 3) or "", "pit_in": key in pit_in,
                             "pit_out": key in pit_out, "track": track, "compound": tire or "", "tire_age": age,
                             "wet": "" if wet is None else wet, "clean": clean})
        grid_back = max([r["grid"] for r in results if r["grid"]] + [n])
        for r in results:
            pit_lane = r["grid"] in (0, None)
            result_rows.append({"race_id": rid, **r, "grid": grid_back + 1 if pit_lane else r["grid"], "pit_lane_start": pit_lane,
                                "cause": cause_of(r["status_code"], r["status"]) or ""})
        for q in race["qualifying"].values():
            quali_rows.append({"race_id": rid, **q, "best": min([t for t in (q.get("q1"), q.get("q2"), q.get("q3")) if t] or [None]) if any(
                q.get(k) for k in ("q1", "q2", "q3")) else None})
        for p in race["pits"]:
            pit_rows.append({"race_id": rid, **p})
        count = lambda kind: sum(1 for s, a, b in periods for _ in range(a, b + 1) if s == kind)
        clean_cars = Counter(row["driver_id"] for row in lap_rows if row["race_id"] == rid and row["clean"])
        usable = wet_share is None or wet_share < WET_SHARE
        usable = usable and sum(1 for n in clean_cars.values() if n >= USABLE[1]) >= USABLE[0]
        race_rows.append({**{k: race[k] for k in ("race_id", "season", "round", "name", "circuit", "locality", "country", "date", "source")},
                          "laps": laps, "cars": n, "flags_from": "race control" if official is not None else "lap times",
                          "sc_laps": count("sc"), "vsc_laps": count("vsc"), "red_flag_laps": count("red"),
                          "wet_share": "" if wet_share is None else round(wet_share, 3),
                          "wet": "" if wet_share is None else wet_share >= WET_SHARE,
                          "green_pace_s": round(pace, 3) if pace else "", "pit_stops": len(race["pits"]), "usable": usable})
    write("races.csv", race_rows, list(race_rows[0]))
    write("results.csv", result_rows, ["race_id", "driver_id", "code", "driver", "number", "team", "grid", "pit_lane_start", "finish", "classified",
                                       "status_code", "status", "cause", "laps_completed", "points"])
    write("qualifying.csv", quali_rows, ["race_id", "driver_id", "team", "q1", "q2", "q3", "best", "position"])
    write("laps.csv.gz", lap_rows, list(lap_rows[0]))
    write("pits.csv", pit_rows, ["race_id", "driver_id", "stop", "lap", "duration"])
    write("flags.csv", flag_rows, list(flag_rows[0]))
    drivers = season_drivers(races)
    write("drivers.csv", drivers, list(drivers[0]))
    coverage(races, race_rows, result_rows, lap_rows, drivers, check, trimmed)


def entries_2020():
    """The drivers who started a Grand Prix in 2020 (from the dump), so 2021's rookies are real ones."""
    seasons = {s["id"]: int(s["year"]) for s in read("season")}
    rounds = {r["id"] for r in read("round") if seasons[r["season_id"]] == 2020}
    sessions = {s["id"] for s in read("session") if s["round_id"] in rounds and s["type"] == "R"}
    round_entries = {e["id"]: e for e in read("roundentry") if e["round_id"] in rounds}
    team_drivers = {t["id"]: t for t in read("teamdriver")}
    drivers = {d["id"]: d["reference"] for d in read("driver")}
    return {drivers[team_drivers[round_entries[e["round_entry_id"]]["team_driver_id"]]["driver_id"]]
            for e in read("sessionentry") if e["session_id"] in sessions and e["status"] != "30"}


def season_drivers(races):
    """One row per driver per season: main team, starts, regular (two thirds of the races), teammates, rookie, team change."""
    started_2020 = entries_2020()
    by = defaultdict(lambda: defaultdict(list))
    info = {}
    for race in races.values():
        for r in race["results"]:
            if r["status_code"] == 30:
                continue
            by[race["season"]][r["driver_id"]].append((race["round"], r["team"]))
            info[r["driver_id"]] = r
    rows = []
    for season in sorted(by):
        races_in = sum(1 for race in races.values() if race["season"] == season)
        team_of = {d: Counter(t for _, t in starts).most_common(1)[0][0] for d, starts in by[season].items()}
        for driver, starts in sorted(by[season].items()):
            prev = by.get(season - 1, {}).get(driver)
            mates = sorted({d for d, t in team_of.items() if t == team_of[driver] and d != driver})
            rows.append({"season": season, "driver_id": driver, "driver": info[driver]["driver"], "code": info[driver]["code"],
                         "nationality": info[driver].get("nationality"), "dob": info[driver].get("dob"), "team": team_of[driver],
                         "teams": len({t for _, t in starts}), "starts": len(starts), "regular": len(starts) >= 2 * races_in / 3,
                         "teammates": " ".join(mates), "starts_prev": len(prev) if prev else 0,
                         "rookie": not any(driver in by[s] for s in by if s < season) and driver not in started_2020,
                         "team_change": bool(prev) and Counter(t for _, t in prev).most_common(1)[0][0] != team_of[driver]})
    return rows


def coverage(races, race_rows, result_rows, lap_rows, drivers, check, trimmed):
    out = {"by_season": {}, "flags_check_2023_on": {f"{a} / {b}": n for (a, b), n in sorted(check.items())},
           "race_control_periods_trimmed": trimmed}
    for season in SEASONS:
        rs = [r for r in race_rows if r["season"] == season]
        if not rs:
            continue
        ids = {r["race_id"] for r in rs}
        laps = [l for l in lap_rows if l["race_id"] in ids]
        res = [r for r in result_rows if r["race_id"] in ids]
        regs = [d for d in drivers if d["season"] == season and d["regular"]]
        out["by_season"][season] = {
            "races": len(rs), "usable": sum(r["usable"] for r in rs), "from_dump": sum(r["source"] == "dump" for r in rs), "from_api": sum(r["source"] == "api" for r in rs),
            "starts": len(res), "laps": len(laps), "clean_laps": sum(l["clean"] for l in laps),
            "pit_stops": sum(int(r["pit_stops"]) for r in rs), "races_without_pit_stops": [r["name"] for r in rs if not int(r["pit_stops"])],
            "flags_from_race_control": sum(r["flags_from"] == "race control" for r in rs),
            "sc_laps": sum(r["sc_laps"] for r in rs), "vsc_laps": sum(r["vsc_laps"] for r in rs),
            "red_flag_laps": sum(r["red_flag_laps"] for r in rs),
            "wet_races": [r["name"] for r in rs if r["wet"] is True], "wet_known": all(r["wet"] != "" for r in rs),
            "drivers": len({r["driver_id"] for r in res}), "regulars": len(regs),
            "retirements": Counter(r["cause"] for r in res if r["cause"])}
    with open(os.path.join(OUT, "coverage.json"), "w", encoding="utf-8") as file:
        json.dump(out, file, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
