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
