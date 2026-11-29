# RS24 ratings: NASCAR Cup Series

How the NASCAR drivers' ratings are worked out from real race data, how they become the simulator's numbers, and how well the simulator then predicts real races. The data and its cleaning are in [DATA.md](DATA.md). Everything here is rebuilt by:

```bash
pip install -r tools/requirements.txt        # numpy, for the tools only
python tools/clean_nascar.py                 # raw feeds -> datasets/nascar/
python tools/derive_nascar.py                # the diagnostics in derivation_report.json
python tools/derive_nascar.py 2025           # ratings_2025.csv (for the backtest)
python tools/derive_nascar.py 2026           # ratings_2026.csv (shipped)
python tools/calibrate_nascar.py             # calibration.json
python tools/backtest_nascar.py              # backtest_*.json
```

## 1. Race pace

For every race that isn't on a superspeedway, each **clean lap** (green, not lap 1, not a restart, not a pit lap, no slower than 1.10 × the race's median clean lap; see DATA.md), as a share of the race's median clean lap, is fitted by least squares:

```
lap / median − 1 = car_i + b₁ · tire_age + b₂ · traffic + b₃ · progress + error
```

- **tire_age**: laps since the car's last stop that changed tires.
- **traffic**: 1 if the car was within 1.0 s of the car ahead at the line.
- **progress**: the lap's share of the race distance (fuel burning off, the track rubbering in).

A car needs 30 clean laps in the race. Its **race pace** is `car_i` minus the field's average: below zero is quicker, in shares of a lap.

Across the 60 fitted races (2025 and 2026), the medians are:

- **Tire age:** +0.51% of a lap per 10 laps.
- **Traffic:** −0.07%: slightly quicker, from drafting.
- **Race progress:** −0.61% from start to finish.

The fitted order agrees with the raw median-lap order at an average Spearman ρ of 0.94. Even so, in each race about 9 of 37 drivers move more than 3 places once tire age and traffic are taken out.

## 2. Team and driver

NASCAR pace is largely the car, so pace is split in two:

- **Team pace in a race:** the average race pace of the team's cars.
- **A driver's gap in a race:** his race pace minus his teammates' average in that race.
- **Single-car teams:** a driver alone in his team has no gap. It is set to zero, and all of the car's pace is the team's. This is the only way the two can't be separated.

## 3. A season rating, and k

```
team pace   = mean over the season's oval races of the team's race pace
driver gap  = mean of his gaps × n / (n + k)        n = races he had a teammate in
pace rating = team pace (his team in the season being rated) + driver gap
```

A driver who changes teams takes his own gap to the new team's pace. A team with no data in the source season is the field's average. A driver nobody has data for gets his team's pace, or the field's average if the team is new too.

**k is tuned inside 2025 only**: ratings from 2025's first 18 races predict every driver's race pace in 2025's later oval races. The error, as % of a lap (RMSE):

| k | 0 | 1 | 2 | 3 | 5 | 8 | 10 | **15** | 20 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|
| RMSE | 0.591 | 0.576 | 0.567 | 0.561 | 0.552 | 0.545 | 0.543 | **0.541** | 0.542 | 0.544 |

k = 15 is used. The backtest is also reported at k = 2, 5 and 10.

## 4. Road courses and superspeedways

- **Road courses** get their own rating, built the same way from the season's road races, then shrunk toward the oval rating: `road = oval + (road_raw − oval) × n_road / (n_road + k)`. There are four to six a season. Unshrunk, 22 of the 36 regulars of 2025 move more than 5 places between their oval and road ranks; shrunk, 2 do.
- **Superspeedways** (Daytona, Talladega, Atlanta) have no pace rating, because a lap there is the pack's speed. They use the oval rating, with form on the day several times wider (see the backtest).

## 5. Passing and defending

Lap-to-lap changes in running position on consecutive green laps (no stops, no restarts) reproduce NASCAR's loop totals well. Across 2,726 starts they correlate at r = 0.89 with green-flag passes and 0.91 with green-flag times passed. They count about 40% and 25% of the loop numbers, because the loops count passes at several timing points a lap. So the laps give per-lap passing with its context.

- **Passing**: a driver's positions gained per green lap.
- **Defending**: positions lost per green lap, with the sign flipped so more is better.

Both are fitted across the drivers with 3+ starts against season pace and average running position, and the residual is the rating, shrunk with the same k. That way a fast car, or one running at the back with plenty to pass, isn't credited for what its speed or place hands it.

| 2025 regulars (36) | vs pace, r |
|---|---|
| Passing, raw | 0.15 |
| Defending, raw | −0.68 (quicker cars are passed less) |
| Passing, adjusted | −0.02 |
| Defending, adjusted | −0.28 |

They are real skills, not noise: a driver's first half of 2025 predicts his second half at r = 0.60 for passing and 0.57 for defending. Pace repeats at r = 0.88.

## 6. Into the simulator's numbers

- **Base lap:** `30.5 × (1 + pace rating)` engine seconds. A race scales engine seconds to the track's real lap, so the field's spread in shares of a lap is the measured one. In 2025 the 36 regulars spread 2.06% of a lap from first to last, 1.08% from the 10th to the 90th percentile, with a standard deviation of 0.44%.
- **Form on the day:** each car's base lap gets a draw from N(0, 0.44% of a lap) every race. That is the measured race-to-race spread of a driver's pace around his season mean (the median across regulars). It is as wide as the spread between drivers (also 0.44%): one race's pace order is about half signal and half noise. On superspeedways it is several times wider.
- **Passing and defending:** z-scores within the field, mapped onto the engine's own ranges: passing 21 ± 2.5 per standard deviation, defending −13 ∓ 2 (more negative is harder to pass), capped at ±2.5 SD.

## 7. Calibration: real 2026 races against the engine

The engine ran every 2026 race twice as the backtest runs it (`tools/calibrate_nascar.py`).

| | Real 2026 | Engine |
|---|---|---|
| Caution periods per race | 6.6 (ovals 7.0, road 4.3, superspeedways 6.0) | 6.8 (7.6, 4.0, 5.6) |
| Laps under caution | 14.7% (ovals 14.8%) | 10.2% (ovals 9.6%): cautions last 3–5 laps, real ones about 6 |
| Green-flag pit loss | 33 s (ovals 33.8, road 32.7, superspeedways 17.5) | 36 s at every track by default; the backtest uses each race's measured loss |
| Time lost per 10 laps of tire age | 0.61% of a lap (ovals 0.62%, road 0.42%) | 0.49% (ovals 0.45%, road 0.80%) |
| Running in traffic | −0.05% (ovals −0.03%, road −0.23%): no cost, slightly quicker | +0.56% of a lap for a car within 0.4 engine-s |
| On-track position changes per race | 1,711 (ovals 1,411, road 1,358, superspeedways 3,245) | 828 (896, 285, 897) |

The biggest mismatch is traffic. Following another car costs nothing in the real data, but in the engine it costs more than half a percent of a lap, and the leading car pays nothing. The engine produces about half the real position changes on ovals, a fifth on road courses, and a quarter on superspeedways.

## 8. Backtest

`tools/backtest_nascar.py` runs every 2026 points race 40 times in the engine:

- **The field:** the real cars, every one an AI driver, starting from the real grid. Each car is 0.2 engine-s behind the one in front, the engine's own spacing.
- **The race:** the real number of laps and stage lengths, the lap scaled to the race's real median clean lap, and the track's measured green-flag pit loss.
- **The drivers:** ratings from 2025 only (no 2026 race touches them), with form on the day as in section 6.

The simulated order is each driver's average finishing place over the runs. Each race is scored three ways:

- Spearman rank correlation with the real finish;
- how many of the real top five are in the simulated top five;
- the log loss of the real winner's simulated chance of winning.

**Baselines:**
- **Random.**
- **Starting grid.**
- **Season average finish to date.** At race 1, and for anyone without a 2026 start yet, it's their 2025 average shrunk toward the field's middle with 5 pseudo-starts; a driver with no 2025 start gets the middle.

**Covered** leaves out the 19 drivers the 2025 data doesn't cover well: no 2025 start, fewer than 10, or a different team in 2026.

Main run, k = 15. The rank correlation columns are mean Spearman ρ:

| | Races | Sim ρ | Grid ρ | Season avg ρ | Covered: sim | grid | avg | Top 5: sim | grid | avg | random | Winner log loss: sim | random |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Oval | 26 | **0.523** | 0.469 | 0.451 | **0.518** | 0.441 | 0.418 | **2.23** | 1.85 | 1.85 | 0.67 | 2.88 | 3.62 |
| Road | 4 | 0.438 | 0.435 | 0.255 | 0.414 | 0.473 | 0.252 | 1.00 | 1.50 | 0.50 | 0.67 | 3.05 | 3.62 |
| Superspeedway | 6 | 0.102 | 0.154 | 0.097 | −0.017 | 0.042 | −0.047 | 1.00 | 0.83 | 1.00 | 0.63 | 3.51 | 3.68 |
| All | 36 | 0.444 | 0.413 | 0.370 | 0.417 | 0.378 | 0.322 | 1.89 | 1.64 | 1.56 | 0.66 | 3.00 | 3.63 |

Sim minus baseline, race by race (mean ± 1 standard error):

| | vs grid | vs season average |
|---|---|---|
| Oval, all drivers | **+0.054 ± 0.027** (better in 18 of 26 races) | +0.072 ± 0.026 (18/26) |
| Oval, covered | **+0.077 ± 0.029** (21/26) | +0.099 ± 0.028 (18/26) |
| Road | +0.002 ± 0.067 (3/4) | +0.182 ± 0.084 (4/4) |
| Superspeedway | −0.052 ± 0.038 (1/6) | +0.005 ± 0.046 (3/6) |

Variants (mean Spearman ρ):

| | Oval | Road | Superspeedway | All |
|---|---|---|---|---|
| 2025 ratings, k = 2 | 0.504 | 0.506 | 0.146 | 0.444 |
| k = 5 | 0.504 | 0.485 | 0.131 | 0.440 |
| k = 10 | 0.513 | 0.445 | 0.100 | 0.437 |
| **k = 15 (main)** | **0.523** | 0.438 | 0.102 | 0.444 |
| Rolling (2025 + 2026 races before), k = 15 | 0.527 | 0.434 | 0.119 | 0.449 |
| Superspeedway form × 1 (the oval's) | | | 0.151 (winner log loss 2.92) | |
| × 3 (main) | | | 0.102 (3.51) | |
| × 6 | | | 0.104 (3.26) | |

What it says:

- **Ovals:** the simulator beats both baselines by about two standard errors, more for the drivers the data covers well.
- **Road courses:** it ties the grid; four races can't tell more.
- **Superspeedways:** near random, as the real races are. Widening form there doesn't help. The oval's form does as well as anything, so there's no case for a wider one.
- **Rolling:** 2026's own races barely improve on 2025's ratings, so the ratings hold up across a season.
