# Formula 1 data

The Formula 1 races RS24's F1 ratings are built from: every Grand Prix of 2021 to 2026 to date. How the NASCAR data was built is in [DATA.md](DATA.md); this follows the same steps.

```bash
python tools/collect_f1.py dump      # the Jolpica database dump, checked against its published hash
python tools/collect_f1.py jolpica   # the races newer than the dump, from Jolpica's API
python tools/collect_f1.py openf1    # race control and tire stints, 2023 on
python tools/clean_f1.py             # -> datasets/f1/
```

## Sources

- **The [Jolpica F1](https://github.com/jolpica/jolpica-f1) database dump** (the Ergast data's successor), free for non-commercial use and 14 days behind. It has every race, its entries with the real starting grid and finishing status, every lap time with each car's position, every pit stop, qualifying, drivers and teams. The dump used is from 2026-11-09 (`data/raw/f1/dump/dump.json` keeps its hash).
- **Jolpica's API** for the races the dump doesn't have yet: the 2026 Las Vegas and Qatar Grands Prix. Also the 2026 driver standings as they stand after Qatar (sprint points included), for the app's cards only.
- **[OpenF1](https://openf1.org)**, from 2023, where it starts. It provides race control's messages (the safety car, the virtual safety car, red flags) and each car's tire stints (compound and tire age), neither of which Jolpica has.

Both are unofficial community sources, not Formula 1's own. Jolpica rebuilds the Ergast data from published results, and OpenF1 relays the live timing feed. Neither is checked against the FIA's documents.

The raw files are kept under `data/raw/f1/`, which isn't in the repository. The dump and the API agree on every 2024 race: the grids, the finishing places, all 484 pit stops and all 479 qualifying places.

**Sprint races are left out.** Only the Grands Prix are used: Jolpica's lap times cover only the Grand Prix, and a sprint is a third as long and run on one set of tires.

## Cleaning

`datasets/f1/` holds:
- `races.csv`, `results.csv`, `qualifying.csv`, `laps.csv.gz`, `pits.csv` and `drivers.csv`;
- `flags.csv`: each race's neutralized laps, both ways;
- `coverage.json`.

- **The starting grid** is the real one, with penalties, not the qualifying order. A pit-lane start goes to the back of the grid.
- **Pace laps** are the clean ones. A lap is left out of pace if it is:
  - lap 1;
  - an in-lap or out-lap;
  - under a safety car, a virtual safety car or a red flag, or the restart lap after a safety car;
  - on intermediates or wets;
  - more than 1.5 times the race's green pace (damage, a spin).
- **Tire age** is the laps since the car's last stop. From 2023 it's OpenF1's, along with the compound.
- **Rookie** means no Grand Prix start since 2020; the 2020 entries come from the dump. Drivers coming back count: 2021's are Alonso and Kubica as well as Mazepin, Schumacher and Tsunoda.
- **Retirement causes** come from the status text: accident, collision, spun off or damage is a crash; any other named failure is mechanical; a plain "Retired" is unknown.

### Safety cars, virtual safety cars and red flags

Jolpica has no flag data, so the track's state is taken two ways.

**From race control (2023 on).** OpenF1's messages mark the periods:
- **Safety car:** from "SAFETY CAR DEPLOYED" to "SAFETY CAR IN THIS LAP".
- **Virtual safety car:** from "VIRTUAL SAFETY CAR DEPLOYED" (or "VSC DEPLOYED") to its "ENDING".
- **Red flags:** on the lap they're shown.

OpenF1 numbers these laps one lower than Jolpica's lap times run. Across about 50 periods of each kind, the field slows on the lap after "DEPLOYED" and is back to pace two laps after "IN THIS LAP", so they're moved up a lap. Seven periods ran on past three laps at green pace: an end message never came, as with a safety car after a red flag. Those end where the green laps start.

**From the lap times (every season, and the only way for 2021 and 2022).**
- **Neutralized:** a leader's lap is neutralized when the field's median lap time is 1.15 times the race's green pace around it.
- **Safety car or VSC:** a run of such laps is a safety car when it closes the field up (the gap back to tenth at least halves) or reaches safety car speed (1.4 times green). Otherwise it's a virtual safety car, whose laps run about 1.26 times green.
- **Red flag:** a lap with a stoppage in it.
- **The lap after:** each period runs one lap longer, since the lap it ends in is often still slow.

| 2023–2026, the lap times against race control | Periods | Found | Same kind |
|---|---|---|---|
| Safety cars | 61 | 61 | 53 (8 more called red flags: a safety car with a red flag in it) |
| Virtual safety cars | 57 | 50 | 41 (7 called safety cars) |
| Red flags | 11 | 8 | 8 |

The lap times also find 14 slow stretches that race control has no message for. The neutralized laps they miss run within 7% of green pace: the green part of a deploy or end lap.

A car's lap takes the track's state from the race time it was run in, so a lapped car's laps are judged by when they happened, not by their number.

### Wet races

- **From 2023:** a lap on intermediates or wets is wet, and a race is wet when a fifth of its laps are. Wet laps are left out of pace.
- **2021 and 2022: wet laps can't be told apart.** There are no compounds. Race pace against the best qualifying lap doesn't separate wet races from dry ones either: wet races from 2023 on run 0.90 to 1.22 times their best qualifying lap, dry ones up to 1.13, because qualifying is often wet too. Those seasons only feed the driver's gap to his teammate, and teammates race in the same conditions.

## What came in

| Season | Races | Usable | Starts | Laps | Clean laps | Pit stops | Safety car laps | VSC laps | Red-flag laps | Flags from | Drivers (regulars) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 22 | 21 | 440 | 23,688 | 19,951 | 798 | 48 | 24 | 25 | lap times | 21 (20) |
| 2022 | 22 | 22 | 440 | 23,529 | 18,061 | 805 | 107 | 46 | 15 | lap times | 22 (20) |
| 2023 | 22 | 20 | 440 | 24,386 | 20,120 | 912 | 55 | 21 | 7 | race control | 22 (19) |
| 2024 | 24 | 21 | 479 | 26,574 | 21,416 | 825 | 55 | 22 | 3 | race control | 24 (19) |
| 2025 | 24 | 22 | 479 | 26,657 | 21,677 | 821 | 80 | 29 | 1 | race control | 21 (20) |
| 2026 to date | 22 | 21 | 484 | 25,663 | 20,443 | 901 | 71 | 57 | 0 | race control | 25 (22) |

- **Usable:** not wet, and at least 10 cars with 10 or more clean laps.
- **Not usable:**
  - Belgium 2021, run behind the safety car;
  - wet races: Monaco and the Netherlands 2023; Canada, Britain and São Paulo 2024; Australia and Britain 2025; Brazil 2026.
- **Regulars:** started two thirds of the season's races.

The 22 regulars of 2026 have between 19 races (Arvid Lindblad, a rookie) and 123 (Hamilton, Norris) against a teammate with clean laps since 2021. Each season has about 200 teammate pairs with 10+ clean laps each.

## What's missing

- **Retirement causes from 2023.** Jolpica writes almost every retirement since 2023 as a plain "Retired" (53 of 66 in 2023, 49 of 54 in 2024, 51 of 60 in 2025, 86 of 95 in 2026). Crashes and mechanical failures can be told apart only in 2021 and 2022.
- **Wet laps, tire compounds and race control before 2023** (OpenF1 starts in 2023). The flags for 2021 and 2022 come from the lap times alone.
- **The 2026 race not yet in:** Abu Dhabi (December 6). The Saudi Arabian Grand Prix of 2026 was cancelled.
- **Sprint races**, left out on purpose (above).
