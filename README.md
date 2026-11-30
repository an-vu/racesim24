# RS24

**RS24** is a race strategy simulator that runs in your browser. Two players each run a car against 14 AI drivers, deciding how hard to push and when to pit.

It is built with Flask and plain JavaScript.

---

## How It Works

1. **Set up**: pick a mode (Sandbox, Formula 1, Endurance or NASCAR) and a track, then press **Start Race**. Each mode runs its series' rules: NASCAR's stages, Formula 1's tire compounds with no refuelling, six hours of endurance into the night. Lap times are the track's real ones for that kind of car.
2. **Race**: run it lap by lap or with **Auto Play**. For each car, set the push level from 1 (conserve) to 5 (attack) and call the pit stops, or let **Auto-pit** and **Auto-strategy** take over. The arrows step back through earlier laps.
3. **Follow it**: live timing, a 3D map of the track, weather that changes during the race, team radio, and a feed of the commentary booth and the internet reacting.
4. **Finish**: the results, the race's stats and awards, an all-time leaderboard kept on your machine, and an export to CSV or Markdown.

The AI drivers are real Formula 1 and NASCAR Cup drivers, with profiles and careers built from real data (see `tools/`). Click any driver for their card: their record in RS24, the ratings the simulator races them with, and their real career.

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

---

## Testing

```bash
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
| GET | `/api/map` | Per-car lap times and positions |

The player cars use the numbers picked on the setup page.

The server holds one race in memory, so it runs one race at a time, and a restart clears the race.

---

## Project Layout

```
routes.py            Flask app: pages and API routes
ai_car_info.csv      The NASCAR Cup field: driver, car number, pace, passing, defending
f1_car_info.csv      The Formula 1 field, the same way
backend/
  car.py             Car: lap times, tire wear, fuel, pit stops
  car_ai.py          AI car: picks a strategy and decides when to pit
  race.py            Race: laps, dirty air, crashes, standings
frontend/
  templates/         Pages: setup, home (the dashboard), end, 404
  static/            CSS, JavaScript, and images
tests/               Pytest suite
```

---

## Data

The NASCAR ratings are being rebuilt from real race data: every lap, pit stop, caution and loop-data line of the 2024 to 2026 Cup seasons, from NASCAR's own data feeds (`cf.nascar.com`). The Formula 1 profiles come from the Jolpica F1 API (`api.jolpi.ca`). `tools/collect_nascar.py` and `tools/clean_nascar.py` collect and clean the NASCAR data; [docs/DATA.md](docs/DATA.md) has the sources, the cleaning rules, and what's missing. [docs/RATINGS.md](docs/RATINGS.md) has how the ratings are worked out and how the simulator is tested against real races.

---

## More

- [changelog.md](changelog.md): what changed and when
- [roadmap.md](roadmap.md): planned versions
- [TODO.md](TODO.md): known gaps and unfinished features

## Your own pictures

Any driver's card can show a picture of your own instead: put it in `data/portraits/`, named for the driver in lower case with dashes (`takumi-fujiwara.jpg`, `cole-trickle.png`, `brian-oconner.webp`). The `data` folder isn't in the repository, so pictures you add there (a still from a film, say) stay on your machine and are never published.
