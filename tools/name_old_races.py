"""
Gives every race already in the record a title, as new races get one when they start
(backend/race_names.py), and counts each event's runnings in the order they were run.

A race recorded before races had titles kept its date, track, kind and length but not its
start time or weather, so its title comes from the date and the place alone. Races that have
a title keep it. Safe to run again: it only names what has no name, and recounts the runnings.

    python tools/name_old_races.py                  # data/leaderboard.json, after a dated backup beside it
    python tools/name_old_races.py path/to/file.json
"""

import os
import random
import shutil
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend import leaderboard, race_names
from backend.modes import MODES
from backend.tracks import TRACKS


def name_races(path):
    board = leaderboard.load(path)
    track_ids = {track["short"]: track["id"] for track in TRACKS}
    mode_ids = {mode["name"]: mode_id for mode_id, mode in MODES.items()}
    races = {}                                   # (date, track, kind) -> every driver's and player's line for it
    lines = list(board["drivers"].values()) + list(board.get("players", {}).values())
    for line in lines:
        for entry in line.get("history", []):
            if entry.get("date") and entry.get("track"):
                races.setdefault((entry["date"], entry["track"], entry.get("mode")), []).append(entry)
    events, named = {}, 0
    for (when, track, kind), entries in sorted(races.items(), key=lambda item: item[0][0]):
        title = next((entry["name"] for entry in entries if entry.get("name")), None)
        if not title and track in track_ids and kind in mode_ids:
            laps = next((entry["laps"] for entry in entries if entry.get("laps")), 60)
            # the same dice for the same race, so a second run gives the same title
            dice = random.Random(race_names.steady(when, track, kind))
            title = race_names.title_for(track_ids[track], mode_ids[kind], laps, datetime.fromisoformat(when).date(), rng=dice)
            named += 1
        if not title:
            continue
        key = leaderboard.event_key(track, title)
        events[key] = events.get(key, 0) + 1
        for entry in entries:
            entry["name"], entry["running"] = title, events[key]
    board["events"] = events
    leaderboard.save(board, path)
    return len(races), named, len(events)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else leaderboard.PATH
    if len(sys.argv) == 1:
        backup = target.replace(".json", f".backup-{datetime.now():%Y%m%d-%H%M}.json")
        shutil.copyfile(target, backup)
        print("backup:", backup)
    total, named, events = name_races(target)
    print(f"{total} races in the record, {named} given a title, {events} events")
