# 2026

## Nov 28 Changelog

Versions `rs24x26.1128.0043.08`, `rs24x26.1128.0113.30`, `rs24x26.1128.0133.28`, `rs24x26.1128.0201.31`, `rs24x26.1128.0230.22`, `rs24x26.1128.0318.01`, `rs24x26.1128.0420.48`, `rs24x26.1128.0447.46`, `rs24x26.1128.0457.01`, `rs24x26.1128.0510.08`, `rs24x26.1128.0517.28`, `rs24x26.1128.0556.47`, `rs24x26.1128.0609.19`, `rs24x26.1128.0624.32`, `rs24x26.1128.0703.21`, `rs24x26.1128.0734.04`, `rs24x26.1128.0829.05`, `rs24x26.1128.1921.57`, `rs24x26.1128.2135.55`, `rs24x26.1128.2155.54`, `rs24x26.1128.2251.20`, `rs24x26.1128.2324.25`, `rs24x26.1128.2344.40`, and `rs24x26.1128.2350.31`. Then, past midnight, `rs24x26.1129.0023.57`, `rs24x26.1129.0041.02`, `rs24x26.1129.0059.09`, `rs24x26.1129.0104.34`, `rs24x26.1129.0154.04`, `rs24x26.1129.0210.22`, `rs24x26.1129.0309.16`, `rs24x26.1129.0332.26`, `rs24x26.1129.0347.32`, `rs24x26.1129.0420.33`, `rs24x26.1129.0450.17`, `rs24x26.1129.0503.52`, `rs24x26.1129.0526.09`, `rs24x26.1129.0540.32`, `rs24x26.1129.0818.19`, `rs24x26.1129.0854.59`, `rs24x26.1129.1827.13`, `rs24x26.1129.1918.11`, `rs24x26.1129.1951.07`, `rs24x26.1129.2006.20`, `rs24x26.1129.2016.02`, `rs24x26.1129.2232.30`, `rs24x26.1129.2301.53`, `rs24x26.1129.2304.54`, and `rs24x26.1129.2324.09`. Then, past midnight, `rs24x26.1130.0001.14`, `rs24x26.1130.0030.55`, `rs24x26.1130.0104.24`, `rs24x26.1130.0129.39`, `rs24x26.1130.0157.32`, `rs24x26.1130.0224.28`, `rs24x26.1130.0247.15`, `rs24x26.1130.0305.21` and `rs24x26.1130.0350.00`. Releases are named with a matching git tag: `rs24x26.MMDD.HHMM.SS`.

### Design:
  - Restyled: neutral frosted glass windows with a rim of light, and borderless capsule buttons that brighten where the pointer is.
  - Hover makes things grow again, gently: windows a little, buttons, avatars, and picker segments a bit more, standings rows barely.
  - The lap controls are now an ornament, a glass toolbar floating over the bottom edge of the standings window.
  - Standings rows are rounded platters, the strategy switch is a segmented picker, and the name fields are recessed.
  - Background streaks now run along a smoothly curved wall (drawn on a canvas), bending toward you at the sides like the angled windows, all travelling right to left in perspective.
  - **Track and weather widget** (top left), styled like the iOS Weather widget: track, location, temperature, conditions, and whether the track is dry or wet. Each race picks one of four tracks and its weather.
  - **Track map** above the standings: the circuit's outline with every car placed by its time gap, the two players in their own colors, and a legend with the leader and both players.
  - **Legend names**: drivers get names mixing the first and last names of 50 racing legends (F1, NASCAR, IndyCar, rally, Le Mans, MotoGP, Japanese racing). Sometimes the mix lands on a real legend. A blank player name races under a suggested name, and a shuffle button rerolls it. The list is in the new `backend/names.py`.
  - **Track picker** on the setup page: four US ovals (Daytona, Indianapolis, Bristol, Martinsville), eight Formula 1 circuits (Monaco, Silverstone, Spa, Monza, Suzuka, Interlagos, Nürburgring, Austin), or Random. The choice is remembered for next time.
  - **Scrolling text**: names and labels too long for their space scroll sideways, like song titles in Apple Music, instead of being cut off with "…".
  - **Auto-pit**: when auto-play pauses for low tires or fuel, a prompt offers **Pit & continue** or **Continue**. The **Auto-pit** switch in the toolbar pits low cars by itself without pausing (remembered). No more warnings for a car that can reach the flag on what it has left.
  - **Globe**, a floating volume: a planet with a deep ocean, pearl continents, light from the top left, a rim of light, an atmosphere glow, and a soft shadow beneath. Apple Maps-style pins on every track; the chosen one pulses red with a glass label, and a glass ornament underneath names it. Spins on Random, turns to face a chosen track. Land shapes in `frontend/static/data/globe-land.json`.
  - **Setup layout**: players (two square widgets) and the track picker on the left, the globe fully visible on the right.
  - **Rain** on the track photo is now real rain: falling streaks at different depths with a bit of wind, and water beads on the glass, some sliding down.
  - **Podium** on the results page: first, second, and third on gold, silver, and bronze steps with their pictures, names, car numbers, and times, plus the winner's words crossing the line (more winner lines: Road Rash trash talk, main-character ego, GTA). The full timing table sits beside it.
  - **8 more tracks (20 in total)**: Singapore, Las Vegas, Baku, and Zandvoort, plus four made-up ones: Shuto Night Run (Tokyo expressway), Lofoten Fjord Ring (Norway), Dune Sea Speedway (Sahara oval), and Outback Thunderdome (a figure-eight in the Australian outback).
  - **LED race clock**: the clock's digits are now real seven-segment LED segments, lit amber over faint unlit ones, for both the track time and the race time.
  - **New backdrop**: near-black graphite with film grain, slow iridescent glows (lilac, ice blue, pink, mint), a chrome horizon line, and twinkling Y2K sparkles. The curved perspective streaks stay, now silver. CSS only, transform animations, no blur filters.
  - **Track photos**: the weather widget shows a real photo of the track, graded live for the time of day (golden at sunset, dark blue with floodlights at night) and the weather (washed out under cloud, rain streaks when wet). The setup page's track tiles show the photos too.
  - **Time of day**: every race gets a local start time (late morning to night). The track clock moves on with the race, so a late start runs through sunset into the night.
  - **Racing clock widget**: an amber LED clock showing the local time at the track, the day / sunset / night phase, and the elapsed race time. It replaces the small real-world clock.
  - **Team radio** (rated M: strong language): drivers get on the radio about crashes, blown tires, running dry, taking or losing the lead, fastest laps, big moves, pit stops, strategy calls, the final laps, rain, and the finish, plus random chatter, with nods to racing movies, GTA, and famous F1 radio moments. Drivers trade lines with each other on overtakes, close battles, crash blame, lead changes, and random beef, and your cars' race engineers talk pit stops and strategy. Each lap rolls how many calls it can carry (usually one or two, sometimes up to five on a crash lap); a full race has around 200 messages. Radio shows in the Log with the speaker in team color and a dot for the mood; the one-line feed sticks to race events. Lines live in the new `backend/radio.py`.
  - **Auto-strategy**: a toolbar switch that lets a planner pick each player car's push level every lap. It estimates the time to the flag at every level from tires, fuel, tire wear, and the stops each level would still need, and only switches when it gains at least 5 seconds. Each switch is logged. With Auto-pit, it averaged P3.6 over 60 simulated races, against P6.5 for the best fixed level. The strategy pickers lock and show AUTO while it drives.
  - **Right side tabs**, under the panels: Play (the player cards), Log (every crash, pit stop, penalty, and strategy change, color-coded, with an All / Mine filter), and Brief (race status plus each player's stops, best and last lap, laps left on tires and fuel, and how many stops are still needed).
  - **Timing table**: the standings read like a timing tower. Places gained or lost (▲ ▼), team-colored car badges and bars, gaps in cyan when within a second of the car ahead, a Last lap column in timing colors (it replaces Total, which stays in the CSV export), tire and fuel colored green to red, and PIT / CRASH / PEN badges on the lap they happen.
  - Data screens (map, standings, log, brief, results) are dark like pit-wall monitors so the colors read clearly; controls stay light glass.
  - The server now reports each car's stops, laps left on tires and fuel, and the car number on every race event. The full race log is sent, not just the last 30 events.
  - **Pit wall**: the map is now a dark timing screen. Left: LIVE light, flag (green, yellow after a crash, checkered), lap counter, leader, and the race's fastest lap. Center: the track, framed to its own shape and sized to the window's free height, with dashes flowing in the race direction, a gold leader, and pulsing player cars. Right: each player's position badge, gap, and last lap in timing colors (purple for the race's fastest lap, green for a personal best, yellow otherwise). Cars keep a little space between them so the whole field shows even on lap 1.
  - The server now tracks every car's last and best lap, the race's fastest lap, and the flag (`/api/race`).
  - The middle column can grow to 880px wide on big screens.
  - About now replaces the menu buttons inside the RaceSim 24 window, with a Back button, so the window keeps its size.
  - Entrance animations now let go when they finish. Chrome was switching off the glass blur under them.

---
  - **3D track map**: the pit wall map is now a tilted ground plane with a grid, fading out toward the horizon like Apple Maps navigation. **Track** shows the whole circuit, swaying gently; **#2** and **#3** ride behind that player's car, heading up like GPS, turning into corners as they come, with a navigation arrow on the road. Road, cars, and the chequered start/finish line all shrink into the distance. The whole field cruises round the lap (slower under yellow) and gaps glide to their new size after each lap. The view is remembered.
  - **Environment backdrop**: the windows now float in front of the track you're racing at, its photo softly out of focus, dimmed, and drifting slowly, graded for the time of day during the race. On the setup page it follows your track pick, and Random cycles through every track. The color glows and sparkles are gone; the streaks stay.
  - **Setup layout**: the title is a large left-aligned title above the players, with the build after the name, smaller and in a lighter shade, matching the release tag (**RaceSim 24** x26.1128.031801). About shows the name and build the same way, and the credits are now small. The players are two wide widgets lined up with the track picker, and Start Race sits under the globe.
  - **Race clock**, redone the Apple way: one centered hero (bigger LED digits), the time of day above with a sun or moon, the sun's path through the day underneath with where it is now (as in Apple Weather), and the race time in quiet text.
  - **Globe**: now a real planet, a satellite image of the Earth drawn with WebGL, with clear blue oceans, the sun glinting off the water, and a thin atmosphere, like the Earth in Apple Maps. Pins are white lights; the chosen track gets a red Apple Maps marker with a chequered flag. **Drag or scroll to spin it, pinch to zoom, hover a pin for its name, click a pin to pick that track.**
  - **Night circuit backdrop** (replaces the track photo and the streaks): the track you picked, seen at night from a drone like a long-exposure photo. It lies huge on a dark ground plane in perspective while the camera slowly circles it, and every car paints a trail of light round it: white headlights coming toward you, red tail lights going away, your two cars in red and blue, floodlights round the edge. On the dashboard the trails are the real race in order with the real gaps; they speed up during auto-play and slow under yellow, and the sky glow follows the time of day at the track. Random on the setup page moves through every circuit. Drawn on one canvas, no images.
  - **Menu trimmed**: the RaceSim 24 window now holds just Advance Lap x10 and Skip to Final Lap, then a gap, then Reset Race and About. Save, Load, and Export to CSV are gone. In About, the credits are just the names, and GitHub is a small round button with the GitHub logo beside Back.
  - **Safari fixes**: the weather card no longer shows square photo corners poking out past its rounded corners, which happened now and then in Safari when the photo's grading faded or the card grew on hover. The photo, its tint layers, and the rain are now clipped to the card's shape with a mask, and the card skips the glass blur its photo covers anyway. Pinch to zoom on the globe now works in Safari too, which sends a trackpad pinch as gesture events.
  - **Extreme weather that changes the race**: besides sun, cloud, and rain, each track gets the wild weather its climate allows: thunderstorms, downpours, typhoons (Suzuka, Tokyo, Singapore), hail, fog (Monza, the Nürburgring), snow and blizzards (Lofoten, the Nürburgring, Indianapolis), sandstorms (the desert tracks, Baku, Las Vegas), and heatwaves. About a quarter of races get one. Each kind slows every lap (each car loses a bit more or less, lap to lap, so the field shuffles), changes tire wear (snow and rain are gentle, heat and sand eat tires), and raises the crash chance: about 7 crashes in a sunny race, 13 or 14 in a typhoon or blizzard. Snow brings freezing temperatures, and a heatwave goes past the track's usual highs. The tire and fuel estimates and the auto-strategy planner account for it, the Brief tab shows the numbers, the race feed opens with a warning, and drivers have something to say about it on the radio. The new `backend/weather.py` holds the effects and the odds.
  - **The sky at the track, in the background**: the night circuit backdrop now follows the time of day and the weather, like the Apple Weather app. A blue sky with drifting clouds by day, golden at sunset, stars and the moon on a clear night, grey and heavy in a storm. By day the light trails shrink to motion blur and the floodlights go off; at night it's a long exposure again. Rain, snow, hail, blowing sand, heat shimmer, fog, and lightning bolts fall and blow across the whole screen, and fog and dust hide the far end of the track (on the 3D map too). The setup page shows the sky outside right now.
  - **Weather widget**: icons for every kind of weather, and the photo graded to match: orange in a sandstorm, burning in a heatwave, white in a blizzard. Snow, hail, sand, fog, and lightning play on the photo, not just rain.
  - **Profile pictures**: the two players start with different pictures (picking the same one on purpose still works), and nobody on the podium shares a picture by chance.
  - **One glass for every window**: the map, standings, log, brief, results, and clock no longer use a separate dark screen. Every window is the same glass, tinted for the time of day and the weather: slate by day, smoky at night, darker under storm clouds. It changes with the sky as the race runs into the evening.
  - **No flashing on reload**: the weather widget's photo stays hidden until it has loaded and its grading is on, then fades in once; the sky and glass take the race's time of day straight away instead of fading in from night. The track picker's tiles use small copies of the photos (250 KB for all 20 instead of 3 MB), and the browser keeps images for a week instead of checking each one on every load.
  - In About, An Vu reads in the about text's color, as the one developer still working on it.
  - **Race trace** (pit wall widget 1 of 8): a **Timing | Trace** switch on the center window flips the timing tower into the race history graph from a pit wall. Every car is measured against one steady pace (the leader's average lap so far), lap by lap, so the lines read top to bottom in race order: a pit stop is a sharp dip, the line climbs back through the stint, and a crash pulls the field together (amber line). The field is thin in team colors, your cars thick in red and blue with dots at their stops and tags with place and gap at the end; hover for any lap's positions. The server records the leader's time and every gap after each lap (`/api/race/trace`, with `?since=` for just the new laps). The choice is remembered.
  - **Sector times** (pit wall widget 2 of 8): every lap splits into three sectors, timed like F1: purple for the race's best in that sector, green for the car's own best, yellow otherwise. The timing tower has a Sectors column with three bars per car (hover for the times), and the pit wall shows your cars' three sector times in color and their last lap against their best (Δ, or PB when they just set it). Tires only get slower through a stint, so mid-stint sectors are mostly yellow; the colors light up on fresh tires after a stop. The server keeps each car's and the race's best sectors (`sectors`, `best_sectors` in `/api/race`).
  - **Tire diagram** (pit wall widget 3 of 8): the player cards show the car from above in your color, with four tires colored by temperature (blue cold, teal cool, green in the window, orange hot, red too hot) and filled like a battery by what's left of each. The corners that work hardest wear faster and run hotter: the right side on ovals, the fronts on road courses. Temperature follows the air, the push level, the weather (a heatwave cooks them, snow and rain keep them cold), wear, and fresh tires warming up over their first laps. Beside it: tire life and laps left, the average temperature, and fuel with laps left. The server now reports each car's laps on its current tires (`tire_age`).
  - **Pit window** (pit wall widget 4 of 8): each player card has a bar from now to the stop after next. The window for the next stop is shaded (grey until it opens, green while it's open, red when the tires or fuel are about to give out), with a white tick at the ideal lap and a tick at the stop after; "L21–41", "Now–41", or "Box now" beside it, and every planned stop on hover. The window opens at the earliest lap that needs no extra stop and closes when the tires or fuel run out; the ideal lap splits the rest of the race into even stints. The Pit button says what stopping right now would cost ("Pit · −3 places": the cars less than a stop behind would get by). The server works it out at the car's current push level (`pit_window` in `/api/race`). On short screens the player cards tighten up so both still fit.
  - **Location dot on the globe**: a locate button in the globe's corner, like Apple Maps, shows an Apple Maps-style blue dot at the device's location (once Safari is allowed to share it) and turns the globe to it; click the dot for how far you are from the chosen track ("You · 4,873 mi to Monza", miles or kilometers by your language). The location stays in the browser; it isn't sent anywhere. Once allowed, the dot comes back by itself next time.
  - **Bigger globe**: the globe now fills a larger space by default (what used to be fully zoomed in), and the layout makes room for it, so it never covers the track picker or Start Race. Pinching zooms it out and back.
  - **Race control and the safety car** (pit wall widget 5 of 8): a crash now brings out a safety car for 3 to 5 laps instead of halving every gap at once. Behind it the field closes up lap by lap (each gap shrinks to under half, down to 0.6 s), laps run about 9 s slower, tires barely wear, and a pit stop costs 24 s instead of 40, so it's the moment to stop. About 4 or 5 safety cars a sunny race, 13 in a typhoon. Race control's notices replace the race feed in the timing window's header, in the style of an F1 race control screen: SAFETY CAR DEPLOYED, INCIDENT · CAR 22 (MOSS) · SECTOR 2, SAFETY CAR IN THIS LAP, TRACK CLEAR · GREEN FLAG, plus track limits and incidents noted and then dropped (those are for show and never change the race). The flag chip shows SC, a safety car with flashing lights leads the field on the 3D map, the race trace shades safety car periods, the Log has a Control filter, the Brief counts safety cars, the Pit button's estimate knows a stop is cheaper behind the safety car, and drivers have something to say about it on the radio.
  - **Status bar** (pit wall widget 6 of 8): the timing window's header is now a monitor status bar: the lap, laps to go, the estimated finish time at the track (from the leader's average lap), the air and track temperature (the sun heats the track, cloud keeps it cooler), the wind, and the humidity, each with a small glyph. The window measures its own width and drops the least important items first when narrow, so it never wraps. Race-day weather now has wind and humidity to suit the conditions (a typhoon blows 45 to 80 mph, fog sits at 95 to 100% humidity). On short screens the player cards' pictures and names are a little smaller, to leave some room.
  - **Speed trace** (pit wall widget 7 of 8): when the 3D map follows #2 or #3, a strip along the bottom shows the lap's speed with the braking zones in red, where the car is on it, and its speed in big numbers like a GPS ("178 mph", or km/h outside the US and UK). The speeds come from the track's shape: each point's top speed from how tight the bend is, then passes round the lap that limit how hard a car speeds up and brakes, which gives every corner its braking zone. They run between each series' slowest corner and top speed (an F1 hairpin to 205 mph; ovals barely slow down), slower in bad weather and capped behind the safety car. The follow camera sits a little higher so the strip never covers the car.
  - **Weather that changes mid-race, with radar** (pit wall widget 8 of 8): about half the races now get a forecast of one to three changes, moving a step at a time the way weather does (sun clouds over, rain builds into a storm, fog lifts, rain turns to snow, a heatwave whips up a sandstorm), only to what the track's climate allows. Race control gives a heads-up ten laps ahead ("RAIN EXPECTED IN 10 LAPS", "CLEARING IN 10 LAPS"), then the racing effects switch over and the temperature, wind, and humidity follow. The weather widget has a second page, a radar like Apple Weather's: the track on a dark map with rain (or snow, sand, fog) drifting in from the west before a change and away after it, the headline ("Rain in ~12 laps", "Clearing in ~7 laps"), and a forecast strip every ten laps like the hourly forecast. Click the widget to flip pages; it turns to the radar by itself when a change is near and back once it has passed. Changes are smooth: the falling weather fades out and the new one in, clouds keep their shapes and fade in and out as the sky fills or clears, fog rolls in on the 3D map, and the sky, the glass, and the photo ease over. The server sends what's still to come (`forecast` in `/api/race`).
  - **Globe zooms in**: it starts at its full size and pinching now grows it (up to half again), behind the track picker's glass like a floating volume, with the location ornament, Start Race, and the locate button staying on top.
  - **Your place by name**: the blue dot's label names the nearest town or city ("Omaha, Nebraska · 4,873 mi to Monza") instead of "You". It's looked up in the browser from a list of about 5,000 places of 30,000 people or more (public domain, from Natural Earth, in `frontend/static/data/places.json`, loaded only when you press locate), so the location still never leaves the browser.
  - **Player cards**: the car number big, and the name stacked beside it, first name small over the last name big, the pair as tall as the number. A long last name shrinks to fit instead of scrolling.
  - **Timing header**: race control keeps a capped width and scrolls a long notice within it, and the status bar shows only the items that fit beside it (measured each lap), so they never overlap.
  - **Race log**: the All / Mine / Control filter sits on its own row under the title, inside the window.
  - **Timing tower**: rows never wrap onto two lines; a long driver name ends in "…" (hover for the whole name). Long names used to push the dashboard taller than a 1280 × 800 screen.
  - The Random track tile says "Anywhere".
  - **Radar, redone after Apple Weather**: the map under it is the real satellite Earth around the track (the globe's picture), darkened and muted. The weather is soft, patchy cells in radar colors, heavier toward the middle: green through yellow, orange, and red to purple for rain, blue-white for snow, tan for sand, grey for fog. The track is a pin with its temperature in a bubble, under a "Precipitation" header. Clearing weather stays over the track until its back edge crosses it on the lap it clears, then drifts off east and fades.
  - **Race log**: the All / Mine / Control filter spreads its three options evenly across the window.
  - **Cars move with the race**: on the 3D map and in the backdrop, the field waits on the grid before the first lap (two by two, pole just behind the line), drives while laps are being run, and glides to a stop when the race is paused. The speed readout runs down to 0 with it, and in the backdrop the trails of light shrink to just the cars' lights.
  - Race control notes incidents about half as often, and only between cars within 0.15 s of each other.
  - **Winner's words, nearly ten times as many** (21 to 198). A section of real ones from real racers, or close to it: Webber's "Not bad for a number two driver", Bottas's "To whom it may concern", Kimi, Senna, Andretti, Earnhardt, Sainz singing Smooth Operator, Ricciardo's shoey, plus Ricky Bobby, Ford v Ferrari, and Clarkson. Over a hundred new unhinged ones. Lines that fit the race come up a little over half the time when they apply: a photo finish (under 0.3 s), a runaway (3 s or more), a pass on the last lap, a finish behind the safety car, a night finish, and rain, storms, snow, fog, sand, or heat. A line isn't used again until 80 other races have gone by.
  - **RS24**: releases are now named `rs24x26.MMDD.HHMM.SS`, and the build after the title follows (`x26.1128.0604.53`). Then the simulator itself: it is RS24 everywhere now (the setup title, About, page titles, the README). The GitHub repo is still `racesim24`.
  - **Race brief**: the plan sits on two lines, when the next stop is and how many are left ("Stop in ~22 laps" over "4 more stops"), and other rows wrap only between their parts, so a name or a number is never split across lines on a narrow screen.
  - **Sandstorm on the wind map**: a sandstorm on the radar page now shows the way Apple Weather's wind map does. Specks of wind stream across the map from the west, leaving fading trails along a gently curling flow, faster in stronger wind and much faster (and sand-colored) inside the dust. The dust itself blows out in long plumes, pale sand to amber to rust. The header reads Wind with its glyph, and the pin shows the wind speed instead of the temperature. Fog's map is titled Visibility, rain and snow stay on Precipitation, and weather that lasts the race reads "Sandstorm to the flag" so the headline fits on one line.
  - **Player names from car culture**: on top of the 50 racing legends, 170 names from the world of cars: Fast & Furious, Cars, Talladega Nights, Days of Thunder, Mad Max, Bullitt, The Italian Job, Wacky Races, Top Gear, the people who built the cars (Ferrari, Lamborghini, Shelby, McLaren, Pagani), drifters and rally drivers, car manga (Initial D, Wangan Midnight, MF Ghost), and racing titles (Gran Turismo, Need for Speed, F-Zero, Mario Kart, GTA), plus Left 4 Dead. That's 202 first names and 174 last names, any of which can pair up, so a player might be Takumi Toretto or Penelope Shelby. An earlier version of the list also had anime heroes, film characters, and characters from other media with nothing to do with cars; those are gone.
  - **Title**: the setup page's title is just RS24 now. Point at it and the build eases out beside it, coming into focus as it goes (`x26.1128.1921.57`); move away and it eases back. It stays while the pointer is on the build itself, so it can be read and selected. (At first it took a click.) About still shows the build.
  - **Team radio, three times the dialogue**: about 1,500 lines now, up from about 490 (1,054 single lines and 184 back-and-forths). Over a race nothing is said twice until every line that fits has had its turn, and nothing more than twice. Before, about half of a race's 480 messages were repeats, and one line could come up 17 times; now a race has 2 to 45 repeats and about 400 lines you haven't heard yet.
  - **Radio that fits the weather**: every kind of weather has its own lines (a typhoon gets wind and flying umbrellas, hail gets golf balls, a blizzard gets whiteouts), where storms used to share one short list. Drivers react when race control gives the ten-lap heads-up ("That sky's the color of a bruise") and on the lap the weather turns or clears, and a player's engineer calls it in ("Radar shows a typhoon on the way. Ten laps."). Sun, cloud, wind, and the sunset get the odd remark too.
  - **More to react to**: the restart after a safety car, tires on their last legs, a lonely lead, running last, and the place itself: five lines for each of the 20 tracks (Eau Rouge flat, the tunnel at Monaco, the hot dogs at Martinsville, the kangaroo at the Outback Thunderdome). Many more lines for crashes, pit stops, lead changes, overtakes, battles, beef, and plain chatter (160 lines of that). In wild weather only the lap's biggest faller and biggest climber get a call, not every car that moved.
  - **Weather falls evenly across the screen**: rain, hail, and snow are blown sideways as they fall, but new drops only started along the top edge, so the wind left the lower left of the screen thin (in a typhoon, empty most of the way across), and a blizzard, which only started at the left edge, left the upper right empty. Now they come in over the top and the left edge, as much over each as the wind carries across.
  - **Clear glass**: every window, the lap toolbar, and the tab bar are clear now, not frosted. The glass softens the scene behind only as much as the words on it need (about a third of the old blur), so the track and the trails of light keep their shape through it. The edge is the same thin rim of light as before. (Two passes at an Apple-style liquid glass came first and were taken back: one put shiny rims on the buttons and switches, the other put light and shade inside the windows' edges. What stayed is the clear blur.) People who ask their system for less transparency get the old frosted blur.
  - **Play / Log / Brief** is the same switch as the log's All / Mine / Control: a recessed track, evenly split, with the chosen one lit. It was a taller glass bar of its own.
  - **Room between the buttons**: neighbouring buttons sit 12px apart everywhere, twice what the lap toolbar had. That is a 16-point gap around a 44-point button, at the size of these buttons. The toolbar's two arrows are circles, as icon buttons are there, and the toolbar has a little more glass around its edge.
  - **The RS24 menu's buttons are one width**, filling the window like the Pit buttons do. Each one used to be as wide as its own words, in a ragged centred stack.
  - Fixed: a browser window between 861 and 883 pixels tall scrolled by a few pixels. The roomier layout needs 884.
  - **Night tracks race at night**: Shuto Night Run, Marina Bay, and the Las Vegas Strip start at 21:00, 22:00, or 23:00, so the whole race is in the dark and the late ones run past midnight. They used to draw from the same start times as every other track, so a Night Run could begin at 11 in the morning.
  - **Race modes, as a first draft**: the home screen has a switch beside the title with Sandbox, NASCAR, Formula 1, and Endurance. Picking one lights the tracks that kind of racing goes to (the rest can't be picked, and Random stays among them) and puts a line in the track picker saying what kind of race it is. Sandbox has every track. The race itself is the same in all four for now.
  - **The AI drivers are real**: the 14 AI cars have always run on 14 real 2024 NASCAR Cup drivers' numbers, and now they race under those drivers' names: Hamlin in the 11, Larson in the 5, Elliott in the 9, and the rest. The mixed names are for the two players only. Race control writes Martin Truex Jr. as TRUEX.
  - **The Log tab is called Radio**: Play / Radio / Brief. Everything in it is a radio channel (everyone, your team, race control), so the name says what's there. Its filter reads All / Team / Control; Team was Mine.
  - **Battle**: a new widget on the left. For each of your two cars it names the car right ahead and the car right behind, the gap to each, and where that gap is going: catching (and in how many laps), dropping back, closing on you (and in how many laps), pulling away, or holding. It judges that from the last five laps, and says Safety car while the field is bunched up.
  - **The RS24 menu is the Battle card's second screen**: click the card to flip between the two, like the weather card, with the same two dots. Battle shows first.
  - **Readouts**: a short card between the clock and Battle with three figures off the timing stand. Pit loss is what a stop costs right now, and turns green when the safety car makes it cheaper (24s, not 40). Wind is the speed with an arrow for the way it blows; each race's weather now has a wind direction. Grip is how much of a dry track's grip the surface has, yellow below 90% and red below 60%.
  - **The whole team is on the radio**: besides the engineer, each of your cars has a crew chief, a spotter, a strategist, and a team boss, each with a tag of their own in the Radio tab (Crew, Spot, Strat, Boss). They talk about what is really happening to that car: the pit window opening, the lap to stop, tires and fuel nearly gone, the car you're catching and the one catching you (with the gap and the laps), a cheap stop under the safety car, the track losing grip, taking the lead, gaining or losing a pile of places, a crash, half distance, and five laps to go. 109 new lines, with two new moods, happy and sad. A lap can carry a little more radio than before.
  - **Odd things happen**: about three times a race, race control notes something strange and a driver has a word about it. There are 22, most of them things that have really happened at a race: a lizard on the track in Singapore, a loose drain cover on a street circuit, a jet dryer fire at Daytona, a pothole on an oval, a kangaroo in the outback, a beach ball, a streaker. Ones that belong to the track come up more often. They never change the race.
  - **Track and Feed**: the left column has two tabs under it, like Play / Radio / Brief on the right. Track is the widgets. Feed is new: a commentary booth and the internet reacting to the race. The booth has eleven voices: Murray Waltrip calling it, Joe Rogan, an ex-driver, a pit reporter, a stats voice, and guests (Snoop Dogg, Shaq, Charles Barkley, Stephen A. Smith, Pat McAfee, Gordon Ramsay); nobody speaks twice running and they share the microphone. Online there are 50 accounts: celebrities, brands, and a made-up world around the track (the timing tower, a weather channel, the track PA, a local radio station, a betting app, a hot dog stand, a marshal's post, a tailgate, a driver's mom). Posts quote the race's real numbers: the gap at the front, the fastest lap, the temperature, the wind, the grip. Accounts reply to each other, and a driver the post names sometimes answers from the car. A small counter beside the title counts everything in the feed, live. 253 lines of commentary, 267 posts, 73 replies.
  - **Before the green flag**: the Feed opens with a few posts building the race up (the laps, the weather, who's on pole, the two newcomers), and the Radio tab with four calls from the grid: two drivers, and each player's crew chief, strategist, or spotter. They're marked Pre.
  - **Race length follows the mode**: NASCAR and Formula 1 run the real race's lap count at the track (200 at Daytona, 500 at Bristol, 78 at Monaco, 53 at Monza) or, where there is no real race, the distance: 400 miles, or the first lap past 305 km. Sandbox runs 60 laps anywhere, or 30, 100, or the old 267, picked in Settings. The home screen shows the laps and the length of a lap for the track you've picked. Every track now has its real lap length. Endurance still runs to Sandbox's length.
  - **Settings**: a gear at the end of the mode switch, a round button with a symbol and no word. It puts a Settings card in the track picker's place, with Auto-pit and Auto-strategy, so they can be set before the race; they're the same switches as the two buttons in the lap toolbar.
  - **Formula 1 drivers**: Formula 1 mode races the top fourteen of the 2024 championship under their own names and numbers (Verstappen in the 1, Hamilton in the 44, Leclerc in the 16). Sandbox and Endurance draw their fourteen from both series, so Hamilton can race Larson. NASCAR keeps the Cup drivers. Their pace, passing, and defending come from their real 2024 results: average grid position, average places gained on Sunday, and average finish.
  - **Driver profiles**: all 28 real drivers have a profile from their 2024 season, gathered from the Jolpica F1 API (every Grand Prix result) and NASCAR's public data feeds (all 36 points races, with the loop data). Each has the team, where they're from, when they were born, wins, poles, average start and finish, and where they ended the season; Cup drivers also have top fives, laps led, passes, quality passes, driver rating, and crew chief, and Formula 1 drivers podiums, points, and fastest laps. Pointing at a name in the standings shows the headline. The booth and the Feed quote the leader's real season. `tools/build_driver_profiles.py` rebuilds it all.
  - **Players are drivers too**: on the home screen each player is dealt a car number, a name, an age, and a country, shown beside Player 1 and Player 2; the shuffle button deals all four again, and the number and the age can be clicked and typed over like the name (the flag, clicked, deals another country). The number is any from 0 to 99 that no real driver has, the age 18 to 45, and the country any that has a flag emoji (about 250). The players' cars were always #2 and #3 before. On the pit wall the flag and age sit under the car number, every driver in the standings has their flag (the real ones their own; hidden when the window is too narrow for the longest names), and pointing at a name gives the age.
  - With Settings open, the gear is the lit one in the mode switch, not the mode behind it.
  - **A finished board worth finishing for**: one board. Its title says who won ("You win at Monza, Lara Hunt!" when it's one of the players), the podium stays on the left, and the right side has four tabs: Results, Feed, Stats, and Leaderboard. Feed opens with 7 to 9 things said after the flag (the booth's verdict, the team boss to each player about where they finished against where they started, the driver who came second on the radio, the internet) and stays live: every few seconds another post, answer, or line from the booth comes in, each said once, about 170 more over a quarter of an hour; a dot on the tab says something new is there. Stats is the race in six numbers that stay put (winning margin, lead changes, fastest lap, most places gained, crashes, safety cars), and under them, scrolling, the awards and a table of every driver: grid place, places gained or lost, laps led, stops, best lap. The awards are worked out from the race: Driver of the Day, Hard Charger, Lap Leader, Fastest Lap, The Closer, Easy on the Car, Rookie of the Race, and three nobody wants (Wrong Way, Body Shop's Favorite, Wooden Spoon). Fireworks and confetti go on behind the board's glass for as long as it is open, whatever the weather was, in waves: quiet spells, build-ups, and now and then a volley with a fresh shower of paper; the rockets come in all sizes.
  - **Leaderboard**: the board's fourth tab. Every finished race is added to a record on your machine, and the leaderboard ranks every AI driver over all of them by points a race (25 for a win, 18, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1 down to twelfth), with races, wins, podiums, average finish, and points in all. The best of those averages is the number to beat: it's named above the table, and what each player scored in the race just run is set in among the drivers where it would rank. Beside each rank is how it moved in the last race: up in green, down in red, or new. Players have no line of their own; their names change every race.
  - **Export data**, beside New Race: the results as CSV (place, car, driver, country, age, gap, total time, stops, best lap), or the race written up as Markdown with its numbers and what was said.
  - **Guests from the films**: Dominic Toretto, Brian O'Conner, Han Lue, Lightning McQueen, Ricky Bobby, Cole Trickle, and Takumi Fujiwara each have a car number, a team, a home, and ratings of their own. In about four Sandbox races in ten, one or two of them take a seat in the field. NASCAR and Formula 1 keep to their real drivers.
  - **Real lap times**: every track has its real race lap, and the cars of each mode run it at their own pace: a Formula 1 car laps Monza in about 1:23 and Spa in about 1:48, a Cup car laps Bristol in about 15.6 seconds and Daytona in 47.5, a stock car is a third slower round a road course and a Formula 1 car a fifth quicker round an oval. Lap times, gaps, sectors, the race total, the trace, pit loss, and what the Feed and the finished board quote are all in those seconds, and laps past a minute read as minutes (1:23.412, a race as 1:23:14.7). The race underneath is the same: it runs on its own clock and every time shown is that clock scaled to the track.
  - **The Feed has a lot more to say**: 546 new lines and 26 new voices. Justin Bieber, Post Malone and Brad Pitt went from about ten lines each to about sixty, Matthew McConaughey and Arnold Schwarzenegger to about fifty, and every race moment has more (the start, lead changes, crashes, the safety car, stops, battles, every kind of weather, the night, the closing laps, the finish, and after the flag). New: DJ Khaled, Travis Scott, Taylor Swift, Rihanna, The Weeknd, Bad Bunny, Cristiano Ronaldo, LeBron James, Tom Brady, Usain Bolt, Tony Hawk, Will Ferrell, Owen Wilson, Adam Sandler, Samuel L. Jackson, Jason Statham, Jack Black, Timothée Chalamet, Ludacris, Kendrick Lamar, Tyler, the Creator, Billie Eilish, Ed Sheeran, Dolly Parton, and Martha Stewart. The posts during a race went from 309 to 764.
  - The Timing Tower's safety car and penalty posts quote this track's real pit loss and penalty, not the old 40, 24, and 80 seconds.
  - The Feed's everyday posts wait until lap 2, so nothing says "1 laps".
  - **Formula 1 rules**: soft, medium, and hard tires. The soft is about half a second a lap quicker than the medium at Monza and lasts about two thirds as long; the hard is slower and lasts half as long again. A switch beside each Pit button picks the next set (Auto lets the team choose), and on the grid it picks the set you start on. There's no refuelling: the car carries its whole race's fuel, so the fuel readout says "to the flag" and never pauses the race for low fuel. A dry race needs two different compounds; a car that runs one only gets a penalty at the flag, the size of a forced stop's (44 seconds), and the strategist reminds you in the last quarter of the race. The tire figure carries the compound's colored letter, the standings show it beside each car's tire life, and the Brief lists the compounds run. The AI teams split their starts and stop for what reaches the flag; in simulated races none of them broke the rule.
  - **Pit stops cost what they do in each series**: about 22 seconds in Formula 1, 36 in a Cup race, 65 in an endurance race, 30 in Sandbox, and less behind the safety car. Tires and fuel go by distance in NASCAR and Endurance: a Cup car runs about 34 laps on a tank at Daytona and 160 at Bristol. Behind a safety car, an AI car takes the cheap stop if what's on the car wouldn't reach the flag anyway.
  - **NASCAR stages**: the race runs in three stages (65, 130, and 200 laps at Daytona; 125, 250, and 500 at Bristol). The first two end with a three-lap caution, race control names the stage winner, and the top ten score stage points, 10 down to 1. The booth and the internet talk about it, your strategist tells you where you finished the stage, and the Brief shows the stage you're in and your stage points.
  - **Endurance runs six hours**: the laps that fit in six hours at the track (171 at Spa, 455 at Daytona), starting between 2:30 and 4:30 in the afternoon so the race ends after dark. A stop is fuel, tires, and a driver change; the Brief shows how long the driver in each player's car has been in it. There are no separate classes of car yet.
  - **Stats by series** on the finished board: a Tires column in Formula 1 (the compounds each car ran) and a Stage points column in NASCAR.
  - **Leaderboard on the home screen**: a trophy beside the gear puts the leaderboard in the track picker's place, with the number to beat and how many races it covers.
  - The track map's tabs name the players: `#2 Senna` and `#3 Hunt`, not just the numbers.
  - The Feed before the green flag talks about the day (the town, the sky, the local time, the humidity, the high and the low) and rarely the race length: at most one line in a dozen quotes the laps.
  - **The race clock on everything said**: each post in the Feed, each radio message, and each race control notice has a time on the race's own clock, real seconds from the green flag (the build-up before it is timed in the 25 minutes before the start). They read like a social feed: now, 40s ago, 12m ago, 1h 5m ago, and keep counting as the race goes on. Point at one for the local time at the track and the weather when it was said ("3:42 pm · at Monza · Rain, 64°"). In the Radio tab the time sits under the lap number; a narrow Feed shows "12m" for "12m ago". On the finished board the newest reaction is "now", and the rest grow older as more come in.
  - **Long names scroll like Apple Music**, instead of ending in "…": the map's player tabs, the standings, the Feed's names and handles, Battle, the Brief, the awards, the winner's line, and both leaderboards. A name that fits stays still.
  - The Feed adds new posts at the top instead of redrawing the whole list every lap, so a scrolling name keeps scrolling and only new posts slide in; a standings row is left alone while its car hasn't changed.
  - **Driver cards**: click a driver's name almost anywhere (standings, results, both leaderboards, the awards, the podium, Battle, the Brief, a player's own name on the Play card) for their card: a portrait, the number, name, flag and country, age and team, and two records side by side. A real driver's is their real 2024 season (Formula 1: championship place, points, wins, podiums, poles, starts, average start and finish, fastest laps, retirements; Cup: place, wins, top fives and tens, poles, laps led, average start and finish, driver rating) next to their record in RS24 (races, wins, podiums, average and best finish, points a race, leaderboard rank, laps led, fastest laps, places gained, the last five finishes). The film drivers' real side is what they did on screen: Lightning McQueen's Piston Cups, Cole Trickle's Daytona 500, Takumi Fujiwara's AE86 down Mount Akina. The page behind blurs and dims while a card is open.
  - **Portraits of all 28 real drivers**, from Wikimedia Commons: each photo's author and licence (CC BY-SA, CC BY, CC0, or the UK's Open Government Licence) is on the card, linked to its source. `tools/fetch_driver_portraits.py` fetches them again; it takes only photos that are on Commons, so only freely licensed ones.
  - **Players have a record and a team**: a player's finishes are kept under their name (apart from the drivers' leaderboard), so a name raced again carries its record on. The setup screen deals each player a team made up from racing talk (Undercut Motorsport, Late Brake Garage), shuffled with the rest and typed over like the name; a long one scrolls. The Card button beside it shows the player's card before the race.
  - **All-time awards on the leaderboard**, like a race's on the Stats tab: All-time MVP, Winningest, Podium Machine, Mr. Consistent, Iron Man, In Form and Ice Cold (the last three finishes), Lap Leader, Fastest Hands and Hard Charger (from now on each race also records laps led, the fastest lap and places gained), Still Waiting (most races without a win), Series War (Cup drivers against Formula 1 drivers, points a race), and Climber. Rates and averages count drivers with three races or more.
  - **Fights in the Feed**: now and then (about one post in five) a post starts an argument in the replies, three to five comments: somebody calls it a bad take, the poster hits back, somebody piles in (sometimes the driver the post named), and someone gets the last word. Rated R, about the race. On the finished board a fight arrives live, a comment every few seconds, under the post that started it.
  - **Red dots on the Feed and Radio tabs** blink when something new comes in while you're looking elsewhere, like the finished board's Feed tab. For the Radio only what's about your cars and race control's notices count.
  - **The Play card's header** is the picture, the name, then the number (no "#", no age or flag).
  - On the home screen, Settings and the leaderboard take the players' place too: the players step out of the way and the card grows into their space.
  - Award details wrap instead of ending in "…".
  - **The driver card, redesigned** after a trading card and Apple's profile pages: the face in a circle with a soft ring, the car number big and faint behind it, the name centered, country and age, and pills for the number, the team and the series. A segmented switch, pinned while the card scrolls, flips between the real record and RS24; each side has its four main figures as big tiles, the rest as a list, and an **Activity** feed under them, grouped by year, every moment like a post with its symbol and its date.
  - **Real careers**: 673 moments for the 28 real drivers. Formula 1 (Jolpica F1 API): the debut, each move to a new team, the first podium and pole, every win with where it started from, and every season's end; Hamilton's runs to 127 moments, from Melbourne 2007. NASCAR (its public feeds, back to 2015, each race's own results where the season's list leaves the winner out): every win, the first pole, and each title, with each driver's Cup debut and first win from their Wikipedia infobox for the years before.
  - **RS24 activity**: every race finished now records, for each driver and player, when, where, the mode and the laps, and the place, laps led, fastest lap and places gained; the card shows them newest first ("Won at Monza", "P3 at Daytona · led 45"), with "12m ago" or the date.
  - **The film drivers' side** is a feed of their films: McQueen's Piston Cups, Cole Trickle's Daytona 500, Takumi's Project D.
  - **Round portraits**, centered on the face, with the wider photos zoomed in. The film drivers have pictures too: the actor who played them (Vin Diesel, Paul Walker, Sung Kang, Will Ferrell, Tom Cruise), or the car for the animated ones (a Lightning McQueen at Sonoma, an Initial D AE86). The photo credit is no longer printed on the card: it's in the photo's hover text and in a Photo credits list in the README.
  - **Drivers tab** on the home screen, a third button beside the trophy and the gear: everyone's card, small, in groups (Players, Formula 1, NASCAR Cup Series, From the films), the two players being set up first; click one for the full card. A player's picture is now kept with their record.
  - On the setup screen the Card button is gone (the Drivers tab has the cards), and "Team" sits on the same line as the team's name.
  - **The film drivers look like they did on screen**: each actor's photo is now one from around the time of the film (Tom Cruise in 1989 for Days of Thunder, Will Ferrell at the UK premiere of Talladega Nights in 2006, Vin Diesel in 2005, Paul Walker in 2006, Sung Kang in 2007); pointing at the photo says who and when.
  - The Drivers tab's heading just says how many drivers there are.
  - **Changes show up straight away**: the server told browsers to keep its files for a week, so Safari could hold on to an old stylesheet, script or photo. The pages now ask for each one at an address with the file's date in it, so a changed file is a new address.
  - **The film drivers are the characters themselves**: Vin Diesel as Dom, Paul Walker as Brian and Sung Kang as Han from the films, Lightning McQueen's Cars art, Takumi's anime face from Initial D, and Ricky Bobby and Cole Trickle from their films' posters, each cropped to the face and credited to its studio. (The actors' event photos they replace are gone.)
  - **Pictures of your own**: any driver's card can use a picture from `data/portraits/` (named like `takumi-fujiwara.jpg`) instead; that folder isn't in the repository, so it stays on your machine.
  - **The player card on the home screen is a registration card**: the picture; the car number big in the player's colour (in place of "Player 1"), with the flag and the country's name under it; the name with the age in its own box at the right; the team in a box under them, like the name. One shuffle button, top right, deals the whole card again: a new picture (never the other player's), number, country, name, age and team.
  - **The registration card, done properly**: the car number in one colour and weight (no grey "#" beside coloured digits), sized to its digits; the player's colour as a ring around the picture; picture, number and country, and the shuffle on one centre line; and Name, Age and Team as rows in one grouped platter, grey labels lined up on the left, values after them, hairlines between rows. The card is 40px shorter.
  - The Feed's celebrities lean toward racing: Dale Earnhardt Jr., Danica Patrick, Guenther Steiner, Pitbull, Matthew McConaughey, Brad Pitt, and Patrick Dempsey joined, and from further afield Justin Bieber, Leo Messi, and Johnny Depp; Elon Musk, Michael Jordan, Kevin Hart, and Ryan Reynolds are out.
  - On short windows the left column tightens its gaps so it stays no taller than the middle one.
  - **Glass is itself from the first frame**: opening the dashboard, the windows showed with no blur at all for most of a second and then gained it. The three columns faded in, and glass inside something that is fading can't blur what's behind it; the blur only appeared when the fade ended. The columns now swing and slide into place without fading, and so does the pause prompt.
  - **Layout fixes found while taking screenshots**:
    - Race control's notice keeps its own width and the status bar beside it gives way. The two used to share the squeeze, so even "TRACK CLEAR" ended up scrolling.
    - In Safari the page was a few pixels too tall to fit at window heights from about 875 to 975 (1440 × 900 among them) and could be scrolled. The car number badge came out 2px taller there than in Chrome, which made each of the 16 timing rows half a pixel taller. Badge and rows have set heights now.
    - Results page: the window has a set width. It used to be only as wide as its longest line of text, so with short names the table cut every driver to "Lara …". In Safari the table's columns no longer spread out evenly; the names get the spare room, as on the dashboard.
    - The radar's headline wraps into two even lines on a narrow widget ("Thunderstorm / in ~10 laps") instead of leaving one word over.
  - **`rs24x26.1129.0818.19`**:
    - **Two saved players**: the home screen opens with the same two every time, each with a record of their own that follows them through a change of name, a hometown, and a 🏎️ profile picture. Anything changed on a card is saved to that player. The shuffle deals someone new for one race only, and that race isn't recorded.
    - **One driver card everywhere**: the leaderboard opens a driver in its own glass with "‹ Leaderboard" to go back, like the Drivers tab; the race and finished screens open the same card over the page, its back button naming where it came from.
    - **The card's tabs are RS24, Ratings and Career.** Ratings shows the three numbers the simulator races a driver with (pace, passing, defending): a score out of 99, where it sits in the field (a hairline for every driver), the engine's own numbers in seconds with which way is better, and how a race is decided. The left side draws them as one radar against the field's average. Career is a real driver's career with their 2024 season, or a film driver's films.
    - **Film drivers** have proper careers on screen: Dom's fifteen moments across nine films, Brian's ten-second car, McQueen's three-way tie, the run to the line at Talladega. Sonny Hayes (F1, 2025) joins as #7, so Han Lue is now #13, for the 13B rotary in his RX-7.
    - **Look back at a race**: the ‹ and › arrows step through every lap, from the grid to now ("Replay" while you're on an earlier one). After the flag, **‹ Pit Wall** on the finished screen opens the race as it ended; **Export** is a menu (Spreadsheet, Race Report); **New Race** starts the next one.
    - **The feed knows the weather and the clock**: race control's forecast, with the minutes until it arrives; the golden hour, sunset, midnight and sunrise at the track; a big city where it's the middle of the night; and the leader's hometown time. Every track has its time zone. Pirelli replaced Duolingo, and Kendrick Lamar's lines are gone.
    - **The globe** in the Drivers tab shows how many countries the drivers come from, and a pin's label gives the last name with the hometown under it. Each group says how many drivers are in it.
    - **The leaderboard** ranks a driver with fewer than three races below everyone with three or more, so a couple of lucky races can't put anyone on top; Dominic Toretto is toned down.
    - The modes run Sandbox, Formula 1, Endurance, NASCAR.
    - **Fixed**: the Formula 1 defending ratings pointed the wrong way (the best finishers defended worst); the reactions after the flag could stop and start again.
    - **README**: shorter, and RS24 is called what it is, a race strategy simulator.
  - **`rs24x26.1129.0854.59`**:
    - **NASCAR data pipeline**: `tools/collect_nascar.py` pulls every 2025 and 2026 Cup points race from NASCAR's data feeds (results, loop data, every lap, every pit stop); `tools/clean_nascar.py` turns them into `datasets/nascar/` (races, results, laps with tire age and traffic, pit stops, drivers), committed so the ratings can be rebuilt if the feeds go away. Sources and cleaning rules are in `docs/DATA.md`.
    - **Ratings from the data**: `tools/derive_nascar.py` fits each race's pace (tire age, traffic and race progress taken out), splits it into team pace and the driver's gap to his teammates, tunes the shrinkage inside 2025, rates road courses separately, and measures passing and defending from lap-to-lap position changes, adjusted for pace and running position. The method is in `docs/RATINGS.md`.
    - **Calibration and backtest**: `tools/calibrate_nascar.py` compares the engine with real races (cautions, pit loss, tire wear, traffic, passing); `tools/backtest_nascar.py` runs real races in the engine against three baselines. On ovals the simulator beats the starting grid and the season average.
    - Clicking the tab you're already on (Drivers, Leaderboard) goes back to its list instead of closing it.
    - The car number on the home screen's player card sits on the Team row's line.
  - **`rs24x26.1129.1827.13`**:
    - **NASCAR options round on 2025**: `tools/engine_options.py` adds engine options measured from 2025 (wrecks that retire cars, real caution lengths, measured traffic, lap-to-lap noise by track type, a balanced push ladder, a push risk term, rolling road ratings); `tools/options_nascar.py` scores each against the season's real numbers first (position changes, laps under caution, cautions, retirements by cause, finish spread), then on rank order against the engine and the regression, with a strategy test for push. Results are in `docs/RATINGS.md` and `datasets/nascar/options_2025.json`.
    - **Cautions and retirements in the data**: `datasets/nascar/cautions.csv` lists every caution with its laps, cause and cars; retirements are split into crash and mechanical; 2024 joins as the season the 2025 ratings come from. The clean step rebuilds byte for byte.
    - **Backtest scoring**: the regression gets chances from its own residual spread, top five is scored by log loss, every score is reported for the covered drivers and for all, and shrinkage is fixed at k = 20 in every season. A race's pace fit needs 20 cars.
    - **Track cards**: a pin on the Leaderboard tab's globe opens its track: the photo, the outline with the start line, and two tabs. RS24 has the races run there, the winners, and the saved players' record; Real life has every NASCAR Cup winner since 2015 and every Formula 1 winner, from NASCAR's feeds and the Jolpica F1 API (`tools/build_track_history.py`). A winner opens their driver card.
    - The race page's lap controls read ‹ Results › after the flag.
    - The Settings globe shows only the studio's blue dot.
  - **`rs24x26.1129.1918.11`**:
    - **NASCAR mode races the 2026 Cup season**: 14 of the 38 regulars of 2026 on their 2026 ratings, form on the day as measured, a grid set by qualifying, the tires losing 2026's measured pace, and the engine options chosen on 2025 at 2026's rates (`backend/cup.py`, `backend/cup_2026.json`, built by `tools/build_cup_model.py`).
    - **Retirements**: a car caught in a wreck or with a mechanical failure is out of the race. It's classified at the back with OUT and the lap it went out on, race control says so, and a player whose car is out can't pit it or change its push level.
    - **Drive as a real driver**: in NASCAR each player's car is the middle of the 2026 field, or a real driver's, picked under Drive as on the setup card (that driver sits the race out).
    - **25 new driver cards**: the rest of the 2026 roster, with their 2026 season from the data, a photo from Wikimedia Commons (credited on the card) and a hometown on the globe.
    - **Ratings tab for Cup drivers**: pace scored across the 2026 roster, and passing and defending as the time they're worth within a second of the car ahead.
    - **The last options round and the 2026 run**: passing and defending as time within a second (kept), lap-to-lap noise with no lag (dropped), the balanced push ladder (kept) and a timing-rule strategy test, all at 600 runs on 2025 (`tools/final_nascar.py`); then 2026 run once. Results and known limits are in `docs/RATINGS.md`, sections 12 and 13; the README says plainly where the simulator wins, ties and loses.
    - The roadmap and TODO list moved out of the repository.
  - **`rs24x26.1129.1951.07`**:
    - **Formula 1 data, 2021 to 2026**: `tools/collect_f1.py` takes the Jolpica F1 database dump (hash-checked), Jolpica's API for the races newer than it, and OpenF1's race control and tire stints from 2023; `tools/clean_f1.py` turns them into `datasets/f1/` (races, results with the real starting grid, qualifying, every lap, pit stops, drivers). 135 Grands Prix, 126 usable; sprints are left out.
    - **Safety cars, virtual safety cars and red flags**: from race control where it exists (2023 on), from the lap times before that, with the two checked against each other; wet laps from the tire compounds (2023 on). The method, the check and what's missing are in `docs/F1_DATA.md`.
  - **`rs24x26.1129.2006.20`**:
    - **Formula 1 ratings, rolling**: `tools/derive_f1.py` fits each race's pace and builds team pace (this season's races before, with last season's as a prior), the driver's gap to his teammates and the one-lap qualifying gap (recency weighted, tuned on 2025), tire saving, passing and defending, with each one's reliability and its correlation with pace. Qualifying is stable and more than pace; tire saving, passing and defending aren't stable enough to rate.
    - **The Formula 1 backtest on 2025**: `tools/backtest_f1.py` runs every 2025 Grand Prix 600 times, each from the races before it, with safety cars, virtual safety cars and retirements at rolled-forward rates (`backend/f1sim.py`). The simulator beats the season average and pace alone and trails the grid and a regression; the results and the calibration are in `docs/F1_RATINGS.md`.
  - **`rs24x26.1129.2016.02`**:
    - **Formula 1 traffic, one attempt**: the costs of running close to another car, fitted on the races through 2025, raced in place of the engine's dirty air; rank correlation fell 2.1 SE and passing went up, so it was dropped.
    - **Two more candidates for the card**: Starts (places gained on lap 1 against the grid slot) is borderline and Consistency isn't stable; the F1 cards show Pace and Qualifying.
  - **`rs24x26.1129.2232.30`**:
    - **Formula 1 mode races 2026**: 14 of the 22 drivers from the last Grand Prix (Qatar) on their ratings after it, form on the day as measured, a grid set by qualifying (race pace moved by the one-lap gap to the teammate), each circuit's measured pit loss, 2026's tire rate, and safety cars, virtual safety cars and retirements at the measured rates (`backend/f1sim.py`, `backend/f1_2026.json`, built by `tools/build_f1_model.py`).
    - **Drive as in Formula 1**: the setup card's Drive as lists the mode's own roster, NASCAR's or Formula 1's, each remembered.
    - **Formula 1 cards are 2026's**: every driver who started a 2026 Grand Prix has his 2026 season, with his place in the standings (Jolpica's, sprint points in). The Ratings tab shows only Pace and Qualifying, with the gaps to the teammate; on the card's front they're two bars, since a radar needs three.
    - **Virtual safety car**: race control and the timing say VIRTUAL SAFETY CAR, there's no safety car on the map, and it ends with VIRTUAL SAFETY CAR ENDING.
    - **The single 2026 run**: every 2026 Grand Prix through Qatar, 600 times a race. Ahead of the season average and pace alone, ahead of the grid within noise, and 0.016 behind the regression. Results, calibration and the app's model are in `docs/F1_RATINGS.md`, sections 5 and 6, and in the README.
    - **Qatar 2026** is in the data; the collector counts a race run today once its results are out.
    - Fixed a flaky test that assumed no car retires in a NASCAR race's first 20 laps.
  - **`rs24x26.1129.2301.53`** (the design pass, first part):
    - **Type**: one family, five sizes (11, 12, 13, 15, 28) and one display size for big numbers, two weights, tabular digits everywhere; no code font, no capitals, no letter-spacing. The clock is plain digits.
    - **Glass**: the text panels (timing, feed, radio, brief, results, leaderboard, drivers, settings, tracks, a driver's card) are regular glass with a dark layer, so the scene never runs through words; the widgets stay clear.
    - **Colour, one meaning each**: one accent, white, for the one prominent button and for selection; red and blue are the players' only. Timing colours only in lap and sector cells; orange and red only for low tires or fuel and for flags. Car numbers are plain, the team bar is the one team cue.
    - **One table style** everywhere: hairline rows, a tint on hover (no growing), the driver last opened stays selected, a focus ring, the arrow keys move between rows and Return opens the driver.
    - **Race page**: each fact once (the lap in the timing title, the leader in the header, weather, wind and grip in the weather widget, the track status once); the pit-loss tile holds just the pit loss; the Brief shows only what nothing else does.
    - **Auto-strategy and Auto-pit per car**: a switch for each on each player's card. With Auto-strategy on, the planner's level is lit and tagged Auto; picking a level by hand turns it off for that car. Auto-pit stops on the planned lap (shown beside Pit) or when the car runs low, on any lap.
    - **Toolbar**: the lap arrows as symbols, Auto Play, and Advance Lap as the one white button. Pit says Pit, with the cost beside it.
    - **Race trace**: the field in grey, the players in colour; safety-car laps shaded and kept out of the scale; pointing at the chart lights the nearest line and gives its values in seconds; the arrow keys walk the laps.
    - **Units follow the series**: NASCAR in °F and mph, Formula 1 in °C and km/h, Sandbox and Endurance by the track; tires and air never mixed. The speed readout hides while the car is stopped.
    - **Driver cards**: a Record tab (it was RS24); the radar takes any number of ratings, with labelled rings, and two ratings show as bars; four season tiles under it, the rest as tiles; values with units (pts, P3.6); the age from the date of birth; the hometown once; no number chip; rating rows open on a click, with "less is better" said once.
    - **Photos**: the Wikimedia and film-still photos are gone; a driver without a photo shows their initials. Drivers' own photos go in `frontend/static/images/drivers/` (committed).
    - **Icons and flags**: SF Symbols as SVG (`frontend/static/icons/`, drawn by `tools/sf_symbols.swift`); flags as small images (`frontend/static/images/flags/`, flag-icons, MIT).
    - **Setup**: the modes as text and the Drivers, Leaderboard and Settings symbols as a group of their own; only the mode's tracks are shown; Settings keeps the Sandbox length (Auto-pit and Auto-strategy are on the cards); dragging the globe no longer selects the page in Safari.
    - **Leaderboard and results**: the table first, four award tiles and More awards for the rest; two seconds of confetti over the podium only (none with Reduce Motion); Winner after the flag.
    - **Feed and radio** show the lap, not rounded minutes (the track's local time on hover). Race control reads in sentence case.
    - **404**: Page not found, one button, and no script.
    - **Docs**: credits and terms for every source in `docs/DATA.md`.
  - **`rs24x26.1129.2304.54`** (the design pass, second part):
    - **Radio**: each call's name and role on one caption line, the words under it; the finished screen's feed uses the same tags.
    - **Accessibility**: a visible focus ring wherever the keyboard is; stronger text, lines and glass with Increase Contrast; the faintest text is 4.5:1 on the panels.
    - **Driver card radar**: the labels sit inside the card, and the rings' numbers clear of the corners.
    - **Cleanup**: the unused `/api/map` route and fifteen unused style classes are gone (the stylesheet is about 210 lines shorter).
  - **`rs24x26.1129.2324.09`** (performance, the two simulator changes, and the simulator and tools cleanup):
    - **Compression**: pages, the stylesheet, the script, the JSON and the SVGs go out gzipped (the script 352 KB → 99 KB, the stylesheet 126 → 27 KB); a static file is compressed once per version.
    - **Only what's new each lap**: the page keeps the feed and race control's log and asks only for what came after (a new race sends them whole); the car list is sent once, not twice. At lap 180 of Bristol the race state is 3.9 KB gzipped instead of 31 KB. A test plays a whole 500-lap race and checks that what the page puts together is exactly the state sent whole, every lap.
    - **Images at twice their size on screen**: the profile pictures 500 → 256 px (2.1 → 0.8 MB), the track photos 720 px wide (2.9 → 2.1 MB). Measured in headless WebKit, the setup page went from 1,292 KB to 399 KB, the race page from 1,177 KB to 131 KB, the results from 1,158 KB to 126 KB, the 404 from 456 KB to 28 KB.
    - **Retirements in every mode**: Sandbox and Endurance run the Cup model's crash-retires option (the engine's crashes, a crashed car out at the 2026 Cup chance, and mechanical failures). The finished screen counts a car that retired, so its player still hears from the boss.
    - **Form for the players**: a player's car draws its form on the day like every AI car in that mode; its card shows the rating and the form.
    - **Unchanged**: the NASCAR 2026 backtest (600 runs, 36 races) and the Formula 1 2025 and 2026 backtests give exactly the same numbers before and after.
    - **Cleanup**: the race's map data (only the removed `/api/map` read it), an AI method nothing called, the Wikimedia photo tool, and unused imports in the tools.
  - **`rs24x26.1130.0001.14`**:
    - **Every icon is an SF Symbol**: the shuffle, Random track, the locate button, the drivers' grid and cards, the results' Pit Wall, Export, Spreadsheet, Race Report and New Race, the status bar, the weather (by day and night), the clock's sun and moon, the radar, the battle chevrons, the feed's verified tick, reposts and likes, places gained and lost, the activity icons, every back arrow, and the low-fuel warning; 74 in all (`tools/sf_symbols.swift` draws eight more). The GitHub link is the word GitHub.
    - **Drive as is gone**: both players always race the middle of the 2026 field in NASCAR and Formula 1, and every real driver can be drawn into the field.
    - **Official driver photos**: the Formula 1 drivers' 2026 photos from Formula 1 (`tools/fetch_driver_photos.py`) and the Cup regulars' 2026 photos from NASCAR, each in his race suit, framed alike on one backdrop by `tools/frame_driver_photos.swift` (Vision finds the face; every face the same size and height). 63 drivers; Martin Truex Jr. and the film drivers keep their initials. Sources in `docs/DATA.md`.
    - A card's Career tab shows long values as rows again (they were forced into big tiles), and photo file names drop any accent (`daniel-suarez.jpg`).
  - **`rs24x26.1130.0030.55`**:
    - **The film drivers' pictures**, framed like the series' photos: Dominic Toretto, Brian O'Conner, Lightning McQueen, Takumi Fujiwara and Sonny Hayes cut out of their films' character art, Han leaning on his orange RX-7 in Tokyo, Ricky Bobby in his Wonder Bread cap, and Cole Trickle in his Mello Yello suit. 71 driver pictures in all; Martin Truex Jr. still shows his initials.
    - **`tools/frame_driver_photos.swift --lift`** cuts out the person whose face Vision finds (or, with no face, the whole subject, framed by its outline). A picture with its own background fills the frame, so its edges never show.
    - A test checks that every film driver has his picture, as it did for the Formula 1 and Cup drivers.
    - **One glass on every window**: the timing, Battle, the radio, the brief and the other text panels were frosted and darker while the widgets were clear, so the race page showed two kinds of window side by side. Now every window is the same, clear by default; Settings has a Glass switch to make them all frosted instead. The track photo stays a photo.
  - **`rs24x26.1130.0104.24`** (the driver card):
    - **Every card is the newest season**: the 13 Cup drivers who were in RS24 first showed their 2024 season; every 2026 Cup regular now shows his 2026 season (`tools/build_cup_model.py` writes a card for each; nothing the races run with changed). Martin Truex Jr., retired, keeps 2024.
    - **Career timelines through 2026** (`tools/add_recent_history.py`): every win, team move and season's end in 2025 and 2026 for every driver with a card, from the cleaned seasons and Jolpica's dump; Formula 1 drivers who had no timeline get their whole career (debut, first podium, first pole, every win, every season); Cup drivers who had none get 2024 to 2026. 2026 in Formula 1 reads "so far" until Abu Dhabi.
    - **The big number is back**: the car number sits large and faint behind the top right of the card, as before the design pass.
    - **The left side is who they are and their ratings**: the four tiles under the radar are gone (their widths changed with their numbers, and they squeezed the radar to a third of its size); every figure is in the Record and Career tabs again. The radar takes the height that's left and is drawn to its edges, nearly twice as big, without the rings' 60–90 numbers (each corner gives its score); a short window gets a smaller photo. Nothing on the left is cut off or scrolls out of sight any more.
    - **Color for the ratings**: Pace orange, Passing green, Defending cyan, Qualifying purple, on their names, bars, sliders and the radar's points, its shape washed in them. The numbers stay white.
    - **Activity in color again**: a title's badge and line gold, a win's badge gold, a podium cyan, a pole purple, a debut green, a team move orange; seasons and ordinary races stay grey. How a race is decided gets its colors back too.
    - **Tiles never wrap**: the leaderboard tile is "#14" with a small "of 35" ("#14 of 35" broke over two lines and stretched its row); every tile in a grid is the same width, and in a narrow card their figures get smaller together.
    - **Color where it means something, again**: places gained green and lost red in the timing tower, the leaderboard and the results (a new name on the leaderboard cyan); the top three places gold, silver and bronze; a gap within a second cyan; the Battle widget's notes green when catching or clear, red under threat, orange dropping back; tire temperatures from cyan (cold) through green (ideal) to red (overheating).
    - **The timing tower's columns stay put**: each is set to its widest figure and the driver takes the rest, so nothing shifts when a place arrow comes or goes, a gap gains a digit or a tire reaches 100% (checked over 40 laps in each mode).
    - **Martin Truex Jr.'s photo**, from 2024 driver introductions in his Bass Pro Shops suit: every driver has a picture now.
  - **`rs24x26.1130.0129.39`**:
    - **Units small in the tiles**: a unit after a figure is small and grey beside it, like the leaderboard's "of 35" ("274" then "pts").
    - **A film driver's Career tab is just the Activity**: the films' tiles and rows are gone.
    - **A radar for Formula 1 cards too**: Car (the team's race pace, the same for teammates), Driver (his gap to his teammate) and Qualifying, from the 2026 model, on the radar and as the Ratings tab's rows. Race pace is the car and the driver added, so it is a figure under Driver rather than a fourth corner. A player's car sits at the field's middle. The two-bar layout is gone.
    - **The locate button sits beside the track's name** under the globe, on the same line, in the same glass and as tall as it, instead of floating by the globe's corner.
  - **`rs24x26.1130.0157.32`** (the leaderboard, laid out as Game Center lays one out):
    - **Drivers and Awards**, a switch across the board in two equal halves, each view from its top.
    - **Drivers**: the top three as a podium of photos (the first in the middle, bigger, ringed in gold, each place on a disc of its medal's color), then a row each from fourth: place and how it moved, photo, the name over a grey line (series, races, wins), and one score, labelled once over the column. The top ten, then Show all. After a race, the players' scores are pinned under the list where they would have ranked. A click on anyone opens their card.
    - **Awards**: nine, three by three, each like a widget: the award's name and SF Symbol in its own color over a wash of it (a crown for the MVP, a trophy for the most wins, a medal for podiums, a flame for In Form, a stopwatch for fastest laps...), then the winner's photo ringed in that color, their name and what for. Ice Cold, Still Waiting, Climber and Series War stay in the record but off the board. `tools/sf_symbols.swift` draws the new symbols.
    - The board's "number to beat" line is gone: the podium says it.
    - **A Jr. stays with the last name**: Martin Truex Jr. is "Martin" over "Truex Jr." on his card, the player cards and the globe (it was "Martin Truex" over "Jr.").
    - **Official track photos** for the 11 Formula 1 circuits (Formula 1's race pages and its 2026 trackside photos), Indianapolis (the speedway's own) and the Nürburgring (the circuit's own), framed for the track cards, the weather widget and the setup's tiles. Daytona, Bristol and Martinsville keep theirs until NASCAR's are saved by hand (its sites refuse scripts); the four made-up tracks keep theirs.
    - **The view buttons' symbols keep clear of their circles**, at about 60% of the button, as Apple sizes them (the two people touched its edge).
  - **`rs24x26.1130.0224.28`** (the track card):
    - **The circuit as the pit wall shows it**: tilted away on a grid that fades toward the horizon, the road glowing, dashes running round it the way the race goes, framed to the circuit itself so it fills the card's left side (it was a small flat outline).
    - **The lap length says it's a lap**: "6.2 km lap" (the official 6.201 km, with nothing around it, read as six thousand), "0.533 mi lap" for a short oval.
    - **A › on the rows that open a card**, like a row in Settings, instead of an RS24 tag that looked like the series.
    - **The race page**:
      - **The LED clock is back**: the track's time in amber seven-segment digits, the colon blinking; the phase (dawn, sunset, dusk, night) in its color again.
      - **Pit loss, Cautions, Out** in one widget: what a stop costs, how many safety cars so far (each a cheap stop; yellow while one is out), and how many cars are out (red once any are).
      - **The timing tower in color where it means something**: car numbers on their team's color, each player's whole row lit in their color, tire and fuel each with a battery-style gauge that drains green to yellow to red.
      - **Auto-strategy and Auto-pit in the dock**, between Auto Play and Advance Lap, for both cars at once.
      - **The player card, laid out again**: the car drawing in a column of its own, clear of the figures; the tires for the next stop under a heading of their own, spelled out (Auto · Soft · Medium · Hard, each with its color), on the grid "Start on"; the Pit button full width under them.
      - **Color back in the feed and the radio**: a verified tick blue for a person, gold for a brand, green for a driver; each radio call's dot in its mood's color and the speaker in their team's; the log's dots by kind. A red dot beats on the Feed and Radio tabs when something new comes in.
  - **`rs24x26.1130.0247.15`**:
    - **Auto in purple again**: while Auto-strategy drives, the level the planner picked and its Auto tag are purple, the planner's color; the dock's Auto-strategy is purple while it's on.
    - **New Race in the dock** when you go back to the pit wall after the flag: ‹ · Results · New Race · ›.
    - **The finished screen celebrates again**: fireworks and confetti in every color behind the board, for as long as it's open, in waves (quiet spells, build-ups, big volleys that bring the paper down again), instead of two seconds of paper over the podium; none for anyone who asks for less motion.
    - **The podium shows the drivers' own photos** (the ones on their cards), not profile pictures dealt out in finishing order; a player keeps the picture they chose.
    - **The podium in its medals' colors**: gold, silver and bronze steps, rings and numbers; the winner's time green, the gaps cyan.
    - **The results in more detail**: each place with the places made up or lost from the grid (green or red), the gap to the winner and to the car ahead (cyan inside a second), the best lap (purple for the race's fastest) and the stops; the race time gives way (the winner's is on the podium).
  - **`rs24x26.1130.0305.21`**:
    - **The winner's words in a bubble** over them on the podium, like a message, its tail pointing down at their photo; it pops up once the podium has risen (the card under the podium is gone).
    - **The Stats tab's table is the results' table**: each place with the places made up from the grid, the car on its team's color, then Grid, Led (gold), Stops, Best (purple for the fastest) and the mode's own column (the compounds run, or the stage points).
    - The Wooden Spoon for a car that retired says the lap it went out, not a time that came out negative.
  - **`rs24x26.1130.0350.00`**:
    - **Highlights under the podium** (the winner's bubble is gone): the race told as a reel of stories, each from an outlet (Sky Sports F1, The Race, FOX Sports, NBC Sports, ESPN...), turning over every seven seconds (a click shows the next, the pointer holds it), the winner's own words last. Each is worked out from the race (`backend/highlights.py`): how the winner won it (from pole, from the back, the lap they took the lead, a stop fewer than the field), a finish decided by a second, the safety car that turned the race and who led when it pulled in, the track getting wet or drying out, each player's race and why (the extra stop that cost places, the pace that wasn't there, the crash), the climber of the day, the fastest lap that didn't win, and who didn't see the flag.

## Nov 27 Changelog

Version `rs24x26.1127.2343.52` (renamed from "Revive RaceSim 24" to match the release naming).

### TLDR:
  - First update since early 2025. The simulator runs from start to finish again.
  - Opening the dashboard used to wipe the race that the setup page had just created, so the standings stayed empty.

### Balance:
  - Push levels rebalanced. Every level can now win: higher levels are faster but need more stops (4 stops at push 1, 8 at push 5). Before, push 3 was the only sensible choice.
  - Crashes happen about 2% of laps (was 5%), and halve the gaps instead of wiping them. Strategy before the last crash now counts.
  - Dirty air: good passers and cars pushing harder than the car ahead lose less time. Strong passers used to lose the most.
  - The push level numbers live in one table, `PUSH_LEVELS` in `car.py`, used by both player and AI cars.

### Fixed:
**`routes.py`**:
  - The race is now reset when START is pressed, not when `home.html` loads. Pressing START twice no longer fails either.
  - `/home` sends you to setup when no race has been started.
  - The race stops after the final lap. It used to keep counting past lap 267.
  - Pit and strategy requests with a missing car number return a clear error.
  - Runs on `127.0.0.1` with the debugger off by default. Set `FLASK_DEBUG=1` to turn it on.

**`race.py`**:
  - Dirty air now only affects cars within 0.4 seconds of the car ahead. It was hitting every car except the leader.
  - A crashed car now drops to last place. It was only losing two positions.
  - Crashes work with any number of cars.
  - Rewrote `update_ai_push` so that every AI car is checked the same way.

**`car_ai.py`**:
  - AI cars now drive at the push level their strategy picked. They were all starting at level 3.

**`main.js`**:
  - Removed the "Learn more" button, which pointed at the removed About page. The GitHub button covers it.
  - No more console error every lap from the switched-off map.
  - Tire and fuel numbers refresh right after a pit stop.

### New:
  - **Auto Play**: runs the race lap by lap and pauses when a player car's tires drop to 15% or fuel to 10%.
  - **Race feed**: crashes, pit stops, and penalties show at the top of the standings.
  - New moving background: drifting colors plus speed streaks that speed up during auto-play. CSS only, no images.
  - The two player cars are highlighted in the standings, on the dashboard and on the results page.
  - The results page says where each player finished, e.g. "An finished P3 · Michael finished P10".
  - The strategy radio buttons now show the car's current level. They used to start with none selected.
  - **Advance Lap x10**, **Skip to Final Lap**, and **Export to CSV** buttons now work.
  - `/api/race/lap` accepts `{"laps": n}` to run several laps in one request.
  - **`tests/test_routes.py`**: tests for the Flask routes. More engine tests in `test_race.py`. 32 tests in total.
  - **`TODO.md`** at root: known gaps and unfinished features.
  - **`pytest.ini`**: plain `pytest` now works without setting `PYTHONPATH`.
  - **`.github/workflows/tests.yml`**: runs the tests on GitHub. Replaces `.gitlab-ci.yml`, which stopped running when the project moved to GitHub.
  - **`.dockerignore`**, and a tidier `Dockerfile`.

### Design:
  - Rebuilt the frontend on shared styles: one card style, one button family, and variables for colors and spacing. No inline styles left in the templates.
  - Side columns lean in gently instead of 45°, and cards no longer grow on hover.
  - Player cards show tire and fuel as bars, and strategy as a 1 to 5 switch.
  - Standings: compact rows, whole-number percentages, and low tire or fuel shown in red.
  - Card titles sit top left. Manage and About are one card, with the buttons in a column, and About opens inside it.
  - Fixed every page opening a second `<body>` inside the base template.
  - Removed the hidden footer, the setup hint line, and the switched-off map from the frontend. `/api/map` is still there.
  - Stacks into one column on screens narrower than 1100px.

### File Updates:
  - `profile.psd` is no longer tracked. It stays on disk, and `.gitignore` skips `*.psd`.

**Renamed**: the project is now **RaceSim 24** everywhere (was NASCAR Manager '24).

**`README.md`**: Rewritten. Correct port (5001), local run steps, how the simulator works, full API list.

**`roadmap.md`**: Updated to match what is done.

### Known Issues:
  - Save, Load, and the **<** **>** buttons still do nothing. See `TODO.md`.
  - Map is still switched off.

---

# 2025

## Jan 18 Changelog

- **Removed `about.html`**:
  - The About section is now integrated into `home.html` for a more streamlined user experience.
  - Updated `routes.py` to reflect this change.
- **Updated "Learn More" Button**:
  - Replaced with a "Send Feedback/Contact" button in `home.html`.
  - Logic for this button will be added in the next update.

---

## Jan 17 Changelog

### File Updates:

**`style.css`**:
  - New animated gradient background.

---

# 2024

## Dec 31 Changelog

- Github Public Release.

### New Files:
- **`roadmap.md`** at root: keep track of planning
- **`profile.psd`** at `frontend/images/`: Photoshop file for profile picture customization

---

## Dec 11 Changelog

### File Updates:
**`setup.html`**:
- Added a hint line.

**`home.html`**:
- Added some new buttons.

---

## Dec 9 Changelog

### File Updates:
**`race.py`**:
  - Added crash mechanics via two functions, 5% chance each lap a crash could happen.

**`test_race.py`**:
  - Added test for new crash mechanics

**`requirements.txt`**:
  - Added pytest-mock

---

## Dec 8 Changelog

### File Updates:
**`home.html`**:
  - Moved Map card to the middle
  - Edited About card
  - Gitlab Button in About card works now, will take to the project page of course
  - Aligned Pit button to the center of Player Control card

**`about.html`**:
  - Started on redesigning the whole thing...

---

## Dec 6 Changelog

### TLDR:
  - Public release for new UI.
  - Make sure new UI works properly with Dec 4 Update.
  - **New UI now works with big screen and small screen.** Fuck yea!

### File Updates:
**`end.html`**:
  - Updated to match with the new UI style.

### Known Issues:
  - Map doesn't work anymore...

---

## Dec 4 Changelog

### File Update:
**`race.py`**: Added starting_gaps to restart() function

**`main.js`**: Changed player car update functions to use player car numbers instead of index in list

**`end.html`**: Added base.html blocking to have the file use the same css

### Next Updates:
  - An's GUI update
  - End standings javascript

---

## Dec 1 Changelog

### File Updates:
**`car.py`**: Removed reset_for_race, unused.

**`race.py`**: 
  - Removed test print statements
  - adjusted restart() to set the race.cars to empty list
  - removed need for reset_for_race

**`main.js`**:
  - added logic to test for race_end
  - added endRace()
  - resetRace() now brings user back to '/'
  - added message for pit stop
  - removed testing console.log statements
  - removed unused resetStrategySelections
  - removed player car numbers

**`end.html`**: added file with basic info

**`setup.html`**: 
  - removed player car number inputs
  - added error handling for no names entered

**`routes.py`**: 
  - hard coded in player numbers as 2 and 3
  - removed race_reset on loading of home.html
  - added /end route

### Next Updates:
  - Get map added and working
  - Highlight Player 1 and Player 2 on the standings board for better visibility.
  - Continue general layout and visual cleanup for consistency across pages.
  - Finalize designs for `about.html` and `404.html`.
  - Add support for dark mode/theme options.

---

## Nov 27 Changelog

### TLDR:
  - Big update brings a whole new look to the simulation: glassmorphism, a 3d vibe,... you name it our project looks 3024 now.
  - It also fixes the display issue with smaller screen - now it does work on my 13 inch macbook pro now fuck yeah!
  - It also comes with some new bugs... for sum reason html and javascript kinda glitchy right now... example if we got this element <bold>car</bold> it doesnt render as bold anymore... something happening and i dont know what is happening...

### File Updates:
**`/frontend/static/images/profiles`**:
  - Added 6 new profile pictures.

**`style.css`**:
  - Cleaned up, change classes names.

**`404.html`**:
  - Redesigned the whole page

### Known Issues:
  - yo why tf the js scripts in `setup.html` stop working when moved to `main.js`...
  - Returning to the setup page and changing input values does not update the displayed values in the simulator's interface. This issue seems related to the recent changes in the `setup.html` structure, including the removal of the required attribute and the introduction of floating labels. The backend or JavaScript may be reusing previously stored values instead of capturing the updated inputs.

---

## Nov 24 Changelog

### File Updates:
  - Moved `favicon.ico` to /frontend/static/images/

**`home.html`**:
  - Updated the layout a bit...

**`setup.html`**:
  - Updated to follow `base.html` rules.

**`routes.py`**:
  - Cleaned up and moved some functions around for better readability.
  - Added shebang line.

**`style.css`**:
  - Cleaned up a bunch, removed unused classes, polished some elements etc etc...

### Known Issues:
  - **Display Issue on Smaller Screens**: `home.html` layout issues on smaller display devices (e.g., 13" MacBook).

### Next Updates:
  - Get map added and working
  - Highlight Player 1 and Player 2 on the standings board for better visibility.
  - Continue general layout and visual cleanup for consistency across pages.
  - Finalize designs for `about.html` and `404.html`.
  - Add support for dark mode/theme options.
  - Update map?
  - Add race ending stuff

---

## Nov 21 Changelog

### File Updates:
**`main.js`**: Fixed player pit functions and stat updates

---

## Nov 19 Changelog

### TLDR:
  - Small update resizing the home screen layout to 80% and moving the "Advance Lap" and "Reset" buttons to the Player Control Center column.

### File Updates:
**`car.py`**: Added lap time calculations

**`race.py`**:
  - Fixed dirty air, swapped updates_needed from list to dictionary
  - Added map_helper method, creates dictionary for use for map building

**`main.js`**: created updateMap() function, updates elements on home.html

**`home.html`**:
  - Created rudimentary map elements
  - Moved Reset and Advance Lap buttons to the Control Center columns
  - The race screen's layout is now the `.home-container` class

**`routes.py`**: /api/map route created, pulls race.lap_data

**`style.css`**:
  - Created .track_cars styling for track
  - Added `.home-container` class: scaled down to 80% for smaller screen

### Known Issues:
  - **Display Issue on Smaller Screens**: `home.html` layout issues on smaller display devices (e.g., 13" MacBook).

### Next Updates:
  - Get map added and working
  - Highlight Player 1 and Player 2 on the standings board for better visibility.
  - Continue general layout and visual cleanup for consistency across pages.
  - Finalize designs for `about.html` and `404.html`.
  - Add support for dark mode/theme options.

---

## Nov 13 Changelog

### New Files and Features
**`.gitignore`**:
  - Re-added and will ignore all future cache files to clean repo

### File Updates:
**`car_AI.py` -> `car_ai.py`**: Renamed for valid snake_case and cleaned up via linter

**`car.py`**: Cleaned up via linter

**`race.py`**: Cleaned up via linter, removed unused import

**`routes.py`**:
  - Moved to root directory to clean imports, didn't make sense to have in the frontend
  - Cleanded via linter, 
  - added static and templates references
  - added favicon.ico route
  - removed static player names and numbers
  - added initialize_race route to get player names and numbers and start race

**`test_race.py`**: Cleaned up via linter

**`Dockerfile`**: Updated reference to `routes.py`

**`setup.html`**: Fixed script to update player names and numbers

### Known Issues:
  - **Display Issue on Smaller Screens**: `home.html` layout issues on smaller display devices (e.g., 13" MacBook).

### Next Updates:
  - Highlight Player 1 and Player 2 on the standings board for better visibility.
  - Continue general layout and visual cleanup for consistency across pages.
  - Finalize designs for `about.html` and `404.html`.
  - Add support for dark mode/theme options.

---

## Nov 10 Changelog

### New Files and Features:
**`setup.html`**: Introduced a new player setup page with fields for selecting a profile picture, entering player name, and specifying car number.

**Profile Picture Selection**: Added six images in `/static/images/profiles` for player selection. Clicking the profile picture cycles through these images.
**Player Info Input**: Added input fields for **Player Name** and **Car Number**.
**Start the Race Button**: Navigates to `home.html` upon clicking, launching the main race screen.

### File Updates:
**`routes.py`**: 
  - Updated route mappings: the root path (`/`) now serves `setup.html`, and `home.html` is accessible at `/home` (see lines 46-52 for reference).

**`style.css`**: 
  - Cleaned up and organized styles for a more consistent look across all pages.

**`home.html`**: 
  - Integrated JavaScript to retrieve and display player data from `setup.html`.
  - Moved JavaScript functions from `home.html` to `main.js` for better code management.

**`base.html`**: 
  - Refined header and footer for improved alignment and uniformity.
  - The "About" button is now functional, linking to `about.html`.

### Known Issues:
**Display Issue on Smaller Screens**: `home.html` layout issues on smaller display devices (e.g., 13" MacBook).
**Profile Sync Issue**: Player profile pictures and information fail to sync correctly between `setup.html` and `home.html`: Player 1’s profile picture appearing in Player 2’s control center.

### Next Updates:
  - Make sure player name and car number display accurately in `home.html`.
  - Highlight Player 1 and Player 2 on the standings board for better visibility.
  - Continue general layout and visual cleanup for consistency across pages.
  - Finalize designs for `about.html` and `404.html`.
  - Add support for dark mode/theme options.
