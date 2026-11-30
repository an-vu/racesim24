# RS24 data: NASCAR Cup Series

Where the race data behind RS24's NASCAR ratings comes from, how it is cleaned, and what is missing; Formula 1's is in [F1_DATA.md](F1_DATA.md). The credits and terms for everything RS24 uses are at the end.

## Sources

All of it comes from **NASCAR's own data feeds at `cf.nascar.com`**, the JSON files that nascar.com and the NASCAR app read.

> **Unofficial and likely to break.** These feeds are public but not a documented API. NASCAR can change their shape or addresses, or close them, without notice. The data belongs to NASCAR. RS24 keeps a raw copy so the rest of the pipeline doesn't depend on the feeds staying up.

| Feed | Address | What it holds |
| --- | --- | --- |
| Race list | `/cacher/<season>/1/race_list_basic.json` | Every race of the season: date, track, scheduled and run laps, cautions, caution laps, lead changes, the drafting-track flag |
| Results | `/cacher/<season>/1/<race>/weekend-feed.json` | Each car's qualifying, start, finish, status, laps, laps led, team, owner, make and crew chief, plus the race's caution periods and their reasons |
| Loop data | `/loopstats/prod/<season>/1/<race>.json` | Green-flag passes, green-flag times passed, quality passes, fastest laps, laps in the top 15, laps led, start, mid-race, closing and average running positions, driver rating |
| Lap times | `/cacher/<season>/1/<race>/lap-times.json` | Every car's time and running position on every lap, and the flag on every lap |
| Lap notes | `/cacher/<season>/1/<race>/lap-notes.json` | Race control's notes, lap by lap |
| Pit stops | `/cacher/<season>/1/<race>/live-pit-data.json` | Every stop: lap, flag, time in the box, travel in and out of pit road, tires changed, places gained or lost |
| Drivers | `/cacher/drivers.json` | Date of birth, rookie year, hometown |

## Collection

`python tools/collect_nascar.py [season ...]` (2025 and 2026 by default; 2024 is collected too, so 2025 can be rated and tuned without touching 2026) saves every feed exactly as it came under `data/raw/nascar/<season>/`. It logs each download in `data/raw/nascar/manifest.json` with its address, size and time. A second run asks only for what's missing. It waits 0.4 s between requests. The `data` folder isn't in the repository.

Only **points races** are collected: exhibition races (the Clash, the All-Star Race, the Duels) and races not yet run are left out.

## Cleaning

`python tools/clean_nascar.py` turns the raw feeds into tables under `datasets/nascar/`. These are committed to the repository, so the ratings can be rebuilt even if the feeds go away:

- `races.csv`: one row per race.
- `results.csv`: one row per car per race, with the loop data joined by driver.
- `laps.csv.gz`: one row per car per lap, with its tire age (laps since the last stop that changed tires) and the gap to the car ahead (within 1.0 s counts as traffic).
- `pits.csv`: one row per stop.
- `cautions.csv`: one row per caution: its first and last lap, NASCAR's reason (Accident, Spin, Debris, Competition for a stage end...), whether it ended a stage, and the cars race control named in it ("#91, 1, 19 Incident Turn 1").
- `drivers.csv`: one row per driver per season.
- `coverage.json`: what came in and what's usable.

A rebuild from the same raw feeds gives byte-for-byte the same files (the compressed lap table carries no timestamp).

The rules, with their constants in the script:

- **Non-starters are dropped.** A car listed in the results with no status and no laps failed to qualify or withdrew (twelve entries, mostly at the Daytona 500). It doesn't count as a start.
- **Track type.** NASCAR marks its drafting tracks itself (the race list's restrictor-plate flag), and those are *superspeedways*: Daytona, Talladega, Atlanta. The road and street courses are *road*: Watkins Glen, Sonoma, the Charlotte Roval, COTA, the Chicago Street Race, the San Diego Street Course, and the Autódromo Hermanos Rodríguez. Every other track is an *oval*.
- **The flag on each lap** comes from the lap-times feed: 1 is green, 2 is yellow, 8 is before the start, 4 is each race's last lap. Counting yellow laps this way matches NASCAR's published caution-lap count exactly in 33 of 72 races. It is within 2 laps in 35 more, and 3 to 4 laps off in 4, which were overtime finishes and long cautions. The lap-by-lap flags are used.
- **Pit laps.** A stop's `lap_count` is the laps run before it, so the stop itself is on the next lap. Under green, that lap averages about 2.8 times a normal lap, and the lap after it is slightly slow. Both laps are marked as pit laps.
- **Tire age** resets at a four-tire or two-tire stop. Stops typed "other" change no tires: the pre-race and post-finish entries to pit road, and fuel-only stops under caution.
- **A clean lap**, the only kind that counts toward a driver's pace, must be:
  - run under green;
  - not lap 1, and not the first green lap after a caution (restarts);
  - not one of the car's pit laps;
  - no slower than **1.10 ×** the race's median clean lap, which drops cars slowed by damage, a problem, or a wreck that didn't bring out the caution.

  About three laps in four are clean (76% in 2025, 79% in 2026).
- **Pace for a race** needs at least **30 clean laps** from that car. Cars that crashed early have fewer.
- **A regular** has at least **10 starts** in the season.
- **Retirements.** A finishing status other than Running is a retirement. *Accident* and *DVP* (the damaged vehicle policy) are crashes; every other status (engine, brakes, suspension, handling, fatigue...) counts as mechanical.
- **Cautions.** A caution's laps, as NASCAR counts them, run from the lap it came out on to its last lap, both included; the laps behind the pace car are one fewer. A caution is a stage end when its reason is *Competition*, or when its comment says a stage ended under it (a wreck that came just before the stage's last lap).
- **Drivers are matched by NASCAR's driver ID**, not by name, so a driver who changes cars or teams mid-season stays one driver. Each entry keeps its own team, car number and make.
- **Team changes** compare a driver's most frequent team in 2025 with their most frequent team in 2026. The team name comes from the results feed, so one-off entries with another team can show up as a change.

## What came in (collected 2026-11-29)

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Points races (all feeds present) | 36 | 36 | 36 |
| By track type | 25 oval, 6 superspeedway, 5 road | 24 oval, 6 superspeedway, 6 road | 26 oval, 6 superspeedway, 4 road |
| Starts | 1,356 | 1,369 | 1,357 |
| Starts with loop data | 1,356 | 1,369 | 1,357 |
| Starts with pace (30+ clean laps) | 1,296 | 1,347 | 1,346 |
| Drivers / regulars (10+ starts) | 62 / 37 | 60 / 37 | 55 / 38 |
| Laps / clean laps | 347,983 / 275,721 | 341,978 / 261,689 | 354,202 / 281,133 |
| Pit stops | 8,152 | 10,860 | 10,713 |
| Cautions (stage ends among them) | 254 (70) | 271 (69) | 236 (78) |
| Retirements: crash / mechanical | 141 / 37 | 145 / 43 | 135 / 29 |

No feed was missing for any race. 2024 has fewer pit stops because its feed rarely lists the "other" stops (1,313 against 3,743 in 2025): the trips down pit road before the start and after the finish. Stops that change four or two tires are much the same every season (6,821, 7,100, 7,133), so tire age isn't affected.

## What's missing

- **No green-flag speed field.** The loop data feed has no speed or speed rank, so pace has to be worked out from the clean lap times.
- **No practice data** was collected. Only qualifying (position and speed, in the results) and the race.
- **Loop data is per race, not per lap.** Passes and times passed can't be split into green-flag running versus restarts beyond what NASCAR's "green flag" columns already do.
- **Equipment changes inside a team**, such as a new chassis, engine supplier or crew chief, aren't in the feeds, beyond the make and crew chief per race.

## 2025 compared with 2024 (the tuning backtest's roster gap)

- **No 2024 Cup starts:** 9 drivers, with 60 of 1,369 starts in 2025.
- **Fewer than 10 starts in 2024:** 17 drivers, with 153 starts in 2025.
- **A different team in 2025:** 21 drivers, with 386 starts in 2025, among them Chase Briscoe (Stewart-Haas Racing to Joe Gibbs Racing), Ryan Preece (to RFK Racing), Josh Berry (to Wood Brothers Racing), Riley Herbst (to 23XI Racing), Shane van Gisbergen (Kaulig Racing to Trackhouse Racing), Zane Smith (to Front Row Motorsports) and Noah Gragson (to Front Row Motorsports). Stewart-Haas Racing closed after 2024.

37 drivers fall in at least one of these, more than in 2026.

## 2026 compared with 2025 (the final run's roster gap)

- **No 2025 Cup starts:** 4 drivers (Daniel Dye, Gray Gaulding, Harrison Burton, Kevin Magnussen), with 9 of 1,357 starts in 2026. None is a regular.
- **Fewer than 10 starts in 2025:** 14 drivers, with 113 starts in 2026. Three are 2026 regulars: Corey Heim (4 starts in 2025), Connor Zilisch (3), Austin Hill (5).
- **A different team in 2026:** 5 drivers, with 50 starts in 2026. One is a regular: Daniel Suárez, Trackhouse Racing to Spire Motorsports.

## Track history (the track cards)

`python tools/build_track_history.py` writes `backend/track_history.json`: who has won at RS24's real tracks, for the track cards on the Leaderboard tab's globe.

- **NASCAR Cup Series, since 2015** (Daytona, Indianapolis, Bristol, Martinsville, COTA): the season race lists from the same feeds (`/cacher/<season>/1/race_list_basic.json`, which go back to 2015), each race's winner named from NASCAR's driver list. The ovals are matched by NASCAR's track id, so Indianapolis is the oval, not the road course.
  - Before 2020 the race list names no winner, and those races' own feeds aren't served. The winner comes from the race's comment ("Denny Hamlin won the Daytona 500 at Daytona International Speedway..."), but only when the comment names this track or this race and the name is a known driver.
  - Some comments were copied from another race: the 2017 summer race at Daytona carries Sonoma's comment, and the 2017 fall race at Martinsville carries Kansas's. Those races are left out, and the card says how many are missing (2 at Daytona, 1 at Martinsville).
  - A retired winner who isn't in NASCAR's current driver list (Martin Truex Jr.) gets his name from a race that has both his id and a comment about it.
- **Formula 1, every championship race at the circuit**, from the [Jolpica F1 API](https://api.jolpi.ca) (`/ergast/f1/circuits/<circuit>/results/1.json`). Indianapolis counts the Indy 500s of 1950–60, which were rounds of the championship, and the United States Grands Prix of 2000–07.

The raw responses are kept under `data/raw/`, and a second run asks only for what's missing.

## The app's Cup model (NASCAR mode)

`python tools/build_cup_model.py` writes `backend/cup_2026.json`, what NASCAR mode races with. It reads the cleaned tables, the 2026 ratings and the options chosen on 2025 (`datasets/nascar/final_2025.json`).

- **The roster:** the 38 regulars of 2026 (`drivers.csv`), under the names NASCAR's driver list gives them (Ricky Stenhouse Jr., John Hunter Nemechek, Shane van Gisbergen). Each driver gets his most-used car number and his team over his last 10 starts. His ratings come from `ratings_2026.csv`, and the engine's numbers are mapped across the roster the way the backtest maps them across a field. A race draws 14 of them, leaving out anyone whose number a player has.
- **Form on the day:** 0.434% of a lap, the 2026 race-to-race spread of a driver's pace.
- **Tire rate:** 2026's median loss with tire age, 0.62% of a lap per 10 laps on ovals and superspeedways, 0.42% on road courses.
- **Qualifying:** a real grid agrees with the race's fitted pace at a rank correlation of 0.686 (30 races of 2026 with a pace fit). A car's qualifying lap is its pace that day, give or take 0.67% of a lap, which gives the same agreement.
- **The options' numbers:** wreck and caution rates, wreck sizes, retirement chances, caution lengths and traffic, all measured on 2026 (`tools/engine_options.py`).
- **Cards for the rest of the roster:** 25 of the 38 had no profile in the app. Their cards show their 2026 season from `results.csv`: starts, wins, top fives and tens, poles, laps led, average start and finish, and the loop data's driver rating. Their birthdays and hometowns come from NASCAR's driver list. There's no championship place, because the data doesn't hold the final standings.
  - Their hometowns were geocoded with OpenStreetMap's Nominatim (`tools/build_driver_places.py`).

## Formula 1

The Formula 1 data (2021 to 2026) is in [F1_DATA.md](F1_DATA.md). It comes from the Jolpica F1 database and API and from OpenF1. Like NASCAR's feeds, OpenF1 is unofficial: a community relay of the live timing feed, not checked against the FIA's documents.


## Credits and terms

What RS24 uses that someone else made, and on what terms:

| Source | What RS24 uses | Terms |
| --- | --- | --- |
| NASCAR's data feeds (`cf.nascar.com`) | Cup results, laps, pit stops, cautions, loop data, drivers (2015–2026) | Public but undocumented; the data belongs to NASCAR. Used here for a non-commercial project, with a raw copy kept locally and not redistributed. |
| [Jolpica F1](https://github.com/jolpica/jolpica-f1) (database dump and API) | Formula 1 results, grids, qualifying, laps, pit stops, standings (2021–2026), the F1 profiles and track histories | Free for non-commercial use, as Jolpica publishes it; the data is the Ergast set's successor, rebuilt from published results. |
| [OpenF1](https://openf1.org) | Race control messages and tire stints, 2023 on | A free, unofficial community relay of the live timing feed; not affiliated with Formula 1. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) via Nominatim | Drivers' hometowns as points on the globe | © OpenStreetMap contributors, under the Open Database Licence; Nominatim's usage policy (one request a second). |
| [flag-icons](https://github.com/lipis/flag-icons) by Panayiotis Lipiridis | The country flags (`frontend/static/images/flags/`) | MIT licence, kept beside the files. |
| SF Symbols, by Apple | The interface symbols (`frontend/static/icons/`, drawn from the SF Symbols app by `tools/sf_symbols.swift`) | Apple's SF Symbols licence. |
| [Formula 1](https://www.formula1.com/en/drivers)'s official 2026 driver photos | The Formula 1 drivers' photos on their cards (`frontend/static/images/drivers/`; fetched by `tools/fetch_driver_photos.py`, framed alike by `tools/frame_driver_photos.swift`) | © Formula One World Championship Limited. Used without a licence; they come down if Formula 1 asks. |
| NASCAR's official 2026 driver photos (each driver's `Firesuit_Image` in NASCAR's driver feed) | The Cup drivers' photos on their cards (saved by hand in a browser, since nascar.com refuses scripts; framed alike by `tools/frame_driver_photos.swift`) | © NASCAR. Used without a licence; they come down if NASCAR asks. |

A driver without a photo in `frontend/static/images/drivers/` shows their initials.
