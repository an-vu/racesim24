# RS24

**RS24** is a race strategy simulator that runs in your browser.

- Two players each run a car against 14 AI drivers.
- You decide how hard to push and when to pit; the simulator does the rest.
- The AI drivers are real Formula 1 and NASCAR Cup drivers, rated from real race data.
- Built with Flask and plain JavaScript. No build step, no accounts, nothing to sign up for.

![The pit wall in a typhoon at Suzuka](docs/screenshots/race.jpg)

---

## The four modes

| Mode | What it runs |
| --- | --- |
| **Sandbox** | Any track, any length (30, 60, 100 or 267 laps), a mixed field |
| **NASCAR** | The 2026 Cup field and data: stages, fuel and tires, 400 miles |
| **Formula 1** | The 2026 grid and data: tire compounds, no refuelling, 305 km |
| **Endurance** | Six hours from the afternoon into the night, with driver stints |

---

## A race, start to finish

**Set up**
- Pick a mode and one of 34 tracks: 4 ovals, 25 Grand Prix circuits and 5 made-up ones.
- Name your two drivers, and give each a number, a country, a team and a picture.
- Press **Start Race**.

**Race**
- Run it lap by lap, ten laps at a time, or with **Auto Play**.
- For each car, set the push level from 1 (conserve) to 5 (attack) and call the pit stops.
- Or switch on **Auto Strategy** and **Auto Pit** and watch.
- The arrows step back through earlier laps.

**Follow it**
- Live timing with sectors, gaps, tires and fuel.
- A 3D map of the track, a race trace, and a brief comparing your two cars.
- Team radio, race control, and a feed of the commentary booth and the internet reacting.
- Weather that changes during the race, with wet and dry tires to match.
- Now and then the sky or the ground joins in: an eclipse, a blood moon, the aurora, an earthquake, a typhoon.

**Finish**
- Results, the race's stats and awards, and an export to CSV or Markdown.
- An all-time leaderboard kept on your machine, ranked by a head-to-head rating.

---

## Drivers

- Click any driver, anywhere, for their card.
- **RS24**: their record in the simulator (place on the leaderboard, rating, wins, finishes).
- **Ratings**: the numbers the simulator races them with.
- **Career**: their real season or career.
- A handful of film drivers race too.

---

## Settings

- **Units**: follow the series (mph and °F for NASCAR, km/h and °C for Formula 1), or hold everything to one.
- **Glass**: clear or frosted windows.
- **Sandbox race length**.
- **God mode**: set the next race's weather, time of day and sky by hand, for a demo or a screenshot.

Settings are on the home screen and in the race page's RS24 menu.

---

## Getting started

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

Then open `http://127.0.0.1:5001`.

- For Flask's reloader and debugger while developing: `FLASK_DEBUG=1 python routes.py`.
- Run this way there is one race, and every browser on your network shares it, so a phone can follow the race a computer is running.

### Run with Docker

```bash
docker build -t rs24 .
docker run -p 5001:5001 rs24
```

Then open `http://localhost:5001`.

- The image runs RS24 under gunicorn.
- Every browser gets a race of its own (`RS24_PRIVATE_RACES=1`).

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

- `tests/test_race.py`: the race engine.
- `tests/test_routes.py`: the Flask routes, the modes and the leaderboard.
- `tests/test_race_names.py` and `tests/test_phenomena.py`: race titles, and the sky and ground events.
- The tests also run on every push through GitHub Actions.

---

## API

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/initialize_race` | Start a race. Body: the two players' names, and optionally `track`, `mode` and `laps` |
| GET | `/api/race` | The race now: lap, standings, every car, weather, events |
| GET | `/api/race/trace` | Every car's gap to the leader, lap by lap |
| POST | `/api/race/lap` | Run one lap, or several with `{"laps": 10}` |
| POST | `/api/race/strategy` | Set a player car's push level: `{"number": 2, "push_level": 4}` |
| POST | `/api/race/auto_strategy` | Let the planner pick push levels: `{"enabled": true}`, optionally with `"number"` |
| POST | `/api/race/pit` | Pit a player car: `{"number": 2}` |
| POST | `/api/race/tires` | Pick the tires for a car's next stop: `{"number": 2, "compound": "S"}` |
| POST | `/api/race/reset` | Clear the race |
| GET | `/api/leaderboard` | The all-time leaderboard |
| GET | `/api/drivers` | Every driver |
| GET | `/api/driver?name=...` | One driver's card |
| GET | `/api/track/<id>` | One track's card |
| GET | `/api/players` | The two saved players |
| POST | `/api/players/<id>` | Save a change to a saved player's card |

The server keeps its races in memory, so a restart clears a race in progress.

---

## Project layout

```
routes.py            Flask app: pages and API routes
backend/
  car.py             Car: lap times, tire wear, fuel, pit stops
  car_ai.py          AI car: picks a strategy and decides when to pit
  race.py            Race: laps, dirty air, crashes, standings
  tracks.py          The 34 tracks
  modes.py           The four modes: where they race and how far
  weather.py         Weather and its effects
  phenomena.py       The sky and ground events
  leaderboard.py     The all-time record and the rating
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
  templates/         Pages: setup (the home screen), home (the race), end, 404
  static/            CSS, JavaScript, icons and images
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

---

## Driver photos

- A driver's card shows their photo from `frontend/static/images/drivers/`, named for the driver in lower case with dashes (`takumi-fujiwara.jpg`).
- A driver without one shows their initials.
- The Formula 1 and Cup drivers' are their series' official 2026 photos; the film drivers' come from their films' character art and stills.
- `tools/frame_driver_photos.swift` frames every picture alike, so any picture put through it matches the set.
