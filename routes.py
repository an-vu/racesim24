#!/usr/bin/env python3

""" Module to run the flask api """

import csv, os, random, re
from datetime import datetime
from flask import Flask, render_template, jsonify, redirect, request, send_from_directory, url_for
from backend.car import COMPOUNDS, Car
from backend.car_ai import AI
from backend.race import Race, restart
from backend.tracks import TRACKS, TRACK_BY_ID, TRACK_IDS, pick_race_day
from backend.modes import (ENDURANCE_START, ENGINE_LAP, MODES, SANDBOX_CHOICES, SANDBOX_LAPS, lap_seconds, race_laps, rules,
                           setup_modes)
from backend.drivers import (FICTIONAL, FICTION_CHANCE, HISTORY, PORTRAITS, PROFILES, REAL_NUMBERS, SCREEN, SCREEN_TIMELINE,
                             flag_and_age, headline, profile_of)
from backend import leaderboard
from backend.names import F1_DRIVERS, FIRST_NAMES, LAST_NAMES, REAL_DRIVERS, random_names, surname

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AI_CAR_INFO = os.path.join(BASE_DIR, "ai_car_info.csv")
F1_CAR_INFO = os.path.join(BASE_DIR, "f1_car_info.csv")
FIELD_SIZE = 14          # AI cars in a race
VERSION_FILE = os.path.join(BASE_DIR, "VERSION")
PLAYER_CAR_NUMBERS = (2, 3)      # when the page doesn't say
FLAG_EMOJI = re.compile("[\U0001F1E6-\U0001F1FF]{2}")     # a country's flag: two regional indicator letters

class RS24App(Flask):
    """Flask, letting browsers keep images and map data for a week instead of checking them on
    every load (CSS and JavaScript are still checked, so changes show up right away)."""

    def get_send_file_max_age(self, filename):
        if filename and filename.startswith(("images/", "data/")):
            return 7 * 24 * 60 * 60
        return super().get_send_file_max_age(filename)


app = RS24App(__name__,  template_folder="frontend/templates", static_folder="frontend/static")

# Initialize the actual race instance
race = Race()

def read_version():
    """The release name from the VERSION file, e.g. rs24x26.1128.0607.12."""
    try:
        with open(VERSION_FILE, encoding="utf-8") as file:
            return file.read().strip()
    except OSError:
        return "dev"

def short_build(version):
    """
    The build shown after the name, matching the git tag: rs24x26.1128.0607.12 -> x26.1128.0607.12.
    Releases were named racesim24x26.MMDD.HHMMSS until Nov 28, 2026; those still work.
    """
    for prefix in ("rs24", "racesim24"):
        if version.startswith(prefix):
            return version[len(prefix):]
    return ""

def asset(filename):
    """
    A static file's address with the file's date in it. Browsers keep static files for a
    week, so a changed file needs a new address to be fetched again.
    """
    try:
        stamp = int(os.path.getmtime(os.path.join(app.static_folder, filename)))
    except OSError:
        stamp = 0
    return url_for('static', filename=filename, v=stamp)

@app.context_processor
def inject_version():
    """Makes {{ version }}, the short {{ build }} and {{ asset(...) }} available in every page."""
    version = read_version()
    return {"version": version, "build": short_build(version), "asset": asset}

def get_player_car(data):
    """
    Look up the player car named by the 'number' field of a request body.

    Returns:
        tuple: (car, None) when found, otherwise (None, error response).
    """
    try:
        car_number = int(data.get('number'))
    except (TypeError, ValueError):
        return None, (jsonify({"error": "A car number is required"}), 400)

    for car in race.cars:
        if car.number == car_number and not isinstance(car, AI):
            return car, None

    return None, (jsonify({"error": f"Car {car_number} not found or is an AI car"}), 404)

@app.route('/favicon.ico')
def favicon():
    """Created to get rid of the favicon load error"""
    return send_from_directory(f"{app.static_folder}/images", 'favicon.ico', mimetype='image/vnd.microsoft.icon')

def read_field(path, names):
    """
    Reads a field of real drivers from a CSV: a short code, the car number, and the ratings.

    Returns:
        list of tuple: (name, number, fast lap time, passing, defending) for each driver.
    """
    with open(path, mode="r", encoding="utf-8-sig") as file:
        reader = csv.reader(file)
        next(reader)
        return [(names.get(row[0], row[0]), int(row[1]), float(row[2]), float(row[3]), float(row[4])) for row in reader]


def ai_field(mode, numbers=PLAYER_CAR_NUMBERS):
    """
    The AI cars for a race: real drivers under their own names and numbers. NASCAR races the
    Cup drivers and Formula 1 the Formula 1 drivers. Sandbox and Endurance mix the two: a
    draw from both, skipping anyone whose number is already taken (by a player, or by a
    driver from the other series).
    """
    cup = read_field(AI_CAR_INFO, REAL_DRIVERS)
    grand_prix = read_field(F1_CAR_INFO, F1_DRIVERS)
    if mode == "nascar":
        return cup
    if mode == "f1":
        return grand_prix
    everyone = cup + grand_prix
    random.shuffle(everyone)
    # now and then, one or two drivers who never existed take the first places in the draw
    if random.random() < FICTION_CHANCE:
        guests = random.sample(list(FICTIONAL.items()), random.choice((1, 1, 2)))
        everyone = [(name, made_up["number"], *made_up["ratings"]) for name, made_up in guests] + everyone
    field, taken = [], set(numbers)
    for driver in everyone:
        if driver[1] not in taken and len(field) < FIELD_SIZE:
            field.append(driver)
            taken.add(driver[1])
    return field


@app.route('/initialize_race', methods=['POST'])
def initialize_race():
    """ Function to start a fresh race by adding AI cars and player cars """

    data = request.get_json(silent=True) or {}
    player1_name = (data.get("player1_name") or "").strip()
    player2_name = (data.get("player2_name") or "").strip()

    # A blank name gets a made-up one, mixed from racing legends
    if not player1_name:
        player1_name = random_names(1, taken={player2_name})[0]
    if not player2_name:
        player2_name = random_names(1, taken={player1_name})[0]

    # The track the players picked, or None for a random one
    track_id = data.get("track") or None
    if track_id == "random":
        track_id = None
    if track_id is not None and track_id not in TRACK_IDS:
        return jsonify({"status": "error", "message": f"Unknown track: {track_id}"}), 400

    # The kind of race. It sets where a random track comes from and how many laps there are.
    mode = data.get("mode") or "sandbox"
    if mode not in MODES:
        return jsonify({"status": "error", "message": f"Unknown mode: {mode}"}), 400
    if track_id is None and MODES[mode]["tracks"]:
        track_id = random.choice(MODES[mode]["tracks"])
    elif track_id is None:
        track_id = random.choice(TRACKS)["id"]

    # Always start from a clean race, so pressing START twice can't stack a second field on top
    restart(race)
    race.mode = mode
    race.lap_count = race_laps(mode, TRACK_BY_ID[track_id], data.get("laps"))
    race.scale = lap_seconds(mode, TRACK_BY_ID[track_id]) / ENGINE_LAP      # a real lap here, against the engine's
    race.set_rules(rules(mode, TRACK_BY_ID[track_id], race.lap_count, race.scale))   # pit loss, tires, fuel, compounds
    race.set_track(pick_race_day(track_id=track_id, lap_count=race.lap_count))
    if mode == "endurance":
        # six hours from the afternoon, so the race ends after dark
        race.track["start_time"] = random.randrange(ENDURANCE_START[0], ENDURANCE_START[1] + 1, 15)

    # Each player's car number, flag and age, as picked on the setup page. A number has to be
    # free: two digits at most, not a real driver's, and not the other player's. Anything
    # missing or taken falls back (the numbers to 2 and 3, as they always were).
    numbers, flags, ages, teams, pictures = [], [], [], [], []
    for slot, fallback in enumerate(PLAYER_CAR_NUMBERS, start=1):
        number = data.get(f"player{slot}_number")
        free = isinstance(number, int) and not isinstance(number, bool) and 0 <= number <= 99 \
            and number not in REAL_NUMBERS and number not in numbers
        if not free:
            number = fallback if fallback not in numbers else next(n for n in range(2, 100) if n not in REAL_NUMBERS and n not in numbers)
        numbers.append(number)
        flag = data.get(f"player{slot}_flag")
        flags.append(flag if isinstance(flag, str) and FLAG_EMOJI.fullmatch(flag) else None)
        age = data.get(f"player{slot}_age")
        ages.append(age if isinstance(age, int) and not isinstance(age, bool) and 16 <= age <= 80 else None)
        team = data.get(f"player{slot}_team")
        teams.append(team.strip()[:28] if isinstance(team, str) and team.strip() else None)
        picture = data.get(f"player{slot}_picture")
        pictures.append(picture if isinstance(picture, str) and re.fullmatch(r"profile\d{1,2}\.png", picture) else None)

    cars = []
    for name, number, lap_time, passing, defending in ai_field(mode, numbers):
        ai_car = AI(name, number, lap_time + random.randint(1, 30) / 1000, passing, defending, race, 3)
        ai_car.flag, ai_car.age = flag_and_age(name)
        cars.append(ai_car)

    # Create Car instances based on input
    player_car_1 = Car(player1_name, numbers[0], 30.5, 22.45, -10.65, race, 1)
    player_car_2 = Car(player2_name, numbers[1], 30.5, 22.45, -10.65, race, 2)
    for car, flag, age, team, picture in zip((player_car_1, player_car_2), flags, ages, teams, pictures):
        car.flag, car.age, car.team, car.picture = flag, age, team, picture
    cars.append(player_car_1)
    cars.append(player_car_2)

    # Add all cars to the race
    for car in cars:
        race.add_car(car)
    race.record_trace(0)
    race.pre_race()
    race.log_event(race.lap, "Green flag", "start")
    weather = race.track["weather"]
    if weather["extreme"]:
        race.log_event(race.lap, f"{weather['condition']} warning: track {weather['surface'].lower()}", "weather")

    return jsonify({"status": "success"}), 200

# API route to get the current race state using the actual race object
@app.route('/api/race', methods=['GET'])
def get_race_state():
    """Return the current state of the race using the actual race object."""
    grid = race.grid()
    real = race.real                 # the engine's seconds as real ones at this track
    timed = lambda value: None if value is None else real(value)
    cars_data = []
    for car in race.cars:
        tire_laps, fuel_laps, stint_laps = car.laps_left()
        cars_data.append({
            "name": car.name,
            "about": headline(car.name),
            "flag": getattr(car, "flag", None),
            "age": getattr(car, "age", None),
            "team": team_of(car),
            "number": car.number,
            "to_leader": real(car.to_leader),
            "total_race_time": real(car.total_race_time),
            "tire_life": car.tire_life,
            "fuel_level": car.fuel_level,
            "ai_or_player": car.ai_or_player,
            "push_tire": car.push_tire if not isinstance(car, AI) else None,
            "last_lap": timed(car.last_lap_time or None),
            "best_lap": timed(car.best_lap_time),
            "laps_led": race.laps_led.get(car.number, 0),
            "grid": grid.get(car.number),
            "stops": car.pit_stops,
            "tire_laps": tire_laps,
            "fuel_laps": fuel_laps,
            "stint_laps": stint_laps,
            "auto_strategy": car.auto_strategy,
            "tire_age": car.tire_age,
            "compound": car.compound,                      # "S", "M" or "H" in a race with compounds, else None
            "compounds_used": car.compounds_used,
            "next_compound": car.next_compound,
            "needs_compound": race.needs_compound(car),     # the rules still want a second compound from this car
            "compound_penalty": getattr(car, "compound_penalty", False),
            "stage_points": race.stage_points.get(car.number, 0),
            "stint_time": real(car.total_race_time - car.stint_start),   # time in the car since the last stop
            "pit_window": race.pit_window(car) if not isinstance(car, AI) else None,
            "sectors": car.last_sectors and [real(time) for time in car.last_sectors],
            "best_sectors": [timed(time) for time in car.best_sectors]
        })

    # Sort cars_data by 'total_race_time'
    cars_data = sorted(cars_data, key=lambda car: car["total_race_time"])
    player_cars_data = sorted(cars_data, key=lambda car: car["ai_or_player"])

    return jsonify({
        "lap": race.lap,
        "lap_count": race.lap_count,
        "mode": race.mode,
        "finished": race.is_finished(),
        "events": race.events,
        "track": race.track,
        "lap_time": real(ENGINE_LAP),                 # a lap here at race pace, before any has been run
        "scale": race.scale,                          # real seconds to one of the engine's (for the weather's cost a lap)
        "fastest_lap": race.fastest_lap and {**race.fastest_lap, "time": real(race.fastest_lap["time"])},
        "best_sectors": [best and {**best, "time": real(best["time"])} for best in race.best_sectors],
        "winner_quote": race.winner_quote,
        "flag": race.flag(),
        "safety_car": race.safety_car,
        "forecast": race.upcoming_weather(),
        "battles": [{**fight, **{side: fight[side] and {**fight[side], "gap": round(real(fight[side]["gap"]), 2),
                                                        "rate": fight[side]["rate"] and round(real(fight[side]["rate"]), 2)}
                                 for side in ("ahead", "behind")}} for fight in race.battles()],
        "pit_loss": round(real(race.pit_loss())),
        # the race's rules: whether a stop refuels, and whether there are compounds to choose from
        "rules": {"refuel": race.refuel, "compounds": race.compounds,
                  "compound_rule": bool(race.compounds and not race.wet_seen)},
        # NASCAR's stages: the laps the first two end on, the stage being run and where it ends, and who won each
        "stages": {"ends": race.stages, "now": race.stage_now()[0], "ends_on": race.stage_now()[1],
                   "winners": race.stage_winners} if race.stages else None,
        "feed": race.feed,
        "aftermath": race.aftermath,
        "awards": race.awards,
        "lead_changes": race.lead_changes,
        "cars": cars_data,
        "player_cars_data": player_cars_data
    })

def record_result():
    """Adds the race to the leaderboard, once, when it has finished: each real driver's finishing place."""
    if race.recorded or not race.is_finished() or not race.cars:
        return
    race.recorded = True
    order = sorted(race.cars, key=lambda car: car.total_race_time)
    series = lambda name: (profile_of(name) or {}).get("series") or (FICTIONAL.get(name) or {}).get("from")
    grid = race.grid()
    fastest = (race.fastest_lap or {}).get("number")
    figures = lambda car, place: {"led": race.laps_led.get(car.number, 0), "fastest": car.number == fastest,
                                  "gained": max(0, grid.get(car.number, place) - place)}
    details = {"track": (race.track or {}).get("short"), "mode": MODES.get(race.mode, {}).get("name"), "laps": race.lap_count,
               "field": len(order), "date": datetime.now().isoformat(timespec="minutes")}
    leaderboard.record([(car.name, series(car.name), figures(car, place)) if series(car.name) else None
                        for place, car in enumerate(order, start=1)], app.config.get("LEADERBOARD_PATH"), details)
    # the players have a record of their own, by name, for their cards
    leaderboard.record_players([(place, car.name, {**figures(car, place), "number": car.number, "flag": getattr(car, "flag", None),
                                                   "age": getattr(car, "age", None), "team": getattr(car, "team", None),
                                                   "picture": getattr(car, "picture", None)})
                                for place, car in enumerate(order, start=1) if not isinstance(car, AI)],
                               app.config.get("LEADERBOARD_PATH"), details)


def team_of(car):
    """Who a car races for: a real driver's team, a film driver's, or the one a player picked (None if not)."""
    profile = profile_of(car.name) or FICTIONAL.get(car.name) or {}
    return profile.get("team") or getattr(car, "team", None)


def season_rows(profile):
    """A real driver's season as (label, value) rows for their card."""
    count = lambda value: f"{value:,}" if isinstance(value, int) else f"{value:g}"
    if profile["series"] == "Formula 1":
        keys = (("Championship", f"P{profile['rank']}"), ("Points", count(profile["points"])), ("Wins", count(profile["wins"])),
                ("Podiums", count(profile["podiums"])), ("Poles", count(profile["poles"])), ("Starts", count(profile["starts"])),
                ("Average start", count(profile["avg_start"])), ("Average finish", count(profile["avg_finish"])),
                ("Fastest laps", count(profile["fastest_laps"])), ("Retirements", count(profile["dnfs"])))
    else:
        keys = (("Championship", f"P{profile['rank']}"), ("Wins", count(profile["wins"])), ("Top fives", count(profile["top5"])),
                ("Top tens", count(profile["top10"])), ("Poles", count(profile["poles"])), ("Laps led", count(profile["laps_led"])),
                ("Starts", count(profile["starts"])), ("Average start", count(profile["avg_start"])),
                ("Average finish", count(profile["avg_finish"])), ("Driver rating", count(profile["driver_rating"])))
    return [list(row) for row in keys]


@app.route('/api/driver', methods=['GET'])
def driver_card():
    """
    Everything on someone's driver card: who they are (number, flag, country, age, team), a
    portrait with its credit, and two records kept apart: the real one (a real driver's 2024
    season, or what a film driver did on screen) and their record in this game. A player has
    only the game's. ?name= says whose; for a player, number, flag, age and team can be sent
    too (the setup page's, before the race), and win over what was kept.
    """
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify({"error": "A name is required"}), 400
    profile, film = profile_of(name), FICTIONAL.get(name)
    car = next((car for car in race.cars if car.name == name), None)
    career = leaderboard.career(name, app.config.get("LEADERBOARD_PATH"))
    kept = (leaderboard.load(app.config.get("LEADERBOARD_PATH")).get("players") or {}).get(name, {})
    flag, age = flag_and_age(name)
    card = {"name": name, "kind": "real" if profile else "film" if film else "player", "flag": flag, "age": age,
            "number": (profile or film or {}).get("number"), "country": (profile or film or {}).get("country"),
            "team": (profile or film or {}).get("team"), "hometown": (profile or film or {}).get("hometown"),
            "series": profile["series"] if profile else film["from"] if film else None,
            "season": season_rows(profile) if profile else None, "season_year": profile["season"] if profile else None,
            "screen": [list(row) for row in SCREEN.get(name, [])] or None, "career": career, "portrait": None}
    if not profile and not film:
        # a player: what the race has, else what was kept, else nothing; what the page sends wins
        for key in ("number", "flag", "age", "team", "picture"):
            card[key] = getattr(car, key, None) if car is not None else kept.get(key)
        for key, cast in (("number", int), ("age", int), ("flag", str), ("team", str)):
            value = request.args.get(key)
            if value:
                try:
                    card[key] = cast(value)[:28] if cast is str else cast(value)
                except ValueError:
                    pass
    card["portrait"] = portrait_of(name)
    # the real side's activity: a real driver's career, or a film driver's films
    if profile:
        card["activity"] = HISTORY.get(name, [])
    elif film:
        card["activity"] = [{"date": f"{year}-01-01", "kind": kind, "title": title, "text": text, "year_only": True}
                            for year, kind, title, text in reversed(SCREEN_TIMELINE.get(name, []))]
    else:
        card["activity"] = []
    return jsonify(card)


# Pictures of your own for any driver (a still from the film, say), kept on this machine only:
# data/portraits/<name>.jpg (or .png, .webp), with the name in lower case and dashes, like
# cole-trickle.jpg. The data folder isn't in the repository, so they're never published.
OWN_PORTRAITS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "portraits")
OWN_KINDS = (".jpg", ".jpeg", ".png", ".webp")


def portrait_slug(name):
    """A driver's name as a file name: "Brian O'Conner" is brian-oconner."""
    plain = name.lower().replace("é", "e").replace("ü", "u").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def own_portrait(name):
    """The file of a picture of your own for this driver, if there is one."""
    folder = app.config.get("OWN_PORTRAITS", OWN_PORTRAITS)
    for kind in OWN_KINDS:
        path = os.path.join(folder, portrait_slug(name) + kind)
        if os.path.isfile(path):
            return path
    return None


@app.route('/portraits/<path:filename>')
def own_portrait_file(filename):
    """Serves a picture from data/portraits (only the kinds of image it allows)."""
    if not filename.lower().endswith(OWN_KINDS) or "/" in filename:
        return jsonify({"error": "Not found"}), 404
    return send_from_directory(app.config.get("OWN_PORTRAITS", OWN_PORTRAITS), filename, max_age=0)


def portrait_of(name):
    """A driver's portrait: its address, where to centre the round crop, and the photo's credit; None if there's none."""
    own = own_portrait(name)
    if own:
        # yours wins: centred, no credit, and a new address whenever the file changes
        return {"url": url_for('own_portrait_file', filename=os.path.basename(own), v=int(os.path.getmtime(own))),
                "focus": "50% 30%", "own": True}
    portrait = PORTRAITS.get(name)
    if not portrait:
        return None
    return {**portrait, "url": asset(portrait["file"])}         # a new photo gets a new address


@app.route('/api/drivers', methods=['GET'])
def drivers_list():
    """
    Everyone with a card, for the home screen's Drivers tab: the players who have raced (by
    name), the Formula 1 and Cup drivers, and the drivers from the films. Each with what a
    small card shows: number, flag, team, series and portrait, and races run in RS24.
    """
    path = app.config.get("LEADERBOARD_PATH")
    board = leaderboard.load(path)
    races = lambda name: (board["drivers"].get(name) or board.get("players", {}).get(name) or {}).get("races", 0)
    entry = lambda name, details, group: {"name": name, "number": details.get("number"), "team": details.get("team"),
                                          "flag": flag_and_age(name)[0] or details.get("flag"), "group": group,
                                          "portrait": portrait_of(name), "picture": details.get("picture"), "races": races(name)}
    players = sorted(board.get("players", {}).items(), key=lambda item: -item[1].get("races", 0))
    groups = [entry(name, line, "players") for name, line in players]
    for series, group in (("Formula 1", "f1"), ("NASCAR Cup Series", "cup")):
        drivers = [(name, profile) for name, profile in PROFILES.items() if profile["series"] == series]
        groups += [entry(name, profile, group) for name, profile in sorted(drivers, key=lambda item: item[1]["rank"])]
    groups += [entry(name, film, "film") for name, film in FICTIONAL.items()]
    return jsonify({"drivers": groups})


@app.route('/api/race/reaction', methods=['POST'])
def next_reaction():
    """
    One more reaction to a finished race, for a finished screen that's still open: the next
    post, reply or line from the booth. {"item": null} once everything has been said.
    """
    if not race.is_finished():
        return jsonify({"error": "The race isn't over yet"}), 409
    return jsonify({"item": race.later_reaction(), "count": len(race.aftermath)})


@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    """How every real driver has done over all the races finished on this machine, best first."""
    board = leaderboard.standings(app.config.get("LEADERBOARD_PATH"))
    for driver in board["drivers"]:
        driver["flag"] = flag_and_age(driver["name"])[0]
    for award in board["awards"]:
        award["flag"] = flag_and_age(award["who"])[0]
    return jsonify(board)


@app.route('/api/race/trace', methods=['GET'])
def get_race_trace():
    """
    Every car's gap to the leader after each lap, for the race trace chart.
    Send ?since=n to get only the laps after lap n.
    """
    try:
        since = int(request.args.get("since", -1))
    except ValueError:
        return jsonify({"error": "since must be a whole number"}), 400
    return jsonify({"lap_count": race.lap_count, "laps": [
        {"lap": entry["lap"], "leader": round(race.real(entry["leader"]), 2),
         "gaps": {number: round(race.real(gap), 2) for number, gap in entry["gaps"].items()}}
        for entry in race.trace if entry["lap"] > since]})

# API route to advance the race by one or more laps
@app.route('/api/race/lap', methods=['POST'])
def advance_lap():
    """
    Advance the race using the actual race object.

    Runs one lap by default. Send {"laps": n} to run up to n laps in one go.
    The race never runs past its final lap.
    """
    if not race.cars:
        return jsonify({"error": "Race has not been set up yet"}), 409

    data = request.get_json(silent=True) or {}
    try:
        laps = int(data.get("laps", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "laps must be a whole number"}), 400
    if laps < 1:
        return jsonify({"error": "laps must be at least 1"}), 400

    try:
        laps_run = 0
        while laps_run < laps and not race.is_finished():
            race.next_lap()  # This will trigger all cars to advance their race time
            laps_run += 1
        record_result()
        return jsonify({
            "message": "Lap advanced" if laps_run else "Race is already finished",
            "lap": race.lap,
            "laps_run": laps_run,
            "finished": race.is_finished()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# API route to update the push level of non-AI cars
@app.route('/api/race/strategy', methods=['POST'])
def update_push_level():
    """Update the push level (aggressiveness) of a non-AI car."""
    data = request.get_json(silent=True) or {}
    try:
        push_level = int(data.get('push_level'))
    except (TypeError, ValueError):
        return jsonify({"error": "A push level is required"}), 400

    if not 1 <= push_level <= 5:
        return jsonify({"error": "Push level must be between 1 and 5"}), 400

    car_to_push, error = get_player_car(data)
    if error:
        return error

    car_to_push.edit_push(push_level)
    return jsonify({"message": f"Car {car_to_push.number} push level updated to {push_level}"})

# API route to turn auto-strategy on or off for the player cars
@app.route('/api/race/auto_strategy', methods=['POST'])
def set_auto_strategy():
    """
    Turns auto-strategy on or off. Body: {"enabled": true}, and optionally {"number": 2}
    for one car; without a number it applies to both player cars.
    """
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("enabled"), bool):
        return jsonify({"error": "enabled must be true or false"}), 400

    if "number" in data:
        car, error = get_player_car(data)
        if error:
            return error
        cars = [car]
    else:
        cars = [car for car in race.cars if not isinstance(car, AI)]

    for car in cars:
        car.auto_strategy = data["enabled"]
    return jsonify({"message": f"Auto-strategy {'on' if data['enabled'] else 'off'}", "cars": [car.number for car in cars]})

# API route to simulate a pit stop for non-AI cars
@app.route('/api/race/pit', methods=['POST'])
def pit_stop():
    """Simulate a pit stop for a non-AI car."""
    data = request.get_json(silent=True) or {}

    car_to_pit, error = get_player_car(data)
    if error:
        return error

    compound = data.get("compound")
    if compound is not None and compound not in COMPOUNDS:
        return jsonify({"error": f"compound must be one of {', '.join(COMPOUNDS)}"}), 400
    if car_to_pit.compound and not (compound or car_to_pit.next_compound):
        # nobody picked: the team fits what lasts to the flag, keeping to the two-compound rule
        compound = car_to_pit.choose_compound(race.lap_count - race.lap + 1, race.needs_compound(car_to_pit))
    car_to_pit.pit_stop(compound)
    race.log_event(race.lap, f"{car_to_pit.name} pitted", "pit", car_to_pit,
                   **({"compound": car_to_pit.compound} if car_to_pit.compound else {}))
    return jsonify({"message": f"Car {car_to_pit.number} pitted successfully"})

@app.route('/api/race/tires', methods=['POST'])
def pick_tires():
    """
    Picks a player car's tires, in a race with compounds. Body: {"number": 2, "compound": "H"},
    or "compound": null to let the team pick. Before the start it changes the tires the car
    starts on; after that, the ones it gets at its next stop.
    """
    data = request.get_json(silent=True) or {}
    car, error = get_player_car(data)
    if error:
        return error
    if not car.compound:
        return jsonify({"error": "This race has no tire compounds"}), 409
    compound = data.get("compound")
    if compound is not None and compound not in COMPOUNDS:
        return jsonify({"error": f"compound must be one of {', '.join(COMPOUNDS)}"}), 400
    if race.lap == 1 and compound:          # still on the grid: change the tires it starts on
        car.compound, car.compounds_used, car.next_compound = compound, [compound], None
        car.strategy = car.choose_strat(race.lap_count) if isinstance(car, AI) else None
        return jsonify({"message": f"Car {car.number} starts on {COMPOUNDS[compound].name}s", "compound": compound})
    car.next_compound = compound
    return jsonify({"message": f"Car {car.number} next tires: {COMPOUNDS[compound].name if compound else 'the team picks'}",
                    "next_compound": compound})

@app.route('/api/race/reset', methods=['POST'])
def restart_race():
    """
    API route to restart the race. This will call the restart function with the race instance.

    Returns:
        JSON response indicating success or failure of the restart operation.
    """
    try:
        # Call the standalone restart function and pass the race_state instance
        restart(race)
        return jsonify({"status": "success", "message": "Race restarted successfully"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/map', methods=['GET'])
def get_map():
    """
    API Route to pull the map data
    """
    try:
        return jsonify(race.lap_data), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Path for pages
@app.route('/')
def setup():
    """
    Function to bring user to setup.html when navigating to the root directory webpage
    """
    return render_template('setup.html', tracks=TRACKS, first_names=FIRST_NAMES, last_names=LAST_NAMES,
                           modes=setup_modes(TRACKS), real_numbers=sorted(REAL_NUMBERS),
                           sandbox_laps=SANDBOX_LAPS, sandbox_choices=SANDBOX_CHOICES)

@app.route('/home')
def home():
    """
    Function to bring user to home.html when navigating to the home subdirectory webpage.
    Sends the user back to setup when no race has been started yet.
    """
    if not race.cars:
        return redirect(url_for('setup'))
    players = sorted((car for car in race.cars if car.ai_or_player != 3), key=lambda car: car.ai_or_player)
    return render_template('home.html', players=[(car.ai_or_player, car.number, surname(car.name)) for car in players])

@app.route("/end", methods=['POST', 'GET'])
def end_race():
    """
    API Route to end the race and display the final standings
    """
    try:
        return render_template('end.html')
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.errorhandler(404)
def page_not_found(error):
    """
    Function to display 404 error
    """
    return render_template('404.html'), 404

if __name__ == '__main__':
    # Local-only and debugger off by default. Set HOST=0.0.0.0 to listen on every
    # interface (the Dockerfile does) and FLASK_DEBUG=1 for the reloader and debugger.
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5001")),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
