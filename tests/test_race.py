import pathlib
""" Module to run tests for CI Pipeline """

import pytest
from backend.car import Car, PUSH_LEVELS
from backend.car_ai import AI
from backend.race import Race

@pytest.fixture
def race_state():
    """Fixture that initializes a race state with some cars."""
    race = Race()
    cars = [
        Car("Player 1", 2, 30.4, 22.45, -10.65, race, 1),
        Car("Player 2", 3, 30.5, 24.68, -6.72, race, 2),
        AI("HAM", 11, 30.6, 23.42, -13.02, race, 3),
        AI("LOG", 22, 30.7, 20, -20, race, 3)
    ]
    for car in cars:
        race.add_car(car)
    return race

def test_race_initialization(race_state):
    """Test if race initializes correctly with cars."""
    assert race_state.lap == 1
    assert len(race_state.cars) == 4
    assert isinstance(race_state.cars[2], AI)

def test_advance_lap(race_state):
    """Test if laps advance correctly and cars drive."""
    race_state.advance_lap()
    assert race_state.lap == 2
    # Check if car's race time increases (confirming drive method is called)
    assert race_state.cars[0].total_race_time > 0

def test_get_standings(race_state):
    """
    Test to check if the get_standings method returns cars sorted by total_race_time.
    """
    # Get the standings from the race_instance
    standings = race_state.get_standings()

    # Extract total_race_time values from the sorted list
    race_times = [car.total_race_time for car in standings]

    # Check if the list is sorted in ascending order
    assert race_times == sorted(race_times), "Cars are not sorted by total race time"

def test_ai_push_update(race_state):
    """AI cars drive their strategy's push level, or one level harder."""
    race_state.update_ai_push()
    for car in race_state.cars:
        if isinstance(car, AI):
            base = car.strategy[4]
            assert car.push_tire in (base, min(base + 1, 5))

def test_pit_stop(race_state):
    """Test if pit stop resets the car's tire and fuel."""
    car = race_state.cars[0]  # Use the first car (non-AI)
    car.pit_stop()
    assert car.tire_life == 100
    assert car.fuel_level == 100
    assert car.current_laptime_standing == car.fast_lap_time
    assert car.total_race_time > 0  # Pit stop adds 40 seconds

def test_dirty_air_effect(race_state):
    """Test if dirty air effect updates car's race time."""
    # Simulate cars having a dirty air effect.

    race_state.advance_lap()  # Simulate at least one lap
    race_state.calc_dirty_air(force_dirty_air=True)  # Calculate dirty air effect
    standings = race_state.get_standings()

    # Check if dirty air has been applied and the second car's race time has increased
    assert standings[1].total_race_time > standings[0].total_race_time


def test_lap_end(race_state):
    """Test if the race ends after the correct number of laps."""
    race_state.lap = race_state.lap_count - 1
    assert not race_state.race_end()
    race_state.advance_lap()
    assert race_state.race_end()

def test_calc_strat(race_state):
    """
    Tests the calc_strat function
    """
    strat = AI("TES", 11, 30.5, 23.42, -13.02, race_state, 3)
    laps_to_go = 80
    laps_able_to_go_on_tires = 50
    base_lap_time = 30.5
    tire_falloff = 0.05
    wear_percent = 2.0
    init_push_level = 3


    result = strat.calc_strat(
        laps_to_go,
        laps_able_to_go_on_tires,
        base_lap_time,
        tire_falloff,
        wear_percent,
        init_push_level,
    )


    expected_avg_lap_time = 31.92625
    expected_stops = 1
    expected_laps_per_stint = 40
    expected_push_available = 10
    expected_init_push_level = init_push_level

    assert result[0] == pytest.approx(expected_avg_lap_time, 0.01)
    assert result[1] == expected_stops
    assert result[2] == expected_laps_per_stint
    assert result[3] == pytest.approx(expected_push_available, 0.01)
    assert result[4] == expected_init_push_level

def test_crash(race_state, mocker):
    """
    Tests the crash mechanics by mocking random values to ensure a crash occurs
    and verifying the resulting standings and time adjustments.
    """
    # Ensure deterministic behavior:
    # First random call (0-1000) must trigger a crash: return a number <= 50, say 10.
    # Second random call (0-15) chooses the crashed car index, say 1.
    # Then the safety car's laps (3-5) and the sector the incident is in (1-3).
    mocker.patch('random.randint', side_effect=[10, 1, 4, 2])

    standings_before = race_state.get_standings()
    crashed_car_pre = standings_before[1]  # Car at index 1 will "crash"
    times_before = [car.total_race_time for car in standings_before]

    # Trigger the crash logic
    race_state.maybe_crash()

    standings_after = race_state.get_standings()
    times_after = [car.total_race_time for car in standings_after]
    crashed_car_post = standings_after[-1]  # The crashed car should now be at the end

    # Check that the same car ended up last
    assert crashed_car_pre is crashed_car_post, "The expected crashed car did not end up last."

    # Check that the leader's time remains the same
    assert times_after[0] == times_before[0], \
        "Leader's time should remain unchanged after crash."

    # The crashed car should sit exactly 1 second behind the (now second-to-last) car.
    second_to_last_car_time = times_after[-2]
    assert crashed_car_post.total_race_time == pytest.approx(second_to_last_car_time + 1), \
        "Crashed car should have a 1-second penalty added to the next-to-last car's time."


def test_crash_drops_car_to_last_in_full_field(mocker):
    """
    In a full 16 car field, whichever car crashes ends up last, one second behind the pack.
    """
    for crashed_index in (0, 7, 15):
        race = Race()
        for number in range(16):
            race.add_car(Car(f"Car {number}", number, 30.5, 22.45, -10.65, race, 3))
        crashed_car = race.get_standings()[crashed_index]

        mocker.patch('random.randint', side_effect=[10, crashed_index, 4, 2])
        race.maybe_crash()

        standings = race.get_standings()
        assert standings[-1] is crashed_car
        assert crashed_car.total_race_time == pytest.approx(standings[-2].total_race_time + 1)

def test_crash_with_small_field(race_state, mocker):
    """
    A crash never picks a car that is not in the race, whatever the field size.
    """
    spy = mocker.spy(race_state, 'deploy_safety_car')
    mocker.patch('random.randint', side_effect=lambda low, high: 10 if high == 1000 else high)

    race_state.maybe_crash()

    assert spy.call_count == 1
    assert len(race_state.cars) == 4

def test_dirty_air_only_hits_close_cars(race_state):
    """
    Dirty air slows a car only when it is within 0.4 seconds of the car ahead.
    """
    standings = race_state.get_standings()
    for position, car in enumerate(standings):
        car.total_race_time = position * 10.0  # 10 seconds apart, nobody in dirty air

    race_state.calc_dirty_air()

    assert [car.total_race_time for car in standings] == [0.0, 10.0, 20.0, 30.0]

def test_ai_drives_its_strategy(race_state):
    """
    AI cars start the race at the push level their strategy chose.
    """
    for car in race_state.cars:
        if isinstance(car, AI):
            assert car.push_tire == car.strategy[4]

def test_is_finished(race_state):
    """
    The race is finished only after the final lap has been run.
    """
    race_state.lap = race_state.lap_count
    assert not race_state.is_finished()
    race_state.advance_lap()
    assert race_state.is_finished()

def test_force_pit(race_state, mocker):
    """
    Test if running out of fuel forces a pit stop with a time penalty.
    """
    mocker.patch.object(race_state, 'maybe_crash')  # a crash would re-space the field and hide the penalty
    car = race_state.cars[0]  # Use the first car (non-AI)
    car.fuel_level = 0
    pre_force_pit = car.total_race_time
    race_state.next_lap()
    post_force_pit = car.total_race_time

    assert car.tire_life == 100
    assert car.fuel_level == 100
    assert pre_force_pit + 80 <= post_force_pit

def test_push_levels_are_ordered():
    """Higher push levels are faster per lap but wear the tires sooner."""
    paces = [PUSH_LEVELS[level].pace for level in range(1, 6)]
    wears = [PUSH_LEVELS[level].wear for level in range(1, 6)]
    assert paces == sorted(paces, reverse=True)
    assert wears == sorted(wears)

def test_dirty_air_rewards_passing_and_pushing():
    """Better passers and harder pushing lose less time stuck behind another car."""
    race = Race()
    ahead = Car("Ahead", 1, 30.5, 20, -12, race, 3)
    weak = Car("Weak", 2, 30.5, 16, -12, race, 3)
    strong = Car("Strong", 3, 30.5, 26, -12, race, 3)
    assert Race.max_dirty_air(strong, ahead) < Race.max_dirty_air(weak, ahead)

    pushing = Car("Pushing", 4, 30.5, 20, -12, race, 3)
    pushing.edit_push(5)
    cruising = Car("Cruising", 5, 30.5, 20, -12, race, 3)
    cruising.edit_push(1)
    assert Race.max_dirty_air(pushing, ahead) < Race.max_dirty_air(cruising, ahead)

def test_events_logged(race_state, mocker):
    """Crashes and forced pit stops show up in the race feed."""
    mocker.patch('random.randint', side_effect=lambda low, high: 10 if high == 1000 else 0)
    player = next(car for car in race_state.cars if not isinstance(car, AI))
    player.fuel_level = 0

    race_state.next_lap()

    kinds = {event["kind"] for event in race_state.events}
    assert {"crash", "penalty"} <= kinds
    penalty = next(event for event in race_state.events if event["kind"] == "penalty")
    assert penalty["lap"] == 1
    assert penalty["player"] is True
    assert "ran out of fuel" in penalty["text"]

def test_safety_car_squeezes_gaps():
    """Each lap behind the safety car shrinks every gap, never below 0.6 s, and keeps the order."""
    race = Race()
    for number, time in [(1, 100.0), (2, 110.0), (3, 110.2), (4, 150.0)]:
        car = Car(f"Car {number}", number, 30.5, 20, -12, race, 3)
        car.total_race_time = time
        race.cars.append(car)

    race.squeeze_field()

    assert [car.total_race_time for car in race.get_standings()] == pytest.approx([100.0, 104.5, 105.1, 123.01])

def test_safety_car_period(race_state, mocker):
    """A crash brings out the safety car: slow laps, little tire wear, cheaper stops, then green."""
    from backend.car import SC_PIT_TIME, PUSH_LEVELS as LEVELS
    mocker.patch('random.randint', side_effect=lambda low, high: {1000: 10, 5: 3, 3: 2}.get(high, low))
    race_state.maybe_crash(1)
    assert race_state.flag() == "sc" and race_state.safety_car == 3
    codes = [event.get("code") for event in race_state.events if event["kind"] == "control"]
    assert codes == ["incident", "sc_out"]
    assert all(car.caution for car in race_state.cars)
    mocker.stopall()

    car = race_state.cars[0]
    car.edit_push(3)
    tires = car.tire_life
    car.drive()
    assert car.tire_life == pytest.approx(tires - LEVELS[3].wear * 0.45 * car.tire_care)     # each car a little easier or harder on its tires
    assert car.last_lap_time > 30.5 + 8
    before = car.total_race_time
    car.pit_stop()
    assert car.total_race_time == pytest.approx(before + SC_PIT_TIME)

    mocker.patch.object(race_state, 'maybe_crash')
    for _ in range(3):
        race_state.next_lap()
    codes = [event.get("code") for event in race_state.events if event["kind"] == "control"]
    assert "sc_in" in codes and "green" in codes and codes.index("sc_in") < codes.index("green")
    assert race_state.flag() == "green" and not any(car.caution for car in race_state.cars)

def test_race_control_notices(race_state):
    """Track limits and noted incidents come up now and then; noted ones are let go later."""
    class Always:
        def random(self): return 0.0
        def choice(self, items): return items[0]
        def randint(self, low, high): return low
    race_state.radio_rng = Always()
    standings = race_state.get_standings()
    standings[1].total_race_time = standings[0].total_race_time + 0.1
    race_state.race_control(5)
    texts = [event["text"] for event in race_state.events if event["kind"] == "control"]
    assert any("TRACK LIMITS" in text and "LAP TIME DELETED" in text for text in texts)
    assert any("INCIDENT NOTED" in text for text in texts)
    race_state.radio_rng = __import__("random").Random(1)
    race_state.race_control(8)
    assert any("NO FURTHER INVESTIGATION" in event["text"] for event in race_state.events)

def test_every_track_and_condition_can_come_up():
    """Over many races, every track and every kind of weather shows up, with sensible temperatures."""
    import random
    from backend.tracks import TRACKS, pick_race_day
    from backend.weather import EFFECTS

    rng = random.Random(24)
    days = [pick_race_day(rng) for _ in range(3000)]

    assert {day["id"] for day in days} == {track["id"] for track in TRACKS}
    night_tracks = {track["id"] for track in TRACKS if track.get("night")}
    starts = {day["start_time"] for day in days if day["id"] not in night_tracks}
    assert min(starts) >= 5 * 60 and max(starts) <= 21 * 60 and len(starts) >= 5      # from a dawn start to a late one
    assert {day["weather"]["condition"] for day in days} == set(EFFECTS)
    for day in days:
        weather = day["weather"]
        assert weather["low"] < weather["temperature"] <= weather["high"]
        assert weather["surface"] == EFFECTS[weather["condition"]].surface
        assert 0 <= weather["wind"] <= 80 and 0 <= weather["humidity"] <= 100

def test_battles_show_who_is_closing():
    """Each player car's battle names the cars right ahead and behind, the gaps, and which way they're going."""
    from backend.car import Car
    from backend.car_ai import AI
    from backend.race import Race

    race = Race()
    hunted = AI("Kyle Larson", 5, 30.5, 20, -10, race, 3)
    player = Car("Lara Hunt", 3, 30.5, 20, -10, race, 2)
    chaser = AI("Martin Truex Jr.", 19, 30.5, 20, -10, race, 3)
    race.cars = [hunted, player, chaser]

    # the player takes 0.2s a lap out of the car ahead, and the car behind takes 0.5s a lap out of the player
    for lap in range(7):
        hunted.total_race_time = 30.0 * lap
        player.total_race_time = 30.0 * lap + 3.0 - 0.2 * lap
        chaser.total_race_time = 30.0 * lap + 9.0 - 0.5 * lap
        race.record_trace(lap)

    (fight,) = race.battles()
    assert (fight["number"], fight["slot"], fight["name"], fight["position"]) == (3, 2, "Hunt", 2)
    assert fight["ahead"] == {"number": 5, "name": "Larson", "gap": 1.8, "rate": -0.2, "laps": 9, "state": "catching"}
    assert fight["behind"] == {"number": 19, "name": "Truex", "gap": 4.2, "rate": -0.3, "laps": 14, "state": "threat"}

    # behind the safety car the gaps mean nothing
    race.safety_car = 2
    assert {race.battles()[0]["ahead"]["state"], race.battles()[0]["behind"]["state"]} == {"caution"}
    race.safety_car = 0

    # in the lead there is nobody ahead, and with no laps run yet nothing is closing
    player.total_race_time = 0.0
    race.trace = race.trace[:1]
    (fight,) = race.battles()
    assert fight["position"] == 1 and fight["ahead"] is None
    assert fight["behind"]["state"] == "holding" and fight["behind"]["rate"] is None and fight["behind"]["laps"] is None


def test_team_voices_and_odd_events():
    """The crew chief, spotter, strategist and boss speak to the players' drivers about what is really
    happening to their cars, and now and then race control notes something odd."""
    import random
    import routes
    from backend.radio import CHANCE, LINES
    from backend.radio_team import ODD_EVENTS, ROLE_NAMES, TEAM_LINES
    from backend.tracks import TRACK_IDS

    # every line fills in with what the race gives it, every situation has a chance, and the events fit real tracks
    fields = dict(driver="Hunt", rival="Larson", gap="1.2", laps=4, places=3, place=5, loss=24, grip=68, lost=32,
                  surface="wet", tires=11, togo=5, start=9, stage=1, points=8)
    assert set(TEAM_LINES) <= set(CHANCE) and "odd_event" in CHANCE
    for situation, (role, lines) in TEAM_LINES.items():
        assert role in ROLE_NAMES and len(lines) >= 4
        for mood, text in lines:
            assert "{" not in text.format(**fields)
    for index, event in enumerate(ODD_EVENTS):
        assert LINES[f"odd:{index}"] == event["lines"] and len(event["lines"]) >= 3
        assert set(event.get("tracks", [])) <= TRACK_IDS
        assert all("{" not in text.format(rival="Larson") for _, text in event["lines"])

    # over a race the players hear from all four, and only the players do
    random.seed(24)                      # the race rolls the shared dice; the radio has its own
    client = routes.app.test_client()
    client.post('/initialize_race', json={"player1_name": "Han Senna", "player2_name": "Lara Hunt", "track": "singapore", "laps": 267})
    race = routes.race
    race.radio_rng = random.Random(11)
    client.post('/api/race/lap', json={"laps": 267})
    team = [event for event in race.events if event.get("role")]
    assert {event["role"] for event in team} == set(ROLE_NAMES)
    assert all(event["player"] and event["engineer"] and event["kind"] == "radio" for event in team)
    assert all(" 1 laps" not in event["text"] and " 0.0 " not in event["text"] for event in team)
    notices = {event["notice"] for event in ODD_EVENTS}
    odd = [event for event in race.events if event["kind"] == "control" and event["text"] in notices]
    assert len(odd) == len({event["text"] for event in odd}) == len(race.odd_seen), "an odd event happens once a race"
    client.post('/api/race/reset')
    assert not race.team_calls and not race.odd_seen


def test_feed_follows_the_race():
    """The booth and the internet talk about the race that is being run: every line fills in, the posters exist,
    and a race gets commentary and posts from the first lap to the flag."""
    import random
    import routes
    from backend.feed import BOOTH, BOOTH_LINES, DRIVER_REPLIES, FEED_CHANCE, POSTERS, POSTS, REPLIES
    from backend.names import surname

    fields = dict(leader="Larson", driver="Hunt", rival="Hamlin", track="Monza", place=3, togo=5, lap=40, laps=267, temp=81,
                  wind=12, grip=68, surface="wet", gap="1.2", best="30.391", bestby="Gibbs", p1="Senna", p2="Hunt",
                  team="Hendrick Motorsports", home="Elk Grove, California", wins=6, rank=6, series="the Cup Series",
                  finish=12.9, led="1,700 laps led", pit=40, scpit=24, penalty=80,
                  city="Monza", sky="sunshine", Sky="Sunshine", time="2:00 pm", daypart="afternoon", Daypart="Afternoon",
                  humid=50, high=81, low=60, stage=1,
                  # the weather on its way, and the time elsewhere
                  coming="a thunderstorm", Coming="A thunderstorm", mins=12, wasword="fog", owl="Tokyo", owltime="3:12 am",
                  hometime="4:40 am",
                      # the race's title, and what the sky and the ground do (backend/phenomena.py)
                      event="Italian Grand Prix", EVENT="ITALIAN GRAND PRIX", running="4th running of the", magnitude=4.4,
                      surge="whiteout")
    assert set(BOOTH_LINES) | set(POSTS) <= set(FEED_CHANCE)
    for situation, lines in BOOTH_LINES.items():
        assert all(voice in BOOTH and "{" not in text.format(**fields) for voice, text in lines), situation
    for situation, posts in POSTS.items():
        assert all(poster in POSTERS and "{" not in text.format(**fields) for poster, text in posts), situation

    assert set(REPLIES) == {group for _, _, group in POSTERS.values()}
    for group, replies in REPLIES.items():
        assert all(poster in POSTERS and text.format(**fields, to="espn").startswith("@espn ") for poster, text in replies), group

    random.seed(24)
    client = routes.app.test_client()
    client.post('/initialize_race', json={"player1_name": "Han Senna", "player2_name": "Lara Hunt", "track": "monza", "laps": 267})
    race = routes.race
    race.radio_rng = random.Random(11)
    client.post('/api/race/lap', json={"laps": 267})
    feed = client.get('/api/race').get_json()["feed"]
    assert {item["kind"] for item in feed} == {"booth", "social"} and len(feed) > 100
    # before the start there are a few things to read: the booth (first its welcome to the race by its title),
    # then posts; then the race, to the flag
    before = [item for item in feed if item["lap"] == 0]
    assert 4 <= len([item for item in before if not item.get("reply_to")]) <= 6
    assert race.track["event"]["title"].lower() in before[0]["text"].lower()
    assert before[0]["kind"] == "booth" and feed[:len(before)] == before
    assert feed[len(before)]["lap"] == 1 and feed[-1]["lap"] == 267
    grid_calls = [event for event in race.events if event["lap"] == 0 and event["kind"] == "radio"]
    assert len(grid_calls) == 4 and sum(1 for event in grid_calls if event.get("role")) == 2
    winner = surname(min(race.cars, key=lambda car: car.total_race_time).name)
    assert any(winner in item["text"] for item in feed if item["lap"] == 267), "the finish names the winner"
    assert all(" 1 laps" not in item["text"] for item in feed)
    # people answer each other, never themselves, and each answer comes right after what it answers
    replies = [(at, item) for at, item in enumerate(feed) if item.get("reply_to")]
    assert len(replies) > 10
    assert all(feed[at - 1]["handle"] == item["reply_to"] != item["handle"] and item["text"].startswith("@" + item["reply_to"]) for at, item in replies)
    # the drivers answer too, when a post names them
    drivers = {car.name for car in race.classified()}          # a car out of the race still talks
    from_drivers = [(at, item) for at, item in replies if item["group"] == "driver"]
    def thread_start(at):
        while feed[at].get("reply_to"):
            at -= 1
        return feed[at]
    # a driver answers a post that named them, or joins a fight under one
    assert all(item["who"] in drivers and (surname(item["who"]) in feed[at - 1]["text"] or surname(item["who"]) in thread_start(at)["text"])
               for at, item in from_drivers)
    # (whether one turns up in a given race is down to the dice, so ask until one does)
    named = next(car for car in race.cars if car.ai_or_player == 3)
    for _ in range(300):
        race.feed.append({"lap": 1, "kind": "social", "who": "ESPN", "voice": "espn", "handle": "espn", "group": "media",
                          "text": f"{surname(named.name)} leads.", "likes": 1, "reposts": 0})
        race.feed_said.clear()
        race.reply("espn", "espn", "media", 1, fields, 1.0)
        if race.feed[-1].get("group") == "driver" or race.feed[-2].get("group") == "driver":
            break
    else:
        raise AssertionError("no driver ever answered a post that named them")
    assert all(text.format(to="espn").startswith("@espn ") for text in DRIVER_REPLIES)
    # and the booth is more than two people
    assert len({item["who"] for item in feed if item["kind"] == "booth"}) >= 8
    assert all(item["likes"] > 0 and item["handle"] for item in feed if item["kind"] == "social")
    client.post('/api/race/reset')
    assert not race.feed and not race.feed_said


def test_the_finished_screen_has_the_race_story():
    """After the flag there are 8 to 15 things to read about the race that was run: its numbers, the booth, the boss
    to each player, the driver who came second, and the internet (and the highlights' own posts among them). They
    don't change if the page is loaded again."""
    import random
    import routes
    from backend.feed import AFTER_BOOTH, AFTER_POSTS, AFTERMATH, BOOTH, POSTERS
    from backend.names import surname

    fields = dict(winner="Larson", second="Hamlin", third="Bell", margin="0.39", laps=60, track="Monza", changes="4 lead changes",
                  crashes="2 crashes", best="30.391", bestby="Gibbs", mover="Hunt", gained=9)
    assert all(voice in BOOTH and "{" not in text.format(**fields) for voice, text in AFTER_BOOTH)
    assert all(poster in POSTERS and "{" not in text.format(**fields) for poster, text in AFTER_POSTS)

    random.seed(7)
    client = routes.app.test_client()
    client.post('/initialize_race', json={"player1_name": "Han Senna", "player2_name": "Lara Hunt", "track": "monza"})
    race = routes.race
    race.radio_rng = random.Random(3)
    assert client.get('/api/race').get_json()["aftermath"] == []
    client.post('/api/race/lap', json={"laps": 60})
    state = client.get('/api/race').get_json()
    story = state["aftermath"]
    own = [item for item in story if not item.get("highlight")]       # (the highlights' posts are in the Feed too)
    assert state["finished"] and AFTERMATH[0] <= len(own) <= AFTERMATH[1]
    kinds = [item["kind"] for item in own]
    assert {"stat", "booth", "radio", "social"} == set(kinds) and kinds.count("radio") == 3
    assert {"social", "press", "team"} <= {item["kind"] for item in story if item.get("highlight")} <= {"social", "press", "team", "radio"}
    winner, second = state["cars"][0], state["cars"][1]
    stats = {item["label"]: item["text"] for item in story if item["kind"] == "stat"}
    margin = second["total_race_time"] - winner["total_race_time"]
    assert stats["Winning margin"] == (f"{margin:.2f}s" if margin < 10 else f"{margin:.1f}s")
    assert stats["Lead changes"] == str(state["lead_changes"]) and "Fastest lap" in stats
    bosses = [item for item in story if item.get("role") == "boss"]
    assert [item["who"] for item in bosses] == ["Han Senna's team boss", "Lara Hunt's team boss"]
    assert any(item["who"] == second["name"] for item in story if item["kind"] == "radio")
    assert any(surname(winner["name"]) in item["text"] for item in story if item["kind"] in ("booth", "social"))
    assert client.get('/api/race').get_json()["aftermath"] == story

    # and the awards, each from what happened
    awards = {award["title"]: award for award in state["awards"]}
    names = {car["name"]: car for car in state["cars"]}
    assert {"Driver of the Day", "Fastest Lap", "Easy on the Car", "Rookie of the Race", "Wooden Spoon"} <= set(awards)
    assert all(award["who"] in names and award["detail"] for award in awards.values())
    assert awards["Fastest Lap"]["who"] == state["fastest_lap"]["name"] and awards["Wooden Spoon"]["who"] == state["cars"][-1]["name"]
    rookie = next(car for car in state["cars"] if car["ai_or_player"] != 3)
    assert awards["Rookie of the Race"]["who"] == rookie["name"] and awards["Rookie of the Race"]["slot"] == rookie["ai_or_player"]
    if "Lap Leader" in awards:
        assert awards["Lap Leader"]["who"] == max(state["cars"], key=lambda car: car["laps_led"])["name"]
    if "Hard Charger" in awards:
        gains = {car["name"]: car["grid"] - place for place, car in enumerate(state["cars"], start=1)}
        assert gains[awards["Hard Charger"]["who"]] == max(gains.values()) > 0
    client.post('/api/race/reset')
    assert race.aftermath == [] and race.lead_changes == 0 and race.awards == []


def test_readouts_have_their_figures():
    """The pit wall's readouts: a stop costs less behind the safety car, and the weather says how much grip and which way the wind blows."""
    import random
    from backend.car import PIT_STOP_TIME, SC_PIT_TIME
    from backend.race import Race
    from backend.weather import EFFECTS, air, describe

    race = Race()
    assert race.pit_loss() == PIT_STOP_TIME
    race.safety_car = 3
    assert race.pit_loss() == SC_PIT_TIME < PIT_STOP_TIME

    assert describe("Sunny")["grip"] == 100
    assert describe("Blizzard")["grip"] < describe("Downpour")["grip"] < describe("Rain")["grip"] < describe("Fog")["grip"] < 100
    assert all(0 < describe(condition)["grip"] <= 100 for condition in EFFECTS)
    rng = random.Random(3)
    assert all(0 <= air(condition, rng)["wind_from"] < 360 for condition in EFFECTS)


def test_night_tracks_start_after_dark():
    """A track that only races at night never starts in daylight, and its whole race is dark."""
    import random
    from backend.tracks import TRACKS, pick_race_day

    rng = random.Random(24)
    night_tracks = {track["id"] for track in TRACKS if track.get("night")}
    assert {"shuto", "singapore", "lasvegas"} <= night_tracks

    for track_id in night_tracks:
        starts = {pick_race_day(rng, track_id)["start_time"] for _ in range(200)}
        # the page shows full night from 21:00 to 05:00, and a race runs a bit over two hours
        assert min(starts) >= 21 * 60 and max(starts) + 150 <= 29 * 60 and len(starts) >= 2


def test_extreme_weather_fits_the_place():
    """Each track only gets the wild weather its climate allows, and the temperature matches it."""
    import random
    from backend.tracks import TRACKS, pick_race_day
    from backend.weather import EXTREME

    for track in TRACKS:
        assert track["extremes"] and set(track["extremes"]) <= set(EXTREME)
        assert all(weight > 0 for weight in track["extremes"].values())

    rng = random.Random(5)
    for track in TRACKS:
        allowed = {"Sunny", "Partly Cloudy", "Cloudy", "Rain"} | set(track["extremes"])
        for _ in range(150):
            weather = pick_race_day(rng, track["id"])["weather"]
            assert weather["condition"] in allowed
            assert weather["extreme"] == (weather["condition"] in EXTREME)
            if weather["condition"] in ("Snow", "Blizzard"):
                assert weather["high"] <= 35
            if weather["condition"] == "Heatwave":
                assert weather["high"] > track["temperature"][1]

def test_weather_changes_the_racing(race_state):
    """Bad weather slows every lap, changes tire wear, and makes crashes likelier."""
    import random
    from backend.tracks import pick_race_day
    from backend.weather import EFFECTS

    race = Race()
    day = pick_race_day(random.Random(1), "lofoten")
    day["weather"]["condition"] = "Blizzard"
    race.set_track(day)
    calm_car = Car("Calm", 7, 30.5, 22.45, -10.65, race_state, 1)
    snowed_in = Car("Snowed", 8, 30.5, 22.45, -10.65, race_state, 1)
    race.add_car(snowed_in)
    assert snowed_in.weather is EFFECTS["Blizzard"] and race.weather is EFFECTS["Blizzard"]

    for car in (calm_car, snowed_in):
        car.edit_push(3)
        car.total_race_time = 0
        car.drive()
    assert snowed_in.tire_life == pytest.approx(100 - PUSH_LEVELS[3].wear * 0.70)
    assert snowed_in.last_lap_time > calm_car.last_lap_time + 4.8 * 0.5

    # The planner knows: slower to the flag, but the tires last longer
    assert snowed_in.time_to_finish(3, 100) > calm_car.time_to_finish(3, 100) + 100
    assert snowed_in.laps_left()[2] >= calm_car.laps_left()[2]

    # A crash roll of 40 out of 1000 is a crash in a blizzard (about 52) but not on a calm day (20)
    calm_race = Race()
    for each in (race, calm_race):
        each.add_car(Car("A", 1, 30.5, 22.45, -10.65, race_state, 1))
        each.events = []
    original = random.randint
    random.randint = lambda a, b: 40 if (a, b) == (0, 1000) else original(a, b)
    try:
        race.maybe_crash(1)
        calm_race.maybe_crash(1)
    finally:
        random.randint = original
    assert [event["kind"] for event in race.events] == ["crash", "control", "control"]   # and the safety car
    assert calm_race.events == []

def test_random_names_mix_legends():
    """Names pair any first name with any last name, from the racing legends and the pop
    culture icons, never repeating, so a real full name can come up too."""
    import random
    from backend.names import ICONS, LEGENDS, FIRST_NAMES, LAST_NAMES, random_names

    assert len(LEGENDS) == 50
    assert len(FIRST_NAMES) - 50 >= 100 and len(LAST_NAMES) - 50 >= 100, "over 100 new names each"
    # the names come from racing and car culture, not from anywhere famous
    assert not {"Naruto", "Goku", "Sasuke", "Skywalker", "Vader", "Kratos", "Corleone"} & set(FIRST_NAMES + LAST_NAMES)
    assert {"Toretto", "McQueen", "Fujiwara", "Shelby"} <= set(LAST_NAMES)
    assert len(FIRST_NAMES) == len(set(FIRST_NAMES)) and None not in FIRST_NAMES + LAST_NAMES
    names = random_names(2000, rng=random.Random(7))
    assert len(set(names)) == 2000
    valid = {f"{first} {last}" for first in FIRST_NAMES for last in LAST_NAMES}
    assert set(names) <= valid
    real = {f"{first} {last}" for first, last, _ in LEGENDS + ICONS if first and last}
    assert set(names) & real, "with 2000 names, some real full names should show up"

def test_tracks_are_complete():
    """Every track has what the picker and the map need."""
    from backend.tracks import TRACKS

    assert len(TRACKS) == 34
    assert len({track["id"] for track in TRACKS}) == 34
    for track in TRACKS:
        assert track["short"] and track["name"] and track["location"]
        assert track["series"] in {"Oval", "Formula 1", "Street", "Road course", "Figure 8"}
        assert track["direction"] in {"with", "against"}
        assert track["outline"].startswith("M") and track["outline"].endswith("Z")
        lat, lon = track["coords"]
        assert -90 <= lat <= 90 and -180 <= lon <= 180
        assert (pathlib.Path("frontend/static") / track["photo"]).is_file()
        assert (pathlib.Path("frontend/static") / track["thumb"]).is_file()
        x, y = track["start"]
        assert 0 <= x <= 400 and 0 <= y <= 160

def test_fastest_lap_and_flags(race_state, mocker):
    """The race keeps its fastest lap, and shows the safety car flag while it's out."""
    mocker.patch.object(race_state, 'maybe_crash')
    assert race_state.fastest_lap is None
    assert race_state.flag() == "green"

    for _ in range(3):
        race_state.next_lap()
    fastest = race_state.fastest_lap
    assert fastest["time"] == min(car.best_lap_time for car in race_state.cars)
    assert all(car.best_lap_time <= car.last_lap_time for car in race_state.cars)

    race_state.safety_car = 2
    assert race_state.flag() == "sc"
    race_state.lap = race_state.lap_count + 1
    assert race_state.flag() == "checkered"

def test_laps_left():
    """Laps left on tires and fuel follow the push level's wear."""
    race = Race()
    car = Car("Solo", 2, 30.5, 20, -12, race, 1)
    assert car.laps_left() == (45, 62, 45)      # push 3 wears 2.2% a lap
    car.edit_push(5)
    tires, fuel, stint = car.laps_left()
    assert tires < 45 and stint < 45 and fuel == 62
    car.tire_life = 10
    car.pit_stop()
    assert car.pit_stops == 1 and car.laps_left()[0] == stint

def test_planner_attacks_when_tires_last_to_the_flag():
    """With fresh tires that last to the flag, the planner pushes as hard as it can,
    but a short sprint isn't worth switching for."""
    race = Race()
    car = Car("Solo", 2, 30.5, 20, -12, race, 1)
    assert car.plan_push(28) == 5
    assert car.plan_push(5) == 3

def test_planner_conserves_to_save_a_stop():
    """When harder pushing would need one more stop, the planner backs off."""
    race = Race()
    car = Car("Solo", 2, 30.5, 20, -12, race, 1)
    car.tire_life = 60
    car.fuel_level = 100
    # 40 laps to go: push 1 (wear 1.55) makes it on these tires; push 5 (wear 3.2) would need a stop
    assert car.plan_push(38) < 3

def test_auto_strategy_logs_changes(race_state, mocker):
    """Cars with auto-strategy get their push level set each lap, and each change is logged."""
    mocker.patch.object(race_state, 'maybe_crash')
    player = next(car for car in race_state.cars if not isinstance(car, AI))
    player.auto_strategy = True
    race_state.lap = race_state.lap_count - 27     # 28 laps to the flag on fresh tires

    race_state.next_lap()

    assert player.push_tire == 5
    assert any(event["kind"] == "strategy" and event["car"] == player.number for event in race_state.events)

def test_radio_lines_fill_in():
    """Every radio line and exchange fills in cleanly, with no leftover {placeholders}."""
    import random
    from backend.radio import CHANCE, EXCHANGES, LINES, radio_exchange, radio_line

    moods = {"angry", "calm", "cocky", "funny", "happy", "sad"}
    rng = random.Random(1)
    for situation, lines in LINES.items():
        for _ in range(len(lines) * 4):
            mood, text = radio_line(situation, rng, name="Ann", rival="Bo", victim="Cy", places=4, place=7)
            assert mood in moods
            assert "{" not in text and "}" not in text
    for situation, talks in EXCHANGES.items():
        assert situation in CHANCE
        for _ in range(len(talks) * 4):
            for role, mood, text in radio_exchange(situation, rng, a="Ann", b="Bo"):
                assert role in {"a", "b", "eng"} and mood in moods
                assert "{" not in text and "}" not in text

def test_radio_lines_do_not_repeat():
    """Nothing is said twice until every line that fits has had its turn, and nothing more
    than MOST_TIMES times; then there's nothing left to say."""
    import random
    from collections import Counter
    from backend import radio

    rng = random.Random(2)
    said = Counter()
    pool = len(radio.LINES["storm"]) + len(radio.LINES["hail"])
    first = [radio.radio_line(("storm", "hail"), rng, said, rival="Bo")[1] for _ in range(pool)]
    assert len(set(first)) == pool, "a line came back before the others had their turn"
    again = [radio.radio_line(("storm", "hail"), rng, said, rival="Bo")[1] for _ in range(pool * (radio.MOST_TIMES - 1))]
    assert set(again) == set(first)
    assert radio.radio_line(("storm", "hail"), rng, said) is None
    assert radio.radio_line("storm", rng, said) is None          # the storm lines are used up for hail and all
    assert radio.radio_line("rain", rng, said) is not None       # other lines aren't

    talks = len(radio.EXCHANGES["lead_change"])
    openers = [radio.radio_exchange("lead_change", rng, said, a="Ann", b="Bo")[0][2] for _ in range(talks)]
    assert len(set(openers)) == talks
    for _ in range(talks * (radio.MOST_TIMES - 1)):
        assert radio.radio_exchange("lead_change", rng, said, a="Ann", b="Bo")
    assert radio.radio_exchange("lead_change", rng, said, a="Ann", b="Bo") == []

def test_radio_fits_the_weather_and_the_track():
    """Every kind of weather and every track has lines of its own, and a change of weather
    maps to the right ones."""
    from backend import radio
    from backend.tracks import TRACKS
    from backend.weather import EFFECTS

    for condition in list(EFFECTS) + ["Sunny", "Partly Cloudy", "Cloudy"]:
        talk, pools = radio.WEATHER_TALK[condition]
        assert talk in radio.CHANCE and pools and all(pool in radio.LINES for pool in pools)
        if condition not in radio.FAIR:
            assert radio.WEATHER_WORDS[condition]
    assert radio.WEATHER_TALK["Typhoon"][1] != radio.WEATHER_TALK["Hail"][1]
    for track in TRACKS:
        assert len(radio.LINES[f"track:{track['id']}"]) >= 5

    change = radio.weather_change
    assert change("Rain", "Cloudy") == "rain" and change("Typhoon", "Rain") == "storm"
    assert change("Sunny", "Rain") == "clear" and change("Cloudy", "Blizzard") == "clear"
    assert change("Cloudy", "Sunny") == "cloud" and change("Sunny", "Cloudy") is None
    assert change("Heatwave", "Sunny") == "heat" and change("Sunny", "Heatwave") is None
    for turning in ("rain", "storm", "snow", "fog", "sand", "heat", "clear", "cloud"):
        assert radio.LINES[f"forecast_{turning}"] and radio.LINES[f"arrival_{turning}"]

def test_radio_reacts_to_the_forecast(race_state, mocker):
    """Race control's heads-up gets a driver and a player's engineer talking about what's
    coming, and the lap it turns gets a reaction too."""
    import random
    from backend import radio
    from backend.tracks import pick_race_day
    from backend.weather import WARNING_LAPS

    mocker.patch.dict(radio.CHANCE, {"forecast": 1.0, "forecast_talk": 1.0, "arrival": 1.0})
    mocker.patch('backend.race.messages_this_lap', return_value=5)
    mocker.patch('random.randint', return_value=500)          # nobody crashes
    day = pick_race_day(random.Random(1), "spa")
    day["weather"]["condition"] = "Cloudy"
    day["forecast"] = [{"lap": 14, "condition": "Thunderstorm"}]
    race_state.set_track(day)
    race_state.radio_rng.seed(5)
    for _ in range(14):
        race_state.next_lap()

    radio_on = lambda lap: [event for event in race_state.events if event["kind"] == "radio" and event["lap"] == lap]
    fill = lambda pool: {text.format(rival=car.name, name="") for _, text in radio.LINES[pool] for car in race_state.cars}
    heads_up = radio_on(14 - WARNING_LAPS)
    assert any(event["text"] in fill("forecast_storm") for event in heads_up)
    assert any(event.get("engineer") and "a thunderstorm" in event["text"] for event in heads_up)
    assert any(event["text"] in fill("arrival_storm") for event in radio_on(14))
    assert race_state.track["weather"]["condition"] == "Thunderstorm"

def test_winner_lines():
    """The winner's lines fill in, fit the kind of win, and don't repeat race after race."""
    import random
    from backend import radio

    for line in radio.LINES["finish_win"] + [line for lines in radio.WIN_MOMENTS.values() for line in lines]:
        text = radio._fill(line[1], {"rival": "Bo", "margin": "0.2", "track": "Monza"})
        assert line[0] in {"angry", "cocky", "funny", "calm"}
        assert "{" not in text and "}" not in text

    radio._recent_wins.clear()
    rng = random.Random(4)
    photo = {radio._fill(text, {"rival": "Bo", "margin": "0.2"}) for _, text in radio.WIN_MOMENTS["photo"]}
    picks = [radio.winner_line(rng, ["photo"], rival="Bo", margin="0.2")[1] for _ in range(40)]
    assert 10 <= sum(text in photo for text in picks) < 40, "photo finish lines should come up often, not always"

    radio._recent_wins.clear()
    picks = [radio.winner_line(rng)[1] for _ in range(60)]
    assert len(set(picks)) == 60, "a winner's line came back within 60 races"

def test_crash_gets_on_the_radio(race_state, mocker):
    """A driver who crashes always gets on the radio, and no lap goes over the limit."""
    from backend.radio import MAX_PER_LAP

    race_state.radio_rng.seed(3)
    mocker.patch('random.randint', side_effect=lambda low, high: 10 if high == 1000 else 1)
    crashed = race_state.get_standings()[1]

    race_state.next_lap()

    radio = [event for event in race_state.events if event["kind"] == "radio"]
    assert any(event["car"] == crashed.number and event["speaker"] == crashed.name for event in radio)
    assert len(radio) <= MAX_PER_LAP

def test_radio_over_a_whole_race():
    """Over a full race the radio stays busy, some laps get chatty, none floods."""
    from collections import Counter
    from backend.radio import MAX_PER_LAP

    race = Race()
    for number in range(16):
        race.add_car(Car(f"Driver {number}", number, 30.5, 20, -12, race, 3))
    race.radio_rng.seed(5)
    for _ in range(race.lap_count):
        race.next_lap()

    radio = [event for event in race.events if event["kind"] == "radio"]
    per_lap = Counter(event["lap"] for event in radio)
    assert 40 <= len(radio) <= 800
    # an exchange is one call of up to three lines; the last lap adds the finish
    assert max(count for lap, count in per_lap.items() if lap != race.lap_count) <= MAX_PER_LAP * 3
    assert any(count >= 3 for count in per_lap.values())

def test_radio_exchanges_and_finish():
    """Over a full race drivers trade lines with each other, and the finish gets its say."""
    race = Race()
    for number in range(14):
        race.add_car(Car(f"Driver {number}", number, 30.5, 20, -12, race, 3))
    player = Car("Ann", 99, 30.5, 20, -12, race, 1)
    race.add_car(player)
    race.radio_rng.seed(11)
    for _ in range(race.lap_count):
        race.next_lap()

    radio = [event for event in race.events if event["kind"] == "radio"]
    by_lap = {}
    for event in radio:
        by_lap.setdefault(event["lap"], set()).add(event["speaker"])
    assert any(len(speakers) >= 2 for speakers in by_lap.values()), "no back-and-forth all race"
    final = [event for event in radio if event["lap"] == race.lap_count]
    assert race.winner_quote and any(event["text"] == race.winner_quote for event in final)
    assert any(event["car"] == race.get_standings()[0].number for event in final)
    assert any(event["car"] == player.number for event in final) or race.get_standings()[0] is player

def test_pit_window(race_state):
    """The next stop's window sits between the earliest sensible lap and running out, the
    ideal lap is inside it, and a stop costs the places of the cars less than a stop behind."""
    race = Race()
    cars = [Car(f"Car {n}", n, 30.5, 22.45, -10.65, race_state, 1) for n in range(4)]
    for car in cars:
        race.cars.append(car)
    for i, car in enumerate(cars):
        car.total_race_time = 1000 + i * 15          # 15 s apart
        car.edit_push(3)
    race.lap = 41

    window = race.pit_window(cars[0])
    assert window["stops"] >= 1
    assert race.lap - 1 <= window["open"] <= window["ideal"] <= window["close"]
    assert all(window["close"] < lap for lap in window["later"])
    assert len(window["later"]) == window["stops"] - 1
    # The two cars 15 s and 30 s behind would get by; the one 45 s behind wouldn't
    assert window["place"] == 1 and window["place_if_stop"] == 3
    # Behind the safety car a stop costs less: only the car 15 s behind gets by
    race.set_caution(True)
    assert race.pit_window(cars[0])["place_if_stop"] == 2
    race.set_caution(False)

    # Near the end, with enough left on board: no stop
    race.lap = race.lap_count - 5
    assert race.pit_window(cars[0])["stops"] == 0
    assert race.pit_window(cars[0])["open"] is None

def test_weather_forecast_changes_mid_race(race_state):
    """The forecast moves the weather on step by step, only to kinds the track allows, with a
    heads-up from race control first; the racing effects switch over when it changes."""
    import random
    from backend.tracks import TRACKS, pick_race_day
    from backend.weather import NEXT, EFFECTS, WARNING_LAPS, odds

    rng = random.Random(9)
    changed = 0
    for _ in range(300):
        day = pick_race_day(rng, lap_count=267)
        track = next(t for t in TRACKS if t["id"] == day["id"])
        allowed = {name for name, _ in odds(track)}
        previous, last_lap = day["weather"]["condition"], 0
        for change in day["forecast"]:
            assert change["condition"] in NEXT[previous] and change["condition"] in allowed
            assert change["lap"] >= last_lap + 30 and change["lap"] <= 267 - 15
            previous, last_lap = change["condition"], change["lap"]
        changed += bool(day["forecast"])
    assert 100 < changed < 220      # about half the races

    day = pick_race_day(random.Random(1), "spa")
    day["weather"]["condition"] = "Cloudy"
    day["forecast"] = [{"lap": 20, "condition": "Rain"}]
    race_state.set_track(day)
    race_state.update_weather(20 - WARNING_LAPS)
    assert race_state.events[-1]["text"] == f"RAIN EXPECTED IN {WARNING_LAPS} LAPS"
    race_state.update_weather(20)
    assert race_state.track["weather"]["condition"] == "Rain" and race_state.track["weather"]["surface"] == "Wet"
    assert race_state.weather is EFFECTS["Rain"] and all(car.weather is EFFECTS["Rain"] for car in race_state.cars)
    assert race_state.events[-1]["kind"] == "weather" and race_state.events[-1]["code"] == "change"


def test_times_are_real_seconds_at_the_track():
    """The engine keeps its own seconds; a race scales them to the track's real lap, and quotes laps past a minute in minutes."""
    from backend.modes import ENGINE_LAP, lap_seconds
    from backend.tracks import TRACK_BY_ID

    assert lap_seconds("f1", TRACK_BY_ID["monza"]) == 83.0 and lap_seconds("nascar", TRACK_BY_ID["daytona"]) == 47.5
    # a stock car is slower round a circuit, a Formula 1 car quicker round an oval
    assert lap_seconds("nascar", TRACK_BY_ID["cota"]) > lap_seconds("f1", TRACK_BY_ID["cota"])
    assert lap_seconds("f1", TRACK_BY_ID["indianapolis"]) < lap_seconds("nascar", TRACK_BY_ID["indianapolis"])

    race = Race()
    assert race.real(30.5) == 30.5 and race.lap_text(30.5) == "30.500"      # no track set: the engine's own seconds
    race.scale = 83.0 / ENGINE_LAP
    assert race.real(ENGINE_LAP) == pytest.approx(83.0)
    assert race.lap_text(ENGINE_LAP) == "1:23.000" and race.lap_text(22.0) == "59.869"


def test_the_picker_lists_the_tracks_by_kind_and_the_circuits_by_the_season():
    """The track picker's order: the ovals, the Grand Prix circuits in the order of the Formula 1 season (the
    Nürburgring, not on the calendar, last), then the made-up tracks. Every track is there once."""
    from backend.tracks import MADE_UP, SEASON, TRACKS, picker_order
    listed = picker_order()
    assert sorted(track["id"] for track in listed) == sorted(track["id"] for track in TRACKS)
    groups = [track["group"] for track in listed]
    assert groups == sorted(groups, key=("oval", "circuit", "madeup").index)
    assert [track["id"] for track in listed if track["group"] == "oval"] == ["daytona", "indianapolis", "bristol", "martinsville"]
    circuits = [track["id"] for track in listed if track["group"] == "circuit"]
    assert circuits == list(SEASON) and circuits[0] == "albertpark" and circuits[-2:] == ["yasmarina", "nurburgring"]
    assert [track["id"] for track in listed if track["group"] == "madeup"] == list(MADE_UP)
    assert "hagiang" in MADE_UP and all("group" not in track for track in TRACKS)


def test_the_last_car_running_is_never_retired():
    """A race always has someone to take the flag: when every other car is out, the one left can't be retired
    (a long oval endurance race once lost all sixteen, and could never finish)."""
    from types import SimpleNamespace
    from backend import cup
    race = SimpleNamespace(cars=["a", "b", "c"], retired=[])
    for lap, car in enumerate(["a", "b", "c"], start=1):
        cup.retire(race, car, lap, "crash")
    assert race.cars == ["c"] and [entry["car"] for entry in race.retired] == ["a", "b"]
