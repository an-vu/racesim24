""" Module for the rare things the sky and the ground do during a race

A solar eclipse that takes the daylight away and gives it back, a blood moon, a meteor shower,
the aurora over a track far enough north or south, a rainbow when the rain clears, a small
earthquake, and the weather at its very worst (a whiteout, a haboob, a super typhoon). Each is
planned before the start, like the forecast: which laps it covers. The race says so when it
comes (race control, the booth, the Feed, a driver on the radio) and the page shows it.

Only two of them touch the racing: an earthquake brings out the safety car while the track is
checked, and extreme weather is slower and easier to crash in while it lasts.
"""

import random

# How often each comes, when the race gives it the chance (daylight for an eclipse, a dark sky
# for the moon, the meteors and the aurora)
ECLIPSE_CHANCE = 0.03
BLOOD_MOON_CHANCE = 0.06
METEORS_CHANCE = 0.08
AURORA_CHANCE = ((60, 0.45), (50, 0.2), (44, 0.04))     # from this latitude (either side of the equator), this often
RAINBOW_CHANCE = 0.6          # when the rain clears in daylight
EARTHQUAKE_CHANCE = 0.025
SURGE_CHANCE = 0.25           # how often a spell of extreme weather has a worst-of-it in the middle

# Where the ground moves more (or less) often than most places
SEISMIC = {"suzuka": 3, "shuto": 3, "lasvegas": 1.5, "baku": 1.5, "monza": 1.2, "interlagos": 0.5, "silverstone": 0.4,
           "zandvoort": 0.3, "mexico": 3, "mexicocity": 3, "imola": 1.5, "jeddah": 0.8, "shanghai": 0.8, "dunesea": 1.5}
MAGNITUDES = (3.4, 5.2)       # felt, never damaging
INSPECTION_LAPS = (2, 3)      # behind the safety car while the track is checked
SURGE_SHARE = (0.2, 0.4)      # how much of a spell of extreme weather is the worst of it
SURGE_PACE = 1.35             # the worst of it against the weather it comes out of: slower, and more crashes
SURGE_CRASH = 1.4
WARNING_LAPS = 5              # an eclipse is known about: race control says so this many laps before

# The worst of each kind of weather, by name
SURGES = {"Blizzard": "whiteout", "Snow": "snow squall", "Typhoon": "super typhoon", "Thunderstorm": "supercell",
          "Hail": "giant hailstorm", "Downpour": "cloudburst", "Sandstorm": "haboob", "Heatwave": "heat dome",
          "Fog": "zero-visibility fog bank"}
WET = {"Rain", "Downpour", "Thunderstorm", "Typhoon", "Hail"}
DRY = {"Sunny", "Partly Cloudy", "Cloudy"}
CLEAR = {"Sunny", "Partly Cloudy"}
SKY_KINDS = ("eclipse", "bloodmoon", "meteors", "aurora")
KINDS = SKY_KINDS + ("rainbow", "earthquake", "surge")
# A forced one (for a look at it) needs its time of day: minutes after midnight
FORCED_START = {"eclipse": 13 * 60, "bloodmoon": 22 * 60, "meteors": 22 * 60, "aurora": 22 * 60}


def hour_at(track, lap, lap_seconds):
    """The hour at the track once a lap has been run."""
    return ((track.get("start_time", 14 * 60) + lap * lap_seconds / 60) / 60) % 24


def stretch(laps, wanted, rng):
    """A run of `wanted` laps somewhere inside the longest unbroken run in `laps`, or None."""
    runs, run = [], []
    for lap in laps:
        if run and lap != run[-1] + 1:
            runs.append(run)
            run = []
        run.append(lap)
    if run:
        runs.append(run)
    best = max(runs, key=len, default=[])
    if len(best) < 4:
        return None
    wanted = max(4, min(wanted, len(best)))
    first = best[0] + rng.randint(0, len(best) - wanted)
    return first, first + wanted - 1


def plan(track, lap_count, lap_seconds, rng=random, force=None):
    """
    What the sky and the ground will do during a race.

    Args:
        track (dict): The race day from backend.tracks.pick_race_day (its start time, weather,
            forecast and coordinates).
        lap_count (int): The race's laps. lap_seconds (float): A real lap, in seconds.
        force (str, optional): One of KINDS that happens whatever the dice say (if the race can
            have it at all), for tests and for a look at it.

    Returns:
        list: {"kind", "from", "to"} for each, the first and last lap it covers, in order; an
              earthquake has its "magnitude", the worst of the weather its "name" and "condition".
    """
    if lap_count < 12:
        return []
    happens = lambda kind, chance: force == kind or (force is None and rng.random() < chance)
    laps = range(2, lap_count - 1)
    hours = {lap: hour_at(track, lap, lap_seconds) for lap in laps}
    day = [lap for lap in laps if 8 <= hours[lap] < 17]
    dark = [lap for lap in laps if hours[lap] >= 20.75 or hours[lap] < 4.5]
    condition = track["weather"]["condition"]
    planned = []

    # one thing in the sky at most
    latitude = abs(track.get("coords", [0, 0])[0])
    aurora = next((chance for least, chance in AURORA_CHANCE if latitude >= least), 0.003)
    sky = None
    if happens("eclipse", ECLIPSE_CHANCE):
        span = stretch(day, round(lap_count * rng.uniform(0.18, 0.28)), rng)
        sky = span and {"kind": "eclipse", "from": span[0], "to": span[1]}
    seen = force in SKY_KINDS or condition in CLEAR        # the night sky's shows need a sky to be seen in
    if not sky and seen and happens("aurora", aurora):
        span = stretch(dark, round(len(dark) * rng.uniform(0.4, 0.7)), rng)
        sky = span and {"kind": "aurora", "from": span[0], "to": span[1]}
    if not sky and seen and happens("bloodmoon", BLOOD_MOON_CHANCE):
        span = stretch(dark, round(len(dark) * rng.uniform(0.4, 0.65)), rng)
        sky = span and {"kind": "bloodmoon", "from": span[0], "to": span[1]}
    if not sky and seen and happens("meteors", METEORS_CHANCE):
        span = stretch(dark, round(len(dark) * rng.uniform(0.25, 0.45)), rng)
        sky = span and {"kind": "meteors", "from": span[0], "to": span[1]}
    if sky:
        planned.append(sky)

    # the weather, spell by spell: a rainbow when the rain clears in daylight, and the worst of an extreme
    spells, start = [], 1
    for change in track.get("forecast", []):
        spells.append((condition, start, change["lap"]))
        if condition in WET and change["condition"] in DRY and 7 <= hours.get(change["lap"] + 1, 0) < 19 \
                and happens("rainbow", RAINBOW_CHANCE):
            last = min(lap_count - 1, change["lap"] + max(3, lap_count // 12))
            planned.append({"kind": "rainbow", "from": change["lap"] + 1, "to": last})
        condition, start = change["condition"], change["lap"] + 1
    spells.append((condition, start, lap_count))
    for spell, first, last in spells:
        first, last = max(first, 2), min(last, lap_count - 2)
        if spell in SURGES and last - first >= 5 and happens("surge", SURGE_CHANCE):
            length = max(3, round((last - first + 1) * rng.uniform(*SURGE_SHARE)))
            begins = rng.randint(first + 1, max(first + 1, last - length))
            planned.append({"kind": "surge", "from": begins, "to": min(last, begins + length - 1),
                            "name": SURGES[spell], "condition": spell})
            break

    if lap_count >= 16 and happens("earthquake", EARTHQUAKE_CHANCE * SEISMIC.get(track.get("id"), 1)):
        lap = rng.randint(3, lap_count - 8)
        planned.append({"kind": "earthquake", "from": lap, "to": lap,
                        "magnitude": round(rng.uniform(*MAGNITUDES), 1)})
    return sorted(planned, key=lambda item: item["from"])


def held(kind, track, lap_count):
    """
    One of KINDS asked for in God mode, for a screenshot: held at full strength from the grid to the
    flag (an earthquake comes on lap 3 as usual). The worst of the weather needs weather it can be
    the worst of; without it there's nothing.
    """
    if kind == "earthquake":
        return [{"kind": "earthquake", "from": 3, "to": 3, "magnitude": 4.8}] if lap_count >= 8 else []
    item = {"kind": kind, "from": 0, "to": max(0, lap_count - 1), "held": True}
    if kind == "surge":
        condition = track["weather"]["condition"]
        if condition not in SURGES:
            return []
        item.update(name=SURGES[condition], condition=condition)
    return [item]


def amount(item, lap):
    """
    How much of it there is once a lap has been run, 0 to 1: an eclipse deepens to totality in
    the middle and lifts again, the others come in over a lap or two and fade at the end.
    """
    if not item["from"] <= lap <= item["to"]:
        return 0.0
    if item.get("held"):
        return 1.0
    length = item["to"] - item["from"] + 1
    done = (lap - item["from"] + 0.5) / length
    if item["kind"] == "eclipse":
        return round(max(0.0, 1 - abs(done - 0.5) / 0.5) ** 0.6, 3)
    edge = min(3, max(1, length // 4))
    return round(min(1.0, (lap - item["from"] + 1) / edge, (item["to"] - lap + 1) / edge), 3)


# Race control's notice when each begins and when it's over
NOTICES = {
    "eclipse": ("SOLAR ECLIPSE · LIGHT FADING · LIGHTS ON", "ECLIPSE OVER · DAYLIGHT BACK"),
    "bloodmoon": ("BLOOD MOON RISING · LUNAR ECLIPSE", None),
    "meteors": ("METEOR SHOWER OVER THE CIRCUIT", None),
    "aurora": ("AURORA OVER THE CIRCUIT", None),
    "rainbow": ("RAINBOW OVER THE CIRCUIT", None),
    "earthquake": ("EARTHQUAKE · MAGNITUDE {magnitude} · TRACK INSPECTION", "TRACK INSPECTED · NO DAMAGE"),
    "surge": ("EXTREME WEATHER · {NAME}", "{NAME} EASING"),
}
WARNING = "SOLAR ECLIPSE IN {laps} LAPS · TOTALITY EXPECTED"

# What the booth says when each begins: (voice, line). {surge} is the weather's name, {magnitude} the earthquake's.
BOOTH = {
    "eclipse": [
        ("lead", "The light is going at {track}. That's the solar eclipse, right on schedule, and they're racing straight through it."),
        ("color", "It's the middle of the day and it's getting DARK. The moon is covering the sun and nobody is lifting."),
        ("stats", "Totality lasts a few minutes. The track temperature drops with it, so watch the tire pressures."),
        ("analyst", "I never raced through an eclipse. Your eyes take a lap to adjust, and so do your brake markers."),
        ("pit", "Every crew member in pit lane has the cardboard glasses on. Every one. It looks like a 3D movie down here."),
        ("mcafee", "THE SUN IS GONE! THE SUN IS GONE AND THEY ARE STILL RACING! THIS IS THE GREATEST SPORT ON EARTH!"),
        ("shaq", "I looked right at it. They told me not to. Now I see two of everything. Two leaders."),
    ],
    "bloodmoon": [
        ("lead", "Look at that moon over {track}. Deep red. A total lunar eclipse, a blood moon, hanging over the back straight."),
        ("color", "A blood moon over a night race. If you wrote this in a movie they'd say it was too much."),
        ("stats", "A blood moon is the Earth's shadow on the moon. It does nothing to the grip. It does a lot to the mood."),
        ("analyst", "Drivers are a superstitious lot. A red moon over the circuit? Half of them are touching wood they don't have."),
        ("chuck", "The moon is red. I don't like that. That's a bad sign where I come from. Where I come from everything's a bad sign."),
        ("snoop", "Moon gone red like a brake disc. That's beautiful, nephew."),
    ],
    "meteors": [
        ("lead", "Shooting stars over {track}! A meteor shower right above the circuit, and they're racing under it."),
        ("color", "Did you see that one? Straight across the sky over turn one. Make a wish, {leader}."),
        ("stats", "Those meteors are doing about forty miles a second. So for once something here is faster than the cars."),
        ("pit", "Half the crew down here is looking up instead of at the pit board. Can't blame them."),
        ("mcafee", "SHOOTING STARS! OVER A RACE! WHO BOOKED THIS?! GIVE THAT PERSON A RAISE!"),
    ],
    "aurora": [
        ("lead", "And the sky over {track} has turned green. That's the aurora, dancing right over the circuit."),
        ("color", "Green and purple curtains across the whole sky. I keep forgetting there's a race on."),
        ("stats", "The aurora is the sun's particles hitting the air sixty miles up. It won't affect the timing loops. Probably."),
        ("analyst", "You'd come out of the last corner and the whole sky is moving. You'd have to make yourself look at the apex."),
        ("shaq", "The sky is green. Nobody told me the sky could do that. I'm staying."),
    ],
    "rainbow": [
        ("lead", "The rain's gone and there's a rainbow right over {track}. A full arc, end to end."),
        ("color", "A rainbow over the circuit. And somewhere at the end of it, a dry line."),
        ("pit", "Rainbow over pit lane. First nice thing the sky has done for these crews all day."),
        ("stats", "No, there's no pot of gold. There is a trophy, and it's {togo} laps away."),
    ],
    "earthquake": [
        ("lead", "Whoa. Did you feel that? The whole booth just shook. That's an earthquake at {track}!"),
        ("color", "The cameras are shaking, the booth is shaking. That was the ground. The actual ground just moved."),
        ("stats", "Magnitude {magnitude}, they're telling us. A small one. Race control will check the track before they go green."),
        ("analyst", "In the car you wouldn't know. At speed everything shakes already. You'd find out from your engineer."),
        ("pit", "Toolboxes rolled, a tire stack went over, nobody hurt. Crews are checking their equipment down here."),
        ("mcafee", "THE EARTH MOVED! THE EARTH LITERALLY MOVED! AND {leader} DID NOT EVEN LIFT!"),
        ("chuck", "Was that an earthquake? I thought that was my stomach. No, that was an earthquake."),
    ],
    "surge": [
        ("lead", "This is as bad as it gets at {track}. They're calling it a {surge}, and the field is driving straight into it."),
        ("color", "I have never seen weather like this at a race track. A {surge}. I can barely see pit lane from here."),
        ("analyst", "In this you drive from memory. You can't see the corner, you just know where it was last lap."),
        ("stats", "Grip is down to {grip} percent. For the record, that's the lowest number I've got on this sheet."),
        ("pit", "It's chaos down here. The {surge} just took a pit board and two umbrellas with it."),
        ("mcafee", "A {surge}! AT A RACE TRACK! AND NOBODY IS STOPPING! THESE PEOPLE ARE NOT WELL AND I LOVE THEM!"),
    ],
}

# What the Feed posts: (poster, post)
POSTS = {
    "eclipse": [
        ("nws", "Solar eclipse over {city} right now. Do not look at the sun without eclipse glasses. Yes, this includes race car drivers."),
        ("news", "Darkness in the middle of the race at {track}: a total solar eclipse is passing over the circuit. The floodlights are on."),
        ("heli", "From up here you can see the moon's shadow crossing the circuit. The whole grandstand just went quiet."),
        ("fan3", "paid for a race, got a total solar eclipse for free. best ticket I ever bought"),
        ("keanu", "The moon passing in front of the sun while they race. We're all very small. It's nice."),
        ("snoop", "Sun just dipped out in the middle of the race. Respect. Everybody needs a break."),
        ("mom", "Honey are your headlights on? It got dark on TV."),
        ("pa", "Attention spectators: please do not look directly at the eclipse. Please do look directly at turn one."),
        ("ramsay", "Middle of the day and it's pitch black. Somebody's turned the sun off. Unbelievable."),
    ],
    "bloodmoon": [
        ("nws", "Total lunar eclipse visible over {city} tonight. The moon stays red for a while. Safe to look at, unlike the other kind."),
        ("fan5", "BLOOD MOON over {track} and {leader} is leading. I don't make the rules, something weird is about to happen"),
        ("vin", "Red moon over the track. Tonight we ride for family."),
        ("posty", "moon is red. track is lit. life is good"),
        ("dolly", "Well now, that moon's blushing redder than I do. Y'all be careful out there."),
        ("news", "A blood moon has risen over {track} mid-race. Astronomers call it a lunar eclipse. The paddock calls it an omen."),
        ("dogs", "Blood moon special at Stand C: everything comes with extra ketchup."),
        ("eilish", "the moon is red and the cars are loud. this is my kind of night"),
    ],
    "meteors": [
        ("nws", "Meteor shower peaking over {city} tonight. Clear skies at {track}: you won't get a better seat."),
        ("fan2", "meteor shower during a night race. I have peaked. nothing will ever top this"),
        ("heli", "Pilot here. A shooting star just went past the windscreen. We're staying up here all night."),
        ("mcconaughey", "Shooting stars over {city}. Each one travelled a billion years to burn up over a car race. Alright, alright."),
        ("keanu", "Somebody asked what I wished for. I said a clean race. And maybe a second meteor."),
        ("taylor", "shooting stars over the back straight. writing this one down"),
        ("timing", "For reference: meteor, 70 km/s. Fastest car through the speed trap tonight: considerably less."),
    ],
    "aurora": [
        ("nws", "Strong geomagnetic storm tonight. Aurora visible over {city}, which doesn't happen often. Look up between laps."),
        ("fan7", "the aurora AND a race. my camera roll is 400 photos of green sky and one blurry car"),
        ("heli", "The aurora from the helicopter. Twenty years flying. Never had a night like this."),
        ("sheeran", "Green sky over {track}. Might write a song about it. Probably will."),
        ("news", "The aurora has appeared over {track} during the race. Drivers report it is \"a bit distracting\"."),
        ("clarkson", "The sky has gone green. Either that's the aurora or somebody's dropped something in the atmosphere."),
    ],
    "rainbow": [
        ("fan1", "rainbow over the track after all that. worth getting soaked for"),
        ("dolly", "The way I see it, if you want the rainbow, you gotta put up with the rain. Told y'all."),
        ("nws", "Showers clearing {city}. Rainbow reported over {track}. You're welcome."),
        ("mom", "A rainbow!! Take a picture for me. Not while driving."),
        ("martha", "A rainbow over the circuit. It's a good thing."),
    ],
    "earthquake": [
        ("nws", "Magnitude {magnitude} earthquake near {city}. Light shaking, no damage expected. Yes, we know there's a race on."),
        ("news", "A small earthquake, magnitude {magnitude}, has shaken {track} mid-race. The track is being checked."),
        ("fan4", "did the grandstand just move or have I had too much sun"),
        ("fan6", "earthquake at the race. my nachos are on the person in front of me. sorry sir"),
        ("marshal", "Marshal post 7: felt it. Track surface looks fine. Kerbs fine. My coffee, not fine."),
        ("rock", "The ground shook at {track}. Wasn't me this time."),
        ("steiner", "An earthquake. Of course. We finally have a good race and the planet says no."),
        ("mom", "Was that an earthquake?? Call me after the race. Not during."),
        ("insure", "A reminder to our customers that \"the track moved\" is covered. Read your policy. Page 40."),
    ],
    "surge": [
        ("nws", "Dangerous conditions at {track}: a {surge} is over the circuit now. If you're in the grandstands, get under cover."),
        ("wx", "Radar over {city} is the worst I've seen all year. That's a {surge} sitting right on the track."),
        ("news", "A {surge} has hit {track} mid-race. Race control is watching it lap by lap."),
        ("fan8", "{surge} at the track. I can't see the cars. I can't see my own hand. 10/10 would attend again"),
        ("heli", "Helicopter is on the ground. Nobody flies in a {surge}. Good luck to the people still racing in it."),
        ("steiner", "A {surge}. Fantastic. Next week maybe a volcano."),
        ("clarkson", "They're still racing. In a {surge}. I've said some stupid things in my life but never \"carry on\" in this."),
        ("mom", "They're still driving in that?? Somebody tell them to pull over."),
    ],
}

# What a driver says on the radio: (mood, line)
RADIO = {
    "eclipse": [
        ("funny", "Who turned the lights off? I'm serious. I can't see my dash."),
        ("calm", "It's getting dark out here. Eclipse, right? Lights are on. I'm fine."),
        ("cocky", "I don't need the sun. I know where the track goes."),
        ("angry", "Nobody said anything about racing in the dark at lunchtime!"),
        ("funny", "Am I allowed to look at it? Just a little? No? Okay."),
    ],
    "bloodmoon": [
        ("funny", "Is the moon supposed to be that colour? Asking for a friend. The friend is me."),
        ("calm", "Red moon over turn three. Pretty. Gap to the car behind, please."),
        ("cocky", "Blood moon. Good. I drive better when it's dramatic."),
        ("funny", "If I turn into a werewolf, tell the stewards it wasn't a track limits thing."),
    ],
    "meteors": [
        ("funny", "Something just went across the sky. Was that debris? Very fast debris?"),
        ("calm", "Shooting stars. Okay. I made a wish. It was about tire wear."),
        ("cocky", "Even the sky wants to watch this lap."),
        ("funny", "Tell race control there's unsafe releases happening in space."),
    ],
    "aurora": [
        ("funny", "The sky is green. Is my visor broken? Tell me my visor's not broken."),
        ("calm", "That's the aurora. Wow. Sorry. Focused. I'm focused."),
        ("happy", "I've wanted to see this my whole life. Didn't think it'd be at two hundred miles an hour."),
        ("cocky", "Nice light show. Tell them it's for me."),
    ],
    "rainbow": [
        ("happy", "There's a rainbow over the last corner. Okay, that's nice. That's actually nice."),
        ("funny", "Rainbow ahead. Do I get points for driving through it?"),
        ("calm", "Rain's gone, rainbow's out. Track's drying on the line."),
    ],
    "earthquake": [
        ("funny", "Did I hit something or did the planet hit me?"),
        ("calm", "Something felt strange through the wheel. An earthquake? Seriously? Car's fine."),
        ("angry", "The track MOVED. I had that corner and the track moved!"),
        ("funny", "I'd like it noted that I kept it out of the wall during an earthquake."),
        ("cocky", "I felt nothing. I was already shaking the ground."),
    ],
    "surge": [
        ("angry", "This is insane! I can't see anything! Why are we still racing?"),
        ("funny", "I'm driving by smell at this point. I can smell the hot dogs at turn four. That's my marker."),
        ("calm", "Visibility is zero. I'm using the wall as a reference. Not touching it. Mostly."),
        ("cocky", "Everybody else is scared. Good. This is where I make time."),
        ("funny", "Tell my family I love them. And tell the strategist I told him so."),
    ],
}
