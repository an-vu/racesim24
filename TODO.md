# TODO

Known gaps as of November 28, 2026. Planned versions live in [roadmap.md](roadmap.md).

## Buttons that do nothing yet

- [ ] The **<** and **>** buttons beside Advance Lap, meant for stepping back through earlier laps (roadmap v1.4).

## Dashboard

- [ ] More tracks: the open F1 circuit dataset has 40 circuits; 12 are in. Made-up tracks are just an SVG outline and a photo in `backend/tracks.py`.
- [ ] The start/finish point on F1 circuits is the dataset's first point. Check it against the real line on each track.
- [ ] Every track uses the same lap count and lap time. A race at Spa plays like one at Bristol.
- [ ] Weather stays the same all race. A storm rolling in mid-race (or clearing up) would make the strategy more interesting, especially with wet tires to choose.
- [ ] `/api/map` is no longer used by the frontend (the map uses `/api/race`). Remove it or use it.
- [ ] Phones (roadmap v1.9). Screens under 1100px wide stack into one column, but no phone has been tested.
- [ ] Add screenshots to the README.
- [ ] Check the frame rate on a real machine with the night circuit backdrop and the 3D map running (headless Chrome without a GPU manages about 8 fps).

## Pit wall widgets

Planned one at a time, each released on its own. Layout plan: per-player data goes in the player cards, per-car data in the timing tower, race-wide status in the timing card's header, and the big charts flip with the timing tower in the center card.

- [x] **Race trace**: every car against the leader's average pace, lap by lap (pit stops dip, crashes bunch the field). Flips with the timing tower in the center card (Timing | Trace).
- [x] **Sector times**: three sectors a lap in F1 timing colors (purple overall best, green personal best, yellow) in the timing tower, and each player's delta to their best lap.
- [x] **Tire diagram**: a top-down car with four tires colored by wear and temperature, in each player card in place of the tire bar. Ovals wear the right side harder; heat runs them hot, snow cold.
- [x] **Pit window**: a bar of the laps left with each player's best stop laps from the planner, and how many places a stop right now would cost.
- [ ] **Race control and safety car**: official notices ("SAFETY CAR DEPLOYED", "TRACK LIMITS · CAR 22") in place of the race feed, and a safety car that bunches the field over a few laps instead of halving every gap at once.
- [ ] **Status bar**: laps left, estimated finish time, air and track temperature, wind, and humidity, as the timing card's header.
- [ ] **Speed trace**: speed through the lap for the car the 3D map is following, from how tight each corner is, along the bottom of the map with a speed readout.
- [ ] **Where you are on the globe**: an Apple Maps-style blue dot at the device's location (if allowed), and how far you are from the chosen track.
- [ ] **Weather radar**: weather that can change during a race (a storm rolling in, a fog lifting), with an Apple Weather-style radar as a second page of the weather widget.

## Race engine

- [ ] AI cars pit only when tires drop below 10% or fuel below 5%. They don't spread their stops evenly, and they will pit with one lap to go.
- [ ] AI cars almost always pick push 1 or push 5 (`choose_strat` in `backend/car_ai.py`). A spread of levels would make the field more varied.
- [ ] Bring back player-chosen car numbers (roadmap v1.3). They are fixed at 2 and 3.
- [ ] The name column in `ai_car_info.csv` is no longer used (AI drivers get legend names). Drop it or use it for something.

## Project

- [ ] The server keeps one race in memory. Two browsers share the same race, and a restart loses it.
- [ ] The Docker image runs Flask's built-in server. Use a production server such as gunicorn before hosting it anywhere public.
- [ ] `requirements.txt` has no version pins and mixes test tools with runtime packages.
- [ ] `profile.psd` is no longer tracked, but it is still in the git history (about 12 MB). Removing it from history means rewriting history and force-pushing.
- [ ] Old remote branches: `Ans-Dec31` and `Ans-Dec8` are fully merged and can go. `ans-nov24-github` and `ans-nov24-github-backup` hold December 2024 commits that are not in `main` and need a look first.
