""" Who has won at RS24's real tracks: the track cards' real-life side.

  NASCAR Cup Series: every points race at the track since 2015 (as far back as NASCAR's race
  list feed goes), from cf.nascar.com: the race list of each season, with each race's winner,
  named from NASCAR's driver list. Before 2020 the list names no winner, so it comes from the
  race's comment, checked (see nascar()); a race whose comment can't be trusted is left out
  and counted as missing. The ovals are matched by NASCAR's track id, so Indianapolis
  is the oval, not the road course.
  Formula 1: every championship race at the circuit, from the Jolpica F1 API (api.jolpi.ca),
  the Ergast data's successor. Indianapolis counts the Indy 500s of 1950-60, which were
  rounds of the championship.

The raw responses are kept under data/raw/ (not in the repository); a second run only asks for
what's missing. Writes backend/track_history.json, which the app reads.

  python tools/build_track_history.py
"""

import json
import os
import re
import time
import unicodedata
import urllib.request
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_NASCAR = os.path.join(ROOT, "data", "raw", "nascar")
RAW_F1 = os.path.join(ROOT, "data", "raw", "f1", "circuits")
OUT = os.path.join(ROOT, "backend", "track_history.json")
AGENT = {"User-Agent": "Mozilla/5.0"}
PAUSE = 0.5                       # seconds between requests
NASCAR_SEASONS = range(2015, 2027)
# RS24 track id -> NASCAR's track id, and the Jolpica (Ergast) circuit id
NASCAR_TRACKS = {"daytona": 105, "indianapolis": 123, "bristol": 14, "martinsville": 22, "cota": 214}
F1_CIRCUITS = {"monaco": "monaco", "silverstone": "silverstone", "spa": "spa", "monza": "monza", "suzuka": "suzuka",
               "interlagos": "interlagos", "nurburgring": "nurburgring", "cota": "americas", "singapore": "marina_bay",
               "lasvegas": "vegas", "baku": "baku", "zandvoort": "zandvoort", "indianapolis": "indianapolis",
               "yasmarina": "yas_marina", "bahrain": "bahrain",
               "albertpark": "albert_park", "shanghai": "shanghai", "jeddah": "jeddah", "miami": "miami", "montreal": "villeneuve",
               "barcelona": "catalunya", "redbullring": "red_bull_ring", "hungaroring": "hungaroring", "mexicocity": "rodriguez",
               "lusail": "losail", "imola": "imola"}


TRACK_WORDS = {"daytona": ("Daytona",), "indianapolis": ("Indianapolis", "Brickyard"), "bristol": ("Bristol",),
               "martinsville": ("Martinsville",), "cota": ("Americas", "COTA")}


def plain(name):
    """A name to match on: no accents, punctuation or case."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z ]", "", name.lower()).strip()


def fetch(url, path):
    """A URL's JSON, from the raw copy when there is one."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    time.sleep(PAUSE)
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as response:
        data = json.load(response)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file)
    return data


def nascar():
    with open(os.path.join(RAW_NASCAR, "drivers.json"), encoding="utf-8") as file:
        names = {d["Nascar_Driver_ID"]: d["Full_Name"].strip() for d in json.load(file)["response"]}
    by_nascar_id = {nascar_id: track for track, nascar_id in NASCAR_TRACKS.items()}
    seasons = {season: fetch(f"https://cf.nascar.com/cacher/{season}/1/race_list_basic.json",
                             os.path.join(RAW_NASCAR, str(season), "race_list_basic.json")) for season in NASCAR_SEASONS}
    points = [(season, race) for season, races in seasons.items() for race in races
              if race["race_type_id"] == 1 and race["race_date"][:10] <= time.strftime("%Y-%m-%d")]

    def said(race, track):
        """The winner a race's comment names, if the comment is about this race ("X won the ... at Y")."""
        comment = race.get("race_comments") or ""
        match = re.match(r"\s*(.+?) (?:has )?(?:won|wins)\b", comment)
        here = any(word in comment for word in TRACK_WORDS.get(track, ())) or race["race_name"].lower() in comment.lower()
        return match.group(1).strip() if match and here else None

    # NASCAR's driver list has today's drivers; a retired winner's id gets his name from a race
    # that has both the id and a comment about it (Martin Truex Jr., id 3368)
    for season, race in points:
        winner_id = race.get("winner_driver_id")
        if winner_id and winner_id not in names:
            name = said(race, by_nascar_id.get(race["track_id"]))
            if name:
                names[winner_id] = name
    known = {plain(name): name for name in names.values()}
    missing = Counter()
    out = {track: [] for track in NASCAR_TRACKS}
    for season, race in points:
        track = by_nascar_id.get(race["track_id"])
        if not track:
            continue
        winner = names.get(race.get("winner_driver_id"))
        if not winner:
            # the race lists before 2020 name no winner, and the races' own feeds aren't served:
            # the race's comment does ("Denny Hamlin won the Daytona 500 at Daytona..."), but some
            # comments were copied from another race, so it counts only when it names this track
            # or this race, and the name is a known driver
            winner = known.get(plain(said(race, track) or ""))
            if not winner:
                missing[track] += 1
                continue
        out[track].append({"year": season, "date": race["race_date"][:10], "race": race["race_name"], "winner": winner})
    return {track: {**summary(races, "NASCAR Cup Series", "NASCAR"), "missing": missing[track]} for track, races in out.items() if races}


def f1():
    out = {}
    for track, circuit in F1_CIRCUITS.items():
        races, offset = [], 0
        while True:
            page = fetch(f"https://api.jolpi.ca/ergast/f1/circuits/{circuit}/results/1.json?limit=100&offset={offset}",
                         os.path.join(RAW_F1, f"{circuit}_{offset}.json"))["MRData"]
            for race in page["RaceTable"]["Races"]:
                result = race["Results"][0]
                driver = result["Driver"]
                races.append({"year": int(race["season"]), "date": race["date"], "race": race["raceName"],
                              "winner": f"{driver['givenName']} {driver['familyName']}", "team": result["Constructor"]["name"]})
            offset += 100
            if offset >= int(page["total"]):
                break
        out[track] = summary(races, "Formula 1", "Jolpica F1 API")
    return out


def summary(races, series, source):
    """A series at a track: how many races, since when, the most wins, and every winner, newest first."""
    races = sorted(races, key=lambda race: race["date"], reverse=True)
    wins = Counter(race["winner"] for race in races)
    return {"series": series, "source": source, "races": len(races), "first": races[-1]["year"], "last": races[0]["year"],
            "most_wins": [{"name": name, "wins": count} for name, count in wins.most_common(5)], "winners": races}


def main():
    history = {}
    for series in (nascar(), f1()):
        for track, block in series.items():
            history.setdefault(track, []).append(block)
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=1, ensure_ascii=False)
    for track, blocks in history.items():
        print(track, "; ".join(f"{b['series']} {b['first']}-{b['last']}: {b['races']} races, most wins {b['most_wins'][0]}" for b in blocks))


if __name__ == "__main__":
    main()
