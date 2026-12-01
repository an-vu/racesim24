#!/usr/bin/env python3

""" Module to run the flask api """

import copy, csv, gzip, itertools, os, random, re, unicodedata, uuid
from collections import OrderedDict
from datetime import datetime
from flask import Flask, g, has_request_context, render_template, jsonify, redirect, request, send_from_directory, url_for
from werkzeug.local import LocalProxy
from backend.car import COMPOUNDS, WORN, Car
from backend.car_ai import AI
from backend.race import Race, restart
from backend.tracks import REAL_HISTORY, TRACKS, TRACK_BY_ID, TRACK_IDS, pick_race_day, picker_order
from backend.weather import EFFECTS as weather_kinds, day_of as weather_day

TREADS = {"W": "wet", "D": "dry"}      # the tire choices that aren't a compound
from backend.modes import (lap_length, ENDURANCE_START, ENGINE_LAP, MODES, SANDBOX_CHOICES, SANDBOX_LAPS, lap_seconds, race_laps, rules,
                           setup_modes)
from backend.drivers import (FICTIONAL, FICTION_CHANCE, HISTORY, LEGEND_CHANCE, LEGENDS, PLACES, PROFILES, REAL_NUMBERS, SCREEN,
                             SCREEN_TIMELINE, flag_and_age, headline, place_of, profile_of)
from backend import cup, f1sim, leaderboard, phenomena, race_names, ratings
from backend.names import F1_DRIVERS, FIRST_NAMES, LAST_NAMES, REAL_DRIVERS, TEAM_KINDS, TEAM_WORDS, random_names, random_team, surname

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AI_CAR_INFO = os.path.join(BASE_DIR, "datasets", "ai_car_info.csv")
F1_CAR_INFO = os.path.join(BASE_DIR, "datasets", "f1_car_info.csv")
FIELD_SIZE = 14          # AI cars in a race
VERSION_FILE = os.path.join(BASE_DIR, "VERSION")
PLAYER_CAR_NUMBERS = (2, 3)      # when the page doesn't say
FLAG_EMOJI = re.compile("[\U0001F1E6-\U0001F1FF]{2}")     # a country's flag: two regional indicator letters
PICTURE = re.compile(r"profile\d{1,2}\.png")                # one of RS24's own profile pictures
PICTURES = sorted(name for name in os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "static", "images", "profiles"))
                  if PICTURE.fullmatch(name))

class RS24App(Flask):
    """Flask, letting browsers keep images and map data for a week instead of checking them on
    every load (CSS and JavaScript are still checked, so changes show up right away)."""

    def get_send_file_max_age(self, filename):
        if filename and filename.startswith(("images/", "data/")):
            return 7 * 24 * 60 * 60
        return super().get_send_file_max_age(filename)


app = RS24App(__name__,  template_folder="frontend/templates", static_folder="frontend/static")

# The race. On your own machine there is one, shared by every browser that opens the page: a phone
# on the Wi-Fi sees the race the computer is running. Somewhere public that would put strangers in
# each other's race, so with RS24_PRIVATE_RACES=1 (the Docker image sets it) every browser gets a
# race of its own instead, found again by a cookie. The races live in memory, the most recently
# used MOST_RACES of them; `race` is whichever one the request at hand belongs to (outside a
# request, the one used last).
PRIVATE_RACES = os.environ.get("RS24_PRIVATE_RACES") == "1"
RACE_COOKIE = "rs24_race"
MOST_RACES = 50
RACES = OrderedDict()                 # browser id -> its race, the most recently used last
LAST_RACE = [Race()]                  # the shared race, or in private mode the one used last
RACE_SERIALS = itertools.count(1)     # each race started gets the next: a page that held another race's feed gets it all again


def current_race():
    """The race this request belongs to: the shared one, or this browser's own."""
    if not app.config.get("PRIVATE_RACES", PRIVATE_RACES) or not has_request_context():
        return LAST_RACE[0]
    if "race" not in g:
        browser = request.cookies.get(RACE_COOKIE)
        if browser not in RACES:
            browser = uuid.uuid4().hex                 # a new browser (or one whose race has been let go): a new race
            RACES[browser] = Race()
            g.new_browser = browser
            while len(RACES) > MOST_RACES:
                RACES.popitem(last=False)
        RACES.move_to_end(browser)
        g.race = LAST_RACE[0] = RACES[browser]
    return g.race


race = LocalProxy(current_race)

def read_version():
    """The release name from the VERSION file, e.g. x26.1130.0224."""
    try:
        with open(VERSION_FILE, encoding="utf-8") as file:
            return file.read().strip()
    except OSError:
        return "dev"

def short_build(version):
    """
    The build shown after the name, matching the git tag: x26.1130.0224. Releases are named
    x26.MMDD.HHMM; a name from before (rs24x26..., racesim24x26...) shows without its prefix.
    """
    if version.startswith("x26."):
        return version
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

# Text goes out gzipped to a browser that takes it: the pages, the stylesheet, the script, the
# race state and the other JSON, the SVG icons and flags. A static file is compressed once for
# each version of it (by its path and ETag) and kept.
COMPRESSIBLE = ("text/", "application/json", "application/javascript", "image/svg+xml")
SMALLEST_TO_COMPRESS = 1024          # bytes: below this gzip isn't worth it
_compressed = {}


@app.after_request
def remember_browser(response):
    """With private races: a browser new to the server is given the cookie its race is found by."""
    if g.get("new_browser"):
        response.set_cookie(RACE_COOKIE, g.new_browser, max_age=30 * 24 * 60 * 60, httponly=True, samesite="Lax")
    return response


@app.after_request
def compress(response):
    """Gzips a 200 text response of 1 KB or more when the request says it accepts gzip."""
    if (response.status_code != 200 or "gzip" not in request.headers.get("Accept-Encoding", "")
            or "Content-Encoding" in response.headers or not response.mimetype
            or not response.mimetype.startswith(COMPRESSIBLE)):
        return response
    etag, _ = response.get_etag()
    key = (request.path, etag) if etag else None
    if key and key in _compressed:
        body = _compressed[key]
    else:
        response.direct_passthrough = False
        data = response.get_data()
        if len(data) < SMALLEST_TO_COMPRESS:
            return response
        body = gzip.compress(data, compresslevel=6, mtime=0)
        if key:
            _compressed[key] = body
    response.direct_passthrough = False
    response.set_data(body)
    response.headers["Content-Encoding"] = "gzip"
    response.headers["Content-Length"] = str(len(body))
    response.vary.add("Accept-Encoding")
    if etag:
        response.set_etag(etag, weak=True)            # the same file, sent another way
    return response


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
    if any(out["car"].number == car_number for out in race.retired):
        return None, (jsonify({"error": f"Car {car_number} is out of the race"}), 409)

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


def ai_field(mode, numbers=PLAYER_CAR_NUMBERS, kind="oval"):
    """
    The AI cars for a race: real drivers under their own names and numbers. NASCAR races a
    draw from the 2026 Cup regulars on their 2026 ratings (backend/cup.py), leaving out anyone
    whose number a player has. Formula 1 races a draw from the field
    of 2026's last Grand Prix on their ratings after it (backend/f1sim.py), the same way. Sandbox and Endurance mix the 2024 Cup field and the Formula 1 drivers: a draw
    from both, skipping anyone whose number is already taken (by a player, or by a driver from
    the other series).
    """
    if mode == "nascar" and cup.MODEL:
        return cup.draw_field(FIELD_SIZE, kind, numbers)
    if mode == "f1" and f1sim.MODEL:
        return f1sim.draw_field(FIELD_SIZE, numbers)
    cup_2024 = read_field(AI_CAR_INFO, REAL_DRIVERS)
    grand_prix = read_field(F1_CAR_INFO, F1_DRIVERS)
    if mode == "nascar":
        return cup_2024
    # now and then a Formula 1 legend or two joins a Formula 1 or Sandbox field, first in the draw
    legends = []
    if LEGENDS and random.random() < LEGEND_CHANCE:
        legends = [(name, legend["number"], *legend["ratings"])
                   for name, legend in random.sample(list(LEGENDS.items()), min(len(LEGENDS), random.choice((1, 1, 2))))]
    if mode == "f1":
        field, taken = [], set(numbers)
        for driver in legends + grand_prix:          # the back of the grid makes room for them
            if driver[1] not in taken and len(field) < FIELD_SIZE:
                field.append(driver)
                taken.add(driver[1])
        return field
    everyone = cup_2024 + grand_prix
    random.shuffle(everyone)
    # now and then, one or two drivers who never existed take the first places in the draw
    if random.random() < FICTION_CHANCE:
        guests = random.sample(list(FICTIONAL.items()), random.choice((1, 1, 2)))
        everyone = [(name, made_up["number"], *made_up["ratings"]) for name, made_up in guests] + everyone
    everyone = legends + everyone
    field, taken = [], set(numbers)
    for driver in everyone:
        if driver[1] not in taken and len(field) < FIELD_SIZE:
            field.append(driver)
            taken.add(driver[1])
    return field


def clean_card(raw):
    """
    A player's card as a page sent it, each thing checked: a name (24 letters at most), a
    number 0 to 99 that no real driver has, a flag, an age 16 to 80, a team (28 letters at
    most) and one of RS24's pictures. Anything that doesn't fit is None.
    """
    name, number, age, flag, team, picture = (raw.get(key) for key in leaderboard.PROFILE)
    whole = lambda value: isinstance(value, int) and not isinstance(value, bool)
    return {"name": name.strip()[:24] or None if isinstance(name, str) else None,
            "number": number if whole(number) and 0 <= number <= 99 and number not in REAL_NUMBERS else None,
            "flag": flag if isinstance(flag, str) and FLAG_EMOJI.fullmatch(flag) else None,
            "age": age if whole(age) and 16 <= age <= 80 else None,
            "team": team.strip()[:28] or None if isinstance(team, str) else None,
            "picture": picture if isinstance(picture, str) and PICTURE.fullmatch(picture) else None}


def flag_of(code):
    """A country's flag from its two letters: "VN" is 🇻🇳."""
    return "".join(chr(0x1F1E6 + ord(letter) - ord("A")) for letter in code)


def make_player(player_id, kept):
    """A new saved player, dealt like the shuffle button deals one: none of it the other player's."""
    others = [line for other, line in kept.items() if other != player_id and other in leaderboard.PLAYER_IDS]
    numbers = [n for n in range(100) if n not in REAL_NUMBERS and n not in {line.get("number") for line in others}]
    pictures = [name for name in PICTURES if name not in {line.get("picture") for line in others}] or PICTURES
    # not anyone else's name: the other player's, or an AI driver's
    taken = {line.get("name") for line in others} | set(PROFILES) | set(FICTIONAL)
    countries = [code for code in PLACES["countries"] if code != "XK"]       # Kosovo has no flag emoji
    return {"name": random_names(1, taken=taken)[0], "number": random.choice(numbers), "age": random.randint(18, 45),
            "flag": flag_of(random.choice(countries)), "team": random_team(), "picture": random.choice(pictures)}


def default_players():
    """The two saved players, {"p1": ..., "p2": ...}, made the first time they're asked for."""
    return leaderboard.players(app.config.get("LEADERBOARD_PATH"), make_player)


def save_player(player_id, card):
    """
    Saves a player's card (what's in it that fits: see clean_card). A name or a number the
    other player has, or a name an AI driver has, isn't taken. Returns the player as saved.
    """
    other = next((line for other_id, line in default_players().items() if other_id != player_id), {})
    card = {key: value for key, value in card.items() if value is not None}
    if card.get("name") in {other.get("name")} | set(PROFILES) | set(FICTIONAL):
        card.pop("name")
    if card.get("number") == other.get("number"):
        card.pop("number")
    return leaderboard.update_player(player_id, card, app.config.get("LEADERBOARD_PATH"))


def player_view(player_id, line):
    """A saved player for the setup page: their card, their id and how many races they've run."""
    return {"id": player_id, **{key: line.get(key) for key in leaderboard.PROFILE}, "home": line.get("home"), "races": line.get("races", 0)}


@app.route('/api/players', methods=['GET'])
def saved_players():
    """The two saved players the setup page starts with."""
    return jsonify({"players": [player_view(player_id, line) for player_id, line in default_players().items()]})


@app.route('/api/players/<player_id>', methods=['POST'])
def change_player(player_id):
    """
    Saves what was changed on a saved player's card (any of name, number, age, flag, team,
    picture). What doesn't fit, or is the other player's, is left as it was; the answer is the
    player as saved, so the page can put it back.
    """
    if player_id not in leaderboard.PLAYER_IDS:
        return jsonify({"error": f"No player {player_id}"}), 404
    card = clean_card(request.get_json(silent=True) or {})
    return jsonify({"player": player_view(player_id, save_player(player_id, card))})


# Every AI driver's (base lap, passing, defending), as the races use them: the Cup and Formula 1
# drivers' from their files, the film drivers' made up
RATED = {name: tuple(numbers) for name, _, *numbers in read_field(AI_CAR_INFO, REAL_DRIVERS) + read_field(F1_CAR_INFO, F1_DRIVERS)}
RATED.update({name: tuple(film["ratings"]) for name, film in FICTIONAL.items()})
RATED.update({name: tuple(legend["ratings"]) for name, legend in LEGENDS.items()})
# The Cup drivers race their 2026 numbers in NASCAR mode (backend/cup.py), and their cards show
# those, ranked among the 2026 roster (RATED keeps what the other modes race with)
CUP_RATED = {name: cup.numbers_of(driver, "oval") for name, driver in cup.ROSTER.items()}
# The Formula 1 drivers' cards show the two ratings that passed for Formula 1, as Formula 1 mode
# races them: (base lap, one-lap lap), ranked among the 2026 field
F1_RATED = {name: (driver["lap"], round(ENGINE_LAP * (1 + driver["one_lap_pct"] / 100), 5)) for name, driver in f1sim.ROSTER.items()}


@app.route('/initialize_race', methods=['POST'])
def initialize_race():
    """ Function to start a fresh race by adding AI cars and player cars """

    data = request.get_json(silent=True) or {}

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
    # (the race itself, not the stand-in for whichever race is current: the models bind their methods to it)
    this = race._get_current_object()
    restart(this)
    this.serial = next(RACE_SERIALS)
    cup.uninstall(this)
    f1sim.uninstall(this)
    race.mode = mode
    race.lap_count = race_laps(mode, TRACK_BY_ID[track_id], data.get("laps"))
    race.scale = lap_seconds(mode, TRACK_BY_ID[track_id]) / ENGINE_LAP      # a real lap here, against the engine's
    race_rules = rules(mode, TRACK_BY_ID[track_id], race.lap_count, race.scale)   # pit loss, tires, fuel, compounds
    # NASCAR runs the Cup model: 2026's drivers, form, qualifying, tire rate and the chosen options
    cup_kind = cup.kind_of(TRACK_BY_ID[track_id]) if mode == "nascar" and cup.MODEL else None
    if cup_kind:
        race_rules = cup.add_rules(race_rules, cup_kind, race.lap_count, WORN)
    # Formula 1 runs the 2026 model: the field, form, qualifying, each circuit's pit loss, the
    # tire rate, safety cars, virtual safety cars and retirements
    grand_prix = mode == "f1" and bool(f1sim.MODEL)
    if grand_prix:
        race_rules = f1sim.add_rules(race_rules, track_id, race.scale)
    race.set_rules(race_rules)
    day = pick_race_day(track_id=track_id, lap_count=race.lap_count)
    if mode == "endurance":
        # six hours from the afternoon, so the race ends after dark
        day["start_time"] = random.randrange(ENDURANCE_START[0], ENDURANCE_START[1] + 1, 15)
    # "sky" asks for one of the rare things the sky and the ground do (backend/phenomena.py), for a
    # look at it: the day is set up so it can happen (the time of day, or the weather it needs)
    wanted = data.get("sky") if data.get("sky") in phenomena.KINDS else None
    if wanted in phenomena.FORCED_START:
        day["start_time"] = phenomena.FORCED_START[wanted]
    if wanted:
        needed = phenomena.SURGES if wanted == "surge" else phenomena.WET if wanted == "rainbow" else \
            phenomena.CLEAR if wanted in phenomena.SKY_KINDS else set(weather_kinds)
        for _ in range(400):
            if day["weather"]["condition"] in needed:
                break
            day = {**pick_race_day(track_id=track_id, lap_count=race.lap_count), "start_time": day["start_time"]}
        if wanted == "rainbow":
            day.update(start_time=13 * 60, forecast=[{"lap": max(3, race.lap_count // 3), "condition": "Partly Cloudy"}])
        elif wanted != "earthquake":
            day["forecast"] = []
    # God mode (Settings): the weather held all race, the start time, a sky held from the grid, and the
    # players on the front row, for staging a screenshot
    god = data.get("god") if isinstance(data.get("god"), dict) else {}
    if god.get("weather") in weather_kinds:
        day["weather"] = weather_day(god["weather"], TRACK_BY_ID[track_id], random)
        day["forecast"] = []
    if isinstance(god.get("time"), int) and 0 <= god["time"] < 24 * 60:
        day["start_time"] = god["time"]
    race.set_track(day)
    if god.get("sky") in phenomena.KINDS:
        race.phenomena = phenomena.held(god["sky"], race.track, race.lap_count)
    else:
        race.phenomena = phenomena.plan(race.track, race.lap_count, lap_seconds(mode, TRACK_BY_ID[track_id]), force=wanted)
    # The race's title, like a real event's, from what fits the day, and which running of it this is
    title = race_names.title_for(track_id, mode, race.lap_count, datetime.now().date(), race.track["start_time"],
                                 race.track["weather"]["condition"], race.track["weather"]["temperature"])
    race.track["event"] = {"title": title, "running": leaderboard.running(race.track["short"], title, app.config.get("LEADERBOARD_PATH"))}

    # Each player's card, as set up on the setup page: name, number, flag, age, team and picture.
    # A blank name gets a made-up one, mixed from racing legends. A number has to be free: two digits at most, not a real driver's, and not the other
    # player's. Anything missing or taken falls back (the numbers to 2 and 3, as they always
    # were). A player sent with an id is one of the two saved players: their card is kept as
    # raced, and the race goes on their record.
    numbers, cards, ids = [], [], []
    saved = default_players() if any(data.get(f"player{slot}_id") for slot in (1, 2)) else {}
    for slot, fallback in enumerate(PLAYER_CAR_NUMBERS, start=1):
        card = clean_card({key: data.get(f"player{slot}_{key}") for key in leaderboard.PROFILE})
        player_id = data.get(f"player{slot}_id")
        player_id = player_id if player_id in saved and player_id not in ids else None
        if player_id:
            # what wasn't sent (or didn't fit) is what the saved player has
            card = {**clean_card(saved[player_id]), **{key: value for key, value in card.items() if value is not None}}
        number = card["number"]
        if number is None or number in numbers:
            number = fallback if fallback not in numbers else next(n for n in range(2, 100) if n not in REAL_NUMBERS and n not in numbers)
        numbers.append(number)
        cards.append(card)
        ids.append(player_id)
    names = [card["name"] for card in cards]
    for index, name in enumerate(names):
        if not name:
            names[index] = random_names(1, taken={other for other in names if other})[0]
    # Form on the day, the same for every car, the players' too: NASCAR's and Formula 1's measured
    # spread; elsewhere the engine's own, up to 30 thousandths slower
    def form_on_the_day(lap_time):
        return cup.form_on_the_day(lap_time) if cup_kind else f1sim.form_on_the_day(lap_time) if grand_prix \
            else lap_time + random.randint(1, 30) / 1000

    cars = []
    for name, number, lap_time, passing, defending in ai_field(mode, numbers, cup_kind):
        lap_time = form_on_the_day(lap_time)
        ai_car = AI(name, number, lap_time, passing, defending, race, 3)
        ai_car.flag, ai_car.age = flag_and_age(name)
        ai_car.home = place_of(name, ai_car.flag)          # where they're from, for the feed's clock back home
        cars.append(ai_car)

    # The players' cars: in NASCAR and Formula 1 the middle of the 2026 field, elsewhere the quickest base lap
    player_numbers = [cup.middle(cup_kind)] * 2 if cup_kind else [f1sim.middle()] * 2 if grand_prix else [ratings.PLAYER] * 2
    player_car_1 = Car(names[0], numbers[0], form_on_the_day(player_numbers[0][0]), *player_numbers[0][1:], race, 1)
    player_car_2 = Car(names[1], numbers[1], form_on_the_day(player_numbers[1][0]), *player_numbers[1][1:], race, 2)
    for car, card, player_id, base in zip((player_car_1, player_car_2), cards, ids, player_numbers):
        car.base_lap = base[0]                      # the car's rating, before its form on the day
        car.flag, car.age, car.team, car.picture, car.player_id = card["flag"], card["age"], card["team"], card["picture"], player_id
        kept = saved.get(player_id) or {}
        car.home = kept.get("home") if player_id and kept.get("flag") == card["flag"] else None
        if player_id:
            save_player(player_id, {**card, "name": car.name, "number": car.number})
    cars.append(player_car_1)
    cars.append(player_car_2)

    # Add all cars to the race
    for car in cars:
        race.add_car(car)
    if cup_kind:
        cup.qualify(this)                 # the grid by qualifying, not by draw
        cup.install_model(this, cup_kind)
    if grand_prix:
        f1sim.qualify(this)               # the grid by qualifying: race pace moved by the one-lap gap
        f1sim.install_model(this)
    if not cup_kind and not grand_prix:
        # Sandbox and Endurance: retirements too. The engine's own crashes, the crashed car out of
        # the race at the chance the 2026 Cup season measured, and mechanical failures at its rate
        cup.install(this, {"dnf": "crash_retires"}, cup.MODEL["params"], cup.kind_of(TRACK_BY_ID[track_id]))
    if god.get("front_row"):
        # the two players on the front row, everyone else behind in the order they qualified
        order = sorted(race.cars, key=lambda car: car.total_race_time)
        slots = [car.total_race_time for car in order]
        for car, slot in zip([car for car in order if not isinstance(car, AI)] + [car for car in order if isinstance(car, AI)], slots):
            if car.last_race_time == car.total_race_time:
                car.last_race_time = slot
            car.total_race_time = slot
    race.record_trace(0)
    race.pre_race()
    race.update_phenomena(0)          # what God mode holds from the grid is in race control's log from the start
    race.log_event(race.lap, "Green flag", "start")
    weather = race.track["weather"]
    if weather["extreme"]:
        race.log_event(race.lap, f"{weather['condition']} warning: track {weather['surface'].lower()}", "weather")
    snapshot()                       # the grid, before a lap is run

    return jsonify({"status": "success"}), 200

# API route to get the current race state using the actual race object
@app.route('/api/race', methods=['GET'])
def get_race_state():
    """
    The race as it stands. ?lap=n: as it stood at lap n instead (a snapshot kept after each
    lap, with the radio and the feed as they were then), for going back through the laps.
    Both say which laps there are to go back to ("laps_kept": [first, last]).

    The feed and race control's log only ever grow, so a page that already has the start of
    them says how much (?race=<serial>&feed_from=<n>&events_from=<m>) and gets only what came
    after ("feed_from" and "events_from" say where the lists sent begin; 0: the whole of them,
    for a page that holds another race's or more than there is).
    """
    kept = [min(race.snapshots), max(race.snapshots)] if race.snapshots else None
    lap = request.args.get("lap")
    if lap is None:
        state = {**race_state(), "laps_kept": kept, "race_serial": getattr(race, "serial", 0), "feed_from": 0, "events_from": 0}
        try:
            same_race = int(request.args.get("race", -1)) == getattr(race, "serial", 0)
            feed_from, events_from = int(request.args.get("feed_from", 0)), int(request.args.get("events_from", 0))
        except ValueError:
            same_race = False
        if same_race and 0 <= feed_from <= len(race.feed) and 0 <= events_from <= len(race.events):
            state.update(feed=race.feed[feed_from:], events=race.events[events_from:], feed_from=feed_from, events_from=events_from)
        return jsonify(state)
    try:
        past = race.snapshots[int(lap)]
    except (ValueError, KeyError):
        return jsonify({"error": f"No lap {lap} to show"}), 404
    return jsonify({**past["state"], "events": race.events[:past["events"]], "feed": race.feed[:past["feed"]],
                    "aftermath": [], "awards": [], "highlights": [], "past": True, "laps_kept": kept})


def snapshot():
    """Keeps the race as it stands now, for going back to it later (see get_race_state)."""
    state = race_state()
    for key in ("events", "feed", "aftermath", "awards", "highlights"):
        state.pop(key)
    # places gained or lost on the lap just run, from the trace (the page works these out live)
    places = lambda entry: {number: rank for rank, number in enumerate(sorted(entry["gaps"], key=entry["gaps"].get), start=1)}
    if len(race.trace) > 1:
        before, now = places(race.trace[-2]), places(race.trace[-1])
        state["moved"] = {number: before[number] - now[number] for number in now if number in before}
    race.snapshots[race.lap] = {"state": copy.deepcopy(state), "events": len(race.events), "feed": len(race.feed)}


def race_state():
    """Everything the pit wall shows of the race as it stands."""
    grid = race.grid()
    real = race.real                 # the engine's seconds as real ones at this track
    timed = lambda value: None if value is None else real(value)
    cars_data = []
    out = {entry["car"].number: entry for entry in race.retired}
    last_time = max((car.total_race_time for car in race.cars), default=0)
    for car in race.classified():
        tire_laps, fuel_laps, stint_laps = car.laps_left()
        retired = out.get(car.number)
        cars_data.append({
            # NASCAR: a car out of the race, and why ("crash" or "mechanical"), on the lap it went out;
            # it's classified behind the running cars (its time is only there to keep it at the back)
            "out": retired and retired["cause"],
            "out_lap": retired and retired["laps"],
            "name": car.name,
            "about": headline(car.name),
            "flag": getattr(car, "flag", None),
            "age": getattr(car, "age", None),
            "team": team_of(car),
            "number": car.number,
            "to_leader": real(car.to_leader),
            "total_race_time": real(last_time + 1 + len(cars_data) if retired else car.total_race_time),
            "tire_life": car.tire_life,
            "fuel_level": car.fuel_level,
            "ai_or_player": car.ai_or_player,
            "push_tire": car.push_tire if not isinstance(car, AI) else None,
            "last_lap": timed(car.last_lap_time or None),
            "best_lap": timed(car.best_lap_time),
            "laps_led": race.laps_led.get(car.number, 0),
            # for the Brief: the time a player's car has spent on its stops, and the best place it has held
            "pit_lost": real(getattr(car, "time_in_pits", 0)),
            "best_place": None if isinstance(car, AI) else min(
                (1 + sum(1 for gap in entry["gaps"].values() if gap < entry["gaps"][car.number])
                 for entry in race.trace[1:] if car.number in entry["gaps"]), default=None),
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
            # wet or dry tires: what's on the car, what a player picked for the next stop, and whether they're wrong for the track
            "tread": car.tread, "next_tread": car.next_tread, "wrong_tires": car.wrong_tires(),
            "needs_compound": race.needs_compound(car),     # the rules still want a second compound from this car
            "compound_penalty": getattr(car, "compound_penalty", False),
            "stage_points": race.stage_points.get(car.number, 0),
            "stint_time": real(car.total_race_time - car.stint_start),   # time in the car since the last stop
            "pit_window": race.pit_window(car) if not isinstance(car, AI) else None,
            "sectors": car.last_sectors and [real(time) for time in car.last_sectors],
            # the stints run so far: first lap, last lap, compound (None where there are none) and the
            # tire left at the end of it, in percent
            "stints": [{"from": first, "to": last, "compound": compound, "life": round(max(0, life))}
                       for first, last, compound, _, life in race.stints.get(car.number, [])],
            "best_sectors": [timed(time) for time in car.best_sectors]
        })

    # in race order already (race.classified): the running cars by time, then the retired ones
    return {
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
        "neutral": getattr(race, "neutral", None),    # Formula 1: "vsc" while the virtual safety car is out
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
        "highlights": getattr(race, "highlights", []),
        # what the sky or the ground is doing right now: an eclipse, a blood moon, an earthquake... (backend/phenomena.py)
        "sky": race.sky_now(),
        "lead_changes": race.lead_changes,
        "cars": cars_data
    }

def record_result():
    """Adds the race to the leaderboard, once, when it has finished: each real driver's finishing place."""
    if race.recorded or not race.is_finished() or not race.cars:
        return
    race.recorded = True
    order = race.classified()          # a car out of the race is classified behind the running ones
    series = lambda name: (profile_of(name) or {}).get("series") or (FICTIONAL.get(name) or {}).get("from") \
        or ("Formula 1" if name in LEGENDS else None)
    grid = race.grid()
    fastest = (race.fastest_lap or {}).get("number")
    figures = lambda car, place: {"led": race.laps_led.get(car.number, 0), "fastest": car.number == fastest,
                                  "gained": max(0, grid.get(car.number, place) - place)}
    details = {"track": (race.track or {}).get("short"), "mode": MODES.get(race.mode, {}).get("name"), "laps": race.lap_count,
               "field": len(order), "date": datetime.now().isoformat(timespec="minutes"),
               "name": ((race.track or {}).get("event") or {}).get("title")}
    leaderboard.record([(car.name, series(car.name), figures(car, place)) if series(car.name) else None
                        for place, car in enumerate(order, start=1)], app.config.get("LEADERBOARD_PATH"), details)
    # the two saved players have a record of their own, for their cards (a shuffled one, raced
    # once, doesn't: they'd fill it with names nobody uses again)
    leaderboard.record_players([(place, car.player_id, {**figures(car, place), "name": car.name, "number": car.number,
                                                        "flag": getattr(car, "flag", None), "age": getattr(car, "age", None),
                                                        "team": getattr(car, "team", None), "picture": getattr(car, "picture", None)})
                                for place, car in enumerate(order, start=1) if getattr(car, "player_id", None)],
                               app.config.get("LEADERBOARD_PATH"), details)
    # and then the ratings, with the drivers and the players of this race both in the record
    leaderboard.rate(app.config.get("LEADERBOARD_PATH"))


def team_of(car):
    """Who a car races for: a real driver's team, a film driver's, or the one a player picked (None if not)."""
    profile = profile_of(car.name) or FICTIONAL.get(car.name) or LEGENDS.get(car.name) or {}
    return profile.get("team") or getattr(car, "team", None)


def season_rows(profile):
    """A real driver's season as (label, value) rows for their card."""
    # each value with its unit: points, a place (P3.6), a count
    count = lambda value: f"{value:,}" if isinstance(value, int) else f"{value:g}"
    place = lambda value: f"P{value:g}" if value is not None else "–"
    if profile["series"] == "Formula 1":
        keys = (("Championship", f"P{profile['rank']}"), ("Points", f"{count(profile['points'])} pts"), ("Wins", count(profile["wins"])),
                ("Podiums", count(profile["podiums"])), ("Poles", count(profile["poles"])), ("Starts", count(profile["starts"])),
                ("Average start", place(profile["avg_start"])), ("Average finish", place(profile["avg_finish"])),
                ("Fastest laps", count(profile["fastest_laps"])), ("Retirements", count(profile["dnfs"])))
    else:
        keys = (("Championship", f"P{profile['rank']}"), ("Wins", count(profile["wins"])), ("Top fives", count(profile["top5"])),
                ("Top tens", count(profile["top10"])), ("Poles", count(profile["poles"])), ("Laps led", count(profile["laps_led"])),
                ("Starts", count(profile["starts"])), ("Average start", place(profile["avg_start"])),
                ("Average finish", place(profile["avg_finish"])), ("Driver rating", count(profile["driver_rating"] or 0)))
    # a 2026 card (from the season's data) has no championship place: the data doesn't hold the final standings
    return [list(row) for row in keys if row[0] != "Championship" or profile.get("rank")]


def screen_rows(name):
    """
    A film driver's career on screen as (label, value) rows: four figures from their timeline
    (how many films, the wins they had on screen, the first film and the latest), then what
    the films show of them. None for anyone not from a film.
    """
    timeline = SCREEN_TIMELINE.get(name)
    if not timeline:
        return None
    films = {text.split(" · ")[0] for _, _, _, text in timeline}
    figures = [("Films", len(films)), ("Wins on screen", sum(kind == "win" for _, kind, _, _ in timeline)),
               ("First film", min(year for year, *_ in timeline)), ("Latest film", max(year for year, *_ in timeline))]
    return [[label, str(value)] for label, value in figures] + [list(row) for row in SCREEN.get(name, [])]


def legend_rows(legend):
    """A legend's whole Formula 1 career as (label, value) rows for their card."""
    count = lambda value: f"{value:,}" if isinstance(value, int) else f"{value:g}"
    years = ", ".join(str(year) for year in legend.get("title_years", []))
    rows = [("World titles", count(legend["titles"])), ("Wins", count(legend["wins"])), ("Poles", count(legend["poles"])),
            ("Podiums", count(legend["podiums"])), ("Starts", count(legend["starts"])), ("Points", count(legend["points"])),
            ("Fastest laps", count(legend["fastest_laps"])), ("Average finish", count(legend["avg_finish"]))]
    if years:
        rows.append(("Title years", years))
    return [list(row) for row in rows]


@app.route('/api/driver', methods=['GET'])
def driver_card():
    """
    Everything on someone's driver card: who they are (number, flag, country, age, team), a
    portrait with its credit, and two records kept apart: the real one (a real driver's latest
    season, or what a film driver did on screen) and their record in RS24. A player has
    only the RS24 one. ?name= says whose; for a player, number, flag, age and team can be sent
    too (the setup page's, before the race), and win over what was kept.
    """
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify({"error": "A name is required"}), 400
    profile, film, legend = profile_of(name), FICTIONAL.get(name), LEGENDS.get(name)
    car = next((car for car in race.classified() if car.name == name), None)
    career = leaderboard.career(name, app.config.get("LEADERBOARD_PATH"))
    kept = leaderboard.player_named(name, leaderboard.load(app.config.get("LEADERBOARD_PATH")))[1] or {}
    flag, age = flag_and_age(name)
    known = profile or film or legend or {}
    card = {"name": name, "kind": "real" if profile else "legend" if legend else "film" if film else "player", "flag": flag,
            "age": age, "number": known.get("number"), "country": known.get("country"), "team": known.get("team"),
            "hometown": known.get("hometown") or known.get("birthplace"),
            # a real driver's series (a legend's is Formula 1); the film drivers and the players are
            # RS24's own (their stats and records are made here), the film they come from kept apart
            "series": profile["series"] if profile else "Formula 1" if legend else "RS24", "film": film["from"] if film else None,
            "season": season_rows(profile) if profile else legend_rows(legend) if legend else None,
            "season_year": profile["season"] if profile else None,
            # a legend's whole career: the seasons it spans, and when they were born (and died)
            "seasons": legend["seasons"] if legend else None, "born": legend["born"] if legend else None,
            "died": legend.get("died") if legend else None,
            "screen": screen_rows(name), "career": career, "portrait": None}
    if not profile and not film and not legend:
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
    # the numbers the race runs them with, and what they're worth
    if name in CUP_RATED:
        card["ratings"] = ratings.cup_card(CUP_RATED[name], CUP_RATED, cup.MODEL)    # as NASCAR mode races them
    elif name in F1_RATED:
        card["ratings"] = ratings.f1_card(F1_RATED[name], F1_RATED, f1sim.MODEL, driver=f1sim.ROSTER[name])   # as Formula 1 mode does
    elif name in RATED:
        card["ratings"] = ratings.card(RATED[name], RATED)
    elif car is not None and race.mode == "nascar" and cup.MODEL:
        # a player's car in a NASCAR race: the middle of the field
        card["ratings"] = ratings.cup_card((getattr(car, "base_lap", car.fast_lap_time), car.passing, car.defending), CUP_RATED, cup.MODEL, player=True)
    elif car is not None and race.mode == "f1" and f1sim.MODEL:
        # a player's car in a Grand Prix: the middle of the field
        base = getattr(car, "base_lap", car.fast_lap_time)
        card["ratings"] = ratings.f1_card((base, base * (1 + f1sim.one_lap_shift(car))), F1_RATED, f1sim.MODEL, player=True)
    else:
        card["ratings"] = ratings.card(ratings.PLAYER, RATED, player=True)
    # where they're from, for the globe: a saved player's hometown while they keep its country
    card["home"] = kept["home"] if not profile and not film and kept.get("home") and kept.get("flag") == card["flag"] \
        else place_of(name, card["flag"])
    # the real side's activity: a real driver's career, or a film driver's films
    if profile:
        card["activity"] = HISTORY.get(name, [])
    elif legend:
        card["activity"] = legend.get("history", [])
    elif film:
        card["activity"] = [{"date": f"{year}-01-01", "kind": kind, "title": title, "text": text, "year_only": True}
                            for year, kind, title, text in reversed(SCREEN_TIMELINE.get(name, []))]
    else:
        card["activity"] = []
    return jsonify(card)


# The drivers' photos: frontend/static/images/drivers/<name>.jpg (or .png, .webp), with the name
# in lower case and dashes, like cole-trickle.jpg, committed like the other images. A driver
# without one shows a placeholder (their initials).
OWN_PORTRAITS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "static", "images", "drivers")
OWN_KINDS = (".jpg", ".jpeg", ".png", ".webp")


def portrait_slug(name):
    """A driver's name as a file name: "Brian O'Conner" is brian-oconner."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace("'", "")   # Suárez is suarez
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def own_portrait(name):
    """The file of this driver's photo, if there is one."""
    folder = app.config.get("OWN_PORTRAITS", OWN_PORTRAITS)
    for kind in OWN_KINDS:
        path = os.path.join(folder, portrait_slug(name) + kind)
        if os.path.isfile(path):
            return path
    return None


@app.route('/portraits/<path:filename>')
def own_portrait_file(filename):
    """Serves a driver's photo (only the kinds of image it allows)."""
    if not filename.lower().endswith(OWN_KINDS) or "/" in filename:
        return jsonify({"error": "Not found"}), 404
    return send_from_directory(app.config.get("OWN_PORTRAITS", OWN_PORTRAITS), filename, max_age=0)


def portrait_of(name):
    """A driver's photo: its address (new whenever the file changes) and where to centre the round crop; None if there's none."""
    own = own_portrait(name)
    if not own:
        return None
    return {"url": url_for('own_portrait_file', filename=os.path.basename(own), v=int(os.path.getmtime(own))),
            "focus": "50% 30%", "own": True}


@app.route('/api/drivers', methods=['GET'])
def drivers_list():
    """
    Everyone with a card, for the home screen's Drivers tab: the two players, the Formula 1
    and Cup drivers, and the drivers from the films. Each with what a small card shows: number,
    flag, team, series and portrait, and races run in RS24.
    """
    path = app.config.get("LEADERBOARD_PATH")
    players = default_players()
    board = leaderboard.load(path)
    races = lambda name: (board["drivers"].get(name) or leaderboard.player_named(name, board)[1] or {}).get("races", 0)
    entry = lambda name, details, group: {"name": name, "number": details.get("number"), "team": details.get("team"),
                                          "flag": flag_and_age(name)[0] or details.get("flag"), "group": group,
                                          "age": flag_and_age(name)[1] or details.get("age"), "country": details.get("country"),
                                          "portrait": portrait_of(name), "picture": details.get("picture"), "races": races(name),
                                          "home": details.get("home") or place_of(name, flag_and_age(name)[0] or details.get("flag"))}
    groups = [{**entry(line["name"], line, "players"), "id": player_id} for player_id, line in players.items()]
    for series, group in (("Formula 1", "f1"), ("NASCAR Cup Series", "cup")):
        drivers = [(name, profile) for name, profile in PROFILES.items() if profile["series"] == series]
        groups += [entry(name, profile, group) for name, profile in sorted(drivers, key=lambda item: (item[1].get("rank") is None, item[1].get("rank") or item[1]["avg_finish"]))]
    groups += [entry(name, film, "film") for name, film in FICTIONAL.items()]
    # the legends are Formula 1 drivers like the rest, after the 2024 grid: most titles first
    legends = [entry(name, legend, "f1") for name, legend in sorted(LEGENDS.items(), key=lambda item: (-item[1]["titles"], -item[1]["wins"]))]
    last_f1 = max((index for index, driver in enumerate(groups) if driver["group"] == "f1"), default=len(groups) - 1)
    groups[last_f1 + 1:last_f1 + 1] = legends
    # the middle of every country, for the players being set up (by their flag)
    return jsonify({"drivers": groups, "countries": PLACES["countries"]})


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
        driver["photo"] = (portrait_of(driver["name"]) or {}).get("url")        # the board shows each driver's photo
    for award in board["awards"]:
        award["flag"] = flag_and_age(award["who"])[0]
    return jsonify(board)


def plain_name(name):
    """A name to match on across sources: no accents, punctuation or case ("Sergio Pérez", "Martin Truex Jr.")."""
    name = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z ]", "", name.lower()).strip()


@app.route('/api/track/<track_id>', methods=['GET'])
def track_card(track_id):
    """
    A track's card, for the Leaderboard tab's globe: the track itself; every RS24 race finished
    there (its winners, who's won most, the players' record there); and who has won there in
    real life (backend/track_history.json), with the winners who race in RS24 marked.
    """
    track = TRACK_BY_ID.get(track_id)
    if not track:
        return jsonify({"error": f"Unknown track: {track_id}"}), 404
    record = leaderboard.track_record(track["short"], app.config.get("LEADERBOARD_PATH"))
    pictures = {player_id: line.get("picture") for player_id, line in default_players().items()}
    for player_id, line in record["players"].items():
        line["picture"] = line.get("picture") or pictures.get(player_id)
    roster = {plain_name(name): name for name in list(PROFILES) + list(LEGENDS)}
    real = copy.deepcopy(REAL_HISTORY.get(track_id, []))
    for block in real:
        for line in block["winners"] + block["most_wins"]:
            name = line.get("winner") or line.get("name")
            line["rs24"] = roster.get(plain_name(name))       # the name RS24 knows them by, if they race in it
    return jsonify({"id": track["id"], "name": track["name"], "short": track["short"], "location": track["location"],
                    "series": track["series"], "length": lap_length("sandbox", track), "night": bool(track.get("night")),
                    "photo": url_for('static', filename=track["photo"]) if track.get("photo") else None,
                    "outline": track["outline"], "start": track["start"], "direction": track["direction"],
                    "real_track": track_id in REAL_HISTORY, "rs24": record, "real": real})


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
            snapshot()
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
    Picks a player car's tires. Body: {"number": 2, "compound": "H"} in a race with compounds,
    "W" for wet-weather tires (any race), "D" for dry ones in a race without compounds,
    or "compound": null to let the team pick. Before the start it changes the tires the car
    starts on; after that, the ones it gets at its next stop.
    """
    data = request.get_json(silent=True) or {}
    car, error = get_player_car(data)
    if error:
        return error
    compound = data.get("compound")
    if compound in TREADS:
        # wet-weather tires, or (in a race without compounds) dry ones
        tread = TREADS[compound]
        if tread == "dry" and car.compound:
            return jsonify({"error": "Pick a compound for dry tires"}), 400
        if race.lap == 1:
            car.tread, car.next_tread = tread, None
            return jsonify({"message": f"Car {car.number} starts on {tread} tires", "tread": tread})
        car.next_tread = tread
        return jsonify({"message": f"Car {car.number} next tires: {tread}", "next_tread": tread})
    if compound is None and not car.compound:
        car.next_tread = None
        return jsonify({"message": f"Car {car.number} next tires: what the track wants", "next_tread": None})
    if not car.compound:
        return jsonify({"error": "This race has no tire compounds"}), 409
    if compound is not None and compound not in COMPOUNDS:
        return jsonify({"error": f"compound must be one of {', '.join(COMPOUNDS)}, W or D"}), 400
    car.next_tread = "dry" if compound else None       # a compound is a dry tire; Auto lets the track decide
    if race.lap == 1 and compound:          # still on the grid: change the tires it starts on
        car.tread = "dry"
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

# Path for pages
@app.route('/')
def setup():
    """
    Function to bring user to setup.html when navigating to the root directory webpage
    """
    players = [player_view(player_id, line) for player_id, line in default_players().items()]
    return render_template('setup.html', tracks=picker_order(), first_names=FIRST_NAMES, last_names=LAST_NAMES,
                           modes=setup_modes(TRACKS), real_numbers=sorted(REAL_NUMBERS), players=players,
                           teams={"words": TEAM_WORDS, "kinds": TEAM_KINDS},
                           sandbox_laps=SANDBOX_LAPS, sandbox_choices=SANDBOX_CHOICES)

@app.route('/home')
def home():
    """
    Function to bring user to home.html when navigating to the home subdirectory webpage.
    Sends the user back to setup when no race has been started yet.
    """
    if not race.cars:
        return redirect(url_for('setup'))
    players = sorted((car for car in race.classified() if car.ai_or_player != 3), key=lambda car: car.ai_or_player)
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
