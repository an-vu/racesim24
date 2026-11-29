# RS24 data: NASCAR Cup Series

Where the race data behind RS24's NASCAR ratings comes from, how it is cleaned, and what is missing. Formula 1 and the film drivers come later.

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

`python tools/collect_nascar.py [season ...]` (2025 and 2026 by default) saves every feed exactly as it came under `data/raw/nascar/<season>/`. It logs each download in `data/raw/nascar/manifest.json` with its address, size and time. A second run asks only for what's missing. It waits 0.4 s between requests. The `data` folder isn't in the repository.

Only **points races** are collected: exhibition races (the Clash, the All-Star Race, the Duels) and races not yet run are left out.

## Cleaning

`python tools/clean_nascar.py` turns the raw feeds into tables under `datasets/nascar/`. These are committed to the repository, so the ratings can be rebuilt even if the feeds go away:

- `races.csv`: one row per race.
- `results.csv`: one row per car per race, with the loop data joined by driver.
- `laps.csv.gz`: one row per car per lap, with its tire age (laps since the last stop that changed tires) and the gap to the car ahead (within 1.0 s counts as traffic).
- `pits.csv`: one row per stop.
- `drivers.csv`: one row per driver per season.
- `coverage.json`: what came in and what's usable.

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
- **Drivers are matched by NASCAR's driver ID**, not by name, so a driver who changes cars or teams mid-season stays one driver. Each entry keeps its own team, car number and make.
- **Team changes** compare a driver's most frequent team in 2025 with their most frequent team in 2026. The team name comes from the results feed, so one-off entries with another team can show up as a change.

## What came in (collected 2026-11-29)

| | 2025 | 2026 |
| --- | --- | --- |
| Points races (all feeds present) | 36 | 36 |
| By track type | 24 oval, 6 superspeedway, 6 road | 26 oval, 6 superspeedway, 4 road |
| Starts | 1,369 | 1,357 |
| Starts with loop data | 1,369 | 1,357 |
| Starts with pace (30+ clean laps) | 1,347 | 1,346 |
| Drivers / regulars (10+ starts) | 60 / 37 | 55 / 38 |
| Laps / clean laps | 341,978 / 261,689 | 354,202 / 281,133 |
| Pit stops | 10,860 | 10,713 |

No feed was missing for any race.

## What's missing

- **No green-flag speed field.** The loop data feed has no speed or speed rank, so pace has to be worked out from the clean lap times.
- **No practice data** was collected. Only qualifying (position and speed, in the results) and the race.
- **Loop data is per race, not per lap.** Passes and times passed can't be split into green-flag running versus restarts beyond what NASCAR's "green flag" columns already do.
- **Equipment changes inside a team**, such as a new chassis, engine supplier or crew chief, aren't in the feeds, beyond the make and crew chief per race.

## 2026 compared with 2025 (the backtest's roster gap)

- **No 2025 Cup starts:** 4 drivers (Daniel Dye, Gray Gaulding, Harrison Burton, Kevin Magnussen), with 9 of 1,357 starts in 2026. None is a regular.
- **Fewer than 10 starts in 2025:** 14 drivers, with 113 starts in 2026. Three are 2026 regulars: Corey Heim (4 starts in 2025), Connor Zilisch (3), Austin Hill (5).
- **A different team in 2026:** 5 drivers, with 50 starts in 2026. One is a regular: Daniel Suárez, Trackhouse Racing to Spire Motorsports.
