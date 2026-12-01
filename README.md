# RS24

**RS24** is a race strategy simulator that runs in your browser. Two players each run a car against 14 AI drivers, deciding how hard to push and when to pit.

It is built with Flask and plain JavaScript.

![The pit wall during a Formula 1 night race](docs/screenshots/race.jpg)

---

## How It Works

1. **Set up**: pick a mode (Sandbox, Formula 1, Endurance or NASCAR) and a track, then press **Start Race**. Each mode runs its series' rules: NASCAR's stages, Formula 1's tire compounds with no refuelling, six hours of endurance into the night. Lap times are the track's real ones for that kind of car.
2. **Race**: run it lap by lap or with **Auto Play**. For each car, set the push level from 1 (conserve) to 5 (attack) and call the pit stops, or switch on that car's **Auto-strategy** and **Auto-pit**. Every car, the players' too, has form on the day, and in every mode a car can crash or break down and be out of the race. The arrows step back through earlier laps.
3. **Follow it**: live timing, a 3D map of the track, weather that changes during the race (with wet and dry tires to match), team radio, and a feed of the commentary booth and the internet reacting. Every race has a title like a real event's, and an event counts its runnings. Now and then the sky or the ground joins in: an eclipse, a blood moon, the aurora, a small earthquake.
4. **Finish**: the results, the race's stats and awards, an all-time leaderboard kept on your machine, and an export to CSV or Markdown.

The AI drivers are real Formula 1 and NASCAR Cup drivers, with profiles and careers built from real data (see `tools/`). Click any driver for their card: their record in RS24, the ratings the simulator races them with, and their real career.

In **NASCAR** mode the race runs on the 2026 Cup season's data, and in **Formula 1** mode on 2026's Grands Prix to date (see below). Each player's car is the middle of the 2026 field.

---

## Getting Started

### Run locally

You need Python 3.9 or newer.

```bash
git clone https://github.com/an-vu/racesim24.git
cd racesim24
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python routes.py
```

Then open `http://127.0.0.1:5001` in your browser.

To turn on Flask's reloader and debugger while developing, start it with `FLASK_DEBUG=1 python routes.py`.

### Run with Docker

```bash
docker build -t rs24 .
docker run -p 5001:5001 rs24
```

Then open `http://localhost:5001`.

The image runs RS24 under gunicorn and gives every browser a race of its own (`RS24_PRIVATE_RACES=1`). Run with `python routes.py`, there is one race and every browser on your network shares it, so a phone can follow the race a computer is running.

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover the race engine (`tests/test_race.py`) and the Flask routes (`tests/test_routes.py`). They also run on every push through GitHub Actions.

---

## API Endpoints

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/initialize_race` | Start a fresh race. Body: `{"player1_name": "...", "player2_name": "..."}` |
| GET | `/api/race` | Current lap, standings, and car data |
| POST | `/api/race/lap` | Advance one lap, or several with `{"laps": 10}` |
| POST | `/api/race/strategy` | Set a player car's push level. Body: `{"number": 2, "push_level": 4}` |
| POST | `/api/race/pit` | Pit a player car. Body: `{"number": 2}` |
| POST | `/api/race/auto_strategy` | Let the planner pick push levels. Body: `{"enabled": true}`, optionally with `"number"` for one car |
| POST | `/api/race/reset` | Clear the race |

The player cars use the numbers picked on the setup page.

The server holds one race in memory, so it runs one race at a time, and a restart clears the race.

---

## Project Layout

```
routes.py            Flask app: pages and API routes
backend/
  car.py             Car: lap times, tire wear, fuel, pit stops
  car_ai.py          AI car: picks a strategy and decides when to pit
  race.py            Race: laps, dirty air, crashes, standings
  cup.py             The NASCAR Cup model: wrecks, cautions, traffic, push ladder, the 2026 field
  cup_2026.json      What NASCAR mode races with (tools/build_cup_model.py)
  f1sim.py           The Formula 1 model: safety cars, virtual safety cars, retirements, qualifying, the 2026 field
  f1_2026.json       What Formula 1 mode races with (tools/build_f1_model.py)
datasets/
  ai_car_info.csv    The 2024 Cup field Sandbox and Endurance race: driver, car number, pace, passing, defending
  f1_car_info.csv    The 2024 Formula 1 field Sandbox and Endurance race, the same way
  nascar/            The cleaned 2024-2026 Cup data, the ratings and the backtests
  f1/                The cleaned 2021-2026 Formula 1 data, the ratings and the backtests
tools/               Data collection, ratings, calibration and backtests
frontend/
  templates/         Pages: setup, home (the dashboard), end, 404
  static/            CSS, JavaScript, and images
tests/               Pytest suite
```

---

## NASCAR: built from real data

**Sources.**
- **NASCAR's own data feeds** (`cf.nascar.com`): every lap, pit stop, caution, result and loop-data line of the 2024, 2025 and 2026 Cup seasons.
- **The Jolpica F1 API** (`api.jolpi.ca`): the Formula 1 profiles and track histories.

**Method, in short.**
- **Pace:** each race's clean laps are fitted for every driver, with tire age, traffic and race progress taken out.
- **Team and driver:** pace is split into the team's and the driver's gap to his teammates, and shrunk over a season (k = 20).
- **Passing and defending:** positions gained and lost per green lap, adjusted for pace and running position.
- **The engine's numbers:** the ratings are mapped onto them. The engine was then tuned on 2025 alone, with ratings from 2024:
  - wrecks and retirements at the real rates;
  - real caution lengths;
  - the measured tire wear and traffic;
  - passing and defending as time within a second of the car ahead, scaled to the real spread;
  - push levels balanced so none wins on its own.
- **The test:** 2026 was kept back and run once at the end, 600 times a race.

**The result, on 2026.**
- **Rank order:** the simulator's predicted finishing order beats the season average and the starting grid (the grid within noise). It ties the drivers' pace rating alone.
- **Against the regression:** it trails a plain statistical model of grid and ratings, by about 0.02 in rank correlation (2 SE for the well-covered drivers, 2.6 SE for all).
- **Chances:** its chances of winning are a little better than that model's, and its top-five chances a little worse. Neither difference is beyond noise.
- **By track type:** it does best on ovals. Superspeedways are close to random for every method. Road courses are only 4 races.
- **Realism:** cautions, retirements and the spread of finishing places come out close to real. It makes about half the real position changes, mostly because it has no restarts.

---

## Formula 1: built from real data

**Sources.**
- **The Jolpica F1 API** (`api.jolpi.ca`, the Ergast data's successor): every Grand Prix from 2021 to 2026, with the real starting grid, results, qualifying, every lap time and every pit stop.
- **OpenF1** (`api.openf1.org`, unofficial, from 2023): race control's safety cars, virtual safety cars and red flags, and the tire stints.

**Method, in short.**
- **Pace:** each race's clean laps are fitted for every car, with tire age, compound, fuel and traffic taken out.
- **Team and driver:** a team's pace this season, starting from last season's (shrunk to 0.64 of it in 2026, a rules change); a driver's gap to his teammate, weighted toward recent races.
- **Qualifying:** the one-lap gap to the teammate. It's stable from race to race and more than race pace, so it sets the grid in qualifying.
- **What didn't pass:** tire saving, passing, defending, starts and consistency aren't stable enough to rate in Formula 1. The cards show Pace and Qualifying only.
- **The engine:** safety cars, virtual safety cars and retirements at the real rates, each circuit's real pit loss, and the measured tire wear. Everything rolls forward: a race uses only the races before it.
- **The test:** tuned on 2025, then 2026 run once at the end, 600 times a race.

**The result, on 2026.**
- **Rank order:** the simulator's predicted finishing order beats the season average and the pace rating alone (both by 2.4 SE), and the starting grid within noise.
- **Against the regression:** it trails a plain statistical model of grid and ratings, by 0.016 in rank correlation (1.6 SE).
- **Chances:** its chances for the winner and the top five are a little better than that model's, both within noise.
- **Realism:** safety cars and the spread of finishing places come out close to real. 2026 had more virtual safety cars and retirements than the years before, which the rolling rates catch only through the season.

---

## More

- Releases are git tags named `x26.MMDD.HHMM` (the build in `VERSION`); each tag's commit says what changed.

## Driver photos

A driver's card shows their photo from `frontend/static/images/drivers/`, named for the driver in lower case with dashes (`takumi-fujiwara.jpg`, `cole-trickle.png`, `brian-oconner.webp`). A driver without one shows their initials. The Formula 1 and Cup drivers' are their series' official 2026 photos (F1's fetched by `tools/fetch_driver_photos.py`, NASCAR's saved by hand; Martin Truex Jr., retired, from 2024), framed alike by `tools/frame_driver_photos.swift`; the film drivers' come from their films' character art and stills, the posters cut out with `--lift`, Han kept leaning on his RX-7 and Ricky Bobby's whole cap kept in. Any picture put through that tool comes out matching the set.
