# RS24 ratings: NASCAR Cup Series

How the NASCAR drivers' ratings are worked out from real race data, how they become the simulator's numbers, and how well the simulator then predicts real races. The data and its cleaning are in [DATA.md](DATA.md). Everything here is rebuilt by:

```bash
pip install -r tools/requirements.txt        # numpy, for the tools only
python tools/clean_nascar.py                 # raw feeds -> datasets/nascar/
python tools/derive_nascar.py                # the diagnostics in derivation_report.json
python tools/derive_nascar.py 2025           # ratings_2025.csv (for the backtest)
python tools/derive_nascar.py 2026           # ratings_2026.csv (shipped)
python tools/calibrate_nascar.py             # calibration_2025.json: real 2025 against the engine
python tools/backtest_nascar.py              # backtest_*.json
python tools/options_nascar.py --group dnf   # options_2025.json: engine options (also traffic, push, road)
python tools/final_nascar.py                 # final_2025.json, backtest_2026_final.json: the last round, then 2026 once
python tools/build_cup_model.py              # backend/cup_2026.json: what the app's NASCAR mode races with
```

## 1. Race pace

For every race that isn't on a superspeedway, each **clean lap** (green, not lap 1, not a restart, not a pit lap, no slower than 1.10 × the race's median clean lap; see DATA.md), as a share of the race's median clean lap, is fitted by least squares:

```
lap / median − 1 = car_i + b₁ · tire_age + b₂ · traffic + b₃ · progress + error
```

- **tire_age**: laps since the car's last stop that changed tires.
- **traffic**: 1 if the car was within 1.0 s of the car ahead at the line.
- **progress**: the lap's share of the race distance (fuel burning off, the track rubbering in).

A car needs 30 clean laps in the race, and a race needs 20 such cars for its fit to count. One race falls short: the 2024 Chicago Street Race, run in changing rain, where 2 cars have 30 clean laps. Its **race pace** is `car_i` minus the field's average: below zero is quicker, in shares of a lap.

Across the 89 fitted races (2024 to 2026), the medians are:

- **Tire age:** +0.45% of a lap per 10 laps. It isn't steady from season to season (section 10).
- **Traffic:** −0.07%: slightly quicker, from drafting.
- **Race progress:** −0.53% from start to finish.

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

**k = 20 in every season, not tuned.** Inside each season, ratings from its first 18 races predict every driver's race pace in its later oval races. The error, as % of a lap (RMSE), barely moves from k = 15 to k = 30 in any season, so picking the lowest would pick noise:

| Season | 5 | 8 | 10 | 15 | **20** | 30 | 45 | 60 |
|---|---|---|---|---|---|---|---|---|
| 2024 | 0.562 | 0.557 | 0.556 | 0.553 | **0.553** | 0.553 | 0.553 | 0.554 |
| 2025 | 0.552 | 0.545 | 0.543 | 0.541 | **0.541** | 0.544 | 0.547 | 0.550 |
| 2026 | 0.536 | 0.526 | 0.522 | 0.517 | **0.515** | 0.515 | 0.516 | 0.517 |

## 4. Road courses and superspeedways

- **Road courses** get their own rating, built the same way from the season's road races, then shrunk toward the oval rating: `road = oval + (road_raw − oval) × n_road / (n_road + k)`. There are four to six a season. Unshrunk, 20 of the 36 regulars of 2025 move more than 5 places between their oval and road ranks; shrunk (k = 20), 1 does.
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

## 9. Tuning on 2025, with 2026 kept back

From here on, nothing is tuned on 2026. The 2026 runs in sections 7 and 8 came before that rule, so 2026 has been run once already. It will be run once more, at the end, with whatever is chosen on 2025; that number goes in a section of its own, which says it is the second run on 2026.

**The tuning setup:**
- **Ratings** for 2025 races come from 2024 alone, which was collected for this.
- **k = 20** (section 3).
- **Form** is 2024's measured 0.39% of a lap. In 2024 too, it is as wide as the spread between drivers (0.40%).
- **The oval's form is used on superspeedways.**
- **Every race runs 200 times.**

**Covered** leaves out the 37 drivers 2024 doesn't cover well: no 2024 start, fewer than 10, or a new team (DATA.md). Every figure is given for the covered drivers first, then for all. Rank correlation falls when the part-timers are taken out, so part of the all-drivers figure comes from ranking weak cars last.

**The baselines** add two to section 8's, to show whether the engine adds anything beyond the ratings themselves:
- **Pace rating alone.**
- **A regression** of finishing place (as a share of the field) on grid slot (as a share of the field), pace, passing and defending. It is fitted on the other 2025 races, leaving each race out. Its chances of winning and of a top five come from its residual spread (0.26 of the field): each car's predicted place plus a draw from that spread, ranked, 4,000 times.

**Scoring the chances:**
- **Winner:** the log loss of the real winner's chance of winning, smoothed (wins + 0.5) / (runs + 0.5 × cars) so no chance is ever zero.
- **Top five:** the mean log loss of each driver's chance of a top five, smoothed (count + 0.5) / (runs + 1).
- **The regression** is scaled to the same 200 runs, so both are smoothed alike.

The engine as it is:

| Mean Spearman ρ (2025, 36 races) | Sim | Regression | Pace alone | Grid | Season avg |
|---|---|---|---|---|---|
| Covered drivers | **0.302** | 0.284 | 0.285 | 0.217 | 0.190 |
| All drivers | 0.368 | **0.381** | 0.333 | 0.336 | 0.309 |
| Ovals (24): covered / all | **0.358** / 0.411 | 0.345 / **0.426** | 0.327 / 0.380 | 0.276 / 0.373 | 0.230 / 0.367 |
| Road (6): covered / all | **0.344** / 0.456 | 0.339 / **0.459** | 0.313 / 0.351 | 0.272 / 0.433 | 0.311 / 0.348 |
| Superspeedways (6): covered / all | 0.039 / 0.112 | −0.015 / 0.127 | **0.089** / **0.130** | −0.073 / 0.087 | −0.093 / 0.037 |

The simulator's lead over each baseline across the 36 races (mean ± 1 standard error, races it's ahead in):

| | Regression | Pace alone | Grid | Season avg |
|---|---|---|---|---|
| Covered | +0.018 ± 0.016 (20/36) | +0.017 ± 0.014 (22/36) | +0.085 ± 0.030 (25/36) | +0.112 ± 0.029 (26/36) |
| All drivers | −0.013 ± 0.010 (13/36) | +0.035 ± 0.010 (28/36) | +0.033 ± 0.020 (19/36) | +0.059 ± 0.022 (25/36) |

**Other measures:**
- **Top five, covered:** 2.08 of the real top five for the simulator, 2.11 for the regression, 1.97 for the grid, 1.09 for random.
- **Top five, all:** 2.22, 2.08, 1.89 and 0.66.
- **Winner log loss:** 2.80 for the simulator, 2.97 for the regression, 3.64 for random.
- **Finish spread:** a regular's finishing place spreads 9.7 places from race to race in real 2025, and 8.4 in the simulator.

**The bar.** The regression is fitted directly on finishing place, so it is near the ceiling for rank order, and the simulator isn't asked to beat it there. The simulator has to:
1. **Rank order:** stay within one standard error of the regression, for the covered drivers and for all.
2. **Chances:** do better than the regression on the winner's log loss and the top five's.
3. **Realism:** match the calibration targets (section 10).

Engine options are chosen by the calibration targets, not by rank correlation; with these standard errors, picking among many options by rank correlation would pick noise. Rank correlation is a check: an option that lowers it by more than one standard error, against the engine as it is, is out.

The engine as it is passes on covered rank order but sits 1.3 standard errors behind on all drivers. It beats the regression on the winner by 1.3 standard errors and ties it on the top five. It fails on realism (section 10).

## 10. Calibration on 2025

`tools/calibrate_nascar.py` (calibration_2025.json): real 2025 against the engine as it is, running every 2025 race 200 times.

| 2025 | Real | Engine as it is |
|---|---|---|
| On-track position changes per race | 1,864 (ovals 1,553, road 1,441, superspeedways 3,529) | 833 (880, 295, 1,182) |
| Laps under caution | 16.9% (ovals 16.5%, road 14.0%, superspeedways 21.1%) | 12.7% (12.3%, 17.4%, 13.5%) |
| Cautions per race | 7.53 (8.12, 4.83, 7.83) | 7.0 (8.1, 3.65, 5.95) |
| Retirements: crash | 10.6% of starts (8.9%, 7.0%, 20.5%) | none |
| Retirements: mechanical | 3.1% (3.5%, 1.3%, 3.3%) | none |
| A regular's finish spread | 9.7 places | 8.4 |
| Laps behind the pace car per caution | stage ends 5.6 (ovals 6.5), others 4.8 (ovals 5.2) | stage ends 3, others 3–5 |
| Green-flag pit loss | 31 s | each race's measured loss |
| Tire age, per 10 laps | 0.43% of a lap (ovals 0.43%) | 0.49% at push 3 (ovals 0.44%) |

**How they're counted.**
- **Position changes:** positions gained between consecutive green laps, neither a restart nor a lap the car stopped on or the lap after. The engine is counted the same way.
- **Laps under caution:** counted NASCAR's way, from the lap a caution comes out on to its last lap, both included. The engine's count adds the lap each caution came out on to its laps behind the pace car.
- **Retirements:** *Accident* and *DVP* are crashes; every other status but Running is mechanical (DATA.md).

**The engine had no retirements at all.** A crashed car dropped to the back, one second behind; the caution closed the field up, and it raced back. That's why its finishing order was too steady.

**Caution reasons, 2025, per race:** Accident 3.8, Competition (stage ends) 1.8, Unknown 0.7, Spin 0.6, Debris 0.4. Race control names the cars in a wreck: 2.2 on average at ovals, 3.65 at superspeedways.

**Traffic and lap-to-lap noise, from the laps** (2025 ovals, 215,754 clean laps; % of a lap, + slower). Each lap is fitted within each driver in each race, against tire age and progress, plus a term for each gap to the car ahead (split by whether that car is slower or quicker on the race's pace) and to the car behind:

| Gap (s) | 0–0.25 | 0.25–0.5 | 0.5–1.0 |
|---|---|---|---|
| Behind a slower car | +0.086 | +0.003 | +0.092 |
| Behind a quicker car | −0.299 | −0.290 | −0.257 |
| A car close behind | −0.132 | −0.178 | −0.159 |

(standard errors 0.010–0.020)

- **Following a slower car costs less than a tenth of a percent.** Every other close-running case is quicker, not slower: drafting, or the laps when a car is running well.
- **There is no cost to the car in front.**
- **The engine's dirty air** charges any follower within 0.4 engine-s about 0.56% of a lap.
- **Lap-to-lap noise:** what's left of a clean lap after the fit spreads 1.55% of a lap, with a lag-1 correlation of 0.67 (road courses: 1.77%, 0.49). The engine's laps have no noise in the dry.

**Tire age on the same tracks.** On oval tracks raced in both seasons, % of a lap per 10 laps:

| Oval tracks raced in both | Tracks | Earlier season | Later season | Change ± SE |
|---|---|---|---|---|
| 2024 → 2025 | 18 | 0.425 | 0.442 | +0.017 ± 0.044 |
| 2024 → 2026 | 17 | 0.423 | 0.614 | +0.191 ± 0.080 |
| 2025 → 2026 | 17 | 0.445 | 0.614 | +0.169 ± 0.047 |

Tire wear was the same in 2024 and 2025, and rose by about 0.17% in 2026, which is a change in the tires, not in the tracks raced. The engine's tire rate should be set per season. For the app, that means 2026's 0.61%. For the final 2026 backtest it means 2025's: 2026's rate is measured on the races being predicted.

## 11. The options round (2025)

`tools/options_nascar.py` tries engine options (`tools/engine_options.py`) on every 2025 race, 200 runs each, ratings from 2024, k = 20. The app's engine is untouched until options are chosen.

- **Measured from 2025:** every number an option uses (rates, sizes, lengths, costs, noise) comes from 2025, by track type, and is listed in calibration_2025.json.
- **The order:** calibration comes first, then rank correlation as a check, race by race against the engine as it is (mean ± standard error).
- **"Out":** the option lowers rank correlation by more than one standard error.
- **Stacking:** each group is tried on top of the options picked before it, for now, to go on.

### DNFs and cautions

- **Crash retires:** the engine's own crash (about 2% a lap); the crashed car retires with one chance at every track (0.72), set so crash retirements match 2025's.
- **Wrecks:** by track type, wrecks and other cautions at 2025's rates per green lap.
  - A wreck collects the car and the cars right behind it, as many as race control named in 2025's wrecks.
  - Each car in it retires with the chance that matches 2025's crash retirements: ovals 0.33, superspeedways 0.67, road 1.0. On road courses many incidents are logged as "Unknown", so every named car is needed to reach the real rate.
  - The rest drop to the back. A spin drops one car to the back.
- **Both crash options** add mechanical failures at 2025's rate, with no caution.
- **Caution lengths:** each caution's laps behind the pace car are drawn from 2025's, by track type, stage ends and other cautions apart.

| Option | Position changes | Under caution | Cautions | Crash DNF | Mech. DNF | Finish SD | Covered ρ vs engine | All ρ vs engine |
|---|---|---|---|---|---|---|---|---|
| **Real 2025** | **1,864** | **16.9%** | **7.53** | **10.6%** | **3.1%** | **9.7** | | |
| engine as it is | 833 | 12.7% | 7.0 | 0.0% | 0.0% | 8.44 |  |  |
| crash retires | 739 | 12.7% | 6.99 | 10.6% | 2.9% | 9.41 | -0.006 ± 0.007 | -0.006 ± 0.003 **out** |
| wrecks | 776 | 14.3% | 7.99 | 11.0% | 2.9% | 9.42 | +0.001 ± 0.008 | +0.000 ± 0.003 |
| caution lengths | 764 | 16.9% | 6.7 | 0.0% | 0.0% | 8.44 | -0.003 ± 0.005 | +0.001 ± 0.002 |
| crash retires + caution lengths | 683 | 16.9% | 6.75 | 10.7% | 2.9% | 9.44 | -0.005 ± 0.006 | -0.003 ± 0.004 |
| wrecks + caution lengths | 732 | 17.5% | 7.79 | 10.8% | 2.9% | 9.4 | -0.009 ± 0.006 **out** | -0.004 ± 0.004 |

| By track type | Under caution: ovals / road / superspeedways | Cautions | Crash DNF |
|---|---|---|---|
| **Real 2025** | 16.5% / 14.0% / 21.1% | 8.12 / 4.83 / 7.83 | 8.9% / 7.0% / 20.5% |
| engine as it is | 12.3% / 17.4% / 13.5% | 8.1 / 3.65 / 5.95 | 0.0% / 0.0% / 0.0% |
| crash retires | 12.3% / 17.6% / 13.4% | 8.09 / 3.7 / 5.88 | 13.0% / 3.9% / 7.9% |
| wrecks | 12.8% / 22.3% / 19.6% | 8.65 / 4.68 / 8.68 | 9.3% / 6.7% / 21.5% |
| caution lengths | 16.9% / 15.5% / 17.5% | 7.7 / 3.64 / 5.75 | 0.0% / 0.0% / 0.0% |
| crash retires + caution lengths | 16.9% / 15.8% / 17.4% | 7.77 / 3.73 / 5.73 | 13.1% / 3.9% / 8.2% |
| wrecks + caution lengths | 16.8% / 14.7% / 22.6% | 8.3 / 5.11 / 8.44 | 9.0% / 7.2% / 20.8% |

**Wrecks + caution lengths** lands on every target, overall and by track type. Its rank change is within one standard error on all drivers. On covered drivers it's −0.009 ± 0.006, out by the rule, but the same option measured −0.002 ± 0.007 in an earlier run with the same draws: see the recheck below.

### Traffic and lap-to-lap noise

All on top of wrecks + caution lengths.

- **Measured follower cost:** only behind a slower car, by the gap, as measured.
- **Measured, all terms:** that, plus the measured gain behind a quicker car and with a car close behind.
- **Measured + defender cost:** the follower's cost charged to the car ahead too; the data shows no such cost.
- **Skill-scaled:** the measured cost, scaled by the engine's passing, defending and push edge the way its dirty air is, so those ratings still count.
- **Noise:** a share of the measured lap-to-lap noise, as an AR(1) process with the measured correlation, on green laps.
- **Noise by track type:** the share that gives each type's real position changes, read off the scan below: ovals ×0.45, road ×1.35, superspeedways ×2.2. Superspeedways use the oval's noise, as there's no pace fit there.

| Option | Position changes | Under caution | Cautions | Crash DNF | Mech. DNF | Finish SD | Covered ρ vs engine | All ρ vs engine |
|---|---|---|---|---|---|---|---|---|
| **Real 2025** | **1,864** | **16.9%** | **7.53** | **10.6%** | **3.1%** | **9.7** | | |
| engine as it is | 833 | 12.7% | 7.0 | 0.0% | 0.0% | 8.44 |  |  |
| base: the DNF pick | 732 | 17.5% | 7.79 | 10.8% | 2.9% | 9.4 | -0.009 ± 0.006 **out** | -0.004 ± 0.004 |
| measured follower cost | 655 | 17.5% | 7.78 | 10.7% | 2.9% | 9.27 | -0.003 ± 0.011 | -0.011 ± 0.006 **out** |
| measured, all terms | 721 | 17.5% | 7.76 | 10.7% | 2.9% | 9.29 | -0.001 ± 0.009 | +0.001 ± 0.004 |
| measured + defender cost | 697 | 17.5% | 7.77 | 10.7% | 2.9% | 9.3 | -0.007 ± 0.010 | -0.018 ± 0.006 **out** |
| no traffic effect | 679 | 17.5% | 7.78 | 10.7% | 2.9% | 9.31 | -0.006 ± 0.012 | -0.016 ± 0.007 **out** |
| measured follower cost, skill-scaled | 659 | 17.5% | 7.77 | 10.8% | 2.9% | 9.25 | +0.004 ± 0.011 | -0.009 ± 0.006 **out** |
| current dirty air + noise x0.25 | 904 | 17.6% | 7.82 | 10.7% | 2.9% | 9.46 | -0.013 ± 0.011 **out** | -0.019 ± 0.006 **out** |
| current dirty air + noise x0.5 | 1,357 | 17.5% | 7.8 | 10.9% | 2.9% | 9.64 | -0.022 ± 0.011 **out** | -0.030 ± 0.007 **out** |
| current dirty air + noise x0.75 | 1,817 | 17.5% | 7.78 | 10.6% | 3.0% | 9.67 | +0.009 ± 0.014 | -0.016 ± 0.007 **out** |
| current dirty air + noise x1 | 2,226 | 17.4% | 7.76 | 10.7% | 2.9% | 9.87 | -0.029 ± 0.011 **out** | -0.035 ± 0.006 **out** |
| measured follower cost + noise x0.25 | 990 | 17.4% | 7.75 | 10.8% | 2.9% | 9.28 | -0.007 ± 0.010 | -0.020 ± 0.007 **out** |
| measured follower cost + noise x0.5 | 1,462 | 17.4% | 7.76 | 10.9% | 2.9% | 9.48 | -0.003 ± 0.012 | -0.021 ± 0.007 **out** |
| measured follower cost + noise x0.75 | 1,894 | 17.3% | 7.71 | 10.7% | 2.9% | 9.58 | -0.011 ± 0.013 | -0.024 ± 0.007 **out** |
| measured follower cost + noise x1 | 2,287 | 17.4% | 7.76 | 10.8% | 2.9% | 9.77 | -0.010 ± 0.012 | -0.029 ± 0.007 **out** |
| measured follower cost + noise by track type | 1,778 | 17.4% | 7.76 | 10.9% | 2.9% | 9.73 | -0.008 ± 0.013 | -0.029 ± 0.009 **out** |
| skill-scaled follower cost + noise by track type | 1,778 | 17.4% | 7.76 | 11.0% | 2.9% | 9.75 | -0.008 ± 0.012 | -0.024 ± 0.009 **out** |

| Position changes by track type | Ovals | Road | Superspeedways |
|---|---|---|---|
| **Real 2025** | **1,553** | **1,441** | **3,529** |
| engine as it is | 880 | 295 | 1,182 |
| base: the DNF pick | 807 | 292 | 872 |
| measured follower cost | 712 | 279 | 806 |
| measured, all terms | 814 | 262 | 810 |
| measured + defender cost | 766 | 287 | 830 |
| no traffic effect | 740 | 286 | 831 |
| measured follower cost, skill-scaled | 717 | 280 | 806 |
| current dirty air + noise x0.25 | 1,001 | 397 | 1,027 |
| current dirty air + noise x0.5 | 1,536 | 640 | 1,358 |
| current dirty air + noise x0.75 | 2,077 | 895 | 1,702 |
| current dirty air + noise x1 | 2,551 | 1,115 | 2,038 |
| measured follower cost + noise x0.25 | 1,113 | 439 | 1,050 |
| measured follower cost + noise x0.5 | 1,670 | 692 | 1,401 |
| measured follower cost + noise x0.75 | 2,172 | 931 | 1,747 |
| measured follower cost + noise x1 | 2,628 | 1,149 | 2,059 |
| measured follower cost + noise by track type | 1,558 | 1,404 | 3,030 |
| skill-scaled follower cost + noise by track type | 1,560 | 1,406 | 3,021 |

- **Position changes come from lap-to-lap noise, not from traffic.** The traffic options move them by 80 a race at most.
- **Noise set per track type** lands on every type's position changes, and the finish spread (9.73 against 9.7).
- **The cost is rank correlation on all drivers:** −0.024 to −0.029 against the engine, 3 standard errors.
- **The measured traffic options make the passing and defending ratings matter far less.** They enter the engine only through its dirty air, and the measured cost behind a slower car is under 0.1% of a lap. Skill-scaling a cost that small changes little.

### Push, and the strategy test

All on top of wrecks + caution lengths + skill-scaled traffic + noise by track type.

- **Balanced ladder:** each push level's pace set at each track so all five take the same time over the race on evenly spread stops.
- **Risk:** the chance of being the car that wrecks or spins rises with the push level (×0.6, 0.8, 1, 1.25, 1.5).

**The strategy test:**
- **The test car:** the field's middle ratings, starting from the middle of the grid.
- **What it does:** it's held at one push level all race, or left to the AI, in every 2025 race, 40 runs each.
- **Fair comparison:** every level gets the same random draws.

| Option | Position changes | Under caution | Cautions | Crash DNF | Mech. DNF | Finish SD | Covered ρ vs engine | All ρ vs engine |
|---|---|---|---|---|---|---|---|---|
| **Real 2025** | **1,864** | **16.9%** | **7.53** | **10.6%** | **3.1%** | **9.7** | | |
| engine as it is | 833 | 12.7% | 7.0 | 0.0% | 0.0% | 8.44 |  |  |
| base: the DNF pick + skill-scaled traffic + noise by type | 1,778 | 17.4% | 7.76 | 11.0% | 2.9% | 9.75 | -0.008 ± 0.012 | -0.024 ± 0.009 **out** |
| balanced ladder | 1,763 | 17.5% | 7.8 | 10.8% | 2.9% | 9.72 | -0.015 ± 0.014 **out** | -0.038 ± 0.008 **out** |
| risk | 1,779 | 17.6% | 7.8 | 10.9% | 2.9% | 9.69 | -0.014 ± 0.010 **out** | -0.033 ± 0.008 **out** |
| balanced ladder + risk | 1,761 | 17.5% | 7.8 | 10.8% | 2.9% | 9.71 | -0.015 ± 0.013 **out** | -0.038 ± 0.006 **out** |

| Test car's average place (of 38) | Push 1 | 2 | 3 | 4 | 5 | AI's own | Push 5 − push 3 | AI on push 5 |
|---|---|---|---|---|---|---|---|---|
| base | 31.8 | 31.3 | 28.5 | 25.1 | 20.1 | 20.5 | -8.42 ± 0.43 | 84.7% |
| balanced ladder | 23.7 | 23.1 | 21.5 | 20.6 | 20.6 | 20.5 | -0.88 ± 0.50 | 64.8% |
| risk | 31.8 | 30.8 | 28.1 | 25.2 | 20.3 | 20.5 | -7.80 ± 0.47 | 84.8% |
| balanced ladder + risk | 23.3 | 22.8 | 21.6 | 20.7 | 20.7 | 20.5 | -0.88 ± 0.52 | 64.5% |
| engine as it is | 37.3 | 36.4 | 33.6 | 29.2 | 20.4 | 21.1 | -13.17 ± 0.39 | 81.1% |

- **Push dominates:** in the engine as it is, holding push 5 is 13 places better than push 3, and the AI runs push 5 on 81% of laps.
- **Risk on its own changes almost nothing.**
- **The balanced ladder** brings push 5 within a place of push 3 (−0.9 ± 0.5). Push 1 and 2 still lose two or three places, and the AI's push 5 falls to 65% of laps.
- **Rank correlation drops further** with every push option.

### Road courses

All on top of the same base.

| Road courses (6 races) | Covered ρ | change vs shrunk | All ρ | change vs shrunk |
|---|---|---|---|---|
| shrunk toward the oval, k = 20 (base) | 0.341 | | 0.389 | |
| oval pace on road courses | 0.335 | -0.007 | 0.374 | -0.014 |
| road rating rolls in the season's road races | 0.364 | +0.022 | 0.428 | +0.040 |

- **Six races can't separate these.** The race-by-race standard errors are about 0.03.
- **Rolling the season's road races into the road rating is the only option that helps:** +0.022 covered, +0.040 all.
- **The noise base costs road races on all drivers:** −0.067 ± 0.029 against the engine as it is, behind it in all 6.

### Against the bar

| | Covered ρ: sim − regression | All ρ: sim − regression | Winner log loss: sim / regression | Top-5 log loss, covered: sim / regression | all: sim / regression |
|---|---|---|---|---|---|
| engine as it is | +0.018 ± 0.016 | -0.013 ± 0.010 | 2.801 / 2.968 (-0.167 ± 0.133) | 0.428 / 0.420 (+0.008 ± 0.015) | 0.337 / 0.334 (+0.003 ± 0.011) |
| DNFs + caution lengths | +0.009 ± 0.016 | -0.017 ± 0.009 | 2.798 / 2.968 (-0.170 ± 0.128) | 0.425 / 0.420 (+0.006 ± 0.014) | 0.334 / 0.334 (-0.000 ± 0.009) |
| measured, all terms | +0.017 ± 0.014 | -0.012 ± 0.010 | 2.990 / 2.968 (+0.022 ± 0.120) | 0.426 / 0.420 (+0.006 ± 0.014) | 0.334 / 0.334 (+0.000 ± 0.010) |
| skill-scaled follower cost + noise by track type | +0.010 ± 0.024 | -0.037 ± 0.015 | 3.158 / 2.968 (+0.190 ± 0.127) | 0.418 / 0.420 (-0.002 ± 0.009) | 0.337 / 0.334 (+0.003 ± 0.007) |
| balanced ladder | +0.003 ± 0.022 | -0.051 ± 0.015 | 3.075 / 2.968 (+0.107 ± 0.124) | 0.420 / 0.420 (-0.000 ± 0.009) | 0.337 / 0.334 (+0.003 ± 0.007) |

**The recheck:** the key options again with 600 runs a race and fresh draws, so the runs' own noise is smaller:

| 600 runs, fresh draws | Covered ρ | change | All ρ | change | Covered: sim − regression | All: sim − regression | Winner log loss: sim / regression | Position changes | Finish spread |
|---|---|---|---|---|---|---|---|---|---|
| engine as it is | 0.302 |  | 0.367 |  | +0.018 ± 0.015 | -0.015 ± 0.010 | 2.77 / 2.94 | 828 | 8.43 |
| wrecks + caution lengths | 0.302 | +0.000 ± 0.004 | 0.367 | -0.000 ± 0.002 | +0.018 ± 0.014 | -0.015 ± 0.010 | 2.71 / 2.94 | 735 | 9.48 |
| + measured traffic, all terms | 0.304 | +0.002 ± 0.008 | 0.364 | -0.002 ± 0.004 | +0.020 ± 0.015 | -0.017 ± 0.009 | 2.88 / 2.94 | 727 | 9.31 |
| + skill-scaled traffic + noise by track type | 0.298 | -0.004 ± 0.013 | 0.344 | -0.023 ± 0.008 | +0.014 ± 0.022 | -0.038 ± 0.014 | 3.07 / 2.94 | 1,779 | 9.8 |

- **Wrecks + caution lengths doesn't change rank correlation at all** (+0.000 ± 0.004 covered, −0.000 ± 0.002 all). Its −0.009 at 200 runs was the runs' noise.
- **Neither does measured traffic with all terms.**
- **Noise by track type costs all-drivers rank correlation for real** (−0.023 ± 0.008), but not the covered drivers' (−0.004 ± 0.013). It also costs the winner's log loss: 3.07, against 2.71 without it and the regression's 2.94.
- **Realism against prediction:** the noise that makes the races look real (position changes, the finish spread) is the noise that makes the simulator a worse forecaster of who finishes where. Its AR(1) persistence (lag-1 0.67) swings a car's running order for whole stints. Noise with less persistence might give the position changes without the swings; section 12 tries it with no lag at all.

## 12. The last round (2025, 600 runs a check)

`tools/final_nascar.py` (final_2025.json). Every check runs each 2025 race 600 times: ratings from 2024, k = 20, the options' numbers measured on 2025. The base is what was already chosen:

- **Wrecks and real caution lengths** (section 11).
- **2025's tire rate.** At push 3 the tires lose 2025's measured pace with age: 0.43% of a lap per 10 laps on ovals and superspeedways, 0.40% on road courses. A falloff factor in the race's rules sets it.

Two of the steps need a scale, for passing and defending and for the noise. It is found with 60-run probes, and the setting it gives is then checked at 600 runs. Each choice is kept or dropped by its rule, in order.

### Choice 2, traffic: kept

The measured traffic terms (section 11), and passing and defending as time. Within 1.0 s of the car ahead, the follower gains c% of a lap for each standard deviation its passing is above the defending of the car ahead.

**How c is set.** The simulation's between-driver spread of positions gained and lost per green lap has to match the real one, measured the same way:
- Each driver's gains and losses per green lap over the season, adjusted for pace and running position as the ratings are, unshrunk.
- The standard deviation across drivers with 10+ starts.
- Ovals and road courses only (superspeedways have no pace fit).
- In the simulation, each run of the season is a season of its own.

| Spread of adjusted positions per green lap (mean of gained and lost) | |
|---|---|
| **Real 2025** | **0.0207** (gained 0.0223, lost 0.0192) |
| Measured traffic alone (c = 0) | 0.0121 |
| c = 0.05 | 0.0146 |
| c = 0.15 | 0.0253 |
| **c = 0.107, chosen** (600 runs) | **0.0204** (gained 0.0220, lost 0.0189) |

**The rule:** rank within 1 SE of the base. Covered −0.003 ± 0.011, all −0.002 ± 0.006, so it's kept. Passing and defending now count in NASCAR races: one standard deviation between a passer and the defender ahead is worth about 0.1 s a lap on a 90-second lap while they're within a second.

### Choice 3, noise with no lag: dropped

The noise was a fresh draw every lap (lag-1 = 0), its size by track type set to the real position changes:
- **Ovals:** 0.344 of the measured 1.55% of a lap.
- **Road:** 1.276 of 1.77%.
- **Superspeedways:** 2.016 of 1.55%.

| Position changes per race | Ovals | Road | Superspeedways |
|---|---|---|---|
| **Real 2025** | **1,553** | **1,441** | **3,529** |
| Base + choice 2 | 986 | 296 | 878 |
| + noise with no lag | 1,467 | 1,481 | 3,556 |

**The rule:** all-driver rank within 1 SE of the base, and the winner's log loss no worse. Rank moved −0.008 ± 0.008, just within. The winner's log loss rose by 0.37 ± 0.10 (2.70 to 3.07), so the noise is dropped. With no noise, the position-change target is dropped too.

**Where real position changes happen.** Of the 67,091 counted in 2025:
- **22.8%** come in the 5 laps after a restart.
- **38.6%** come in green pit cycles (3 or more cars stopping under green on the lap or the one before).
- **59.0%** come in one or the other.

The engine has no restart: the field goes green in order. That accounts for much of the gap.

### Choice 4, push: the ladder ships; the timing rule doesn't win

**Rank.** The balanced ladder, with no risk term and no noise, against the same setup without it: covered −0.003 ± 0.006, all −0.001 ± 0.003. That's within.

**The strategy test.** A test car with the field's middle ratings starts mid-grid, 600 runs per race and level, with the same draws for every level. Its average finishing place:

| Test car's average place | Push 1 | 2 | 3 | 4 | 5 | AI's own | Timing rule | Timing − best fixed | Push 5 − push 3 |
|---|---|---|---|---|---|---|---|---|---|
| All races | 23.6 | 23.1 | 21.9 | 21.0 | 21.1 | 20.8 | 20.7 | −0.29 ± 0.31 (vs push 4) | −0.74 ± 0.54 |
| Ovals | 22.9 | 22.7 | 21.4 | 20.6 | 21.2 | 20.6 | 20.0 | −0.60 ± 0.31 (vs push 4) | −0.12 ± 0.64 |
| Road | 24.1 | 23.6 | 23.9 | 21.9 | 20.6 | 20.4 | 23.0 | +2.43 ± 1.42 (vs push 5) | −3.33 ± 1.55 |
| Superspeedways | 25.6 | 23.9 | 22.0 | 21.6 | 21.3 | 21.6 | 21.2 | −0.12 ± 0.62 (vs push 5) | −0.66 ± 0.71 |

The timing rule runs push 3, and flat out for the last third of each stint. It beats the best fixed level by 0.29 ± 0.31 places, short of the full place the rule asks. On ovals it's 0.60 ± 0.31 better; on road courses it loses 2.4 places to staying flat out. That's a known limit, and the ladder ships anyway.

On the ladder:
- Push 3, 4 and 5 finish within a place of each other.
- Push 1 and 2 still lose about 2 places.
- The AI runs push 5 on 66% of green laps and push 4 on 20%.

### The final setup on 2025

Wrecks, real caution lengths, 2025's tire rate, measured traffic with passing and defending (c = 0.107), and the balanced ladder.

| 2025 | Real | Base | Final |
|---|---|---|---|
| Position changes per race | 1,864 | 739 | 905 |
| Laps under caution | 16.9% | 17.4% | 17.4% |
| Cautions per race | 7.53 | 7.76 | 7.76 |
| Crash / mechanical retirements | 10.6% / 3.1% | 10.7% / 2.9% | 10.8% / 2.9% |
| A regular's finish spread | 9.7 | 9.48 | 9.61 |

| 2025, final setup | Races | Covered ρ: sim / regression | sim − regression | All ρ: sim / regression | sim − regression | Winner log loss: sim / regression | sim − regression |
|---|---|---|---|---|---|---|---|
| All races | 36 | 0.287 / 0.284 | +0.003 ± 0.014 | 0.362 / 0.381 | −0.019 ± 0.010 | 2.87 / 2.94 | −0.07 ± 0.14 |
| Ovals | 24 | 0.344 / 0.345 | −0.001 ± 0.019 | 0.402 / 0.426 | −0.024 ± 0.013 | 2.82 / 2.90 | −0.07 ± 0.20 |
| Road | 6 | 0.330 / 0.339 | −0.009 ± 0.016 | 0.453 / 0.459 | −0.006 ± 0.007 | 3.18 / 3.05 | +0.13 ± 0.14 |
| Superspeedways | 6 | 0.017 / −0.015 | +0.032 ± 0.024 | 0.115 / 0.127 | −0.012 ± 0.029 | 2.74 / 3.03 | −0.29 ± 0.26 |

Top-5 log loss on 2025: covered 0.415 against the regression's 0.420 (−0.005 ± 0.010), all 0.328 against 0.334 (−0.006 ± 0.007). All-driver rank sits 1.9 SE behind the regression; as agreed, it's reported as it is and not tuned for.

## 13. 2026, the final run

2026 was run once before, in sections 7 and 8, with the engine as it was then, before the rule that kept it back. This is the second and last run on 2026. It uses the setup chosen on 2025 (section 12):
- 2025's ratings, form (0.442% of a lap), options' numbers and tire rate.
- 600 runs a race.

Nothing was changed after it. `backtest_2026_final.json`.

**Covered** leaves out the 19 drivers 2025 doesn't cover well. Each figure is the 2026 mean over races; the brackets give the simulator's lead over that baseline, race by race, ± its standard error.

| 2026, covered drivers: rank correlation | Races | Simulator | Regression | Pace alone | Grid | Season average |
|---|---|---|---|---|---|---|
| All races | 36 | **0.404** | 0.424 (−0.021 ± 0.011) | 0.397 (+0.007 ± 0.013) | 0.378 (+0.026 ± 0.025) | 0.322 (+0.081 ± 0.022) |
| Ovals | 26 | **0.491** | 0.511 (−0.020 ± 0.013) | 0.499 (−0.008 ± 0.013) | 0.441 (+0.050 ± 0.029) | 0.418 (+0.072 ± 0.026) |
| Road | 4 | **0.416** | 0.441 (−0.025 ± 0.010) | 0.299 (+0.117 ± 0.039) | 0.473 (−0.057 ± 0.058) | 0.252 (+0.164 ± 0.051) |
| Superspeedways | 6 | **0.019** | 0.037 (−0.019 ± 0.037) | 0.018 (+0.000 ± 0.024) | 0.042 (−0.023 ± 0.069) | −0.047 (+0.066 ± 0.063) |

| 2026, all drivers: rank correlation | Races | Simulator | Regression | Pace alone | Grid | Season average |
|---|---|---|---|---|---|---|
| All races | 36 | **0.434** | 0.461 (−0.026 ± 0.010) | 0.420 (+0.014 ± 0.010) | 0.413 (+0.022 ± 0.022) | 0.370 (+0.064 ± 0.022) |
| Ovals | 26 | **0.501** | 0.531 (−0.029 ± 0.012) | 0.499 (+0.002 ± 0.011) | 0.469 (+0.032 ± 0.027) | 0.451 (+0.050 ± 0.025) |
| Road | 4 | **0.436** | 0.451 (−0.015 ± 0.009) | 0.341 (+0.095 ± 0.042) | 0.435 (+0.000 ± 0.065) | 0.255 (+0.180 ± 0.070) |
| Superspeedways | 6 | **0.143** | 0.165 (−0.022 ± 0.023) | 0.129 (+0.014 ± 0.017) | 0.154 (−0.011 ± 0.048) | 0.097 (+0.046 ± 0.051) |

| 2026, chances | Winner log loss: sim / regression | sim − regression | Top-5 log loss, covered: sim / regression | sim − regression | Top-5 log loss, all: sim / regression | sim − regression |
|---|---|---|---|---|---|---|
| All races | 2.83 / 2.89 | −0.06 ± 0.09 | 0.356 / 0.348 | +0.008 ± 0.006 | 0.330 / 0.326 | +0.005 ± 0.005 |
| Ovals | 2.69 / 2.81 | −0.11 ± 0.11 | 0.338 / 0.337 | +0.001 ± 0.006 | 0.314 / 0.316 | −0.002 ± 0.005 |
| Road | 3.40 / 3.27 | +0.13 ± 0.36 | 0.368 / 0.348 | +0.020 ± 0.017 | 0.345 / 0.333 | +0.012 ± 0.016 |
| Superspeedways | 3.02 / 3.01 | +0.01 ± 0.19 | 0.428 / 0.396 | +0.033 ± 0.021 | 0.392 / 0.363 | +0.028 ± 0.018 |

Of the real top five, the simulator's top five has 1.78 a race (covered), against the regression's 1.94, pace alone's 1.86, the grid's 1.72 and the season average's 1.58.

| 2026 | Real | Simulator |
|---|---|---|
| Position changes per race | 1,711 | 899 |
| Laps under caution | 14.6% | 17.5% |
| Cautions per race | 6.56 | 7.9 |
| Crash / mechanical retirements | 9.9% / 2.1% | 10.8% / 3.0% |
| A regular's finish spread | 9.53 | 9.64 |

**In short:**
- **Against the regression, the simulator is behind on rank order.** Covered drivers −0.021 ± 0.011 (1.9 SE), all drivers −0.026 ± 0.010 (2.6 SE). It doesn't meet the bar's first test on 2026, for either.
- **Its chances are no better than the regression's.** For the winner, 2.83 against 2.89: a little better, within noise. For the top five, a little worse (+0.008 ± 0.006 covered). It doesn't meet the bar's second test either.
- **Against the simple baselines:**
  - It beats the season average (+0.081 ± 0.022 covered).
  - It's ahead of the grid, within noise (+0.026 ± 0.025).
  - It's level with pace alone (+0.007 ± 0.013).
- **By track type:** ovals carry it. Superspeedways are close to random for everything. Road courses are 4 races.
- **Realism:**
  - The finish spread matches 2026's (9.64 against 9.53).
  - Cautions and retirements run at 2025's rates, which were higher than 2026's.
  - It makes about half the real position changes.

## Known limits

- **It trails a plain regression on 2026** by about 0.02 in rank correlation, and its chances are no better (section 13).
- **Superspeedways** are close to random, in real races and in the simulator.
- **Road ratings** rest on 4 to 6 races a season, shrunk toward the oval rating.
- **No restarts.** The simulator makes about half the real position changes; most real ones come after restarts and in green pit cycles.
- **Push timing** barely pays: flat out for the last third of each stint beats the best fixed level by 0.3 places.
- **The app's NASCAR field** is 16 cars, against real fields of about 38, so a wreck takes a bigger share of it.
