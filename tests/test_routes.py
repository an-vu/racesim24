""" Module to run tests for the Flask routes """

import json
import pytest
import routes
from backend.weather import EFFECTS

PLAYERS = {"player1_name": "Ann", "player2_name": "Bo"}

@pytest.fixture
def client():
    """Fixture that gives a test client with a freshly reset race."""
    routes.restart(routes.race)
    yield routes.app.test_client()
    routes.restart(routes.race)

def start(client):
    """Start a race the same way the setup page does."""
    response = client.post('/initialize_race', json=PLAYERS)
    assert response.status_code == 200

def test_setup_then_home_keeps_the_field(client):
    """Loading the dashboard after setup must not wipe the cars."""
    start(client)
    assert client.get('/home').status_code == 200

    data = client.get('/api/race').get_json()
    assert len(data["cars"]) == 16
    assert {car["name"] for car in data["cars"] if car["ai_or_player"] != 3} == {"Ann", "Bo"}

def test_home_without_race_goes_to_setup(client):
    """The dashboard sends the user to setup when there is no race."""
    response = client.get('/home')
    assert response.status_code == 302
    assert response.headers["Location"].endswith('/')

def test_starting_twice_gives_one_field(client):
    """Pressing START again replaces the race instead of failing."""
    start(client)
    start(client)
    assert len(client.get('/api/race').get_json()["cars"]) == 16

def test_blank_names_get_legend_names(client):
    """A blank player name gets a name mixed from the legends' first and last names."""
    from backend.names import FIRST_NAMES, LAST_NAMES

    response = client.post('/initialize_race', json={"player1_name": "Ann", "player2_name": " "})
    assert response.status_code == 200
    players = [car for car in routes.race.cars if car.ai_or_player != 3]
    assert players[0].name == "Ann"
    generated = players[1].name
    assert any(generated == f"{first} {last}" for first in FIRST_NAMES for last in LAST_NAMES)

def test_bots_are_the_real_drivers(client):
    """The 14 AI cars race under real drivers' names and numbers: a draw from the 2026 Cup regulars in NASCAR,
    Formula 1 drivers in Formula 1, and a mix of the 2024 Cup field and Formula 1 in Sandbox."""
    from backend.cup import ROSTER
    from backend.names import F1_DRIVERS, REAL_DRIVERS

    def field(mode):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": mode}).status_code == 200
        assert len({car.number for car in routes.race.cars}) == 16 == len({car.name for car in routes.race.cars})
        return {car.number: car.name for car in routes.race.cars if car.ai_or_player == 3}

    cup = field("nascar")
    assert len(cup) == 14 and set(cup.values()) <= set(ROSTER) and len(ROSTER) == 38
    assert all(ROSTER[name]["number"] == number for number, name in cup.items()) and not {2, 3} & set(cup)
    from backend import f1sim
    grand_prix = field("f1")
    assert len(grand_prix) == 14 and set(grand_prix.values()) <= set(f1sim.ROSTER) and len(f1sim.ROSTER) == 22
    assert all(f1sim.ROSTER[name]["number"] == number for number, name in grand_prix.items()) and not {2, 3} & set(grand_prix)
    assert f1sim.ROSTER["Max Verstappen"]["number"] == 3 and f1sim.ROSTER["Lewis Hamilton"]["team"] == "Ferrari"

    # Sandbox mixes the two, and now and then a driver or two from the films joins in (never in the real modes)
    from backend.drivers import FICTIONAL, flag_and_age, headline
    assert not set(FICTIONAL) & (set(cup.values()) | set(grand_prix.values()))
    everyone = set(REAL_DRIVERS.values()) | set(F1_DRIVERS.values())
    seen, guests = set(), []
    for _ in range(80):
        mixed = field("sandbox")
        made_up = set(mixed.values()) & set(FICTIONAL)
        assert len(mixed) == 14 and set(mixed.values()) <= everyone | set(FICTIONAL) and not {2, 3} & set(mixed)
        assert len(made_up) <= 2 and all(mixed[FICTIONAL[name]["number"]] == name for name in made_up)
        seen |= set(mixed.values())
        guests.append(len(made_up))
    assert everyone <= seen, "over a few races every real driver from both series turns up"
    assert 0 < sum(1 for count in guests if count) < 80, "the made-up drivers come and go"
    assert flag_and_age("Dominic Toretto") == ("🇺🇸", 46) and "quarter mile" in headline("Dominic Toretto")

def test_race_control_uses_surnames():
    """Race control writes a car by its number and the driver's surname, without a Jr. on the end."""
    from types import SimpleNamespace
    from backend.names import surname
    from backend.race import Race

    assert surname("Martin Truex Jr.") == "Truex" and surname("John Hunter Nemechek") == "Nemechek"
    assert surname("Lara Hunt") == "Hunt" and surname("Senna") == "Senna" and surname("Jr.") == "Jr."
    assert Race.tag(SimpleNamespace(number=19, name="Martin Truex Jr.")) == "CAR 19 (TRUEX)"

def test_advance_one_lap(client):
    """A plain POST advances exactly one lap."""
    start(client)
    data = client.post('/api/race/lap').get_json()
    assert data["lap"] == 2
    assert data["laps_run"] == 1

def test_advance_many_laps(client):
    """The laps field advances several laps in one request."""
    start(client)
    data = client.post('/api/race/lap', json={"laps": 10}).get_json()
    assert data["lap"] == 11
    assert data["laps_run"] == 10

def test_race_stops_after_final_lap(client):
    """The race cannot run past its lap count."""
    start(client)
    lap_count = routes.race.lap_count

    data = client.post('/api/race/lap', json={"laps": lap_count + 50}).get_json()
    assert data["laps_run"] == lap_count
    assert data["finished"] is True

    data = client.post('/api/race/lap').get_json()
    assert data["laps_run"] == 0
    assert routes.race.lap == lap_count + 1

def test_advance_without_race(client):
    """Advancing before setup is refused."""
    assert client.post('/api/race/lap').status_code == 409

def test_bad_lap_count(client):
    """A lap count that is not a positive whole number is refused."""
    start(client)
    assert client.post('/api/race/lap', json={"laps": "lots"}).status_code == 400
    assert client.post('/api/race/lap', json={"laps": 0}).status_code == 400

def test_pit_stop_route(client):
    """Players can pit their own cars, but not AI cars or missing cars."""
    start(client)
    client.post('/api/race/lap', json={"laps": 5})

    assert client.post('/api/race/pit', json={"number": 2}).status_code == 200
    car = next(car for car in routes.race.cars if car.number == 2)
    assert car.tire_life == 100
    assert car.fuel_level == 100

    assert client.post('/api/race/pit', json={"number": 11}).status_code == 404
    assert client.post('/api/race/pit', json={}).status_code == 400

def test_strategy_route(client):
    """Players can set a push level from 1 to 5 on their own cars."""
    start(client)

    assert client.post('/api/race/strategy', json={"number": 3, "push_level": 5}).status_code == 200
    car = next(car for car in routes.race.cars if car.number == 3)
    assert car.push_tire == 5

    assert client.post('/api/race/strategy', json={"number": 3, "push_level": 9}).status_code == 400
    assert client.post('/api/race/strategy', json={"number": 3}).status_code == 400
    assert client.post('/api/race/strategy', json={"number": 11, "push_level": 2}).status_code == 404

def test_pages(client):
    """Every page renders, and removed or unknown pages give the 404 page."""
    assert client.get('/').status_code == 200
    assert client.get('/end').status_code == 200
    assert client.get('/favicon.ico').status_code == 200
    assert client.get('/about').status_code == 404

def test_race_feed(client):
    """The race state carries the race feed, starting with the green flag and logging player pit stops."""
    start(client)
    client.post('/api/race/pit', json={"number": 2})

    events = client.get('/api/race').get_json()["events"]
    assert next(event for event in events if event["lap"] >= 1)["text"] == "Green flag"   # after the calls from the grid
    pitted = next(event for event in events if event["text"] == "Ann pitted")
    assert {key: pitted[key] for key in ("lap", "kind", "car", "player")} == {"lap": 1, "kind": "pit", "car": 2, "player": True}
    ann = next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == 2)
    assert ann["stops"] == 1

def test_race_has_track_and_weather(client):
    """Every race is set at a track, with race-day weather."""
    start(client)
    track = client.get('/api/race').get_json()["track"]

    assert track["name"] and track["location"] and track["outline"].startswith("M")
    assert track["series"] and track["direction"] in {"with", "against"}
    weather = track["weather"]
    assert weather["condition"] in EFFECTS
    assert weather["low"] < weather["temperature"] <= weather["high"]
    assert weather["surface"] == EFFECTS[weather["condition"]].surface
    assert {"pace", "wear", "crash", "extreme"} <= set(weather)

    client.post('/api/race/reset')
    assert client.get('/api/race').get_json()["track"] is None

def test_extreme_weather_is_announced(client, monkeypatch):
    """A race in extreme weather starts with a warning in the race feed."""
    import backend.weather as weather
    monkeypatch.setattr(weather, "EVERYDAY", [])
    client.post('/initialize_race', json={**PLAYERS, "track": "lofoten"})
    data = client.get('/api/race').get_json()
    condition = data["track"]["weather"]["condition"]
    assert condition in weather.EXTREME
    warnings = [event for event in data["events"] if event["kind"] == "weather"]
    assert len(warnings) == 1 and warnings[0]["text"].startswith(f"{condition} warning")

def test_players_can_pick_the_track(client):
    """The setup page can choose the track; "random" or nothing picks one at random."""
    for track_id in ("daytona", "martinsville"):
        response = client.post('/initialize_race', json={**PLAYERS, "track": track_id})
        assert response.status_code == 200
        assert client.get('/api/race').get_json()["track"]["id"] == track_id

    assert client.post('/initialize_race', json={**PLAYERS, "track": "random"}).status_code == 200
    assert client.post('/initialize_race', json={**PLAYERS, "track": "rainbow-road"}).status_code == 400

def test_setup_page_lists_tracks(client):
    """The setup page offers every track."""
    page = client.get('/').get_data(as_text=True)
    for name in ("Daytona", "Indianapolis", "Bristol", "Martinsville", "Monaco", "Spa", "Suzuka", "Nürburgring"):
        assert name in page

def test_setup_page_shows_race_modes(client):
    """The setup page offers the four race modes, starting on Sandbox."""
    page = client.get('/').get_data(as_text=True)
    for name in ("Sandbox", "NASCAR", "Formula 1", "Endurance"):
        assert f">{name}</button>" in page
    assert page.count('class="mode-option"') == 4 and page.count('aria-checked="true" data-mode="sandbox"') == 1
    # and the gear after them opens the settings (Auto-pit and Auto-strategy are two switches in the race's dock, for both cars)
    assert 'id="settings-button"' in page and 'data-setting="sandboxLaps"' in page and 'data-setting="autoPit"' not in page
    start(client)
    race_page = client.get('/home').get_data(as_text=True)
    assert race_page.count('role="switch"') == 2 and 'id="dock-autostrategy"' in race_page and 'id="dock-autopit"' in race_page

def test_about_shows_version(client):
    """About (in Settings on the home screen) and the title there show the build from the VERSION file, matching the release tag."""
    start(client)
    build = routes.short_build(routes.read_version())
    assert build and routes.read_version().endswith(build)
    home = client.get('/').get_data(as_text=True)
    assert home.count(build) >= 2 and f"{build} · RS24 is" in home and "<b>About</b>" in home
    assert "about-panel" not in client.get('/home').get_data(as_text=True), "the race page keeps only the race's own actions"

def test_short_build():
    """The build is the release name, x26.MMDD.HHMM (an older name without its "rs24" or "racesim24"); anything else shows no build."""
    assert routes.short_build("x26.1130.0224") == "x26.1130.0224"
    assert routes.short_build("rs24x26.1128.0607.12") == "x26.1128.0607.12"
    assert routes.short_build("racesim24x26.1128.004512") == "x26.1128.004512"
    assert routes.short_build("dev") == ""

def test_race_state_has_timing(client):
    """The race state carries lap times, the fastest lap, and the flag for the pit wall."""
    start(client)
    data = client.get('/api/race').get_json()
    assert data["fastest_lap"] is None and data["flag"] == "green"
    assert data["cars"][0]["last_lap"] is None

    client.post('/api/race/lap', json={"laps": 3})
    data = client.get('/api/race').get_json()
    assert data["fastest_lap"]["time"] > 0
    assert all(car["last_lap"] > 0 and car["best_lap"] <= car["last_lap"] for car in data["cars"])

def test_auto_strategy_route(client):
    """Auto-strategy can be switched on for both player cars or for one."""
    start(client)
    assert client.post('/api/race/auto_strategy', json={"enabled": True}).status_code == 200
    players = [car for car in client.get('/api/race').get_json()["cars"] if car["ai_or_player"] != 3]
    assert all(car["auto_strategy"] for car in players)

    assert client.post('/api/race/auto_strategy', json={"enabled": False, "number": 3}).status_code == 200
    by_number = {car["number"]: car for car in client.get('/api/race').get_json()["cars"]}
    assert by_number[2]["auto_strategy"] and not by_number[3]["auto_strategy"]

    assert client.post('/api/race/auto_strategy', json={"enabled": "yes"}).status_code == 400
    assert client.post('/api/race/auto_strategy', json={"enabled": True, "number": 11}).status_code == 404

def test_images_are_cached_but_code_is_not(client):
    """Images can be kept for a week; CSS and JavaScript are checked every load."""
    image = client.get('/static/images/tracks/thumbs/monza.jpg')
    assert image.status_code == 200 and "max-age=604800" in image.headers.get("Cache-Control", "")
    script = client.get('/static/js/main.js')
    assert "max-age=604800" not in script.headers.get("Cache-Control", "")
    image.close()
    script.close()

def test_race_trace_records_every_lap(client):
    """The race trace has the grid (lap 0) and every lap run, and can send only the new laps."""
    start(client)
    client.post('/api/race/lap', json={"laps": 5})
    trace = client.get('/api/race/trace').get_json()
    assert [entry["lap"] for entry in trace["laps"]] == [0, 1, 2, 3, 4, 5]
    assert trace["lap_count"] == 60        # a Sandbox race, when nothing else is asked for
    latest = trace["laps"][-1]["gaps"]
    running = sum(1 for car in client.get('/api/race').get_json()["cars"] if not car.get("out"))
    assert len(latest) == running >= 12 and min(latest.values()) == 0, "every car still running (now and then one is out early)"
    assert trace["laps"][-1]["leader"] > trace["laps"][1]["leader"] > 0
    assert all(gap >= 0 for gap in latest.values())

    newer = client.get('/api/race/trace?since=3').get_json()
    assert [entry["lap"] for entry in newer["laps"]] == [4, 5]
    assert client.get('/api/race/trace?since=x').status_code == 400

    client.post('/api/race/reset')
    assert client.get('/api/race/trace').get_json()["laps"] == []

def test_sector_times(client):
    """Each lap splits into three sectors that add up to the lap, with personal and race bests."""
    start(client)
    assert client.get('/api/race').get_json()["best_sectors"] == [None, None, None]
    client.post('/api/race/lap', json={"laps": 6})
    data = client.get('/api/race').get_json()
    for car in data["cars"]:
        assert len(car["sectors"]) == 3 and all(time > 0 for time in car["sectors"])
        assert sum(car["sectors"]) == pytest.approx(car["last_lap"], abs=0.002)
        assert all(best <= time + 1e-9 for best, time in zip(car["best_sectors"], car["sectors"]))
    for i, best in enumerate(data["best_sectors"]):
        assert best["time"] == min(car["best_sectors"][i] for car in data["cars"])
        holder = next(car for car in data["cars"] if car["number"] == best["number"])
        assert holder["best_sectors"][i] == best["time"]

def test_tire_age_counts_laps_on_the_tires(client):
    """Each car counts the laps on its current tires, starting over at a pit stop."""
    start(client)
    client.post('/api/race/lap', json={"laps": 4})
    ann = next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == 2)
    assert ann["tire_age"] == 4
    client.post('/api/race/pit', json={"number": 2})
    client.post('/api/race/lap', json={"laps": 1})
    ann = next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == 2)
    assert ann["tire_age"] == 1

def test_modes_set_the_race_length(client):
    """NASCAR and Formula 1 run the real race's laps at the track; Sandbox runs the length that was picked (60 unless
    told otherwise); Random stays in the mode."""
    from backend.modes import MODES, lap_length, lap_seconds, race_laps, setup_modes
    from backend.tracks import TRACK_BY_ID, TRACKS

    def laps(mode, track):
        assert client.post('/initialize_race', json={**PLAYERS, "track": track, "mode": mode}).status_code == 200
        race = client.get('/api/race').get_json()
        return race["mode"], race["track"]["id"], race["lap_count"]

    assert laps("f1", "monza") == ("f1", "monza", 53) and laps("f1", "monaco")[2] == 78
    assert laps("nascar", "daytona")[2] == 200 and laps("nascar", "bristol")[2] == 500
    assert laps("sandbox", "monza")[2] == 60
    # Endurance runs six hours: as many laps as fit at the track's endurance pace
    assert laps("endurance", "spa")[2] == round(6 * 3600 / lap_seconds("endurance", TRACK_BY_ID["spa"])) == 171
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza"}).status_code == 200      # no mode: Sandbox
    assert client.get('/api/race').get_json()["lap_count"] == 60
    # Sandbox runs as long as it's asked to, within reason; the real modes don't take requests
    for asked, runs in ((30, 30), (267, 267), (100, 100), (5, 60), (9000, 60), ("lots", 60)):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "laps": asked}).status_code == 200
        assert client.get('/api/race').get_json()["lap_count"] == runs
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1", "laps": 30}).status_code == 200
    assert client.get('/api/race').get_json()["lap_count"] == 53
    for _ in range(12):
        assert laps("nascar", "random")[1] in MODES["nascar"]["tracks"]
    assert client.post('/initialize_race', json={**PLAYERS, "mode": "karts"}).status_code == 400

    # a track with no real race of that kind gets the distance: 400 miles, or the first lap past 305 km
    assert race_laps("nascar", TRACK_BY_ID["dunesea"]) == 119 and race_laps("f1", TRACK_BY_ID["shuto"]) == 42
    assert lap_length("nascar", TRACK_BY_ID["daytona"]) == "2.5 mi" and lap_length("f1", TRACK_BY_ID["monza"]) == "5.793 km"
    assert lap_length("sandbox", TRACK_BY_ID["bristol"]) == "0.533 mi" and lap_length("sandbox", TRACK_BY_ID["spa"]) == "7.004 km"
    page = setup_modes(TRACKS)
    assert page["f1"]["at"]["monza"] == {"laps": 53, "length": "5.793 km"} and len(page["sandbox"]["at"]) == len(TRACKS)
    assert set(page["nascar"]["at"]) == set(MODES["nascar"]["tracks"])


def test_drivers_have_real_profiles(client):
    """Every 2026 Cup regular has his 2026 season from the data (no championship place: the data doesn't hold
    the final standings), and every Formula 1 driver who started a 2026 Grand Prix his 2026 season, with his
    place in the standings; a driver who didn't race in 2026 keeps his 2024 season. The race passes each one's
    headline to the page."""
    from backend.cup import ROSTER
    from backend.drivers import PROFILES, headline
    from backend.f1sim import MODEL as F1
    from backend.names import F1_DRIVERS, REAL_DRIVERS

    older = set(REAL_DRIVERS.values()) | set(F1_DRIVERS.values())
    assert set(PROFILES) == older | set(ROSTER) | set(F1["profiles"]) and len(set(ROSTER) - older) == 25
    assert set(F1_DRIVERS.values()) <= set(F1["profiles"]) and len(F1["profiles"]) == 25
    for name, profile in PROFILES.items():
        if name in F1["profiles"]:
            assert profile["season"] == 2026 and profile["team"] and profile["born"] and 1 <= profile["rank"] <= 25, name
            assert profile["starts"] >= 1 and profile["podiums"] >= profile["wins"] >= 0, name
        elif name in ROSTER:
            assert profile["season"] == 2026 and profile["team"] and profile["starts"] >= 10 and profile["rank"] is None, name
            assert 1 <= profile["avg_finish"] <= 40 and profile["number"] == ROSTER[name]["number"], name
        else:
            assert name in older and profile["season"] == 2024 and profile["team"] and profile["born"], name
            assert profile["starts"] >= 20 and 1 <= profile["avg_finish"] <= 40 and profile["rank"] >= 1, name
    # a few things that are a matter of record
    max_v, larson, logano = PROFILES["Max Verstappen"], PROFILES["Kyle Larson"], PROFILES["Joey Logano"]
    assert (max_v["rank"], max_v["wins"], max_v["points"], max_v["number"], max_v["team"]) == (2, 4, 316.0, 3, "Red Bull")
    assert (PROFILES["Andrea Kimi Antonelli"]["rank"], PROFILES["Lewis Hamilton"]["team"]) == (1, "Ferrari")
    assert (larson["wins"], larson["laps_led"], larson["team"], larson["hometown"]) == (3, 1238, "Hendrick Motorsports", "Elk Grove, California")
    assert (logano["season"], PROFILES["Martin Truex Jr."]["season"], PROFILES["Lewis Hamilton"]["number"]) == (2026, 2024, 44)
    assert "4 wins" in headline("Max Verstappen") and "1,238 laps led" in headline("Kyle Larson") and headline("Ann") is None

    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    cars = client.get('/api/race').get_json()["cars"]
    assert all((car["about"] is None) == (car["ai_or_player"] != 3) for car in cars)
    # the numbers on the cars are the ones in the profiles
    assert all(car["number"] == PROFILES[car["name"]]["number"] for car in cars if car["ai_or_player"] == 3)

def test_players_bring_a_number_a_flag_and_an_age(client):
    """Each player races under the car number, flag and age picked on the setup page; a number that's taken falls back."""
    from backend.drivers import REAL_NUMBERS

    def cars(**extra):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1", **extra}).status_code == 200
        return {car["ai_or_player"]: car for car in client.get('/api/race').get_json()["cars"] if car["ai_or_player"] != 3}

    mine = cars(player1_number=77, player1_flag="🇧🇷", player1_age=24, player2_number=8, player2_flag="🇯🇵", player2_age=31)
    assert (mine[1]["number"], mine[1]["flag"], mine[1]["age"]) == (77, "🇧🇷", 24)
    assert (mine[2]["number"], mine[2]["flag"], mine[2]["age"]) == (8, "🇯🇵", 31)
    page = client.get('/home').get_data(as_text=True)
    assert 'data-car="77"' in page and '>77</span>' in page and 'data-car="8"' in page

    # a real driver's number, the other player's number, or nonsense: the player gets a free number instead
    mine = cars(player1_number=44, player2_number=44, player1_flag="hello", player1_age=7)
    numbers = {mine[1]["number"], mine[2]["number"]}
    assert len(numbers) == 2 and not numbers & REAL_NUMBERS and mine[1]["flag"] is None and mine[1]["age"] is None
    all_numbers = [car["number"] for car in client.get('/api/race').get_json()["cars"]]
    assert len(all_numbers) == len(set(all_numbers)) == 16
    assert (cars()[1]["number"], cars()[2]["number"]) == (2, 3)          # nothing said: 2 and 3, as before

    # the real drivers carry their own flags and ages (in the season their figures are from)
    from backend.drivers import flag_and_age
    field = [car for car in client.get('/api/race').get_json()["cars"] if car["ai_or_player"] == 3]
    assert all((car["flag"], car["age"]) == flag_and_age(car["name"]) and car["flag"] for car in field)
    assert flag_and_age("Max Verstappen") == ("🇳🇱", 29) and flag_and_age("Alexander Albon")[0] == "🇹🇭"
    assert flag_and_age("Andrea Kimi Antonelli")[0] == "🇮🇹" and flag_and_age("Lewis Hamilton")[0] == "🇬🇧"


def test_leaderboard_remembers_finished_races(client, leaderboard_file):
    """Each finished race is added to the leaderboard once: every real driver's place, best average first."""
    from backend.leaderboard import POINTS, points_for
    empty = client.get('/api/leaderboard').get_json()
    assert empty["races"] == 0 and empty["drivers"] == [] and empty["points"] == list(POINTS)
    assert points_for(1) == 25 and points_for(12) == 1 and points_for(13) == points_for(16) == points_for(40) == 0

    def run(mode):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": mode, "laps": 30}).status_code == 200
        client.post('/api/race/lap', json={"laps": 10})
        assert client.get('/api/leaderboard').get_json()["races"] == before          # not until it's over
        client.post('/api/race/lap', json={"laps": 500})
        client.post('/api/race/lap', json={"laps": 1})                                 # asking again adds nothing
        return client.get('/api/race').get_json()["cars"]

    before = 0
    first = run("f1")
    board = client.get('/api/leaderboard').get_json()
    assert board["races"] == 1 and len(board["drivers"]) == 14
    places = {car["name"]: place for place, car in enumerate(first, start=1)}
    for driver in board["drivers"]:
        assert driver["series"] == "Formula 1" and driver["races"] == 1 and driver["flag"]
        assert driver["average"] == driver["best"] == places[driver["name"]], "a driver keeps the place they really finished in"
        assert driver["wins"] == (places[driver["name"]] == 1) and driver["podiums"] == (places[driver["name"]] <= 3)
        # one race in: the points are the place's points, and so is the number to beat
        assert driver["points"] == driver["per_race"] == points_for(places[driver["name"]])
    scores = [driver["per_race"] for driver in board["drivers"]]
    assert scores == sorted(scores, reverse=True) and scores[0] >= 18, "most points a race first"
    assert not {"Ann", "Bo"} & {driver["name"] for driver in board["drivers"]}, "the players aren't on it"

    assert all(driver["moved"] is None for driver in board["drivers"]), "everyone is new after the first race"
    order_then = [driver["name"] for driver in board["drivers"]]

    before = 1
    run("nascar")
    board = client.get('/api/leaderboard').get_json()
    assert board["races"] == 2 and len(board["drivers"]) == 28
    # who moved: the Formula 1 drivers against where they stood a race ago, and the Cup drivers are new
    for rank, driver in enumerate(board["drivers"], start=1):
        if driver["series"] == "Formula 1":
            assert driver["moved"] == order_then.index(driver["name"]) + 1 - rank
        else:
            assert driver["moved"] is None
    assert {driver["series"] for driver in board["drivers"]} == {"Formula 1", "NASCAR Cup Series"}
    import json
    kept = json.load(open(leaderboard_file, encoding="utf-8"))
    assert kept["races"] == 2 and all(len(line["finishes"]) == line["races"] for line in kept["drivers"].values())
    # the race's other figures are kept too: laps led, the fastest lap, places gained
    assert sum(line["led"] for line in kept["drivers"].values()) > 0
    assert sum(line["fastest"] for line in kept["drivers"].values()) <= 2
    # and the all-time awards come from them: an MVP always, the rest when there's someone for them
    titles = [award["title"] for award in board["awards"]]
    assert titles[0] == "All-time MVP" and "Iron Man" in titles and "Lap Leader" in titles
    assert all(award["who"] and award["detail"] and "flag" in award for award in board["awards"])

    # a record from before there were points still loads, scored from what was kept: a win as a win, the
    # other podium as a second or third, and the rest at the average of the places left over
    old = {"races": 2, "drivers": {
        "Kyle Larson": {"races": 3, "wins": 1, "podiums": 2, "places": 9, "best": 1, "series": "NASCAR Cup Series"},
        "Ty Gibbs": {"races": 3, "wins": 0, "podiums": 0, "places": 9, "best": 2, "series": "NASCAR Cup Series"}}}
    json.dump(old, open(leaderboard_file, "w", encoding="utf-8"))
    larson, gibbs = client.get('/api/leaderboard').get_json()["drivers"]
    assert (larson["name"], larson["average"], larson["points"], larson["per_race"]) == ("Kyle Larson", 3.0, 50.5, 16.8)   # 25 + 16.5 + 9 (5.5th)
    assert (gibbs["average"], gibbs["points"]) == (3.0, 36.0), "the same average without the win is worth less"

def test_stats_have_the_grid_and_laps_led(client):
    """For the Stats tab: every car knows where it started, and the laps led add up to the laps run."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "laps": 30}).status_code == 200
    cars = client.get('/api/race').get_json()["cars"]
    assert sorted(car["grid"] for car in cars) == list(range(1, 17)) and all(car["laps_led"] == 0 for car in cars)
    client.post('/api/race/lap', json={"laps": 12})
    cars = client.get('/api/race').get_json()["cars"]
    assert sum(car["laps_led"] for car in cars) == 12 and cars[0]["laps_led"] >= 1
    assert sorted(car["grid"] for car in cars) == list(range(1, 17)), "the grid doesn't change once the race is on"

def test_the_feed_keeps_coming_after_the_flag(client):
    """A finished screen left open keeps getting reactions: one at a time, none said twice, answers naming
    who they answer, until there is nothing left to say."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "laps": 30}).status_code == 200
    assert client.post('/api/race/reaction').status_code == 409, "not while the race is on"
    client.post('/api/race/lap', json={"laps": 30})
    story = client.get('/api/race').get_json()["aftermath"]
    said = {item["text"] for item in story}
    more = []
    for _ in range(600):
        answer = client.post('/api/race/reaction').get_json()
        if not answer["item"]:
            break
        more.append(answer["item"])
        assert answer["count"] == len(story) + len(more)
    assert len(more) > 100, "there's a lot to say"
    texts = [item["text"] for item in more]
    assert len(texts) == len(set(texts)) and not said & set(texts), "nothing is said twice"
    assert all("{" not in text for text in texts)
    handles = {item["handle"] for item in story + more if item.get("handle")}
    replies = [item for item in more if item.get("reply_to")]
    assert len(replies) > 10 and all(item["reply_to"] in handles and item["text"].startswith("@" + item["reply_to"]) and item["handle"] != item["reply_to"] for item in replies)
    assert {item["kind"] for item in more} == {"social", "booth"}
    assert more[-1] != more[0] and client.post('/api/race/reaction').get_json()["item"] is None
    assert client.get('/api/race').get_json()["aftermath"] == story + more, "what came in is kept"


def test_the_api_gives_real_lap_times(client):
    """Every time the API gives is in the track's real seconds: a lap of Monza is about 83, of Bristol about 15.6."""
    for mode, track, lap in (("f1", "monza", 83.0), ("nascar", "bristol", 15.6), ("sandbox", "spa", 108.0)):
        assert client.post('/initialize_race', json={**PLAYERS, "track": track, "mode": mode}).status_code == 200
        client.post('/api/race/lap', json={"laps": 3})
        race = client.get('/api/race').get_json()
        assert race["lap_time"] == pytest.approx(lap) and race["scale"] == pytest.approx(lap / 30.5)
        for car in race["cars"]:
            assert 0.9 * lap < car["best_lap"] < 1.6 * lap
            assert sum(car["sectors"]) == pytest.approx(car["last_lap"], abs=0.01)   # sectors are kept to thousandths
        assert 0.9 * lap < race["fastest_lap"]["time"] < 1.6 * lap
        # each mode's real pit loss (a Grand Prix's, measured at the circuit), less behind the safety car
        loss = {"f1": routes.f1sim.MODEL["pit_loss_s"].get(track), "nascar": 36, "sandbox": 30}[mode]
        assert race["pit_loss"] == round(loss * (0.6 if race["flag"] == "sc" else 1))
        trace = client.get('/api/race/trace').get_json()["laps"]
        leader = min(race["cars"], key=lambda car: car["total_race_time"])
        assert trace[-1]["leader"] == pytest.approx(leader["total_race_time"], abs=0.05)   # the trace keeps hundredths


def test_formula_one_has_compounds_and_no_refuelling(client):
    """Formula 1: a stop is for tires only, the tank lasts the race, the players pick compounds (on the grid, the ones they
    start on), and a dry race needs two of them: a car that runs one only is penalised at the flag. No AI ever is."""
    def player(number):
        return next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == number)

    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    routes.race.maybe_crash = lambda *args, **kwargs: None     # no retirements: the players' cars are pitted below
    race = client.get('/api/race').get_json()
    assert race["rules"]["refuel"] is False and race["rules"]["compounds"] is True
    assert race["rules"]["compound_rule"] == (race["track"]["weather"]["surface"] in ("Dry", "Scorching"))   # off in the wet
    routes.race.wet_seen = False
    assert {car["compound"] for car in race["cars"]} <= {"S", "M", "H"} and player(2)["compound"] == "M"
    # on the grid the switch changes the tires the car starts on
    assert client.post('/api/race/tires', json={"number": 2, "compound": "S"}).status_code == 200
    assert player(2)["compound"] == "S" and player(2)["compounds_used"] == ["S"]
    assert client.post('/api/race/tires', json={"number": 2, "compound": "X"}).status_code == 400
    client.post('/api/race/lap', json={"laps": 10})
    fuel = player(2)["fuel_level"]
    assert client.post('/api/race/tires', json={"number": 2, "compound": "H"}).status_code == 200
    assert player(2)["next_compound"] == "H" and player(2)["compound"] == "S"
    client.post('/api/race/pit', json={"number": 2})
    car = player(2)
    assert car["compound"] == "H" and car["compounds_used"] == ["S", "H"] and not car["needs_compound"]
    routes.race.wet_seen = False
    assert car["fuel_level"] == fuel and car["tire_life"] == 100, "new tires, no fuel"
    # a pit stop with nobody picking: the team fits what keeps to the rule
    client.post('/api/race/pit', json={"number": 3})
    assert player(3)["compound"] != "M" and not player(3)["needs_compound"]

    routes.race.wet_seen = False
    client.post('/api/race/lap', json={"laps": 60})
    race = client.get('/api/race').get_json()
    assert race["finished"]
    assert all(car["fuel_level"] > 0 for car in race["cars"]), "the tank lasts the race"
    penalised = [event for event in race["events"] if event.get("compound")]
    assert all(event["car"] in (2, 3) or not event["player"] for event in penalised) and not any(
        car["compound_penalty"] for car in race["cars"] if car["ai_or_player"] == 3)


def test_one_compound_only_is_penalised(client):
    """A car that ran one compound in a dry race gets a penalty at the flag, the size of a forced stop's."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monaco", "mode": "f1"}).status_code == 200
    race = routes.race
    car = next(car for car in race.cars if car.number == 2)
    car.pit_stop("M")                       # a stop, but on the same compound
    race.wet_seen = False
    race.lap = race.lap_count
    before = car.total_race_time
    race.check_compounds(race.lap)
    assert car.total_race_time == pytest.approx(before + race.penalty_time) and car.compound_penalty
    assert round(race.real(race.penalty_time)) == 44
    # in a race that has been wet, the rule is off
    other = next(car for car in race.cars if car.number == 3)
    race.wet_seen = True
    assert not race.needs_compound(other)


def test_modes_set_pit_loss_tires_and_fuel(client):
    """Each mode's pit loss is real seconds; Cup cars run out of fuel by distance, so a Daytona tank is far fewer laps
    than a Bristol one; Sandbox keeps the engine's own tires and fuel."""
    from backend.modes import rules, lap_seconds, race_laps
    from backend.tracks import TRACK_BY_ID

    def of(mode, track):
        track = TRACK_BY_ID[track]
        return rules(mode, track, race_laps(mode, track), lap_seconds(mode, track) / 30.5), track

    daytona, _ = of("nascar", "daytona")
    bristol, _ = of("nascar", "bristol")
    assert 100 / daytona["fuel_per_lap"] < 40 < 120 < 100 / bristol["fuel_per_lap"]
    assert daytona["refuel"] and not daytona["compounds"]
    sandbox, _ = of("sandbox", "monza")
    assert sandbox["tire_factor"] == 1.0 and sandbox["fuel_per_lap"] == 1.6
    monza, track = of("f1", "monza")
    assert not monza["refuel"] and monza["compounds"] and monza["fuel_per_lap"] * 53 < 100
    # Formula 1 at a circuit it hasn't raced since 2021 (or never): the field's measured loss
    for mode, loss in (("f1", round(routes.f1sim.MODEL["pit_loss_field_s"])), ("nascar", 36), ("sandbox", 30)):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "daytona", "mode": mode}).status_code == 200
        assert client.get('/api/race').get_json()["pit_loss"] == loss


def test_nascar_runs_in_stages(client):
    """A Cup race at Daytona has stages ending on laps 65 and 130: the top ten score 10 points down to 1, race control
    names the winner, and the field goes under caution. Other modes have no stages."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "daytona", "mode": "nascar"}).status_code == 200
    race = client.get('/api/race').get_json()
    assert race["stages"]["ends"] == [65, 130] and race["stages"]["now"] == 1 and race["stages"]["ends_on"] == 65
    client.post('/api/race/lap', json={"laps": 65})
    race = client.get('/api/race').get_json()
    assert race["stages"]["now"] == 2 and race["stages"]["winners"][0]["stage"] == 1
    scorers = min(10, sum(1 for car in race["cars"] if not car["out"]))     # (fewer than ten, if that few are still running)
    assert sorted((car["stage_points"] for car in race["cars"]), reverse=True) == list(range(10, 10 - scorers, -1)) + [0] * (16 - scorers)
    winner = race["stages"]["winners"][0]["number"]
    assert next(car for car in race["cars"] if car["number"] == winner)["stage_points"] == 10
    notices = [event["text"] for event in race["events"] if event["kind"] == "control" and event["lap"] == 65]
    assert any(text.startswith("END OF STAGE 1") for text in notices) and race["flag"] == "sc"
    client.post('/api/race/lap', json={"laps": 200})
    race = client.get('/api/race').get_json()
    # two stages of 10 points down to 1: 110 in all, or less when fewer than ten cars were still running at a stage's end
    scored = sum(car["stage_points"] for car in race["cars"])
    running = sum(1 for car in race["cars"] if not car["out"])
    stage = lambda scorers: sum(range(11 - scorers, 11))
    assert [stage["stage"] for stage in race["stages"]["winners"]] == [1, 2]
    assert scored == 110 if running >= 10 else scored in {stage(first) + stage(second) for first in range(1, 11) for second in range(1, first + 1)}
    for mode in ("f1", "sandbox", "endurance"):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "daytona", "mode": mode}).status_code == 200
        assert client.get('/api/race').get_json()["stages"] is None


def test_endurance_runs_six_hours_into_the_night(client):
    """An endurance race starts in the afternoon and runs six hours of laps, so it ends after dark; each car's stint
    time counts from its last stop."""
    from backend.modes import ENDURANCE_START
    for _ in range(5):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "silverstone", "mode": "endurance"}).status_code == 200
        race = client.get('/api/race').get_json()
        assert ENDURANCE_START[0] <= race["track"]["start_time"] <= ENDURANCE_START[1]
        assert race["lap_count"] * race["lap_time"] == pytest.approx(6 * 3600, rel=0.01)
        assert (race["track"]["start_time"] + 6 * 60) % (24 * 60) >= 20 * 60      # finishes after 8 pm
    client.post('/api/race/lap', json={"laps": 10})
    car = next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == 2)
    assert car["stint_time"] == pytest.approx(car["total_race_time"], abs=1)
    client.post('/api/race/pit', json={"number": 2})
    car = next(car for car in client.get('/api/race').get_json()["cars"] if car["number"] == 2)
    assert car["stint_time"] == pytest.approx(0)



def test_what_is_said_has_a_time(client):
    """Everything in the feed and the radio carries a time on the race clock: real seconds from the green flag, before
    it for the build-up, never going back, and within the race (or after the flag, on the finished screen)."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    race = client.get('/api/race').get_json()
    assert race["feed"] and all(-25 * 60 <= item["at"] < 0 for item in race["feed"])
    assert all(event["at"] <= 0 for event in race["events"])
    client.post('/api/race/lap', json={"laps": 60})
    first = [item for item in client.get('/api/race').get_json()["aftermath"] if item["kind"] != "stat"]
    client.post('/api/race/reaction')
    race = client.get('/api/race').get_json()
    times = [item["at"] for item in race["feed"]]
    assert times == sorted(times), "the feed never goes back in time"
    finish = min(car["total_race_time"] for car in race["cars"] if not car["out"])     # the winner's (a car out stopped earlier)
    assert all(item["at"] <= finish + 0.1 for item in race["feed"])
    events = [event["at"] for event in race["events"]]
    assert events == sorted(events)
    lap_30 = [item["at"] for item in race["feed"] if item["lap"] == 30]
    assert all(29 * 83 * 0.9 < at < 30 * 83 * 1.2 for at in lap_30), "said during lap 30, about 41 minutes in"
    # the first reactions within 40 minutes of the flag; one asked for later comes after them (a few minutes on)
    assert first and all(finish <= item["at"] <= finish + 41 * 60 for item in first)
    after = [item for item in race["aftermath"] if item["kind"] != "stat"]
    assert all(item["at"] >= first[-1]["at"] for item in after[len(first):])
    assert all(item["sky"] and item["temp"] is not None for item in race["feed"])



def test_posts_start_fights(client):
    """Now and then a post starts a fight: three to five comments, each answering the one before, the poster or
    somebody else hitting back, nobody answering themselves. On the finished screen they come one at a time."""
    from backend.feed import ARGUE_LENGTH
    fights = []
    for _ in range(4):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
        client.post('/api/race/lap', json={"laps": 60})
        feed = client.get('/api/race').get_json()["feed"]
        for at, item in enumerate(feed):
            if item.get("thread") and not feed[at - 1].get("thread"):
                thread = [item]
                while at + len(thread) < len(feed) and feed[at + len(thread)].get("thread") == item["thread"]:
                    thread.append(feed[at + len(thread)])
                fights.append((feed[at - 1], thread))
    assert len(fights) >= 4, "fights break out"
    for post, comments in fights:
        assert comments[0]["reply_to"] == post["handle"] == comments[0]["thread"]
        assert len(comments) <= ARGUE_LENGTH[1]
        for before, comment in zip(comments, comments[1:]):
            assert comment["reply_to"] == before["handle"] != comment["handle"]
            assert comment["text"].startswith("@" + before["handle"])
    assert sum(len(comments) >= ARGUE_LENGTH[0] for _, comments in fights) >= len(fights) // 2
    # after the flag: a fight comes a comment at a time, under the post that started it
    seen = []
    for _ in range(200):
        item = client.post('/api/race/reaction').get_json()["item"]
        if not item:
            break
        seen.append(item)
    assert any(item.get("thread") for item in seen)


def test_driver_cards(client):
    """Anyone's card: a real driver's has their real season (no photo until one is added: a placeholder), a film
    driver's what they did on screen, a saved player's only their record in RS24; the RS24 record is apart."""
    real = client.get('/api/driver', query_string={"name": "Max Verstappen"}).get_json()
    assert real["kind"] == "real" and (real["number"], real["flag"], real["country"], real["age"], real["team"]) == (3, "🇳🇱", "Netherlands", 29, "Red Bull")
    assert real["portrait"] is None, "the free photos are gone; a driver's own photo comes from frontend/static/images/drivers"
    assert ["Championship", "P2"] in real["season"] and real["career"] is None and real["screen"] is None
    film = client.get('/api/driver', query_string={"name": "Lightning McQueen"}).get_json()
    assert film["kind"] == "film" and film["number"] == 95 and film["team"] == "Rust-eze" and film["season"] is None
    assert film["series"] == "RS24" and film["film"] == "Cars", "a film driver races in RS24; the film is kept apart"
    assert any("Piston Cup" in label for label, _ in film["screen"]) and film["portrait"] is None
    assert film["activity"] and all(item["year_only"] for item in film["activity"])
    assert real["activity"][0]["date"] >= real["activity"][-1]["date"] and any(item["kind"] == "title" for item in real["activity"])
    # a player: what the setup page sends, and no real record
    fresh = client.get('/api/driver', query_string={"name": "Ann", "number": "12", "age": "29", "flag": "🇻🇳", "team": "Apex Racing"}).get_json()
    assert fresh["kind"] == "player" and (fresh["number"], fresh["age"], fresh["team"]) == (12, 29, "Apex Racing")
    assert fresh["season"] is None and fresh["screen"] is None and fresh["career"] is None and fresh["series"] == "RS24"
    assert client.get('/api/driver').status_code == 400
    # after a race, a saved player's record is on their card, with the team they raced for
    assert client.post('/initialize_race', json={**PLAYERS, "player1_id": "p1", "player2_id": "p2", "player1_team": "Apex Racing",
                                                 "track": "monza", "laps": 10}).status_code == 200
    client.post('/api/race/lap', json={"laps": 20})
    card = client.get('/api/driver', query_string={"name": "Ann"}).get_json()
    assert card["career"]["races"] == 1 and card["career"]["player"] and card["team"] == "Apex Racing"
    assert 1 <= card["career"]["rank"] <= card["career"]["of"], "a player has a place too: where their rating puts them among the drivers"
    assert len(card["career"]["last"]) == 1
    racer = next(car for car in client.get('/api/race').get_json()["cars"] if car["ai_or_player"] == 3)
    assert client.get('/api/driver', query_string={"name": racer["name"]}).get_json()["career"]["races"] == 1
    board = client.get('/api/leaderboard').get_json()
    assert "Ann" not in {driver["name"] for driver in board["drivers"]}, "the players stay off the drivers' board"


def test_cards_keep_an_activity(client):
    """Each finished race goes into everyone's activity: when, where, the mode and how it went. A player's picture is
    kept with their record. The drivers list has the players who've raced, both series' drivers and the film ones."""
    client.get('/')                                   # the saved players are made
    before = client.get('/api/players').get_json()["players"][1]["picture"]
    assert client.post('/initialize_race', json={**PLAYERS, "player1_id": "p1", "player2_id": "p2", "player1_picture": "profile3.png",
                                                 "player2_picture": "../x.png", "track": "monza", "mode": "f1"}).status_code == 200
    client.post('/api/race/lap', json={"laps": 60})
    order = sorted(client.get('/api/race').get_json()["cars"], key=lambda car: car["total_race_time"])
    ann = client.get('/api/driver', query_string={"name": "Ann"}).get_json()
    assert ann["picture"] == "profile3.png"
    assert client.get('/api/driver', query_string={"name": "Bo"}).get_json()["picture"] == before, "only RS24's own pictures"
    moment = ann["career"]["history"][0]
    assert moment["track"] == "Monza" and moment["mode"] == "Formula 1" and moment["laps"] == 53 and moment["field"] == 16
    assert moment["place"] == next(place for place, car in enumerate(order, start=1) if car["name"] == "Ann") and moment["date"]
    winner = client.get('/api/driver', query_string={"name": order[0]["name"]}).get_json()
    if winner["kind"] == "real":
        assert winner["career"]["history"][0]["place"] == 1
    listed = client.get('/api/drivers').get_json()["drivers"]
    groups = {driver["group"] for driver in listed}
    assert groups == {"players", "f1", "cup", "film"}
    assert {"Ann", "Bo"} <= {driver["name"] for driver in listed if driver["group"] == "players"}
    # no photos until the drivers' own are added: every card has a placeholder
    assert not any(driver["portrait"] for driver in listed if driver["group"] in ("f1", "cup", "film"))
    assert [driver["name"] for driver in listed if driver["group"] == "f1"][0] == "Andrea Kimi Antonelli", "in championship order"


def test_static_files_get_a_new_address_when_they_change(client):
    """Browsers keep static files for a week, so the pages ask for the stylesheet and the script at an address with the
    file's date in it: a changed file is fetched again."""
    page = client.get('/').get_data(as_text=True)
    assert "css/style.css?v=" in page and "js/main.js?v=" in page



def test_a_picture_of_your_own_wins(client, own_portraits):
    """A photo in the drivers' folder (frontend/static/images/drivers), named for the driver, shows on their card,
    at an address that changes with the file; any other driver has none (a placeholder)."""
    picture = own_portraits / "takumi-fujiwara.png"
    picture.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)
    card = client.get('/api/driver', query_string={"name": "Takumi Fujiwara"}).get_json()
    assert card["portrait"]["own"] and card["portrait"]["url"].startswith("/portraits/takumi-fujiwara.png?v=")
    assert "author" not in card["portrait"], "no credit for a picture of your own"
    assert client.get('/portraits/takumi-fujiwara.png').status_code == 200
    assert client.get('/portraits/../leaderboard.json').status_code == 404
    assert client.get('/portraits/notes.txt').status_code == 404
    listed = {driver["name"]: driver for driver in client.get('/api/drivers').get_json()["drivers"]}
    assert listed["Takumi Fujiwara"]["portrait"]["own"] and listed["Lightning McQueen"]["portrait"] is None
    assert "o-conner" not in __import__("routes").portrait_slug("Brian O'Conner") and routes.portrait_slug("Brian O'Conner") == "brian-oconner"


def test_drivers_have_a_home_on_the_globe(client):
    """Every real and film driver has a place on the globe; a player is placed at their flag's country, and the list
    carries every country's middle for the players being set up."""
    data = client.get('/api/drivers').get_json()
    listed = {driver["name"]: driver for driver in data["drivers"]}
    assert listed["Kyle Larson"]["home"]["place"] == "Elk Grove, California"
    assert all(driver["home"] and len(driver["home"]["coords"]) == 2 for driver in data["drivers"] if driver["group"] != "players")
    lat, lon = listed["Charles Leclerc"]["home"]["coords"]
    assert 43 < lat < 44.5 and 7 < lon < 8, "Monte Carlo"
    assert data["countries"]["FR"] and len(data["countries"]) > 200
    card = client.get('/api/driver', query_string={"name": "Ann", "flag": "🇯🇵"}).get_json()
    assert card["home"]["place"] is None and 30 < card["home"]["coords"][0] < 40, "a player at their country's middle"


def test_two_saved_players(client, leaderboard_file):
    """The setup page starts with the same two players every time, made once and saved. What's changed on a card is
    kept; the record follows the player through a change of name. A shuffled player (no id) isn't recorded."""
    page = client.get('/').get_data(as_text=True)
    first = client.get('/api/players').get_json()["players"]
    # (the page carries the players as JSON, where an accented letter is written as its escape: "H\\u00e9lio")
    assert [player["id"] for player in first] == ["p1", "p2"] and json.dumps(first[0]["name"])[1:-1] in page
    assert client.get('/api/players').get_json()["players"] == first, "the same two every time"
    assert first[0]["number"] != first[1]["number"] and first[0]["name"] != first[1]["name"]
    assert first[0]["number"] not in routes.REAL_NUMBERS and 18 <= first[0]["age"] <= 45 and first[0]["team"]
    assert routes.PICTURE.fullmatch(first[0]["picture"]) and routes.FLAG_EMOJI.fullmatch(first[0]["flag"])
    # a change is saved; what's the other player's, or an AI driver's, or doesn't fit, isn't
    changed = client.post('/api/players/p1', json={"name": "Ann", "number": 77, "age": 30, "flag": "🇻🇳", "team": "Apex Racing",
                                                   "picture": "profile4.png"}).get_json()["player"]
    assert (changed["name"], changed["number"], changed["age"], changed["flag"], changed["team"], changed["picture"]) == \
        ("Ann", 77, 30, "🇻🇳", "Apex Racing", "profile4.png")
    kept = client.post('/api/players/p2', json={"name": "Ann", "number": 77, "age": 7, "picture": "../x.png"}).get_json()["player"]
    assert (kept["name"], kept["number"], kept["age"], kept["picture"]) == (first[1]["name"], first[1]["number"], first[1]["age"], first[1]["picture"])
    assert client.post('/api/players/p2', json={"name": "Max Verstappen"}).get_json()["player"]["name"] == first[1]["name"]
    assert client.post('/api/players/p3', json={"name": "Cy"}).status_code == 404
    # a race with the saved player 1 and a shuffled player 2: only player 1's goes on a record
    client.post('/initialize_race', json={"player1_name": "Ann", "player1_id": "p1", "player2_name": "Guest Driver",
                                          "track": "monza", "laps": 10})
    client.post('/api/race/lap', json={"laps": 20})
    client.get('/api/race')
    assert client.get('/api/driver', query_string={"name": "Ann"}).get_json()["career"]["races"] == 1
    assert client.get('/api/driver', query_string={"name": "Guest Driver"}).get_json()["career"] is None
    board = routes.leaderboard.load(leaderboard_file)
    assert set(board["players"]) == {"p1", "p2"}, "kept by the player, not the name"
    # renamed, the record comes along
    client.post('/api/players/p1', json={"name": "Ann Racer"})
    card = client.get('/api/driver', query_string={"name": "Ann Racer"}).get_json()
    assert card["career"]["races"] == 1 and card["team"] == "Apex Racing" and card["number"] == 77
    assert client.get('/api/driver', query_string={"name": "Ann"}).get_json()["career"] is None
    listed = [driver for driver in client.get('/api/drivers').get_json()["drivers"] if driver["group"] == "players"]
    assert [driver["name"] for driver in listed] == ["Ann Racer", first[1]["name"]] and listed[0]["races"] == 1
    # a hometown set in the file puts them there on the globe, until their country changes
    board = routes.leaderboard.load(leaderboard_file)
    board["players"]["p1"]["home"] = {"place": "Nebraska, USA", "coords": [41.5, -99.9]}
    routes.leaderboard.save(board, leaderboard_file)
    assert client.get('/api/driver', query_string={"name": "Ann Racer", "flag": "🇻🇳"}).get_json()["home"]["place"] == "Nebraska, USA"
    assert client.get('/api/players').get_json()["players"][0]["home"]["coords"] == [41.5, -99.9]
    client.post('/api/players/p1', json={"flag": "🇯🇵"})
    assert client.get('/api/driver', query_string={"name": "Ann Racer"}).get_json()["home"]["place"] is None
    # a blank name with a saved player's id races under the saved name
    client.post('/initialize_race', json={"player1_name": "", "player1_id": "p1", "track": "monza"})
    assert any(car["name"] == "Ann Racer" for car in client.get('/api/race').get_json()["cars"])


def test_cards_show_the_ratings_the_race_uses(client):
    """Every card has the three numbers the race runs that driver with, out of 99, their rank among the AI drivers and
    what they're worth in seconds; a player's car has the quickest base lap and no form on the day."""
    from backend.cup import ROSTER, numbers_of
    ratings_of = lambda name: client.get('/api/driver', query_string={"name": name}).get_json()["ratings"]
    # the Cup drivers: their 2026 numbers, ranked among the 2026 roster
    larson = ratings_of("Kyle Larson")
    assert larson["pace"]["value"] == numbers_of(ROSTER["Kyle Larson"], "oval")[0] and larson["pace"]["of"] == len(ROSTER)
    # passing and defending as NASCAR mode races them: time within a second of the car ahead
    from backend.cup import MODEL
    passer = ratings_of(max(ROSTER, key=lambda name: ROSTER[name]["engine_passing"]))
    assert passer["passing"]["rank"] == 1 and passer["passing"]["gain"] == passer["passing"]["best"] >= passer["passing"]["worst"]
    defender = ratings_of(min(ROSTER, key=lambda name: ROSTER[name]["engine_defending"]))
    assert defender["defending"]["rank"] == 1 and defender["defending"]["holds"] == defender["defending"]["best"]
    assert passer["cup"]["season"] == 2026 and passer["form"] > 0
    if MODEL["settings"].get("skill"):
        assert passer["passing"]["best"] > 0 > passer["passing"]["worst"]
    # the Formula 1 drivers: only the two ratings that passed for Formula 1, pace and qualifying, among the 2026 field
    from backend import f1sim
    max_v = ratings_of("Max Verstappen")
    assert max_v["keys"] == ["car", "driver", "qualifying"] and "passing" not in max_v and max_v["pace"]["of"] == len(f1sim.ROSTER) == 22
    assert max_v["pace"]["value"] == f1sim.ROSTER["Max Verstappen"]["lap"] and max_v["f1"]["season"] == 2026 and max_v["form"] > 0
    quickest = ratings_of(min(f1sim.ROSTER, key=lambda name: f1sim.ROSTER[name]["one_lap_pct"]))["qualifying"]
    assert (quickest["rank"], quickest["score"], quickest["gap"]) == (1, 99, 0) and max_v["qualifying"]["teammate"] is not None
    truex = ratings_of("Martin Truex Jr.")                # not in 2026: his 2024 numbers, among every AI driver
    assert truex["pace"]["of"] == len(routes.RATED)
    film = client.get('/api/driver', query_string={"name": "Han Lue"}).get_json()["ratings"]
    assert film["passing"]["value"] == 26.0 and film["form"] > 0
    player = client.get('/api/driver', query_string={"name": "Ann"}).get_json()["ratings"]
    assert player["pace"] == {**player["pace"], "score": 99, "rank": 1, "gap": 0} and player["form"] == film["form"] > 0, "form like everyone"
    assert player["pace"]["of"] == len(routes.RATED) + 1
    assert player["race"]["push"] > 0 and player["race"]["crash"] == 2


def test_feed_knows_the_time_and_whats_coming(client):
    """The feed knows the track's clock (sunset, midnight, sunrise, each once, as the clock passes them), what time it
    is elsewhere (a big city in the middle of the night, the leader's hometown) and the weather race control warns of."""
    import random
    import routes
    from backend.race import home_zone
    from backend.weather import WARNING_LAPS
    race = routes.race
    client.post('/initialize_race', json={"player1_name": "Ann", "player2_name": "Bo", "track": "monza", "laps": 60})
    race.scale = 1.0
    race.track["start_time"] = 19 * 60 + 40                       # 7:40 pm
    assert race.clock_moments(0, 3 * 60, "Sunny") == []
    assert race.clock_moments(3 * 60, 6 * 60, "Sunny") == ["dusk"], "sunset at 7:45"
    race.track["start_time"] = 23 * 60 + 50
    assert race.clock_moments(0, 20 * 60, "Rain") == ["midnight"]
    race.track["start_time"] = 18 * 60 + 20
    assert race.clock_moments(0, 20 * 60, "Rain") == [] and race.clock_moments(0, 20 * 60, "Sunny") == ["golden"]
    # the time elsewhere: from Monza in the afternoon it's the middle of the night somewhere far east, or far west
    race.track["start_time"] = 14 * 60
    world = race.world_fields(0, {"place": "Melbourne, Australia", "coords": [-37.8, 145.0]}, "🇦🇺")
    assert world["home"] == "Melbourne" and world["hometime"].endswith(("pm", "am")) and world["homepart"] in ("late", "early", "day")
    assert home_zone({"coords": [41.26, -95.93]}, "🇺🇸") == "America/Chicago"
    assert home_zone({"coords": [10.78, 106.7]}, "🇻🇳") == "Asia/Ho_Chi_Minh" and home_zone(None, "🇯🇵") == "Asia/Tokyo"
    # race control's warning of rain brings the feed's lines about it, with the minutes to go
    race.track["forecast"] = [{"lap": race.lap + WARNING_LAPS + 2, "condition": "Rain"}]
    race.radio_rng = random.Random(4)
    client.post('/api/race/lap', json={"laps": 3})
    warned = [item for item in race.feed if "minutes" in item["text"] and "rain" in item["text"].lower()]
    assert warned, [item["text"] for item in race.feed[-6:]]


def test_formula_1_defending_points_the_right_way():
    """In the engine a more negative defending is harder to pass, so the best finisher of the season defends hardest."""
    assert routes.RATED["Max Verstappen"][2] < routes.RATED["Esteban Ocon"][2]
    card = routes.ratings.card(routes.RATED["Max Verstappen"], routes.RATED)
    assert card["pace"]["best"] == 0 and card["pace"]["worst"] > 0, "pace has a field range like the other two"


def test_track_card(client, leaderboard_file):
    """A track's card has every RS24 race finished there, with its winner and the players' record there, and at a
    real track who has won there in real life, the winners who race in RS24 marked. A made-up track has only RS24's."""
    empty = client.get('/api/track/monza').get_json()
    assert empty["rs24"]["races"] == 0 and empty["rs24"]["winners"] == [] and empty["short"] == "Monza"
    formula1 = next(block for block in empty["real"] if block["series"] == "Formula 1")
    assert formula1["races"] > 60 and formula1["first"] == 1950 and formula1["winners"][0]["year"] >= formula1["winners"][-1]["year"]
    marked = [line for line in formula1["winners"] if line["rs24"]]
    assert marked and all(line["rs24"] in routes.PROFILES for line in marked), "RS24's own drivers are marked by the name RS24 knows"
    client.post('/initialize_race', json={"player1_name": "Ann", "player1_id": "p1", "track": "monza", "laps": 10})
    client.post('/api/race/lap', json={"laps": 20})
    client.get('/api/race')
    record = client.get('/api/track/monza').get_json()["rs24"]
    assert record["races"] == 1 and record["winners"][0]["winner"] and record["winners"][0]["mode"]
    assert record["most_wins"][0]["wins"] == 1 and record["players"]["p1"]["races"] == 1
    made_up = client.get('/api/track/outback').get_json()
    assert made_up["real"] == [] and not made_up["real_track"]
    assert client.get('/api/track/nowhere').status_code == 404


def test_nascar_races_the_2026_cup_model(client):
    """NASCAR runs the Cup model: 14 of the 2026 regulars on their 2026 numbers, the players' cars the middle of the
    2026 field (a request to drive as a real driver is ignored: that's gone), the grid set by qualifying, the tires
    losing 2026's measured pace, and the chosen options. A car out of the race is classified at the back, shown
    as out, can't be driven, and goes on the record where it was classified. Other modes don't run the model."""
    from backend import cup
    race = routes.race
    assert client.post('/initialize_race', json={**PLAYERS, "track": "bristol", "mode": "nascar",
                                                 "player2_drive_as": "Kyle Larson", "player1_drive_as": "Nobody"}).status_code == 200
    ann, bo = (next(car for car in race.cars if car.name == name) for name in ("Ann", "Bo"))
    # both players' cars are the mid-field car, with form on the day like every car
    assert (ann.base_lap, ann.passing, ann.defending) == (bo.base_lap, bo.passing, bo.defending) == cup.middle("oval")
    assert ann.fast_lap_time != ann.base_lap and abs(ann.fast_lap_time / ann.base_lap - 1) < 0.05
    assert len(race.cars) == 16
    assert sorted(round(car.total_race_time, 6) for car in race.cars) == [round(0.2 * i, 6) for i in range(16)], "a qualifying grid"
    assert race.falloff_factor != 1.0 and ("maybe_crash" in race.__dict__) == (cup.MODEL["settings"].get("dnf") == "wrecks")
    card = client.get('/api/driver', query_string={"name": "Bo"}).get_json()
    assert "drive_as" not in card and card["ratings"]["cup"]["season"] == 2026

    client.post('/api/race/lap', json={"laps": 20})
    out = next(car for car in race.cars if car.ai_or_player == 3)
    # a player still running (the model may already have retired one in the first 20 laps, now and then both)
    ann = next((car for car in race.cars if car.ai_or_player != 3), None)
    cup.retire(race, out, race.lap, "crash")
    if ann:
        cup.retire(race, ann, race.lap, "mechanical")
    else:
        entry = next(entry for entry in race.retired if entry["car"].ai_or_player != 3)
        ann = entry["car"]
        entry.update(laps=race.lap, cause="mechanical")
    state = client.get('/api/race').get_json()
    running = [car for car in state["cars"] if not car["out"]]
    assert state["cars"][len(running):] and all(car["out"] for car in state["cars"][len(running):]), "out cars at the back"
    gone = {car["name"]: car for car in state["cars"] if car["out"]}
    assert gone[out.name]["out"] == "crash" and gone[ann.name]["out"] == "mechanical" and gone[ann.name]["out_lap"] == race.lap
    assert any("OUT OF THE RACE" in event["text"] for event in state["events"])
    assert client.post('/api/race/pit', json={"number": ann.number}).status_code == 409
    client.post('/api/race/lap', json={"laps": 600})
    assert client.get('/api/race').get_json()["finished"]
    assert client.get('/home').status_code == 200, "the race page still has both players"
    history = client.get('/api/driver', query_string={"name": out.name}).get_json()["career"]["history"]
    # behind every car still running at the flag (and ahead of any the model retired before lap 20)
    assert history and history[0]["place"] > len(race.cars), "classified behind the running cars"

    # Sandbox runs none of the Cup model but its retirements: the engine's crashes, a crashed car out at the measured chance
    assert client.post('/initialize_race', json={**PLAYERS, "track": "bristol", "mode": "sandbox"}).status_code == 200
    assert "maybe_crash" in race.__dict__ and "calc_dirty_air" not in race.__dict__ and race.falloff_factor == 1.0 and not race.retired
    ann = next(car for car in race.cars if car.name == "Ann")
    assert ann.base_lap == ratings_player_lap() and 0.001 <= ann.fast_lap_time - ann.base_lap <= 0.030, "form, as the AI's"
    client.post('/api/race/lap', json={"laps": 60})
    state = client.get('/api/race').get_json()
    assert state["finished"] and all(car["out"] in (None, "crash", "mechanical") for car in state["cars"])


def test_formula_one_races_the_2026_model(client):
    """Formula 1 runs the 2026 model: a draw from the last Grand Prix's field on their ratings after it, the players
    the middle of the field (a request to drive as a real driver is ignored), a qualifying grid, the circuit's measured pit
    loss and tire rate, and safety cars, virtual safety cars and retirements at the measured rates. A virtual safety car
    keeps the gaps and has its own words; the next race in another mode takes the model off."""
    from backend import f1sim
    race = routes.race
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1",
                                                 "player1_drive_as": "Lando Norris", "player2_drive_as": "Lando Norris"}).status_code == 200
    ann, bo = (next(car for car in race.cars if car.name == name) for name in ("Ann", "Bo"))
    assert (ann.base_lap, ann.passing, ann.defending) == (bo.base_lap, bo.passing, bo.defending) == f1sim.middle()
    assert ann.fast_lap_time != ann.base_lap, "form on the day"
    assert len(race.cars) == 16
    assert sorted(round(car.total_race_time, 6) for car in race.cars) == [round(0.2 * i, 6) for i in range(16)], "a qualifying grid"
    assert race.pit_time * race.scale == pytest.approx(f1sim.MODEL["pit_loss_s"]["monza"]) and race.falloff_factor != 1.0
    assert {"maybe_crash", "squeeze_field", "count_down_safety_car"} <= set(race.__dict__)
    card = client.get('/api/driver', query_string={"name": "Ann"}).get_json()
    assert "drive_as" not in card and card["ratings"]["keys"] == ["car", "driver", "qualifying"] and card["ratings"]["form"] > 0
    assert card["ratings"]["pace"]["value"] == f1sim.middle()[0], "the card shows the rating, not the day's form"

    # a virtual safety car: the gaps stay, race control says so, and it ends in its own words
    client.post('/api/race/lap', json={"laps": 3})
    while race.safety_car:
        client.post('/api/race/lap', json={"laps": 1})
    gaps = sorted(car.total_race_time for car in race.cars)
    race.neutral, race.safety_car = "vsc", 3
    race.set_caution(True)
    race.squeeze_field()
    assert sorted(car.total_race_time for car in race.cars) == gaps, "a virtual safety car doesn't close the field up"
    race.count_down_safety_car(race.lap)
    race.count_down_safety_car(race.lap)
    assert race.events[-1]["text"] == "VIRTUAL SAFETY CAR ENDING" and client.get('/api/race').get_json()["neutral"] == "vsc"
    race.count_down_safety_car(race.lap)
    assert race.neutral is None and race.events[-1]["text"] == "TRACK CLEAR · GREEN FLAG"

    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "sandbox"}).status_code == 200
    assert not {"squeeze_field", "count_down_safety_car"} & set(race.__dict__) and race.neutral is None, "Sandbox has its own retirements only"


def ratings_player_lap():
    from backend import ratings
    return ratings.PLAYER[0]


def test_the_page_gets_only_what_is_new_and_the_race_is_the_same(client):
    """Each lap the page asks for the feed and race control's log from where its copy ends, and puts the two together:
    at every lap of a whole race, that is exactly the state sent whole, and each answer is a small part of it. A page
    holding another race's feed (or more than there is) gets it all again."""
    import json
    assert client.post('/initialize_race', json={**PLAYERS, "track": "bristol", "mode": "nascar"}).status_code == 200
    whole = client.get('/api/race').get_json()
    kept = {"race": whole["race_serial"], "feed": whole["feed"], "events": whole["events"]}
    small = []
    while not whole["finished"]:
        client.post('/api/race/lap', json={"laps": 1})
        part = client.get('/api/race', query_string={"race": kept["race"], "feed_from": len(kept["feed"]),
                                                    "events_from": len(kept["events"])}).get_json()
        assert part["feed_from"] == len(kept["feed"]) and part["events_from"] == len(kept["events"])
        kept["feed"] = kept["feed"] + part["feed"]
        kept["events"] = kept["events"] + part["events"]
        whole = client.get('/api/race').get_json()
        merged = {**part, "feed": kept["feed"], "events": kept["events"], "feed_from": 0, "events_from": 0}
        assert json.dumps(merged, sort_keys=True) == json.dumps(whole, sort_keys=True), f"lap {whole['lap']}"
        small.append(len(json.dumps(part)) / len(json.dumps(whole)))
    assert len(small) > 400 and max(small[200:]) < 0.5, "late in a race each answer is well under half the whole"
    # another race, or counts past the end: the whole lists again
    other = client.get('/api/race', query_string={"race": kept["race"] + 1, "feed_from": 3, "events_from": 3}).get_json()
    beyond = client.get('/api/race', query_string={"race": kept["race"], "feed_from": 10 ** 6, "events_from": 0}).get_json()
    assert other["feed_from"] == beyond["feed_from"] == 0 and len(other["feed"]) == len(whole["feed"]) == len(beyond["feed"])
    assert "player_cars_data" not in whole, "the cars are sent once"


def test_text_goes_out_gzipped(client):
    """A browser that takes gzip gets the script, the stylesheet, the pages and the JSON compressed, the same bytes once
    unpacked; one that doesn't gets them plain; and a file it already has is still a 304."""
    import gzip
    for path in ('/static/js/main.js', '/static/css/style.css', '/', '/api/drivers'):
        plain = client.get(path)
        packed = client.get(path, headers={"Accept-Encoding": "gzip, deflate, br"})
        assert plain.headers.get("Content-Encoding") is None and packed.headers["Content-Encoding"] == "gzip", path
        assert gzip.decompress(packed.data) == plain.data and len(packed.data) < len(plain.data) / 2, path
        assert "Accept-Encoding" in packed.headers["Vary"]
    tag = client.get('/static/js/main.js', headers={"Accept-Encoding": "gzip"}).headers["ETag"]
    assert client.get('/static/js/main.js', headers={"Accept-Encoding": "gzip", "If-None-Match": tag}).status_code == 304


def test_every_formula_one_and_cup_driver_has_his_photo():
    """Each Formula 1 driver with a 2026 card, each 2026 Cup regular and each film driver has his picture in the drivers'
    folder, framed alike: a square JPEG named for him as the cards look for it (accents dropped: daniel-suarez)."""
    import os
    from backend.cup import ROSTER
    from backend.f1sim import MODEL
    folder = routes.OWN_PORTRAITS
    assert routes.portrait_slug("Daniel Suárez") == "daniel-suarez"
    from backend.drivers import FICTIONAL
    for name in list(MODEL["profiles"]) + list(ROSTER) + list(FICTIONAL):
        path = os.path.join(folder, routes.portrait_slug(name) + ".jpg")
        assert os.path.isfile(path), name
        with open(path, "rb") as file:
            assert file.read(3) == b"\xff\xd8\xff", f"{name}: a JPEG"


def test_every_2026_driver_card_is_his_2026_season():
    """A Cup regular or Formula 1 driver of 2026 shows his 2026 season, not an older one, and his
    timeline runs past 2024 (tools/add_recent_history.py)."""
    from backend.cup import ROSTER
    from backend.drivers import HISTORY, PROFILES
    from backend.f1sim import MODEL
    for name in list(MODEL["profiles"]) + list(ROSTER):
        assert PROFILES[name]["season"] == 2026, name
        assert any(moment["date"] >= "2025" for moment in HISTORY.get(name, [])), name


def test_a_formula_one_card_radar_is_car_driver_and_qualifying():
    """A Formula 1 card's ratings, on its radar and in its Ratings tab, split race pace into the car (the team's
    pace, the same for teammates) and the driver (his gap to his teammate), with qualifying."""
    from backend.f1sim import ROSTER
    cards = {name: routes.app.test_client().get(f'/api/driver?name={name}').get_json()["ratings"] for name in ROSTER}
    for name, ratings in cards.items():
        assert ratings["keys"] == ["car", "driver", "qualifying"] and ratings["pace"]["score"], name
        assert all(1 <= ratings[key]["score"] <= 99 and 1 <= ratings[key]["rank"] <= ratings[key]["of"] for key in ratings["keys"]), name
    teams = {}
    for name, ratings in cards.items():
        teams.setdefault(ROSTER[name]["team"], set()).add(ratings["car"]["score"])
    assert all(len(scores) == 1 for scores in teams.values())


def test_a_finished_race_has_its_highlights(client):
    """After the flag the highlights tell the race's story (backend/highlights.py) in sixteen to thirty posts (more
    the more happened; past thirty the least telling give way): the
    headline first, the race as it went, each player's team debrief (grid, finish, what worked and what cost time),
    the analysis of the figures, the finish, the first three in the press conference, and one star's reaction to
    close. Every one of them is a post in the Feed too, marked with the highlight it is."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    client.post('/api/race/lap', json={"laps": 1000})
    state = client.get('/api/race').get_json()
    reel = state["highlights"]
    of = lambda kind: [item for item in reel if item["kind"] == kind]
    winner = state["cars"][0]
    assert {"report", "stats", "press", "team", "reaction"} <= {item["kind"] for item in reel} <= {"report", "stats", "press", "team", "radio", "reaction"}
    assert 16 <= len(reel) <= 30 and [item["id"] for item in reel] == [f"h{index}" for index in range(1, len(reel) + 1)]
    assert all(item["by"] and item["role"] and item["text"] and "{" not in item["text"] for item in reel)
    assert reel[0]["kind"] == "report" and all(item["title"] for item in of("report") + of("stats") + of("team"))
    assert winner["name"].split()[-1] in reel[0]["title"] + reel[0]["text"]
    assert len(of("stats")) >= 3 and any("pace" in item["text"] for item in of("stats")), "the figures, in words"
    press = of("press")
    assert 2 <= len(press) <= 3 and (press[0]["by"], press[0]["number"]) == (winner["name"], winner["number"])
    debriefs = of("team")
    assert [item["by"] for item in debriefs] == ["Ann's team", "Bo's team"] and [item["slot"] for item in debriefs] == [1, 2]
    for item in debriefs:
        car = next(car for car in state["cars"] if car["number"] == item["number"])
        assert car["out"] or f"P{car['grid']} on the grid, P{state['cars'].index(car) + 1} at the flag" in item["text"]
    assert len(of("reaction")) == 1 and reel[-1]["kind"] == "reaction" and reel[-1]["handle"].startswith("@")
    # the Feed has every one of them, each marked with its highlight and with its time
    marked = {item["highlight"]: item for item in state["aftermath"] if item.get("highlight")}
    assert set(marked) == {item["id"] for item in reel} and all("at" in post for post in marked.values())
    assert all(item["text"] in marked[item["id"]]["text"] for item in reel), "the same words in both places"


def test_each_car_has_its_stints_for_the_tire_chart(client):
    """The Stats tab's tire chart: each car's stints run back to back from lap 1 to the last lap it finished
    (the flag, or the lap before it went out), one more than its stops, each on a compound in Formula 1; a
    player's stop starts a new stint on the next lap."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    client.post('/api/race/lap', json={"laps": 10})
    running = [car for car in client.get("/api/race").get_json()["cars"] if car["ai_or_player"] in (1, 2) and not car["out"]]
    number = running[0]["number"] if running else None
    if number is not None:
        assert client.post('/api/race/pit', json={"number": number, "compound": "H"}).status_code == 200
    client.post('/api/race/lap', json={"laps": 1000})
    state = client.get('/api/race').get_json()
    for car in state["cars"]:
        stints = car["stints"]
        # (a car that stopped and went out before a lap on the new tires has nothing of that stint to show)
        assert stints[0]["from"] == 1 and len(stints) in ((car["stops"] + 1, car["stops"]) if car["out"] else (car["stops"] + 1,)), car["name"]
        assert all(later["from"] == earlier["to"] + 1 for earlier, later in zip(stints, stints[1:])), car["name"]
        assert stints[-1]["to"] == (car["out_lap"] - 1 if car["out"] else state["lap_count"]), car["name"]
        assert all(stint["compound"] in ("S", "M", "H") and 0 <= stint["life"] <= 100 for stint in stints)
    if number is not None:
        mine = next(car for car in state["cars"] if car["number"] == number)
        assert mine["stints"][0]["to"] == 10 and mine["stints"][1]["from"] == 11 and mine["stints"][1]["compound"] == "H"


def test_the_players_are_ranked_on_the_board_by_their_own_record():
    """The two players sit on the all-time board where their own rating would place them, by the board's rules:
    the highest rating first, and below everyone with three rated races or more while they have fewer."""
    from backend.leaderboard import players_on_board, ranked
    line = lambda races, points, places, rating, rated, wins=0: {"series": "Formula 1", "races": races, "wins": wins, "podiums": 0,
                                                                "best": 1, "points": points, "places": places,
                                                                "rating": rating, "rated": rated}
    board = {"drivers": {"Fast": line(10, 150, 30, 1700, 10), "Middle": line(10, 80, 80, 1550, 10),
                         "Slow": line(10, 20, 140, 1400, 10), "New": line(1, 25, 1, 1530, 1, 1)},
             "players": {"p1": {**line(10, 100, 60, 1600, 10), "name": "Ann"}, "p2": {**line(2, 50, 2, 1800, 2, 2), "name": "Bo"}}}
    drivers = ranked(board)
    assert [driver["name"] for driver in drivers] == ["Fast", "Middle", "Slow", "New"], "New has one rated race: below the regulars"
    ann, bo = players_on_board(board, drivers)
    assert (ann["name"], ann["slot"], ann["rating"], ann["rank"]) == ("Ann", 1, 1600, 2), "1600: between Fast and Middle"
    assert (bo["rating"], bo["provisional"], bo["rank"]) == (1800, True, 4), "two races: below the regulars, above New"


def test_the_rating_rewards_beating_stronger_drivers():
    """A race is a head-to-head between every pair in it: the winner of an even field gains about half of RATING_K,
    the last loses as much, and nothing is made or lost overall. Beating drivers rated higher is worth more than
    beating drivers rated lower."""
    from backend.leaderboard import RATING_K, START_RATING, rate_race
    field = [{} for _ in range(16)]
    rate_race([(line, place) for place, line in enumerate(field, start=1)])
    assert field[0]["rating"] - START_RATING == pytest.approx(RATING_K / 2)
    assert field[-1]["rating"] - START_RATING == pytest.approx(-RATING_K / 2)
    assert sum(line["rating"] for line in field) == pytest.approx(16 * START_RATING)
    assert [line["rating"] for line in field] == sorted((line["rating"] for line in field), reverse=True)
    assert all(line["rated"] == 1 for line in field) and field[0]["peak"] == field[0]["rating"]
    underdog, favourite, others = {"rating": 1400}, {"rating": 1700}, [{"rating": 1550} for _ in range(4)]
    rate_race([(underdog, 1), (favourite, 2)] + [(line, place) for place, line in enumerate(others, start=3)])
    favourite_wins = {"rating": 1700}
    rate_race([(favourite_wins, 1), ({"rating": 1400}, 2)] + [({"rating": 1550}, place) for place in range(3, 7)])
    assert underdog["rating"] - 1400 > favourite_wins["rating"] - 1700 > 0, "an upset is worth more than a win expected"


def test_finished_races_are_rated_once_with_the_players_in_them(client, leaderboard_file):
    """Each finished race is rated once, after both the drivers and the saved players are in the record: the board
    ranks by the rating, a player is rated alongside the drivers, and rating the record again changes nothing."""
    from backend import leaderboard
    for mode in ("f1", "f1"):
        payload = {**PLAYERS, "track": "monza", "mode": mode, "laps": 30}
        saved = client.get('/api/players').get_json()["players"]
        payload.update({f"player{slot}_id": player["id"] for slot, player in enumerate(saved, start=1)})
        payload.update({f"player{slot}_name": player["name"] for slot, player in enumerate(saved, start=1)})
        assert client.post('/initialize_race', json=payload).status_code == 200
        client.post('/api/race/lap', json={"laps": 500})
        client.get('/api/race')
    kept = leaderboard.load(leaderboard_file)
    assert len(kept["rated"]) == 2, "two races, each rated once"
    rated = [line for line in list(kept["drivers"].values()) + list(kept["players"].values()) if "rating" in line]
    assert rated and all(line["rated"] == line["races"] for line in rated)
    assert all(line.get("rated") for line in kept["players"].values()), "both saved players are rated"
    total = sum(line["rating"] - leaderboard.START_RATING for line in rated)
    assert total == pytest.approx(0, abs=0.5), "a race moves ratings between drivers, it doesn't add any"
    before = {id(line): line["rating"] for line in rated}
    again = leaderboard.rate_new_races(kept)
    assert all(line["rating"] == before[id(line)] for line in rated) and len(again["rated"]) == 2
    board = client.get('/api/leaderboard').get_json()
    keys = [(driver["provisional"], -driver["rating"]) for driver in board["drivers"]]
    assert keys == sorted(keys), "the board is ranked by rating"
    assert all(player["rating"] and "rank" in player for player in board["players"])


def test_formula_one_teams_plan_their_races_differently(client):
    """In a race with compounds every AI car has a plan made before the start: stints that add up to the race, on
    two compounds or more, each at a push level its tires last at. Across the field the plans differ (the cars use
    their tires at different rates, and the teams don't all pick the same stops)."""
    from backend.car import WORN
    from backend.car_ai import AI, TIRE_CARE
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    race = routes.race
    cars = [car for car in race.cars if isinstance(car, AI)]
    for car in cars:
        assert sum(stint[0] for stint in car.stints) == race.lap_count and len({stint[1] for stint in car.stints}) >= 2
        assert car.stints[0][1] == car.compound == car.compounds_used[0] and car.push_tire == car.strategy[4]
        assert all(car.wear(push, compound) * laps <= 100 - WORN for laps, compound, push in car.stints), car.name
        assert min(stint[0] for stint in car.stints) >= 3 and TIRE_CARE[0] <= car.tire_care <= TIRE_CARE[1]
    assert len({car.tire_care for car in cars}) > len(cars) // 2, "no two cars quite alike on their tires"
    plans = {tuple((laps, compound) for laps, compound, _ in car.stints) for car in cars}
    assert len(plans) >= 4 and len({car.stints[0][0] for car in cars}) >= 3, "not one plan for everybody, nor one lap for the first stop"


def test_an_ai_car_stops_on_plan_and_not_for_nothing(client):
    """An AI car in a race with compounds stops on the lap its plan has, for the compound its plan has. Tires worn
    sooner than planned stay on near the end if they reach the flag and new ones wouldn't win the stop back; tires
    that won't reach it are changed."""
    from backend.car_ai import AI
    from backend.weather import CALM
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    race = routes.race
    car = next(car for car in race.cars if isinstance(car, AI) and len(car.stints) >= 2)
    laps, nxt = car.stints[0][0], car.stints[1][1]
    car.tire_age, car.tire_life = laps - 1, 60
    assert not car.check_pit_stop(race.lap_count - laps + 1, True), "a lap before the plan's stop"
    car.tire_age = laps
    assert car.check_pit_stop(race.lap_count - laps, True) and car.compound == nxt and car.pit_stops == 1
    assert sum(stint[0] for stint in car.stints) == race.lap_count - laps, "the rest of the plan, as it was"

    # the last stint, two laps to go, the tires under the worn mark (in calm weather, on a car average on its tires)
    last = next(car for car in race.cars if isinstance(car, AI) and car.pit_stops == 0)
    last.weather, last.tire_care = CALM, 1.0
    last.stints, last.stops_seen = [[20, last.compound, 3]], 0
    last.tire_age, last.tire_life, last.current_laptime_standing = 18, 9.5, last.fast_lap_time + 0.5
    assert last.wear(1) * 2 < 9, "they reach the flag, if the driver backs off"
    assert not last.check_pit_stop(2, False) and last.pit_stops == 0, "two laps on worn tires beat a stop"
    last.tire_life = 1.0
    assert last.check_pit_stop(2, False) and last.pit_stops == 1, "tires that won't see the flag are changed"


def test_a_race_has_a_title_and_the_event_counts_up(client, leaderboard_file):
    """A race starts with a title like a real event's (backend/race_names.py) and which running of it this is; the
    booth says so before the start, the record keeps both with the race, and the next race by that title at the
    same track is the next running."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
    state = client.get('/api/race').get_json()
    event = state["track"]["event"]
    assert "Grand Prix" in event["title"] and event["running"] == 1
    assert any(item["kind"] == "booth" and event["title"].lower() in item["text"].lower() for item in state["feed"])
    client.post('/api/race/lap', json={"laps": 1000})
    client.get('/api/race')
    board = routes.leaderboard.load(leaderboard_file)
    assert board["events"] == {f"Monza|{event['title']}": 1}
    entries = [line["history"][0] for line in board["drivers"].values()]
    assert entries and all(entry["name"] == event["title"] and entry["running"] == 1 for entry in entries)
    assert routes.leaderboard.running("Monza", event["title"], leaderboard_file) == 2
    assert routes.leaderboard.track_record("Monza", leaderboard_file)["winners"][0]["name"] == event["title"]


def test_sandbox_ai_cars_plan_their_stops_and_spread_their_pace(client):
    """In Sandbox (and Endurance) the AI cars plan the race like Formula 1's do, without compounds: stints of about
    the same length, nobody in for tires with the flag a few laps away, and not everyone at the same push level."""
    stops, pushes, shortest = [], set(), []
    for _ in range(3):
        assert client.post('/initialize_race', json={**PLAYERS, "track": "daytona", "mode": "sandbox", "laps": 100}).status_code == 200
        race = routes.race
        race.track["forecast"] = []                       # a dry race from start to finish: no stops for the weather
        race.phenomena = []
        if race.weather.surface not in ("Dry", "Scorching"):
            continue
        cars = [car for car in race.cars if car.ai_or_player == 3]
        assert all(car.stints for car in cars), "every AI car has a plan"
        pushes |= {car.strategy[4] for car in cars}
        client.post('/api/race/lap', json={"laps": 1000})
        for car in cars:
            if car not in race.cars:
                continue
            stints = [last - first + 1 for first, last, *_ in race.stints.get(car.number, [])]
            stops.append(len(stints) - 1)
            if len(stints) > 1:
                shortest.append(min(stints))
    if stops:
        assert max(stops) <= 5 and min(shortest) >= 4, (stops, shortest)
        assert len(pushes) >= 2, pushes


def test_wet_and_dry_tires(client):
    """A wet track wants wet-weather tires: dry ones lose seconds a lap there, wet ones are slow and wear fast in the
    dry. Cars start on what the track wants, a stop fits it unless a player picked otherwise, and when the weather
    turns the AI cars come in for the other kind."""
    from backend.weather import EFFECTS
    assert client.post('/initialize_race', json={**PLAYERS, "track": "spa", "mode": "sandbox", "laps": 60}).status_code == 200
    race = routes.race
    race.track["forecast"], race.phenomena = [], []
    race.set_weather("Sunny", 0)
    for car in race.cars:
        car.tread = "dry"
    ann = next(car for car in race.cars if car.ai_or_player != 3)
    assert ann.wants() == "dry" and not ann.wrong_tires() and ann.tread_loss() == 0
    dry_wear = ann.wear(3)
    # the rain comes: dry tires are the wrong ones, and cost more than the rain itself costs everyone
    race.set_weather("Rain", 1)
    assert ann.wants() == "wet" and ann.wrong_tires() and ann.tread_loss() >= 2.0 > EFFECTS["Rain"].pace
    state = client.get('/api/race').get_json()
    mine = next(car for car in state["cars"] if car["number"] == ann.number)
    assert mine["tread"] == "dry" and mine["wrong_tires"] is True
    # a stop fits what the track wants; the AI cars are called in over the next few laps
    assert client.post('/api/race/pit', json={"number": ann.number}).status_code == 200
    assert ann.tread == "wet" and not ann.wrong_tires() and ann.tread_loss() == 0
    client.post('/api/race/lap', json={"laps": 8})
    ai = [car for car in race.cars if car.ai_or_player == 3]
    assert ai and all(car.tread == "wet" for car in ai)
    # it dries: wet tires are slow and wear fast; a player can also pick the tires for the next stop
    race.set_weather("Sunny", race.lap)
    assert ann.wrong_tires() and ann.tread_loss() > 0 and ann.wear(3) > dry_wear * 1.5
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": "W"}).get_json()["next_tread"] == "wet"
    client.post('/api/race/pit', json={"number": ann.number})
    assert ann.tread == "wet" and ann.next_tread is None            # what was asked for, once
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": "D"}).get_json()["next_tread"] == "dry"
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": None}).get_json()["next_tread"] is None
    client.post('/api/race/pit', json={"number": ann.number})
    assert ann.tread == "dry"
    # damp or dusty, either will do
    race.set_weather("Fog", race.lap)
    assert ann.wants() is None and not ann.wrong_tires()
    # in Formula 1 a compound is a dry tire, and W the wet one
    assert client.post('/initialize_race', json={**PLAYERS, "track": "spa", "mode": "f1"}).status_code == 200
    ann = next(car for car in routes.race.cars if car.ai_or_player != 3)
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": "W"}).get_json()["tread"] == "wet"
    assert ann.tread == "wet"
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": "S"}).status_code == 200
    assert (ann.tread, ann.compound) == ("dry", "S")
    assert client.post('/api/race/tires', json={"number": ann.number, "compound": "D"}).status_code == 400


def test_private_races_give_every_browser_its_own(client):
    """On your own machine every browser shares the one race. With private races on (RS24_PRIVATE_RACES=1, as the
    Docker image runs) each browser gets its own, found again by a cookie: one's laps never move another's race."""
    other = routes.app.test_client()
    start(client)
    assert other.get('/api/race').get_json()["cars"], "one race, shared"
    routes.app.config["PRIVATE_RACES"] = True
    try:
        first, second = routes.app.test_client(), routes.app.test_client()
        assert first.post('/initialize_race', json={**PLAYERS, "track": "monza", "mode": "f1"}).status_code == 200
        assert first.get_cookie(routes.RACE_COOKIE) is not None
        assert second.get('/api/race').get_json()["cars"] == [], "a new browser starts with no race"
        assert second.post('/initialize_race', json={**PLAYERS, "track": "daytona", "mode": "nascar"}).status_code == 200
        first.post('/api/race/lap', json={"laps": 5})
        one, two = first.get('/api/race').get_json(), second.get('/api/race').get_json()
        assert (one["track"]["id"], one["lap"]) == ("monza", 6) and (two["track"]["id"], two["lap"]) == ("daytona", 1)
        assert one["race_serial"] != two["race_serial"]
        # each race runs its own model: Formula 1's safety cars on one, the Cup's stages on the other
        second.post('/api/race/lap', json={"laps": 3})
        assert first.get('/api/race').get_json()["lap"] == 6 and second.get('/api/race').get_json()["lap"] == 4
        assert first.get('/api/race').get_json()["stages"] is None and second.get('/api/race').get_json()["stages"]
        assert len(routes.RACES) == 2
    finally:
        routes.app.config.pop("PRIVATE_RACES", None)
        routes.RACES.clear()
        routes.LAST_RACE[0] = routes.Race()


def test_a_record_rated_for_the_first_time_shows_nobody_moved(leaderboard_file):
    """A record kept before there were ratings is rated from its histories the first time it's read, and that order
    is where the board starts: no driver shows as moved until the next race."""
    from backend import leaderboard
    entry = lambda place, when: {"date": when, "track": "Monza", "mode": "Sandbox", "laps": 60, "field": 3, "place": place}
    line = lambda places, wins: {"series": "Formula 1", "races": len(places), "wins": wins, "podiums": len(places), "places": sum(places),
                                 "best": min(places), "points": 0, "finishes": places,
                                 "history": [entry(place, f"2026-11-30T0{n}:00") for n, place in enumerate(places)]}
    old = {"races": 3, "previous": ["C", "B", "A"],
           "drivers": {"A": line([1, 1, 1], 3), "B": line([2, 2, 2], 0), "C": line([3, 3, 3], 0)}}
    json.dump(old, open(leaderboard_file, "w", encoding="utf-8"))
    board = leaderboard.standings(leaderboard_file)
    assert [driver["name"] for driver in board["drivers"]] == ["A", "B", "C"]
    assert all(driver["moved"] == 0 for driver in board["drivers"]), "the old order isn't compared with the new one"
    assert board["drivers"][0]["rated"] == 3 and board["drivers"][0]["rating"] > leaderboard.START_RATING > board["drivers"][2]["rating"]


def test_god_mode_stages_the_next_race(client):
    """God mode (Settings) sets the next race up for a screenshot: the weather held all race, the start time, a sky held
    at full strength from the grid, and the two players on the front row. Without it the race is drawn as usual."""
    god = {"weather": "Snow", "time": 22 * 60, "sky": "aurora", "front_row": True}
    assert client.post('/initialize_race', json={**PLAYERS, "track": "lofoten", "mode": "sandbox", "laps": 30, "god": god}).status_code == 200
    race = routes.race
    assert race.track["weather"]["condition"] == "Snow" and race.track["forecast"] == [] and race.track["start_time"] == 22 * 60
    grid = sorted(race.cars, key=lambda car: car.total_race_time)
    assert {car.name for car in grid[:2]} == {"Ann", "Bo"}, "the players on the front row"
    state = client.get('/api/race').get_json()
    assert [(item["kind"], item["amount"]) for item in state["sky"]] == [("aurora", 1.0)], "held from the grid"
    assert any(event["text"] == "AURORA OVER THE CIRCUIT" for event in state["events"])
    client.post('/api/race/lap', json={"laps": 20})
    state = client.get('/api/race').get_json()
    assert state["track"]["weather"]["condition"] == "Snow" and state["sky"][0]["amount"] == 1.0
    # the worst of the weather needs weather it can be the worst of
    client.post('/initialize_race', json={**PLAYERS, "track": "monza", "god": {"weather": "Sunny", "sky": "surge"}})
    assert routes.race.phenomena == []
    client.post('/initialize_race', json={**PLAYERS, "track": "monza", "god": {"weather": "Typhoon", "sky": "surge"}})
    from backend.weather import EFFECTS
    assert routes.race.phenomena[0]["name"] == "super typhoon" and routes.race.weather.pace > EFFECTS["Typhoon"].pace, "worse from the start"
    # off, nothing is held: rubbish in a request changes nothing either
    client.post('/initialize_race', json={**PLAYERS, "track": "monza", "god": {"weather": "Lava", "time": 9999, "sky": "dragons"}})
    assert routes.race.track["weather"]["condition"] != "Lava" and routes.race.track["start_time"] != 9999
