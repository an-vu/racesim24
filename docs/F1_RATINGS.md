# RS24 ratings: Formula 1

How the Formula 1 drivers' ratings are worked out from real race data, and how well the simulator then predicts real Grands Prix. The data is in [F1_DATA.md](F1_DATA.md); the NASCAR version of all this is [RATINGS.md](RATINGS.md).

```bash
python tools/derive_f1.py                    # fits, tuning on 2025, reliability -> datasets/f1/derivation_report.json, ratings_now.csv
python tools/backtest_f1.py --season 2025    # the rolling backtest on 2025 -> datasets/f1/backtest_2025_rolling.json
python tools/backtest_f1.py --season 2026    # the single 2026 run -> datasets/f1/backtest_2026_rolling.json
python tools/build_f1_model.py               # what the app's Formula 1 mode races with -> backend/f1_2026.json
```

Everything is rolling: a race's ratings, rates and track values use only the races before it. Tuning is on 2025; 2026 was run once, after it (section 5).

## 1. The ratings

- **Race pace.** In each usable race (not wet, 10+ cars with 10+ clean laps), every clean lap as a share of the race's median clean lap is fitted with:
  - a term for each car;
  - tire age;
  - the race's progress (fuel burning off);
  - the compound against the medium (2023 on);
  - running within 1.0 s of the car ahead.

  A car's race pace is its term against the field's average. Median effects in 2025:
  - **Tire age:** +0.43% of a lap per 10 laps.
  - **The whole race's fuel burn:** −3.8%.
  - **Running within a second of the car ahead:** +0.29%.
- **Team pace.** A team's pace in a race is its cars' average. Its rating combines:
  - the current season's races before the one being rated;
  - last season's pace as a prior worth **M = 1** race (tuned on 2025; RMSE flat from 0.5 to 2), times the carry-over from one season to the next.

  The carry-over, measured as the regression of a team's season pace on its last:

  | | Carry-over | Team pairs |
  |---|---|---|
  | Normal years (2022→23, 23→24, 24→25) | 0.73 | 30 |
  | Rules change (2021→22, the only one before 2026; used for 2026) | 0.64 | 10 |

  Teams are followed through their names: Racing Point → Aston Martin, Renault → Alpine, Alfa Romeo → Sauber → Audi, AlphaTauri → RB. Cadillac (2026) starts at the field's average.
- **Driver gap.** A driver's pace against his team's average in the same race, over every race since 2021. Each race is weighted by exp(−races ago / τ) and the total is shrunk toward zero with K = 5. **τ = 10 races**, tuned on 2025; the RMSE is flat from 5 to 20.
- **Qualifying.** The one-lap gap to the teammate, in the deepest session both set a time in, against their average. Gaps past 2% are a crash or no lap, and are left out. Rolled the same way, **τ = 10**.
- **Tire saving** (2023 on, where compounds are known). In each stint of 8+ clean laps, the slope of lap time on tire age, against the teammate's on the same compound in the same race. Rolled the same way.
- **Passing and defending.** Positions gained and lost per green lap (consecutive green laps, no stops, no restarts), against what pace and running position give (a fit in each season). Rolled the same way.
- **Starts** (display only). Places gained on lap 1, against what the grid slot gives (a fit in each season on slot and slot squared). Pit-lane starts and lap-1 retirements are left out.
- **Consistency** (display only). The spread of a driver's clean laps after the race's fit, against his teammate's.

## 2. Are they stable, and are they pace again?

Split-half: each driver's average over the season's odd races against his even ones, across the regulars. Year to year: each regular's season average against his next season's.

| | Split-half 2024 | Split-half 2025 | Year to year (2021→22 … 2024→25) | r with pace (2024, 2025) |
|---|---|---|---|---|
| Pace (driver gap) | 0.42 | 0.79 | 0.50, 0.71, 0.71, 0.73 | — |
| Qualifying | 0.92 | 0.91 | 0.51, 0.71, 0.91, 0.62 | 0.80, 0.83 |
| Tire saving | 0.07 | 0.21 | (2023→) 0.18, 0.36 | −0.07, 0.30 |
| Passing | −0.27 | 0.20 | 0.15, 0.49, 0.12, 0.22 | 0.06, −0.35 |
| Defending | −0.03 | 0.58 | 0.07, 0.30, −0.04, 0.31 | 0.12, 0.52 |
| Starts | 0.28 | 0.28 | 0.48, 0.71, 0.45, 0.32 | −0.04, −0.22 |
| Consistency | −0.35 | −0.04 | −0.19, 0.38, −0.39, −0.53 | 0.09, −0.21 |

**Qualifying goes much of the way with race pace, but it's more than pace.** The part of the one-lap gap that race pace doesn't explain is itself stable: split-half 0.65 in 2024 and 0.73 in 2025. That's a skill of its own, so Qualifying goes on the card, and it sets the grid in the app's qualifying step.

**Starts carry over from one season to the next (0.32–0.71) but are noisy within one (split-half 0.28), and aren't pace again: borderline, kept off the card for now. Consistency isn't stable at all.**

**Tire saving, passing and defending aren't stable enough to rate in Formula 1.** Their split-half and year-to-year correlations are weak (Formula 1 cars pass little, and a stint's slope is noisy). They stay off the card for F1 drivers, and in the engine every F1 car races with the field's middle passing and defending.

## 3. The backtest on 2025 (rolling, 600 runs)

Each Grand Prix of 2025 is run 600 times, each race predicted from the races before it:
- **Field and grid:** the real field on the real starting grid, the real laps, the lap scaled to the race's green pace.
- **Pace:** each car's team rating plus driver gap as they stood, with form on the day drawn from the measured spread (0.47% of a lap).
- **Pit loss:** the circuit's measured loss before (median 23.5 s, 19.3–35.3).
- **Tires:** the measured falloff (0.43% of a lap per 10 laps).
- **Safety cars and virtual safety cars** at race control's rates and lengths before the race (2023 on).
- **Retirements** at the rate of every race before, half of them crashes (the 2021–22 share).

**Covered** drivers have 10+ races against a teammate before the race.

**The baselines:**
- **Grid:** the real starting grid.
- **Season average:** each driver's average finish this season so far; at the start, last season's, shrunk toward the middle.
- **Pace alone:** the pace rating.
- **Regression:** finishing place on the grid, pace and qualifying, fitted on every race before. Its chances come from its residual spread.

| 2025, rank correlation | Simulator | Grid | Season average | Pace alone | Regression |
|---|---|---|---|---|---|
| Covered, all 24 races | **0.627** | 0.672 (−0.046 ± 0.029) | 0.557 (+0.069 ± 0.026) | 0.579 (+0.047 ± 0.012) | 0.675 (−0.048 ± 0.018) |
| All drivers, all 24 races | **0.608** | 0.648 (−0.040 ± 0.025) | 0.530 (+0.078 ± 0.026) | 0.557 (+0.051 ± 0.012) | 0.653 (−0.045 ± 0.016) |
| Covered, 22 dry races | **0.645** | 0.689 (−0.044 ± 0.031) | 0.571 (+0.074 ± 0.027) | 0.591 (+0.054 ± 0.012) | 0.691 (−0.046 ± 0.019) |
| All drivers, 22 dry races | **0.622** | 0.665 (−0.044 ± 0.027) | 0.547 (+0.075 ± 0.025) | 0.566 (+0.056 ± 0.012) | 0.668 (−0.046 ± 0.017) |

| 2025, chances | Winner log loss: sim / regression | Top-5 log loss, covered | Top-5 log loss, all | Top-5 hits, covered: sim / grid / regression |
|---|---|---|---|---|
| All 24 races | 1.58 / 1.55 (+0.03 ± 0.09) | 0.349 / 0.335 (+0.015 ± 0.016) | 0.323 / 0.312 (+0.011 ± 0.014) | 3.75 / 4.04 / 3.96 |
| 22 dry races | 1.62 / 1.56 (+0.06 ± 0.10) | 0.333 / 0.325 (+0.008 ± 0.016) | 0.308 / 0.301 (+0.007 ± 0.015) | 3.82 / 4.09 / 4.04 |

**In short:**
- **Season average and pace:** the simulator beats both, by 0.05–0.08 in rank correlation, 2–4 SE.
- **Grid and regression:** it trails both by about 0.045. That's 1.5 SE behind the grid and 2.7 SE behind the regression. In Formula 1 the starting grid already carries most of what the pace says, and the engine lets cars pass more easily than they do (below).
- **Chances:** the winner's chances tie the regression's (+0.03 ± 0.09); the top five's are a little worse, within 1 SE.
- **Wet races:** leaving the 2 wet races out moves nothing.

**The cards show only what passed for the series:**
- **NASCAR:** Pace, Passing, Defending.
- **Formula 1:** Pace and Qualifying.

The radar takes three or more axes and falls back to bars below that.

### Traffic: one attempt

The traffic costs are fitted the NASCAR way on the usable races through 2025 (98,081 clean laps, % of a lap, within driver and race):

| Gap | 0–0.25 s | 0.25–0.5 s | 0.5–1.0 s |
|---|---|---|---|
| Behind a slower car | +0.66 | +0.50 | +0.23 |
| Behind a quicker car | +0.65 | +0.54 | +0.07 |
| With a car close behind | +0.72 | +0.47 | +0.10 |

Unlike NASCAR, where close running was quicker (the draft), in Formula 1 any car close by costs time.

Run in the engine in place of its dirty air (backend/cup.py, "measured_all"):

| 2025, 600 runs | Engine's dirty air | Measured traffic | Change |
|---|---|---|---|
| Rank, covered | 0.627 | 0.612 | −0.015 ± 0.007 |
| Rank, all | 0.608 | 0.593 | −0.015 ± 0.007 |
| Winner log loss | 1.58 | 1.69 | +0.10 ± 0.03 |
| Positions gained per race (real 123) | 151 | 167 | |

The rule was to keep it if rank didn't drop by more than 1 SE. It dropped 2.1 SE, so it's dropped, and the engine keeps its dirty air. The cost to the car ahead slows the leaders, so passing went up, not down.

## 4. Calibration on 2025

| 2025 | Real | Engine |
|---|---|---|
| Safety cars per race | 0.67 (5 laps each) | 0.61 |
| Virtual safety cars per race | 0.50 (2.4 laps each) | 0.41 |
| Laps per neutralization (both) | about 3.9 | 3.2 |
| Retirements | 10.7% of starts | 13.2% (half crashes) |
| A regular's finish spread | 4.36 places | 4.43 |
| Pit loss | each circuit's, measured | the same, from the races before |
| Tire falloff | 0.43% of a lap per 10 laps | the same |
| *Positions gained on track per race (diagnostic, not a target)* | *123* | *151* |

The rates roll forward from the races before: 2023 and 2024 had fewer safety cars than 2025, and 2021 to 2024 more retirements. The engine makes about a quarter more passes than real Formula 1 does, which is why its predicted order leans to pace over the grid.

## 5. 2026: the single run (rolling, 600 runs)

Run once, after everything above was settled on 2025, with nothing changed for it: all 22 Grands Prix of 2026 through Qatar (Abu Dhabi wasn't run yet). 2026 is a rules change, so each team starts the season from last season's pace times **0.64**, the carry-over measured across 2022's change, worth one race (section 1).

| 2026, rank correlation | Simulator | Grid | Season average | Pace alone | Regression |
|---|---|---|---|---|---|
| Covered, all 22 races | **0.702** | 0.665 (+0.037 ± 0.030) | 0.656 (+0.046 ± 0.019) | 0.680 (+0.022 ± 0.009) | 0.718 (−0.016 ± 0.010) |
| All drivers, all 22 races | **0.700** | 0.663 (+0.037 ± 0.030) | 0.655 (+0.046 ± 0.020) | 0.677 (+0.024 ± 0.010) | 0.717 (−0.016 ± 0.010) |
| Covered, 21 dry races | **0.693** | 0.677 (+0.016 ± 0.022) | 0.649 (+0.045 ± 0.020) | 0.673 (+0.020 ± 0.009) | 0.714 (−0.021 ± 0.009) |
| All drivers, 21 dry races | **0.692** | 0.676 (+0.016 ± 0.023) | 0.649 (+0.043 ± 0.021) | 0.670 (+0.022 ± 0.011) | 0.714 (−0.022 ± 0.009) |

| 2026, chances | Winner log loss: sim / regression | Top-5 log loss, covered | Top-5 log loss, all | Top-5 hits, covered: sim / grid / regression |
|---|---|---|---|---|
| All 22 races | 1.57 / 1.70 (−0.14 ± 0.11) | 0.266 / 0.279 (−0.013 ± 0.008) | 0.258 / 0.273 (−0.014 ± 0.007) | 3.45 / 3.64 / 3.59 |
| 21 dry races | 1.56 / 1.72 (−0.16 ± 0.11) | 0.266 / 0.276 (−0.010 ± 0.008) | 0.259 / 0.271 (−0.012 ± 0.008) | 3.43 / 3.67 / 3.57 |

**In short:**
- **Season average and pace alone:** the simulator beats both, by 0.046 (2.4 SE) and 0.022 (2.4 SE).
- **Grid:** ahead by 0.037, within noise (1.2 SE). On 2025 it trailed the grid by 0.046.
- **Regression:** behind by 0.016 (1.6 SE), about a third of 2025's gap.
- **Chances:** better than the regression's for the winner and the top five, both within 2 SE.
- **Wet races:** the one wet race (Brazil) moves little; without it the lead over the grid shrinks to 0.016.

| 2026 calibration | Real | Engine |
|---|---|---|
| Safety cars per race | 0.50 (5.7 laps each) | 0.60 |
| Virtual safety cars per race | 1.18 (2.2 laps each) | 0.54 |
| Retirements | 18.1% of starts | 13.6% (half crashes) |
| A regular's finish spread | 4.08 places | 4.25 |
| *Positions gained on track per race (diagnostic)* | *103* | *113* |

2026 brought more than twice the virtual safety cars and about two-thirds more retirements than the seasons before it. The rates roll forward, so the engine catches up only as the season goes on. Passing came closer to the real number than on 2025 (113 against 103, where 2025 was 151 against 123).

## 6. The app's Formula 1 mode

The app races what the data gives after the last Grand Prix (backend/f1_2026.json, built by tools/build_f1_model.py, run by backend/f1sim.py):

- **The field:** a draw of 14 from the last Grand Prix's 22 drivers, under their own numbers and teams, each on his race pace after it (team pace plus his gap to his teammate). A driver whose number a player has sits the race out. Passing and defending are the field's middle for everyone.
- **The players:** the middle of the 2026 field.
- **Form on the day:** each AI driver's lap drawn from the measured spread, 0.69% of a lap (2025 and 2026).
- **Qualifying sets the grid:** each car's lap that day, moved by its one-lap gap against its race gap (the Qualifying rating), give or take 0.72% of a lap. That's how far 2026's grids strayed from that order (rank correlation 0.86).
- **Pit loss:** each circuit's measured green-flag loss (19.4 s at Spa to 27.6 s at Singapore; the field's 23.3 s at the Nürburgring).
- **Tires:** 2026's measured loss, 0.33% of a lap per 10 laps.
- **Safety cars, virtual safety cars and retirements:** at the rates of every race so far: 1.0 safety car and 1.1 virtual safety cars every 100 green laps, and a car retires 0.25% of laps, half of them crashes. A virtual safety car slows everyone and keeps the gaps; stops under it cost less.
- **Strategy (from 30 Nov 2026):** each AI car has a plan before the start. Every way to split the race into one to four stints on the three compounds is costed with the numbers the cars drive with, each stint at the push level that runs it quickest while the tires last, and a stop counted at 1.4 times its time (the place lost in traffic, the risk). The team takes one of the quick ones, the quicker the likelier, and moves each stop up to three laps early or late. A car uses its tires 6% faster or slower than the field (one standard deviation, drawn each race: tire saving isn't stable enough to rate, section 2), backs off to reach its planned lap, takes a planned stop early behind the safety car (once the tires have done 40% of their stint), and near the end stays out on worn tires that reach the flag when a stop wouldn't pay. About 40% of the field stops once and 60% twice, 1.6 stops a car, as before.
- **The cards** show Pace and Qualifying, each out of 99 across the 2026 field, with the gaps to the teammate. Starts stays off.

## Known limits

- **Grid and regression:** on 2025 the simulator trails both by about 0.045 in rank correlation. On 2026 it's ahead of the grid within noise and 0.016 behind the regression. Both gaps are reported as they are, not tuned for.
- **Tire saving, passing and defending** aren't stable enough to rate in Formula 1.
- **The 2026 prior** uses the carry-over measured across 2022's rules change (0.64). That's only a little harder than a normal year (0.73). Worth one race, it matters only at the start of the season.
- **2026's virtual safety cars and retirements** ran well above the years before. Rolled forward, the engine's rates catch up only through the season.
- **The app's field** is 14 of the 22 drivers, drawn each race, like NASCAR's. A real driver whose number a player has sits out.
- **Retirement causes** are known only for 2021–22, so the crash share comes from those two seasons.
- **The backtests above were run before the strategies of 30 Nov 2026.** A 150-run check on 2025 after them: rank correlation 0.60 (0.62 before, the same check), 3.67 of the top five (3.75), the winner's log loss 1.72 (1.63), and 211 position changes a race (152; real 123), because the stops no longer fall on the same lap. 2026 was not run again.
- **Too many passes:** the engine passed about 25% more than real Formula 1 on 2025 (10% more on 2026). The measured traffic costs made it worse, and were dropped.
