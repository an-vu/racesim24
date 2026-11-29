""" Collects NASCAR Cup Series race data, raw, for the ratings and the backtest.

For every points race of the seasons asked for (2025 and 2026 by default), from NASCAR's own
data feeds at cf.nascar.com (the ones nascar.com and the NASCAR app read; public, but not a
documented API, so they can change or go away without notice):

  race_list_basic.json        the season's races (date, track, laps, cautions, lead changes)
  <race>/weekend-feed.json    the results: start, finish, status, laps led, team, make, crew
                              chief, and the race's caution periods with their reasons
  loopstats/<race>.json       NASCAR's loop data: green-flag passes, times passed, quality
                              passes, fastest laps, laps in the top 15, average running
                              position, driver rating
  <race>/lap-times.json       every car's time and running position on every lap, and the
                              flag on every lap
  <race>/lap-notes.json       race control's notes, lap by lap
  <race>/live-pit-data.json   every pit stop: time in the box, travel in and out of pit road,
                              the flag, which tires were changed, places gained or lost

plus drivers.json (date of birth, rookie year). Everything is saved as it came, under
data/raw/nascar/<season>/ (the data folder isn't in the repository), and every download is
logged in data/raw/nascar/manifest.json with its address, size and time. A second run only
asks for what's missing. Exhibition races (the Clash, the All-Star Race, the Duels) are left
out, and so are races that haven't been run yet.

Run it from the repository root:  python tools/collect_nascar.py [season ...]
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "raw", "nascar")
FEEDS = "https://cf.nascar.com"
AGENT = {"User-Agent": "Mozilla/5.0"}
PAUSE = 0.4                      # seconds between requests
SEASONS = (2025, 2026)
PER_RACE = {
    "weekend-feed": "{feeds}/cacher/{season}/1/{race}/weekend-feed.json",
    "loopstats": "{feeds}/loopstats/prod/{season}/1/{race}.json",
    "lap-times": "{feeds}/cacher/{season}/1/{race}/lap-times.json",
    "lap-notes": "{feeds}/cacher/{season}/1/{race}/lap-notes.json",
    "live-pit-data": "{feeds}/cacher/{season}/1/{race}/live-pit-data.json",
}


def load_manifest():
    try:
        with open(os.path.join(OUT, "manifest.json"), encoding="utf-8") as file:
            return json.load(file)
    except OSError:
        return {}


def save_manifest(manifest):
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=1, sort_keys=True)


def get(url, path, manifest):
    """Saves what's at an address to a file, unless it's there already. True if the file is there afterwards."""
    if os.path.exists(path) and os.path.getsize(path) > 2:
        return True
    for wait in (2, 6, 20):
        try:
            request = urllib.request.Request(url, headers=AGENT)
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            json.loads(body)                                    # only keep what parses
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as file:
                file.write(body)
            manifest[os.path.relpath(path, OUT)] = {"url": url, "bytes": len(body),
                                                    "fetched": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            time.sleep(PAUSE)
            return True
        except urllib.error.HTTPError as error:
            if error.code in (403, 404):
                manifest[os.path.relpath(path, OUT)] = {"url": url, "missing": error.code}
                return False
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ValueError):
            time.sleep(wait)
    manifest[os.path.relpath(path, OUT)] = {"url": url, "missing": "failed"}
    return False


def main(seasons):
    os.makedirs(OUT, exist_ok=True)
    manifest = load_manifest()
    get(f"{FEEDS}/cacher/drivers.json", os.path.join(OUT, "drivers.json"), manifest)
    for season in seasons:
        folder = os.path.join(OUT, str(season))
        listing = os.path.join(folder, "race_list_basic.json")
        os.remove(listing) if os.path.exists(listing) else None      # always the latest list
        get(f"{FEEDS}/cacher/{season}/1/race_list_basic.json", listing, manifest)
        with open(listing, encoding="utf-8") as file:
            races = [race for race in json.load(file) if race["race_type_id"] == 1 and race.get("winner_driver_id")]
        have = {feed: 0 for feed in PER_RACE}
        for race in sorted(races, key=lambda race: race["race_date"]):
            for feed, url in PER_RACE.items():
                path = os.path.join(folder, f"{race['race_id']}_{feed}.json")
                have[feed] += get(url.format(feeds=FEEDS, season=season, race=race["race_id"]), path, manifest)
            save_manifest(manifest)
        print(f"{season}: {len(races)} points races run; " + ", ".join(f"{feed} {count}" for feed, count in have.items()))
    save_manifest(manifest)


if __name__ == "__main__":
    main([int(arg) for arg in sys.argv[1:]] or SEASONS)
