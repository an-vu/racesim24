""" The rest of the team on the radio, and the odd things that happen at a race.

The players' cars have more than an engineer on the pit wall: a crew chief (the car: tires,
fuel, stops), a spotter (who is around you), a strategist (the plan, the weather, the safety
car) and the team boss (how they feel about it). Each line here is said to a player's driver
when the thing it talks about is really happening to that car.

Fields: {driver} the driver's surname, {rival} the other car's driver, {gap} seconds,
{laps} laps, {places} places gained or lost, {place} the place now, {loss} what a stop
costs, {grip} percent, {lost} percent of grip gone, {surface} the track surface, {tires} percent of tire
left, {togo} laps to go, {start} the place they started in.
"""

ROLE_NAMES = {"chief": "crew chief", "spotter": "spotter", "strategist": "strategist", "boss": "team boss"}

# situation: (who says it, [(mood, line), ...])
TEAM_LINES = {
    # After the flag: how the boss took each player's result. {start} is where they started.
    "team_result_great": ("boss", [
        ("happy", "P{place}, {driver}! From P{start}! Get in here, I'm hugging somebody!"),
        ("happy", "{driver}, that's P{place}. I've never been prouder of anything I didn't do myself."),
        ("cocky", "P{place}. I told the board we'd do that. I didn't believe it. But I told them."),
        ("funny", "P{place}, {driver}! Drinks are on me. Don't tell accounting."),
        ("happy", "That's a P{place} finish from a P{start} start. {driver}, you were magnificent."),
    ]),
    "team_result_fine": ("boss", [
        ("calm", "P{place}, {driver}. Solid. We take it, we learn, we come back."),
        ("calm", "Started P{start}, finished P{place}. Not the dream, not a disaster. Good work."),
        ("funny", "P{place}. It's fine. I'm fine. Everything is fine, {driver}."),
        ("calm", "We brought the car home in P{place}. That's a day's work, {driver}."),
    ]),
    "team_result_bad": ("boss", [
        ("angry", "P{place}, {driver}. From P{start}. We need to talk, and I need a drink first."),
        ("sad", "P{place}. Okay. I'm not angry, {driver}. I'm just going to sit in the motorhome for a while."),
        ("angry", "We started P{start} and finished P{place}. Explain that to me like I'm the sponsor. Because I have to explain it to the sponsor."),
        ("sad", "That's P{place}, {driver}. Long flight home. Long, quiet flight home."),
        ("funny", "P{place}. {driver}, the good news is nobody will remember this. The bad news is I will."),
    ]),
    # On the grid, before the start
    "team_grid_chief": ("chief", [
        ("calm", "{driver}, radio check from the box. Four fresh tires, full tank. She's all yours."),
        ("funny", "Car's perfect, {driver}. If it comes back bent, that's on you."),
        ("calm", "Pressures are set, fuel's in. We'll see you in the pits when the tires say so."),
        ("angry", "{driver}, the boys were here till three in the morning on that car. Do not put it in the wall on lap one."),
    ]),
    "team_grid_strategist": ("strategist", [
        ("calm", "{driver}, plan for today: {laps} laps, track is {surface}. We'll call the stops as they come."),
        ("calm", "Grip's at {grip} percent to start, {driver}. First stint is about tires, not heroics."),
        ("funny", "{laps} laps, {driver}. I have a plan A, a plan B, and a plan C I'd rather not talk about."),
        ("calm", "Numbers say a clean first lap is worth more than three places. Remember that, {driver}."),
    ]),
    "team_grid_spotter": ("spotter", [
        ("calm", "Spotter's up top, {driver}. I've got you all day. Cars all around at the start, hold your line."),
        ("calm", "{driver}, I can see the whole place from here. I'll call inside and outside. You just drive."),
        ("funny", "Great view from up here, {driver}. I can see my car in the lot. And yours, briefly, I hope, in front."),
        ("calm", "Sixteen cars into one corner, {driver}. I'll talk you through it."),
    ]),
    # Lap 1
    "team_start": ("boss", [
        ("calm", "Radio check, {driver}. Long race. Bring the car home and bring it home fast."),
        ("happy", "Lights out and away we go. Make me look smart for hiring you, {driver}."),
        ("funny", "{driver}, the sponsors are watching. No pressure. Actually, some pressure."),
        ("calm", "Clean first lap, {driver}. You can't win it here but you can bin it here."),
        ("cocky", "Best car, best crew, best-looking boss. Go finish the job, {driver}."),
        ("funny", "Remember, {driver}: the pedal on the right makes the invoices worth it."),
    ]),
    # The pit window has opened
    "team_window": ("strategist", [
        ("calm", "{driver}, pit window is open. Any lap from here works on the numbers."),
        ("calm", "Window's open, {driver}. We can stop whenever the gap looks right."),
        ("calm", "We're inside the window now. Tell me when the tires start to go, {driver}."),
        ("funny", "Pit window's open, {driver}. Like a drive-through, but four hundred times the price."),
        ("calm", "Strategy says we can box from this lap. No rush yet, {driver}."),
        ("calm", "Window open. I'm watching the traffic behind you for a clean gap."),
    ]),
    # The ideal lap to stop
    "team_box": ("chief", [
        ("calm", "{driver}, this is the lap. Box, box. Crew's out and waiting."),
        ("calm", "Box now, {driver}. Tires are off the blankets and ready."),
        ("angry", "{driver}, you're past the ideal lap. Every lap out there now costs us."),
        ("calm", "Plan says stop this lap. Bring it in, hit your marks."),
        ("funny", "Box, box, {driver}. The boys have been standing here so long they've unionized."),
        ("calm", "This lap, {driver}. In, four tires, fuel, out. Nothing fancy."),
        ("angry", "We want you in, {driver}. Staying out is not the plan."),
    ]),
    # Tires nearly gone
    "team_tires": ("chief", [
        ("angry", "{driver}, tires are at {tires} percent. You've got maybe {laps} laps in them."),
        ("calm", "Rubber's down to {tires} percent, {driver}. Start thinking about a stop."),
        ("angry", "Those tires are done, {driver}. {tires} percent. Do not make me watch one let go."),
        ("funny", "{tires} percent on the tires, {driver}. That's not tread, that's a rumor."),
        ("calm", "I'm reading {tires} percent on the tires. {laps} laps and they're cord."),
        ("sad", "We're at {tires} percent, {driver}. I've seen how this movie ends."),
        ("angry", "{driver}! {tires} percent! Box before one of them boxes you!"),
    ]),
    # Fuel nearly gone
    "team_fuel": ("chief", [
        ("angry", "{driver}, fuel for {laps} laps. That's it. That's all there is."),
        ("calm", "Fuel light's coming, {driver}. {laps} laps in the tank."),
        ("funny", "{laps} laps of fuel, {driver}. After that it's a very expensive soapbox."),
        ("angry", "We are {laps} laps from running dry, {driver}. Bring it in."),
        ("calm", "Tank says {laps} laps. I'd rather not find out if it's lying."),
        ("sad", "{laps} laps of fuel left, {driver}. Please don't make me push the car back."),
    ]),
    # NASCAR: the end of a stage, and where the car finished it ({stage}, {place}, {points})
    "team_stage": ("strategist", [
        ("happy", "End of stage {stage}, {driver}. P{place}, that's {points} points. Pit this time by."),
        ("calm", "Stage {stage} done. We were P{place}: {points} points. Four tires and fuel under the yellow."),
        ("happy", "P{place} at the end of stage {stage}. {points} stage points banked. Good work."),
        ("sad", "Stage {stage} over and we're P{place}, {driver}. Nothing for that one. Next stage."),
        ("angry", "P{place} for stage {stage}. Not where we want to be. Use the stop, get the spots back."),
        ("funny", "Stage {stage}: P{place}, {points} points. I've written it down. In pen."),
    ]),
    # Formula 1: the race still needs a second compound from this car ({laps} laps to go)
    "team_compound": ("strategist", [
        ("calm", "{driver}, reminder: we still have to run a second compound. {laps} laps to go. We'll do it at the stop."),
        ("calm", "We haven't used a second compound yet, {driver}. That has to happen before the flag."),
        ("angry", "{laps} laps left and one compound on the sheet, {driver}. We stop, or we take the penalty. We stop."),
        ("funny", "Rules say two compounds, {driver}. I've checked. Twice. They haven't changed."),
        ("calm", "Box for the other tires before the end, {driver}. It's not optional."),
        ("sad", "We're the only ones who haven't stopped for a second set, {driver}. Let's fix that."),
    ]),
    # Catching the car ahead
    "team_push": ("boss", [
        ("happy", "{rival} is {gap} ahead and you're quicker, {driver}. {laps} laps and he's yours."),
        ("cocky", "You're reeling in {rival}, {driver}. {gap} seconds. Go and get him."),
        ("calm", "Gap to {rival} is {gap} and coming down. Keep doing exactly that."),
        ("angry", "{rival} is right there, {driver}! {gap} seconds! Push!"),
        ("happy", "That's the pace, {driver}. {rival} is looking in his mirrors now."),
        ("funny", "{gap} to {rival}, {driver}. He can smell you. Sorry, hear you."),
        ("cocky", "{laps} laps at this pace and you're past {rival}. Don't lift."),
        ("calm", "You're taking time out of {rival} every lap. Stay on it, {driver}."),
    ]),
    # The car behind is closing
    "team_defend": ("spotter", [
        ("calm", "{rival} closing, {driver}. {gap} back. He'll be on you in {laps}."),
        ("angry", "Car behind, {gap} and shrinking. That's {rival}. Cover the inside."),
        ("calm", "Watch your mirrors, {driver}. {rival}, {gap} seconds, coming fast."),
        ("calm", "{rival} is quicker right now. {gap} back. Don't give him the bottom."),
        ("funny", "{driver}, {rival} is {gap} behind and he looks hungry."),
        ("angry", "He's coming, {driver}. {rival}. {laps} laps and he's at your door."),
        ("calm", "Still clear, but {rival} has the run on you. {gap} and closing."),
        ("calm", "{gap} to {rival} behind. Protect the line into the corners, {driver}."),
    ]),
    # Nobody close: look after the car
    "team_save": ("strategist", [
        ("calm", "Nobody near you, {driver}. Bring the pace down a notch and save the tires."),
        ("calm", "You've got clear road both ways. Lift and coast into the corners."),
        ("funny", "{driver}, you're all alone out there. Drive it like you paid for it."),
        ("calm", "Gaps are comfortable front and back. Look after the rubber, {driver}."),
        ("calm", "No threat behind, nobody to catch. This is free tire life, {driver}. Take it."),
        ("funny", "Quiet out there, {driver}. Easy on the car. I'm not asking twice. I'm asking nicely."),
    ]),
    # The safety car is out
    "team_sc": ("strategist", [
        ("calm", "Safety car, {driver}. A stop costs {loss} seconds right now. That's cheap."),
        ("happy", "Yellow's out. Pit loss is down to {loss} seconds. This could be our stop, {driver}."),
        ("calm", "Safety car deployed. If we need tires, this is the lap to take them: {loss} seconds."),
        ("funny", "Safety car, {driver}. Stops are on sale: {loss} seconds, today only."),
        ("calm", "Field's bunching up behind the safety car. Stop now and we lose {loss}, not forty."),
        ("angry", "Safety car! {driver}, think about boxing. {loss} seconds. We won't get it cheaper."),
    ]),
    # The track just lost grip
    "team_wet": ("strategist", [
        ("calm", "Track's gone {surface}, {driver}. Grip's down to {grip} percent. Smooth hands."),
        ("angry", "It's {surface} out there now. {grip} percent grip. Don't be a hero, {driver}."),
        ("calm", "Surface is {surface}. I'm seeing {grip} percent grip. Brake early, {driver}."),
        ("funny", "{grip} percent grip, {driver}. The other {lost} percent went home."),
        ("calm", "Conditions have turned: {surface} track, {grip} percent. Everybody's slower, not just you."),
        ("sad", "Track's {surface}, {driver}. This is where races get thrown away. Not ours, please."),
    ]),
    # Took the lead
    "team_lead": ("boss", [
        ("happy", "P1! {driver}, you're leading this thing! Head down!"),
        ("happy", "That's the lead, {driver}! I am not crying. It's the tire smoke."),
        ("cocky", "Leading. As planned. Obviously. Keep it there, {driver}."),
        ("funny", "{driver}, you're in front. I've told the sponsors it was my idea."),
        ("happy", "You're P1, {driver}! The whole garage just lost its mind."),
        ("calm", "You have the lead, {driver}. Nothing changes. Same marks, same lap."),
    ]),
    # Gained a pile of places in one lap
    "team_praise": ("boss", [
        ("happy", "{places} places in a lap, {driver}! P{place}! That's why we pay you!"),
        ("happy", "Up to P{place}! Beautiful, {driver}. Do that again."),
        ("cocky", "{places} cars in one lap. Somebody check {driver} for a cheat code."),
        ("funny", "P{place}, {driver}! I take back most of what I said in the meeting."),
        ("happy", "That is a drive, {driver}. {places} places. Keep it coming."),
        ("happy", "P{place} now. The pit wall is on its feet, {driver}."),
        ("funny", "{places} places! {driver}, whatever you had for breakfast, we're ordering it for everybody."),
    ]),
    # Lost a pile of places in one lap
    "team_angry": ("boss", [
        ("angry", "{places} places, {driver}! In one lap! What are we doing out there?!"),
        ("angry", "P{place}? We were not P{place} a minute ago, {driver}!"),
        ("sad", "That's {places} places gone, {driver}. Talk to me. What do you need?"),
        ("angry", "{driver}, you just got mugged by {places} cars. Wake up!"),
        ("funny", "{places} places, {driver}. I've seen better defending from a traffic cone."),
        ("sad", "P{place}. Okay. Okay. Deep breath. We go again, {driver}."),
        ("angry", "I've got {places} cars past you on my screen. Tell me the screen is broken."),
    ]),
    # The driver crashed
    "team_crash": ("boss", [
        ("sad", "{driver}, are you okay? Talk to me. The car we can fix."),
        ("angry", "That's a lot of carbon fiber, {driver}. A LOT of carbon fiber."),
        ("sad", "Okay. Okay. You're all right? Good. That's what matters. Mostly."),
        ("angry", "{driver}! What was that?! No, don't tell me. I saw it. Everybody saw it."),
        ("funny", "{driver}, the wall has been there all weekend. It did not jump out."),
        ("sad", "We'll get you going again, {driver}. The boys are going to hate you tonight, though."),
    ]),
    # Blew a tire or ran dry after being told
    "team_blunder": ("chief", [
        ("angry", "We TOLD you to box, {driver}! Now look at it!"),
        ("angry", "That one's on all of us, {driver}. But mostly on you."),
        ("sad", "Eighty seconds, {driver}. Eighty. I'm going to go sit in the truck for a minute."),
        ("angry", "That is exactly what the warning was for, {driver}!"),
        ("funny", "{driver}, the car has two gauges. Two. We went over both of them."),
        ("sad", "There goes the race, {driver}. Bring it round. Carefully. Please."),
    ]),
    # Half distance
    "team_halfway": ("strategist", [
        ("calm", "Halfway, {driver}. You're P{place}. The plan is still the plan."),
        ("calm", "Half distance. P{place}. Car's healthy, numbers look fine."),
        ("funny", "That's half the race done, {driver}. P{place}. Now do the hard half."),
        ("calm", "We're at the halfway mark. P{place}, and the second half is where it's won."),
        ("calm", "Halfway. P{place}. Drink something, {driver}. Long way to go yet."),
    ]),
    # Five laps to go
    "team_final": ("boss", [
        ("happy", "{togo} laps, {driver}! P{place}! Everything you've got!"),
        ("calm", "{togo} to go. P{place}. No mistakes now, {driver}. Bring it home."),
        ("angry", "{togo} laps left, {driver}. Leave nothing in that car. Nothing!"),
        ("funny", "{togo} laps, {driver}. P{place}. I've stopped breathing, so hurry up."),
        ("sad", "{togo} to go and we're P{place}. Whatever happens, {driver}, hell of a drive."),
        ("happy", "{togo} laps. Just {togo}. P{place}. Come on, {driver}!"),
    ]),
}

TEAM_ROLES = {situation: role for situation, (role, _) in TEAM_LINES.items()}

# Odd things that happen at a race, most of them things that really have. Each is a notice
# from race control and what a driver says about it. They never change the race. An event
# with "tracks" only happens there; one with "night" only after dark.
ODD_EVENTS = [
    {"notice": "ANIMAL ON TRACK · MARSHALS ATTENDING", "lines": [
        ("funny", "There's something alive at the apex. It has more grip than me."),
        ("calm", "Animal on the circuit. Small. Fast. Braver than {rival}."),
        ("funny", "I just got out-braked by wildlife."),
    ]},
    {"notice": "LARGE LIZARD ON TRACK · TURN 3", "tracks": ["singapore"], "lines": [
        ("funny", "There's a giant lizard on the track. I'm not joking. Godzilla is at turn three."),
        ("funny", "Lizard on the racing line. He's not lifting either."),
        ("calm", "Big lizard, turn three, driver's left. He looks like he lives here."),
    ]},
    {"notice": "LOOSE DRAIN COVER · MARSHALS ATTENDING", "tracks": ["baku", "lasvegas", "monaco", "singapore", "shuto"], "lines": [
        ("angry", "There's a drain cover loose down there! That'll go straight through the floor!"),
        ("calm", "Something metal just moved under the car. Tell race control to check the drains."),
        ("funny", "Street circuits. Lovely. The street is coming apart."),
    ]},
    {"notice": "SPECTATOR ON TRACK · SECURITY ATTENDING", "lines": [
        ("angry", "There's a man on the track! An actual man! Walking!"),
        ("funny", "Somebody's out for a stroll at turn six. Wave if you see him."),
        ("calm", "Person trackside, wrong side of the fence. Please get him before I do."),
    ]},
    {"notice": "TRACK DRYER FIRE · TURN 3 · UNDER CONTROL", "tracks": ["daytona"], "lines": [
        ("funny", "Somebody hit the jet dryer? Again? That is a truck full of jet fuel!"),
        ("calm", "There's a fire up at turn three and it isn't a race car."),
        ("funny", "The track is on fire. Not a figure of speech. The track."),
    ]},
    {"notice": "TRACK SURFACE BREAKING UP · REPAIRS AFTER THE RACE", "tracks": ["daytona", "martinsville", "bristol", "indianapolis", "dunesea"], "lines": [
        ("angry", "There's a pothole down there you could lose a tire changer in!"),
        ("calm", "Track's coming up in the groove. Chunks of it. I'm moving up a lane."),
        ("funny", "That's not a bump, that's a hole. I waved at the guy living in it."),
    ]},
    {"notice": "DEBRIS ON TRACK · BEACH BALL", "lines": [
        ("funny", "Beach ball on the back straight. I gave it a wide berth. It has rights."),
        ("funny", "Who brings a beach ball to a race? Who throws it?"),
        ("calm", "Debris on the straight. It's inflatable. I'm not making this up."),
    ]},
    {"notice": "DEBRIS ON TRACK · ADVERTISING BOARD", "lines": [
        ("angry", "There's a whole sponsor board in the road! Somebody's logo is on my front wing!"),
        ("funny", "Advertising board on track. Great exposure for them, I suppose."),
        ("calm", "Big piece of debris off line. Flat, white, expensive-looking."),
    ]},
    {"notice": "BIRDS ON TRACK · TURN 1", "tracks": ["zandvoort", "lofoten", "monaco", "daytona", "baku"], "lines": [
        ("funny", "Two seagulls on the apex. They did not move. I did."),
        ("funny", "The birds here have no fear and no respect."),
        ("calm", "Birds sitting on the racing line again. Brave little idiots."),
    ]},
    {"notice": "DEER NEAR TRACK · MARSHALS ATTENDING", "tracks": ["spa", "nurburgring", "cota", "suzuka", "silverstone", "monza"], "lines": [
        ("angry", "Deer! Deer by the barrier! That's a forest animal, not a marshal!"),
        ("calm", "There's a deer watching from the trees. Keep an eye on it, please."),
        ("funny", "Something with antlers just looked at me like I'm the problem."),
    ]},
    {"notice": "DOG ON TRACK · MARSHALS ATTENDING", "tracks": ["interlagos", "monza", "bristol", "martinsville", "singapore"], "lines": [
        ("funny", "There's a dog on the track. He's faster than {rival} through sector one."),
        ("sad", "Somebody catch that dog, please. Gently. He looked like a good boy."),
        ("calm", "Dog loose on the main straight. Everybody lift."),
    ]},
    {"notice": "KANGAROO ON TRACK · TURN 2", "tracks": ["outback"], "lines": [
        ("funny", "Kangaroo! At the crossover! He's got right of way, apparently!"),
        ("funny", "That roo just out-jumped my braking point."),
        ("calm", "Big red one, turn two. They don't move for anybody."),
    ]},
    {"notice": "CAMEL ON TRACK · BACK STRAIGHT", "tracks": ["dunesea"], "lines": [
        ("funny", "There is a camel on the back straight. He's not in a hurry."),
        ("funny", "Camel, high line. Honestly, better lane choice than {rival}."),
        ("calm", "Animal on track. Large. One hump. Unbothered."),
    ]},
    {"notice": "REINDEER ON TRACK · TURN 5", "tracks": ["lofoten"], "lines": [
        ("funny", "Reindeer on the circuit. A whole family. It's their road, to be fair."),
        ("calm", "Reindeer at turn five, standing on the line. Very calm about it."),
        ("funny", "I braked for Rudolph. Put that in the report."),
    ]},
    {"notice": "WATER BUFFALO ON TRACK · TURN 9", "tracks": ["hagiang"], "lines": [
        ("funny", "There's a water buffalo on the racing line. He's not moving. He lives here."),
        ("calm", "Buffalo at turn nine. Big one. I'm going round the outside, slowly."),
        ("funny", "A kid on a buffalo just waved at me. I waved back. Lost two tenths. Worth it."),
    ]},
    {"notice": "CIVILIAN VEHICLE ON CIRCUIT · BEING ESCORTED OFF", "tracks": ["shuto", "lasvegas", "baku", "monaco"], "lines": [
        ("funny", "There's a taxi on the circuit. Meter running."),
        ("angry", "Is that a delivery truck?! On the racing line?! Who let him in?"),
        ("funny", "Somebody missed the road-closed sign. He's indicating, at least."),
    ]},
    {"notice": "TUMBLEWEED ON TRACK", "tracks": ["cota", "lasvegas", "dunesea", "outback"], "lines": [
        ("funny", "Tumbleweed across the front straight. Very atmospheric."),
        ("funny", "I just got passed by a tumbleweed on the outside."),
        ("calm", "Debris on track. Round, brown, rolling. It's a plant."),
    ]},
    {"notice": "FLOODLIGHT FAILURE · SECTOR 2 · BACKUP ON", "night": True, "lines": [
        ("angry", "The lights just went out in sector two! I'm driving on memory here!"),
        ("funny", "Who didn't pay the electric bill?"),
        ("calm", "Lost the floodlights for a second through the middle sector. They're back."),
    ]},
    {"notice": "TIMING SCREENS DOWN · BACK IN A MOMENT", "lines": [
        ("funny", "Pit wall's gone quiet. Did somebody trip over the plug?"),
        ("calm", "I've got no gaps on the dash. Tell me when the screens are back."),
        ("funny", "No timing? Fine. I'm winning. Write that down."),
    ]},
    {"notice": "DRONE OVER CIRCUIT · POLICE INFORMED", "lines": [
        ("angry", "There's a drone over the track. If that thing comes down on me, I'm suing somebody."),
        ("funny", "Drone at turn four. Hope it got my good side."),
        ("calm", "Something hovering over the back section. Not one of ours."),
    ]},
    {"notice": "TRACKSIDE SPRINKLERS ON · TURN 6", "lines": [
        ("angry", "Why is turn six wet?! It's not raining! Who turned the sprinklers on?!"),
        ("funny", "The lawn's getting watered at turn six. So am I."),
        ("calm", "Water on track at six. It's coming from the infield, not the sky."),
    ]},
    {"notice": "STREAKER ON INFIELD · SECURITY ATTENDING", "lines": [
        ("funny", "There's a naked guy running across the infield. Good pace, honestly."),
        ("funny", "I saw things at turn two I can't unsee."),
        ("calm", "Spectator on the grass. No clothes. Lots of confidence."),
    ]},
    {"notice": "BOLLARD KNOCKED ONTO TRACK · TURN 8", "lines": [
        ("angry", "Somebody punted the bollard into the road at eight. It's right on the line!"),
        ("calm", "Bollard's down at turn eight, sitting on the exit. Mind it."),
        ("funny", "The bollard has left its post. I respect the ambition."),
    ]},
]

ODD_CHANCE = 0.012        # each lap; about three a race
