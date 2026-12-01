""" Tests for the races' titles: what fits a race, and events that come back """

import random
from datetime import date

from backend import leaderboard, race_names
from backend.modes import MODES
from backend.tracks import TRACKS


def test_there_are_about_five_hundred_titles_and_half_the_sponsors_are_made_up():
    titles = race_names.every_title()
    assert len(set(titles)) >= 500
    assert len(race_names.REAL_SPONSORS) >= 50 and len(race_names.PARODY_SPONSORS) >= 50
    assert abs(len(race_names.REAL_SPONSORS) - len(race_names.PARODY_SPONSORS)) <= 5
    assert not set(race_names.REAL_SPONSORS) & set(race_names.PARODY_SPONSORS)
    picks = [race_names.sponsor_for("track", "mode", index) for index in range(400)]
    made_up = sum(pick in race_names.PARODY_SPONSORS for pick in picks)
    assert 140 <= made_up <= 260                       # half and half, near enough


def test_every_track_gets_a_title_in_every_kind_of_race():
    rng = random.Random(3)
    for mode, details in MODES.items():
        for track in TRACKS:
            if details["tracks"] and track["id"] not in details["tracks"]:
                continue
            for day in (date(2026, 11, 30), date(2027, 7, 4), date(2027, 3, 9)):
                for start, sky in ((11 * 60, "Sunny"), (19 * 60, "Rain"), (23 * 60, "Fog"), (14 * 60, "Snow")):
                    title = race_names.title_for(track["id"], mode, 60, day, start, sky, 70, rng)
                    assert title and "{" not in title, (track["id"], mode, title)
                    if mode == "f1":
                        assert "Grand Prix" in title, title
                    if mode == "endurance":
                        assert any(word in title for word in ("Hours", "Classic", "Marathon", "360", "Le Mans", "Bricks",
                                                              "Challenge", "Trophy", "Mayhem", "Kilometres", "Long One",
                                                              "Sprint")), title


def test_a_title_fits_the_day_the_time_and_the_weather():
    always = lambda low=0.0: type("Dice", (), {"random": lambda self: low, "choice": lambda self, items: items[0]})()
    # a race on Halloween night is named for Halloween: the holiday comes first
    words = race_names.facts(race_names.TRACK_BY_ID["bristol"], "nascar", date(2027, 10, 31), 21 * 60, "Fog", 50)
    assert {"halloween", "night", "fog", "oct", "autumn", "sun", "short", "stock"} <= words
    title = race_names.title_for("bristol", "nascar", 500, date(2027, 10, 31), 21 * 60, "Fog", 50, always())
    assert any(title.endswith(template.format(race="500")) for template in race_names.POOL["halloween"] + race_names.POOL["halloween night"])
    # the Fourth of July is kept in America, and the seasons are the other way round south of the equator
    assert "july4" not in race_names.facts(race_names.TRACK_BY_ID["monza"], "f1", date(2027, 7, 4))
    assert "july4" in race_names.facts(race_names.TRACK_BY_ID["daytona"], "nascar", date(2027, 7, 4))
    assert "winter" in race_names.facts(race_names.TRACK_BY_ID["interlagos"], "f1", date(2027, 7, 10))
    assert {"thanksgiving", "blackfriday", "cybermonday"} == {name for day in (26, 27, 30) for name in race_names.holidays(date(2026, 11, day))}
    assert race_names.holidays(date(2027, 3, 28)) == ["easter"]


def test_an_ordinary_day_gets_the_real_race_there():
    never = type("Dice", (), {"random": lambda self: 0.999, "choice": lambda self, items: items[0]})()
    assert race_names.title_for("monza", "f1", 53, date(2027, 3, 9), 14 * 60, "Cloudy", 70, never) == "Italian Grand Prix"
    assert race_names.title_for("daytona", "nascar", 200, date(2027, 3, 9), 14 * 60, "Cloudy", 70, never) == "Daytona 500"
    assert race_names.title_for("indianapolis", "endurance", 150, date(2027, 3, 9), 15 * 60, "Cloudy", 70, never) == "Battle on the Bricks"
    # and the distance is the title's number: 60 laps of Daytona are 150 miles
    assert race_names.title_for("daytona", "sandbox", 60, date(2027, 3, 9), 14 * 60, "Cloudy", 70, never).endswith(" 150")
    assert race_names.distance(race_names.TRACK_BY_ID["bristol"], 500) == 500        # laps at a short track


def test_an_event_comes_back_and_counts_its_runnings(tmp_path):
    # the same day in the same place draws from the same short list every time
    rng = random.Random(8)
    seen = {race_names.title_for("spa", "sandbox", 60, date(2027, 3, 9), 14 * 60, "Rain", 60, rng) for _ in range(300)}
    assert len(seen) <= 7 * race_names.SHORT_LIST
    path = str(tmp_path / "board.json")
    details = {"track": "Spa", "mode": "Sandbox", "laps": 60, "field": 2, "name": "Rain Dance 400"}
    assert leaderboard.running("Spa", "Rain Dance 400", path) == 1
    leaderboard.record([("Max Verstappen", "Formula 1"), None], path, details)
    leaderboard.record_players([(2, "p1", {"name": "Player One"})], path, details)
    assert leaderboard.running("Spa", "Rain Dance 400", path) == 2
    assert leaderboard.running("Monza", "Rain Dance 400", path) == 1          # the same title elsewhere is another event
    leaderboard.record([("Max Verstappen", "Formula 1")], path, details)
    board = leaderboard.load(path)
    history = board["drivers"]["Max Verstappen"]["history"]
    assert [(entry["name"], entry["running"]) for entry in history] == [("Rain Dance 400", 2), ("Rain Dance 400", 1)]
    assert board["players"]["p1"]["history"][0]["running"] == 1
    races = leaderboard.track_record("Spa", path)["winners"]
    assert {race["name"] for race in races} == {"Rain Dance 400"}
    assert race_names.running_text(1) == "inaugural" and race_names.running_text(22) == "22nd running of the"
