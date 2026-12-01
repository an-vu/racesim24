""" Tests for the rare things the sky and the ground do during a race """

import random

import routes
from backend import phenomena
from backend.tracks import pick_race_day
from backend.weather import EFFECTS
from tests.test_routes import PLAYERS, client      # noqa: F401 (the fixture: a test client with a fresh race)


def day_at(track_id, start, condition="Sunny", forecast=()):
    day = pick_race_day(random.Random(1), track_id, 60)
    day["start_time"] = start
    day["weather"]["condition"] = condition
    day["forecast"] = list(forecast)
    return day


def test_each_one_is_planned_inside_the_race_when_the_day_allows_it():
    rng = random.Random(5)
    for kind, day in (("eclipse", day_at("monza", 13 * 60)), ("bloodmoon", day_at("monza", 22 * 60)),
                      ("meteors", day_at("monza", 22 * 60)), ("aurora", day_at("lofoten", 22 * 60)),
                      ("rainbow", day_at("spa", 13 * 60, "Rain", [{"lap": 20, "condition": "Partly Cloudy"}])),
                      ("earthquake", day_at("suzuka", 14 * 60)), ("surge", day_at("lofoten", 14 * 60, "Blizzard"))):
        planned = phenomena.plan(day, 60, 90, rng, force=kind)
        assert [item["kind"] for item in planned] == [kind], (kind, planned)
        item = planned[0]
        assert 2 <= item["from"] <= item["to"] <= 59
        assert phenomena.amount(item, item["from"] - 1) == 0 and phenomena.amount(item, item["to"] + 1) == 0
        assert all(0 < phenomena.amount(item, lap) <= 1 for lap in range(item["from"], item["to"] + 1))
    assert planned[0]["name"] == "whiteout"
    # an eclipse needs daylight and the moon a dark sky: asked for at the wrong time, nothing comes
    assert phenomena.plan(day_at("monza", 22 * 60), 60, 90, rng, force="eclipse") == []
    assert phenomena.plan(day_at("monza", 13 * 60), 60, 90, rng, force="bloodmoon") == []
    # an eclipse deepens to totality in the middle and lifts again
    eclipse = {"kind": "eclipse", "from": 10, "to": 20}
    depths = [phenomena.amount(eclipse, lap) for lap in range(10, 21)]
    assert max(depths) == depths[5] == 1 and depths[0] < depths[2] < depths[5] > depths[8] > depths[10]


def test_they_are_rare_and_never_two_in_the_sky_at_once():
    rng = random.Random(11)
    races = 3000
    counts = {}
    for index in range(races):
        day = pick_race_day(rng, None, 60)
        planned = phenomena.plan(day, 60, 90, rng)
        assert sum(item["kind"] in phenomena.SKY_KINDS for item in planned) <= 1
        for item in planned:
            counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    assert set(counts) <= set(phenomena.KINDS)
    assert 0.02 * races < sum(counts.values()) < 0.3 * races, counts
    assert all(counts.get(kind, 0) < 0.12 * races for kind in phenomena.KINDS), counts


def test_the_race_says_so_and_an_earthquake_brings_out_the_safety_car(client):
    """Asked for with "sky", an earthquake is planned; on its lap race control says so, the safety car comes out
    while the track is checked, the booth and the Feed talk about it, a driver does on the radio, and the page
    is told the ground is shaking; it's in the highlights after the flag."""
    assert client.post('/initialize_race', json={**PLAYERS, "track": "suzuka", "mode": "f1", "sky": "earthquake"}).status_code == 200
    quake = routes.race.phenomena[-1]
    assert quake["kind"] == "earthquake"
    quake["from"] = quake["to"] = 6
    client.post('/api/race/lap', json={"laps": 6})
    state = client.get('/api/race').get_json()
    assert [item["kind"] for item in state["sky"]] == ["earthquake"] and state["sky"][0]["amount"] == 1
    notices = [event["text"] for event in state["events"] if event["lap"] == 6 and event["kind"] == "control"]
    assert any(text.startswith("EARTHQUAKE · MAGNITUDE") for text in notices)
    # the safety car is out for the inspection (called now, unless a crash had it out already)
    assert state["safety_car"] >= 1 and state["neutral"] == "sc"
    assert "SAFETY CAR DEPLOYED" in notices or any(event.get("code") == "sc_out" and event["lap"] < 6 for event in state["events"])
    # the booth and the Feed say one of their lines about it
    said = [item["text"] for item in state["feed"] if item["lap"] == 6]
    openings = [line.split("{")[0][:16] for _, line in phenomena.BOOTH["earthquake"] + phenomena.POSTS["earthquake"]]
    assert any(text.startswith(opening) for text in said for opening in openings), said
    assert any(event["kind"] == "radio" and event["lap"] == 6 for event in state["events"])
    client.post('/api/race/lap', json={"laps": 1})
    state = client.get('/api/race').get_json()
    assert state["sky"] == [] and any(event["text"] == "TRACK INSPECTED · NO DAMAGE" for event in state["events"])
    client.post('/api/race/lap', json={"laps": 1000})
    assert "The ground shook" in [item["title"] for item in client.get('/api/race').get_json()["highlights"]]


def test_the_worst_of_the_weather_is_slower_and_riskier_until_it_eases(client):
    assert client.post('/initialize_race', json={**PLAYERS, "track": "lofoten", "mode": "sandbox", "laps": 60, "sky": "surge"}).status_code == 200
    race = routes.race
    surge = next(item for item in race.phenomena if item["kind"] == "surge")
    usual = EFFECTS[race.track["weather"]["condition"]]
    assert surge["name"] == phenomena.SURGES[race.track["weather"]["condition"]]
    client.post('/api/race/lap', json={"laps": surge["from"]})
    assert race.weather.pace > usual.pace and race.weather.crash > usual.crash
    assert all(car.weather is race.weather for car in race.cars)
    state = client.get('/api/race').get_json()
    assert state["sky"][0]["kind"] == "surge" and state["sky"][0]["name"] == surge["name"]
    assert any(event["text"] == f"EXTREME WEATHER · {surge['name'].upper()}" for event in state["events"])
    client.post('/api/race/lap', json={"laps": surge["to"] - surge["from"]})
    assert race.weather == usual
    assert any(event["text"] == f"{surge['name'].upper()} EASING" for event in race.events)


def test_every_line_has_a_voice_and_fills_in():
    from backend import feed, radio
    fields = {"track": "Monza", "leader": "Senna", "city": "Monza", "togo": 9, "grip": 40, "magnitude": 4.4, "surge": "whiteout"}
    for kind in phenomena.KINDS:
        assert all(voice in feed.BOOTH and "{" not in line.format(**fields) for voice, line in phenomena.BOOTH[kind])
        assert all(poster in feed.POSTERS and "{" not in line.format(**fields) for poster, line in phenomena.POSTS[kind])
        assert len(radio.LINES[f"sky:{kind}"]) >= 3
        assert kind in feed.FEED_CHANCE and kind in phenomena.NOTICES
