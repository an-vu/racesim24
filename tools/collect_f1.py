""" Collects the Formula 1 races of 2021 to 2026 to date, for the F1 ratings.

Three steps, from two public sources:

  dump     The Jolpica F1 database dump (api.jolpi.ca, the Ergast data's successor): every race,
           its entries (with the real starting grid and finishing status), every lap time and
           position, every pit stop, qualifying, drivers and teams, as CSV. The free dump is 14
           days behind; its SHA256 is checked against the one Jolpica publishes.
  jolpica  The races the dump doesn't have yet, from Jolpica's API: results, qualifying, every
           lap time (100 a page) and every pit stop; and the season's driver standings as they
           are now (sprint points in them), for the app's cards. About 500 requests an hour are
           allowed, so requests are paced (JOLPICA_PAUSE).
  openf1   OpenF1 (api.openf1.org), from 2023 (where it starts): each race's race control
           messages (safety car and virtual safety car deployed and ended, with laps; red flags)
           and tire stints (compound, laps, tire age), which Jolpica doesn't have.

Everything is kept as it comes under data/raw/f1/ (not in the repository); a second run only
asks for what's missing. Sprint races aren't used.

  python tools/collect_f1.py dump
  python tools/collect_f1.py jolpica [--seasons 2026]
  python tools/collect_f1.py openf1 [--seasons 2023 2024 2025 2026]
"""

import argparse
import csv
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "f1")
DUMP = os.path.join(RAW, "dump")
JOLPICA = "https://api.jolpi.ca/ergast/f1"
DUMPS = "https://api.jolpi.ca/data/dumps/download/"
OPENF1 = "https://api.openf1.org/v1"
AGENT = {"User-Agent": "Mozilla/5.0"}
JOLPICA_PAUSE = 7.5               # seconds between requests: under 500 an hour
OPENF1_PAUSE = 1.5
PAGE = 100                        # Jolpica's most rows a page
SEASONS = range(2021, 2027)
csv.field_size_limit(10_000_000)


def get(url, pause, raw=False):
    """A URL's JSON (or bytes), waiting `pause` first; on "too many requests" waits and tries again, longer each time."""
    for wait in (60, 180, 600, 1200):
        time.sleep(pause)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as response:
                return response.read() if raw else json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code != 429:
                raise
            retry = error.headers.get("Retry-After")
            print(f"  429, waiting {retry or wait}s", flush=True)
            time.sleep(float(retry) if retry and retry.isdigit() else wait)
    raise RuntimeError(f"still refused: {url}")


def cached(path, url, pause):
    """The JSON kept at path, fetched first if it isn't there yet."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    data = get(url, pause)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file)
    return data


def collect_dump():
    """The latest free dump, checked against its published hash, unpacked to data/raw/f1/dump/csv."""
    info = get(DUMPS, 0)["delayed_dumps"]["csv"]
    name = f"jolpica_csv_{info['uploaded_at'][:10]}.zip"
    path = os.path.join(DUMP, name)
    if not os.path.exists(path):
        data = get(info["download_url"], 0, raw=True)
        os.makedirs(DUMP, exist_ok=True)
        with open(path, "wb") as file:
            file.write(data)
    with open(path, "rb") as file:
        digest = hashlib.sha256(file.read()).hexdigest()
    if digest != info["file_hash"]:
        raise SystemExit(f"{name}: hash {digest} isn't the published {info['file_hash']}")
    with zipfile.ZipFile(path) as archive:
        archive.extractall(os.path.join(DUMP, "csv"))
    with open(os.path.join(DUMP, "dump.json"), "w", encoding="utf-8") as file:
        json.dump({"file": name, "uploaded_at": info["uploaded_at"], "sha256": digest}, file, indent=1)
    print(name, "checked and unpacked")


def dump_races_with_laps():
    """(season, round) of every race the dump has lap times for."""
    folder = os.path.join(DUMP, "csv")
    read = lambda table: csv.DictReader(open(os.path.join(folder, f"formula_one_{table}.csv"), encoding="utf-8"))
    seasons = {r["id"]: int(r["year"]) for r in read("season")}
    rounds = {r["id"]: (seasons[r["season_id"]], int(r["number"] or 0)) for r in read("round")}
    races = {s["id"]: rounds[s["round_id"]] for s in read("session") if s["type"] == "R"}
    entries = {e["id"]: races[e["session_id"]] for e in read("sessionentry") if e["session_id"] in races}
    counts = Counter(entries[lap["session_entry_id"]] for lap in read("lap") if lap["session_entry_id"] in entries and lap["number"])
    return {key for key, count in counts.items() if count}


def jolpica(path, endpoint):
    """A Jolpica endpoint, every page of it, kept as one list of pages."""
    pages, offset = [], 0
    while True:
        page = cached(os.path.join(RAW, f"{path}_{offset}.json"), f"{JOLPICA}/{endpoint}.json?limit={PAGE}&offset={offset}", JOLPICA_PAUSE)
        pages.append(page)
        offset += PAGE
        if offset >= int(page["MRData"]["total"]):
            return pages


def collect_jolpica(seasons):
    """The Grands Prix run so far (today's once its results are out) that the dump has no laps for."""
    have = dump_races_with_laps()
    today = datetime.date.today().isoformat()
    for season in seasons:
        schedule = jolpica(f"{season}/schedule", f"{season}")[0]["MRData"]["RaceTable"]["Races"]
        for race in schedule:
            if race["date"] > today or (season, int(race["round"])) in have:
                continue
            # a race run today counts once its results are out
            if race["date"] == today and not get(f"{JOLPICA}/{season}/{race['round']}/results.json", JOLPICA_PAUSE)["MRData"]["RaceTable"]["Races"]:
                continue
            for kind in ("results", "qualifying", "pitstops", "laps"):
                pages = jolpica(f"{season}/{int(race['round']):02d}/{kind}", f"{season}/{race['round']}/{kind}")
            print(season, race["round"], race["raceName"], int(pages[0]["MRData"]["total"]), "lap times", flush=True)
        # the standings change with every race, so they're asked for again each time
        standings = get(f"{JOLPICA}/{season}/driverstandings.json", JOLPICA_PAUSE)
        with open(os.path.join(RAW, str(season), "driver_standings.json"), "w", encoding="utf-8") as file:
            json.dump(standings, file)
        print(season, "standings after round", standings["MRData"]["StandingsTable"]["StandingsLists"][0]["round"], flush=True)


def collect_openf1(seasons):
    for season in seasons:
        sessions = cached(os.path.join(RAW, "openf1", f"{season}_races.json"),
                          f"{OPENF1}/sessions?year={season}&session_name=Race", OPENF1_PAUSE) or []
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        done = [s for s in sessions if s["date_end"] < now and not s.get("is_cancelled")]
        for session in done:
            for kind in ("race_control", "stints", "drivers"):
                cached(os.path.join(RAW, "openf1", str(season), f"{session['session_key']}_{kind}.json"),
                       f"{OPENF1}/{kind}?session_key={session['session_key']}", OPENF1_PAUSE)
        print(season, len(done), "races from OpenF1", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=("dump", "jolpica", "openf1"))
    parser.add_argument("--seasons", type=int, nargs="+")
    args = parser.parse_args()
    if args.source == "dump":
        collect_dump()
    elif args.source == "jolpica":
        collect_jolpica(args.seasons or [2026])
    else:
        collect_openf1(args.seasons or [2023, 2024, 2025, 2026])


if __name__ == "__main__":
    sys.exit(main())
