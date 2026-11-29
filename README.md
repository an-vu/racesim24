# RS24

**RS24** is a race strategy game that runs in your browser. Two players each manage a car through a race against 14 AI drivers, deciding how hard to push and when to pit.

It is built with Flask and plain JavaScript.

---

## How the Game Works

1. Pick profile pictures, a mode, and a track, then press **Start Race**. Sandbox runs at any track for as long as you like (60 laps, or 30, 100, or 267 from Settings); NASCAR and Formula 1 light the tracks they race at and run the real race's lap count there (200 at Daytona, 53 at Monza), shown with the lap length beside the Track title. A NASCAR race runs in three stages, as in the Cup Series: the first two end with a caution, and the top ten score stage points (10 down to 1). Endurance runs six hours, turned into laps at the track, from the afternoon into the night, with long stops for fuel, tires, and a fresh driver. The trophy beside the gear shows the leaderboard, with its all-time awards (MVP, Winningest, Podium Machine, Mr. Consistent, Iron Man, In Form, Ice Cold, Lap Leader, Hard Charger, Still Waiting, Series War), in the place of the players and the track picker. Every time in the game is the track's real lap time for that kind of car: about 1:23 for a Formula 1 car at Monza, 15.6 seconds for a Cup car at Bristol. Each player is set up like a card being registered: a picture, the car number big with the country under it, the name with the age beside it, and a team. The name is suggested from racing legends and car culture (Fast & Furious, Cars, Initial D, the people who built the cars, and driving games), the team is made up from racing talk, and one shuffle button deals the whole card again: picture, number, country, name, age and team. Each part can be typed over, the country clicked for another, the picture clicked for the next. The 14 AI cars are real drivers under their own names and numbers: 2024 NASCAR Cup drivers in NASCAR, the top fourteen of the 2024 Formula 1 season in Formula 1, and a mix of both in Sandbox, where now and then a driver from the films (Dominic Toretto, Lightning McQueen, Takumi Fujiwara) takes a seat. Each has a profile built from their real 2024 season (team, home, wins, poles, average finish, laps led); point at a name in the standings to see it. `tools/build_driver_profiles.py` rebuilds the profiles from the Jolpica F1 API and NASCAR's public data feeds.
2. Press **Auto Play** to run the race, or **Advance Lap** to go one lap at a time. Auto-play pauses when a player car runs low on tires or fuel and offers **Pit & continue**; turn on **Auto-pit** to have it pit for you without stopping, and **Auto-strategy** to have it pick the push level every lap. **Advance Lap x10** and **Skip to Final Lap** move faster.
3. On the right, **Play** has the car controls, **Log** lists everything that has happened, and **Brief** sums up the race and each car's plan.
4. Manage each car from its control card:
   - **Strategy** runs from 1 (conserve) to 5 (attack). Higher levels are faster per lap but wear the tires sooner, so they need more pit stops.
   - **Pit** fits new tires, and refills the tank where the rules allow it. A stop costs what it does in that series: about 22 seconds in Formula 1, 36 in a Cup race, 65 in an endurance race (fuel, tires and a driver change), 30 in Sandbox, and less behind the safety car.
   - **Tires** (Formula 1): soft, medium, or hard, picked beside the Pit button, or Auto to let the team choose. On the grid the switch picks the tires you start on. There's no refuelling: the car carries its whole race's fuel. A dry race needs two different compounds, and a car that runs one only gets a penalty at the flag.
5. After the final lap the results page shows the podium, the winner's victory line, where each player finished, and the full standings.

Every strategy level can win. The trick is spreading your stops evenly so that the last stint ends at the flag.

Things to watch for during a race:

- **Tires and fuel** drop every lap. How far a set or a tank goes depends on the series and the length of a lap: a Cup car runs about 34 laps on a tank at Daytona and 160 at Bristol. Running either one to zero forces a pit stop with a penalty twice a stop's cost.
- **Dirty air** costs time when a car is within 0.4 seconds of the car ahead. Good passers, and cars pushing harder than the car ahead, lose less.
- **Crashes** happen about 5 times a race. A crash halves every gap in the field and sends the crashed car to the back.
- **The race feed** above the standings shows crashes, pit stops, and penalties as they happen.
- **Team radio** in the Radio tab: drivers react to what happens (crashes, passes, the weather turning, the safety car, the track they're at, each other), angry, cocky, or just running their mouths. Your own team talks to your drivers too: the engineer calls in the forecast, the crew chief warns about tires, fuel and the stop that's due, the spotter calls the car closing behind, the strategist calls the pit window and the cheap stop under the safety car, and the team boss cheers or loses it. Now and then race control notes something odd on the track, most of it things that have really happened at a race. About 1,500 lines, and none repeats until the rest have had a turn. Rated M for strong language.
- **The pit wall** above it shows the track with every car on it, the flag, the lap, the leader, the race's fastest lap (purple), and each player's last lap: green for a personal best, yellow otherwise.

Each race runs at the track you pick (US ovals, Formula 1 circuits, and a few made-up tracks, 20 in all, or Random), with its own weather, shown in the widget at the top left. The 3D map above the standings shows every car on the track, either the whole circuit or riding behind one of your cars like GPS. You can also pick the track by spinning the globe on the setup page and clicking its pin. Races start anywhere from late morning to night, and the track clock runs with the race, so you can race into the sunset.

**Weather changes the race.** Besides sun, cloud, and rain, each track can get the wild weather its climate allows: thunderstorms, downpours, typhoons, hail, fog, snow, blizzards, sandstorms, and heatwaves. Bad weather slows every lap (and shuffles the field, since each car loses a different amount), changes how fast tires wear (snow and rain are gentle, heat and sand eat them), and makes crashes likelier: a typhoon or blizzard brings about twice as many. Every crash brings out the safety car for a few laps: the field closes up behind it, and a pit stop costs less. The Brief tab shows the numbers, and the auto-strategy planner takes them into account. About half the races also get a forecast: a storm rolls in, rain clears, fog lifts, with a heads-up from race control and a radar page on the weather widget. The background shows it all: the sky at the track's time of day with drifting clouds, stars at night, and whatever is falling or blowing.

On the left, under the weather and the clock, three **readouts** give what a pit stop costs right now (less behind the safety car), the wind, and how much grip the track has. The **Battle** card under them names the car right ahead of and right behind each of your cars, the gap, and who is catching whom.

Two tabs under the left column switch it between those widgets (**Track**) and the **Feed**: a commentary booth of eleven voices calling the race, and made-up posts from about fifty celebrities, brands, local stations, fans, and the drivers themselves, replying to each other. All of it is tied to what is happening on track and in the weather, and it starts before the green flag. Every post and every radio message shows how long ago it was said on the race's own clock (now, 40s ago, 1h 5m ago); point at the time for the local time at the track and the weather then. Names too long for their space scroll, the way song titles do in Apple Music. Now and then a post starts a fight in the replies: three to five comments of back and forth, rated R. While you're on another tab, a red dot blinks on Feed or Radio when something new comes in.

**Driver cards**: click any driver's name (the standings, the leaderboards, the awards, the podium, Battle, the Brief, your own name on the Play card), or open the **Drivers** tab on the home screen, for their card: the face in a circle, the number, country, age and team, then a switch between two records kept apart. A real driver's real side is their 2024 season in figures and their whole career as an activity feed, newest first: the debut, team moves, the first podium and pole, every win, each season's end and each title, dated (Formula 1 from the Jolpica F1 API; NASCAR from its feeds back to 2015, with each driver's Cup debut, first win and titles from earlier years). A film driver's real side is what they did on screen. The RS24 side is their record in the game and every race they've finished in it, when and where. Players get the RS24 side only, kept under their name, with their picture. `tools/build_driver_history.py` and `tools/fetch_driver_portraits.py` build the careers and the portraits again.

When the race ends, the **Finished!** board says who won under fireworks and confetti that keep going. The podium stays on the left; on the right, four tabs: **Results**, **Feed** (the booth, your team boss, the driver who came second, and the internet, with more coming in every few seconds for as long as you stay), **Stats** (the race in numbers, its awards such as Driver of the Day and Hard Charger, and for every driver the grid place, places gained, laps led, stops, and best lap), and a **Leaderboard** of how every AI driver has done over all the races finished on your machine, ranked by points a race, with the best of them as the number to beat (kept in `data/leaderboard.json`, which isn't in the repository). **Export data** saves the results as CSV or the whole race written up as Markdown.

Click the Battle card to flip it to the menu: **Advance Lap x10** and **Skip to Final Lap** move the race on quickly, and **Reset Race** returns to the setup page.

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

The player cars are always numbers 2 and 3.

The server holds one race in memory, so it is meant for one game at a time, and a restart clears the race.

---

## Project Layout

```
routes.py            Flask app: pages and API routes
ai_car_info.csv      The AI field: driver, car number, pace, passing, defending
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

## More

- [changelog.md](changelog.md): what changed and when
- [roadmap.md](roadmap.md): planned versions
- [TODO.md](TODO.md): known gaps and unfinished features

## Your own pictures

Any driver's card can show a picture of your own instead: put it in `data/portraits/`, named for the driver in lower case with dashes (`takumi-fujiwara.jpg`, `cole-trickle.png`, `brian-oconner.webp`). The `data` folder isn't in the repository, so pictures you add there (a still from a film, say) stay on your machine and are never published.

## Photo credits

The real drivers' portraits are from Wikimedia Commons, used under their licences:

- Brad Keselowski: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Brad_Keselowski_Driver_Introductions_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Carlos Sainz: [LucaFazPhoto](https://commons.wikimedia.org/wiki/File:Carlos_Sainz_at_the_83rd_Venice_FILM_festival-9_(cropped).jpg), CC BY-SA 4.0
- Charles Leclerc: [Gabriel Hutchinson](https://commons.wikimedia.org/wiki/File:Charles_Leclerc_at_the_2026_Cannes_Film_Festival_(cropped).jpg), CC BY-SA 4.0
- Chase Elliott: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Chase_Elliott_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Chris Buescher: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Chris_Buscher_Driver_Introductions_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Christopher Bell: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Christopher_Bell_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Denny Hamlin: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Denny_Hamlin_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Esteban Ocon: [Rrtb505050](https://commons.wikimedia.org/wiki/File:Esteban_Ocon_2024_Suzuka_(cropped).jpg), CC0
- Fernando Alonso: [United Autosports](https://commons.wikimedia.org/wiki/File:Alonso-68_(24710447098).jpg), CC BY-SA 2.0
- George Russell: [Raph_PH](https://commons.wikimedia.org/wiki/File:KingsLeonSilverstne040724_(28_of_112)_(53838006028)_(cropped).jpg), CC BY 2.0
- Joey Logano: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Joey_Logano_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- John Hunter Nemechek: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:John_Hunter_Nemechek_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Kyle Larson: [Nascar9919](https://commons.wikimedia.org/wiki/File:Kyle_Larson,_2026_fall_Las_Vegas_portrait.jpg), CC BY 4.0
- Lance Stroll: [Liauzh](https://commons.wikimedia.org/wiki/File:2025_Japan_GP_-_Aston_Martin_-_Lance_Stroll_-_Fanzone_Stage_(cropped).jpg), CC BY-SA 4.0
- Lando Norris: [Original: Steffen Prößdorf; Derivative work: Mb2437](https://commons.wikimedia.org/wiki/File:2024-08-25_Motorsport,_Formel_1,_Gro%C3%9Fer_Preis_der_Niederlande_2024_STP_3968_by_Stepro_(cropped2).jpg), CC BY-SA 4.0
- Lewis Hamilton: [Picture by Lauren Hurley / No 10 Downing Street](https://commons.wikimedia.org/wiki/File:Prime_Minister_Keir_Starmer_meets_Sir_Lewis_Hamilton_(54566928382)_(cropped).jpg), OGL 3
- Martin Truex Jr.: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Martin_Truex_Jr._Driver_Introductions_Las_Vegas_Fall_2024.jpg), CC BY-SA 4.0
- Max Verstappen: [Steffen Prößdorf](https://commons.wikimedia.org/wiki/File:2024-08-25_Motorsport,_Formel_1,_Gro%C3%9Fer_Preis_der_Niederlande_2024_STP_3973_by_Stepro_(medium_crop).jpg), CC BY-SA 4.0
- Nico Hülkenberg: [Marc Alvarado](https://commons.wikimedia.org/wiki/File:2019_Formula_One_tests_Barcelona,_Hulkenberg_(40287128313).jpg), CC BY-SA 2.0
- Oscar Piastri: [Liauzh](https://commons.wikimedia.org/wiki/File:2026_Chinese_GP_-_Oscar_Piastri_(cropped)_(cropped).jpg), CC BY 4.0
- Pierre Gasly: [Morio](https://commons.wikimedia.org/wiki/File:Pierre_Gasly_2017_Malaysia.jpg), CC BY-SA 4.0
- Ross Chastain: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Ross_Chastain_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Ryan Blaney: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Ryan_Blaney_Driver_Introductions_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Sergio Pérez: [XaviYuahanda](https://commons.wikimedia.org/wiki/File:Sergio_P%C3%A9rez_2019_(cropped).jpg), CC BY-SA 4.0
- Ty Gibbs: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Ty_Gibbs_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Tyler Reddick: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:Tyler_Reddick_Driver_Introductions_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- William Byron: [TaurusEmerald](https://commons.wikimedia.org/wiki/File:William_Byron_Las_Vegas_Fall_2026.jpg), CC BY-SA 4.0
- Yuki Tsunoda: [Yu Chu Chin](https://commons.wikimedia.org/wiki/File:Yuki_Tsunoda_at_the_Melbourne_Walk_during_the_2026_Australian_Grand_Prix_(028A8096).jpg), CC BY-SA 4.0

The drivers from the films are the characters themselves: stills, posters and art from the films and the manga, which belong to their studios and publishers, used here in a non-commercial fan project:

- Brian O'Conner (Paul Walker as Brian O'Conner): [Universal Pictures](https://fastandfurious.fandom.com/wiki/Brian_O'Conner), studio image, used in a fan project
- Cole Trickle (Tom Cruise as Cole Trickle, on the Days of Thunder poster): [Paramount Pictures](https://en.wikipedia.org/wiki/File:Days_of_Thunder.png), studio image, used in a fan project
- Dominic Toretto (Vin Diesel as Dominic Toretto): [Universal Pictures](https://fastandfurious.fandom.com/wiki/Dominic_Toretto), studio image, used in a fan project
- Han Lue (Sung Kang as Han in Tokyo Drift): [Universal Pictures](https://fastandfurious.fandom.com/wiki/Han_Lue), studio image, used in a fan project
- Lightning McQueen (Lightning McQueen in Cars): [Disney/Pixar](https://pixar.fandom.com/wiki/Lightning_McQueen), studio image, used in a fan project
- Ricky Bobby (Will Ferrell as Ricky Bobby, on the Talladega Nights poster): [Columbia Pictures](https://en.wikipedia.org/wiki/File:Talladega_nights.jpg), studio image, used in a fan project
- Takumi Fujiwara (Takumi Fujiwara, Initial D): [Shuichi Shigeno / Kodansha, Initial D](https://initiald.fandom.com/wiki/Takumi_Fujiwara), studio image, used in a fan project
