""" The race's highlights, for the finished screen: the story of the race, told the way you'd tell
it to someone who wasn't there: about twenty posts for a quiet race, up to thirty for one where a
lot happened (a safety car, the lead changing and staying changed, a penalty, a front-runner who
didn't finish, a turn in the weather each get their own; past thirty, the ones that changed the
race least give way: they're highlights). They are
the best of the Feed: every one of them is a post in the Feed too, marked as a highlight there.
Each is worked out from what happened (the grid, the laps led, the stops and stints, the crashes
and safety cars, the weather, the stages, the retirements, the lap times), so no two races read
alike. In the order they're told:

  the headline          an outlet's report of who won and how
  the race as it went   the start, each stage's end, each safety car, the weather turning, the
                        move that won it, in the order they happened
  each player's race    their team's debrief: what worked, what cost time, in figures
  the analysis          what the Stats tab's charts show, in words: who led, how the stops fell,
                        who had the pace, who was steadiest, the fastest lap
  the others            the climber, the one who went backwards, who didn't finish
  the finish            the last ten laps, then the first three in the press conference
  to close              the awards, the race in numbers, the winner's radio, one star's reaction
"""

import re
import statistics

from backend.car_ai import AI
from backend.names import surname

# Who tells the story, by the kind of race
OUTLETS = {
    "f1": ["Sky Sports F1", "Formula 1", "The Race", "Autosport", "ESPN F1", "BBC Sport"],
    "nascar": ["FOX Sports", "NBC Sports", "NASCAR.com", "The Athletic", "ESPN", "Jayski"],
    "other": ["ESPN", "Sky Sports", "The Athletic", "Motorsport.com", "BBC Sport", "Autosport"],
}
STUCK = 3                   # laps a new leader has to stay in front for the change of lead to be told
MOST = 30                   # the most highlights a race has: past it, the least telling give way
# how much each kind of story tells about the race (100: always told); the things that happened
# along the way get theirs where they're told, by how much they changed
WEIGHT = {"headline": 100, "lead": 100, "strategy": 100, "pace": 100, "finish": 100, "numbers": 100, "fastest": 65,
          "out": 62, "climber": 60, "awards": 58, "steady": 55, "course": 50, "slide": 25}

# Famous people reacting to the race, between the stories: made-up lines, harmless jokes about
# what happened. Each is (who, handle, line); the line is filled with the race's facts. The ones
# under a situation only come up when it happened; "any" fits every race.
STARS = {
    "tiesto": ("Tiësto", "tiesto"), "gaga": ("Lady Gaga", "ladygaga"), "rockstar": ("Rockstar Games", "RockstarGames"),
    "guetta": ("David Guetta", "davidguetta"), "snoop": ("Snoop Dogg", "SnoopDogg"),
    "drake": ("Drake", "Drake"), "rock": ("Dwayne Johnson", "TheRock"), "ramsay": ("Gordon Ramsay", "GordonRamsay"),
    "beast": ("MrBeast", "MrBeast"),
}
REACTIONS = {
    "dominant": [
        ("tiesto", "{winner} led {led} of {laps} laps. That's a longer set than my Ibiza closing night. Respect."),
        ("gaga", "{winner} led {led} laps at {track} and never looked back. Some of us are just born for the front."),
        ("guetta", "{winner} led {led} of {laps} at {track}. Playing this one on the main stage tonight."),
    ],
    "close": [
        ("gaga", "{margin} seconds?! I've held a note longer than that. What a finish at {track}."),
        ("drake", "{second} lost by {margin}s. I know that feeling. Wrote a whole album about it."),
    ],
    "comeback": [
        ("rockstar", "{winner} from P{start} to the win at {track}. Our missions aren't scripted that well. GTA VI, see you soon."),
        ("rock", "P{start} to P1. That's not luck. That's work. {winner}, respect."),
        ("tiesto", "From P{start} to P1. {winner} just built the perfect drop."),
    ],
    "chaos": [
        ("ramsay", "{crashes} crashes at {track}. That's not a race, that's my kitchen on a Friday night."),
        ("rockstar", "{crashes} crashes and a safety car. Looks like a normal afternoon in Vice City. GTA VI, coming soon."),
    ],
    "player_bad": [
        ("snoop", "{player} finished P{place}. Ain't nothin' but a G thing, come back stronger next time."),
        ("drake", "{player} P{place}. Started from the bottom, still there. We go again."),
    ],
    "player_good": [
        ("rock", "{player} P{place}! Can you smell what {player} is cooking?"),
        ("beast", "{player} finished P{place} at {track}. Giving {player} $10,000 for that drive. Check your DMs."),
    ],
    "any": [
        ("rockstar", "Somebody clip {winner}'s last lap at {track}. That's getting a GTA VI mission named after it."),
        ("tiesto", "Remixing {winner}'s winning lap at {track}. Drops next week."),
        ("beast", "First to the flag at {track} gets $10,000. {winner}, check your DMs."),
        ("gaga", "{winner} at {track}. Applause, applause, applause."),
        ("guetta", "{winner} won at {track} and I've already got the remix in my head."),
    ],
}


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 'es' if word.endswith(('sh', 'ch', 's', 'x')) else 's'}"


def seconds(value):
    """A margin as a timing screen writes it: 0.004 (a photo finish), 0.32, 7.3."""
    return f"{value:.3f}" if value < 0.1 else f"{value:.2f}" if value < 10 else f"{value:.1f}"


def span(value):
    """A stretch of time lost or won: 48.8s, or 3m 12s past a minute and a half."""
    return f"{value:.1f}s" if value < 90 else f"{int(value // 60)}m {int(value % 60):02d}s"


def ordinal(number):
    """4 as "4th"."""
    return f"{number}{'th' if 10 <= number % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')}"


def place_text(place):
    return f"P{place}"


def stories(race, order, started, finished, rng):
    """
    The race told in a few stories, the headline first.

    Args:
        race (Race): The finished race.
        order (list): The cars in finishing order (a car out of the race behind the running ones).
        started, finished (dict): Each car number's place on the grid and at the flag.
        rng: The race's own random draw, so the wording varies from race to race.

    Returns:
        list: {"id", "kind": "report", "stats", "press", "team", "radio" or "reaction", "by": who
        says it, "role": what they are, "title": the headline (none on a quote), "text": a sentence
        or two}; a driver's or a player's carries the car's "number", a player's team its "slot".
    """
    if len(order) < 3:
        return []
    laps = race.lap_count
    track = (race.track or {}).get("short", "the track")
    out = {entry["car"].number: entry for entry in race.retired}
    running = [car for car in order if car.number not in out]
    led = lambda car: race.laps_led.get(car.number, 0)
    grid = lambda car: started.get(car.number, finished[car.number])
    median_stops = statistics.median(car.pit_stops for car in running) if running else 0
    # who led each lap, from the trace
    leaders = [(entry["lap"], min(entry["gaps"], key=entry["gaps"].get)) for entry in race.trace if entry["lap"] >= 1 and entry["gaps"]]
    by_number = {car.number: car for car in order}
    told = {}                            # the stories, by what they're about (put in order at the end)

    def tell(about, title, text, kind="report", lap=None, weight=None):
        told.setdefault(about, []).append({"kind": kind, "role": "Report" if kind == "report" else "Analysis", "title": title,
                                           "text": text, "lap": lap, "weight": WEIGHT[about] if weight is None else weight})

    def quote(car, text):
        return {"kind": "press", "role": "Press conference", "by": car.name, "number": car.number, "title": "", "text": text}

    # the safety car periods, and the laps each car came out of the pits on (a stop is made between laps)
    periods, since = [], None
    for event in race.events:
        if event["kind"] == "control" and event.get("code") == "sc_out" and since is None:
            since = event["lap"]
        elif event["kind"] == "control" and event.get("code") == "green" and since is not None:
            periods.append((since, event["lap"]))
            since = None
    if since is not None:
        periods.append((since, laps))
    stop_cost = race.real(race.pit_time)
    place_on = lambda entry, car: (sorted(entry["gaps"], key=entry["gaps"].get).index(car.number) + 1
                                   if car.number in entry["gaps"] else None)

    def debrief(car):
        """A player's team on their race: where it started and finished, what worked, what cost time."""
        p, place, begin = surname(car.name), finished[car.number], grid(car)
        item = {"kind": "team", "role": "Debrief", "by": f"{car.name}'s team", "number": car.number, "slot": car.ai_or_player}
        if car.number in out:
            entry = out[car.number]
            cause = "A crash" if entry["cause"] == "crash" else "A mechanical failure"
            return {**item, "title": f"{p}: race over on lap {entry['laps']}",
                    "text": f"{cause} ended it on lap {entry['laps']}, from {place_text(begin)} on the grid. Nothing the pit wall could do from there."}
        good, bad = [], []
        opening = place_on(race.trace[1], car) if len(race.trace) > 1 else None
        if opening and begin - opening >= 2:
            good.append((begin - opening, f"{plural(begin - opening, 'place')} made up on the opening lap"))
        elif opening and opening - begin >= 2:
            bad.append((opening - begin, f"{plural(opening - begin, 'place')} lost on the opening lap"))
        late = place_on(race.trace[-11], car) if len(race.trace) > 11 else None
        if late and late - place >= 2:
            good.append((late - place, f"{plural(late - place, 'place')} gained in the last ten laps"))
        elif late and place - late >= 2:
            bad.append((place - late, f"{plural(place - late, 'place')} lost in the last ten laps"))
        if car.pit_stops < median_stops:
            good.append((3, f"{plural(car.pit_stops, 'stop')} when most made {median_stops:g}, about {round((median_stops - car.pit_stops) * stop_cost)}s saved in the pit lane"))
        elif car.pit_stops > median_stops:
            extra = car.pit_stops - median_stops
            bad.append((3 * extra, f"{plural(car.pit_stops, 'stop')} when most made {median_stops:g}, about {round(extra * stop_cost)}s more in the pit lane"))
        came_out = [stint[0] for stint in race.stints.get(car.number, [])[1:]]
        cheap = [lap for lap in came_out if any(first <= lap - 1 <= last or first <= lap <= last for first, last in periods)]
        if cheap:
            good.append((2.5, f"a stop under the safety car on lap {cheap[0] - 1 or 1}, when it costs the least"))
        for event in race.events:
            if event["kind"] == "penalty" and event.get("car") == car.number:
                why = event["text"].replace(car.name, "").strip(" ,")
                time = re.match(r"^(.*), (\d+)s penalty$", why)
                bad.append((4, f"a {time.group(2)}s penalty ({time.group(1)})" if time else f"a penalty ({why})"))
                break
        if car is not winner:
            behind = race.real(car.total_race_time - winner.total_race_time)
            on_track = (behind - max(0, car.pit_stops - winner.pit_stops) * stop_cost) / max(1, laps)
            if on_track >= 0.5:
                bad.append((min(6, on_track * 3), f"{on_track:.2f}s a lap off {w}'s pace, {span(on_track * laps)} over the race"))
            elif 0 <= on_track < 0.3:
                good.append((2, f"race pace within {max(on_track, 0.01):.2f}s a lap of {w}"))
        top = lambda factors: [text for _, text in sorted(factors, key=lambda factor: -factor[0])[:2]]
        summary = f"{place_text(begin)} on the grid, {place_text(place)} at the flag."
        if not good and not bad:
            summary += " A steady race: nothing gained, nothing thrown away."
        text = summary
        if good:
            text += f" What worked: {' and '.join(top(good))}."
        if bad:
            text += f" What cost time: {' and '.join(top(bad))}."
        # (the card lists what worked and what cost time under the summary; the Feed has it as one line)
        item.update(summary=summary, worked=top(good), cost=top(bad))
        if car is winner:
            title = f"How {p} won it"
        elif begin - place >= 3 or place <= 3:
            title = rng.choice([f"What went right for {p}", f"{p}: {place_text(begin)} to {place_text(place)}"])
        elif place - begin >= 3:
            title = f"What went wrong for {p}"
        else:
            title = f"{p}'s debrief"
        return {**item, "title": title, "text": text}

    # ---- the headline: how the winner won it ----
    winner, second, third = order[0], order[1], order[2]
    w, start = surname(winner.name), grid(winner)
    margin = race.real(second.total_race_time - winner.total_race_time) if second.number not in out else None
    took = next((lap for lap, number in leaders if number == winner.number), None)
    event = ((race.track or {}).get("event") or {}).get("title")     # the race's title, where it has one
    if start == 1 and led(winner) >= 0.8 * laps:
        title = rng.choice([f"{w} wins from pole, never headed", f"Lights to flag for {w}", f"{w} owns {track}"])
    elif start == 1:
        title = rng.choice([f"{w} turns pole into the win", f"{w} does it from the front"])
    elif start >= 6:
        title = rng.choice([f"{w} wins from {place_text(start)}", f"From {place_text(start)} to the top step: {w}"])
    elif event:
        title = rng.choice([f"{w} wins the {event}", f"{w} takes the {event}"])
    else:
        title = rng.choice([f"{w} takes {track}", f"{w} wins at {track}"])
    if led(winner) >= laps:
        sentence = rng.choice([f"{winner.name} led every one of the {laps} laps", f"Nobody else led a lap: {winner.name} had all {laps}"])
    elif took and took > 1:
        sentence = rng.choice([f"{winner.name} took the lead on lap {took} and led {led(winner)} of {laps} laps from there",
                               f"{winner.name} didn't hit the front until lap {took}, then led {led(winner)} of the {laps} laps"])
    else:
        sentence = f"{winner.name} led {plural(led(winner), 'lap')} of {laps}"
    if winner.pit_stops < median_stops:
        sentence += f", one stop fewer than most of the field ({plural(winner.pit_stops, 'stop')})"
    elif winner.pit_stops > median_stops:
        sentence += f", and made an extra stop pay ({plural(winner.pit_stops, 'stop')})"
    sentence += "."
    if event and event not in title:
        sentence = f"The {event} goes to {winner.name}. " + sentence
    if margin is not None:
        sentence += f" {surname(second.name)} was {seconds(margin)}s back at the flag." if margin < 10 else f" {surname(second.name)} finished {seconds(margin)}s behind."
    tell("headline", title, sentence)

    # ---- the race as it went ----
    # the start: who had pole, who led lap one, who made the best start
    pole = min(order, key=grid)
    if len(race.trace) > 1:
        after_one = {car.number: place_on(race.trace[1], car) for car in order}
        ahead = next((car for car in order if after_one.get(car.number) == 1), None)
        text = f"{pole.name} started on pole"
        text += " and led the first lap." if ahead is pole else f", but {surname(ahead.name)} led at the end of lap one." if ahead else "."
        movers = [car for car in order if after_one.get(car.number) and car is not ahead]
        jump = max(movers, key=lambda car: grid(car) - after_one[car.number], default=None)
        if jump and grid(jump) - after_one[jump.number] >= 2:
            text += f" {jump.name} made the best start, {place_text(grid(jump))} to {place_text(after_one[jump.number])} on the opening lap."
        tell("course", rng.choice(["Lights out", "The start", f"Lap one at {track}"]), text, lap=1, weight=90)

    # each stage's end (NASCAR)
    for stage in getattr(race, "stage_winners", []) or []:
        car = by_number.get(stage["number"])
        text = f"{stage['name']} won stage {stage['stage']} on lap {stage['lap']}"
        if car is winner:
            text += ", and went on to win the race."
        elif car is not None and car.number in out:
            text += f", then was out of the race by lap {out[car.number]['laps']}."
        elif car is not None:
            text += f"; {surname(car.name)} finished {place_text(finished[car.number])}."
        else:
            text += "."
        tell("course", f"Stage {stage['stage']} to {surname(stage['name'])}", text, lap=stage["lap"] + 0.5, weight=85)

    # each safety car (a stage break's caution is the stage's story): who brought it
    # out, how many took the cheap stop, and who led when it pulled in
    stop_laps = {car.number: {stint[0] for stint in race.stints.get(car.number, [])[1:]} for car in order}
    called = [event for event in race.events if event["kind"] == "control" and event.get("code") == "sc_out" and event["lap"] >= 1]
    cautions = [event for event in called if "STAGE" not in event["text"]]
    sc_word = "caution" if race.mode == "nascar" else "safety car"
    caution = cautions[0] if cautions else None
    for index, event in enumerate(cautions):
        lap = event["lap"]
        virtual = "VIRTUAL" in event["text"]
        car_word = "virtual safety car" if virtual else sc_word
        until = next((last for first, last in periods if first <= lap <= last), lap)
        crashed = [by_number[crash["car"]] for crash in race.events if crash["kind"] == "crash" and crash["lap"] == lap and crash["car"] in by_number]
        before = next((number for at, number in reversed(leaders) if at < lap), None)
        after = next((number for at, number in leaders if at >= until + 1), None)
        if len(crashed) >= 3:
            text = f"A {len(crashed)}-car crash on lap {lap}, {crashed[0].name} among them, brought out the {car_word}"
        elif len(crashed) == 2:
            text = f"{crashed[0].name} and {crashed[1].name} crashed on lap {lap} and brought out the {car_word}"
        elif crashed:
            text = f"{crashed[0].name} crashed on lap {lap} and brought out the {car_word}"
        else:
            text = f"The {car_word} came out on lap {lap}"
        stopped = sum(1 for car in order if any(lap <= came_out - 1 <= until or lap <= came_out <= until for came_out in stop_laps[car.number]))
        if stopped:
            text += f"; {plural(stopped, 'car')} took the cheap stop"
        turned = bool(before and after and before != after and after in by_number)
        if turned:
            text += f". When it pulled in, {surname(by_number[after].name)} was leading."
        else:
            text += ", and the field bunched up again." if not virtual else ", and the gaps froze where they were."
        title = rng.choice([f"Lap {lap} changed the race", "The turning point"]) if turned and index == 0 \
            else f"{car_word.capitalize()}, lap {lap}" if index == 0 else f"{car_word.capitalize()} again, lap {lap}"
        # the first one and the ones that changed who led tell the most
        tell("course", title, text, lap=lap, weight=(80 if index == 0 else 45) + (15 if turned else 0) + min(10, 2 * len(crashed)))
    # what the sky and the ground did (backend/phenomena.py): rare enough to be told every time
    for item in getattr(race, "phenomena", []):
        kind, first, last = item["kind"], item["from"], item["to"]
        if first > race.lap - 1:
            continue
        over = f"laps {first} to {last}" if last > first else f"lap {first}"
        title, text = {
            "eclipse": ("Racing through an eclipse", f"A solar eclipse took the daylight away over {over}: the field raced through totality with the lights on."),
            "bloodmoon": ("Under a blood moon", f"The moon turned red over {track} from lap {first}, a total lunar eclipse hanging over the circuit."),
            "meteors": ("Shooting stars over the track", f"A meteor shower crossed the sky over {over}. Nobody lifted to make a wish."),
            "aurora": ("The aurora came out", f"From lap {first} the sky over {track} was green: the aurora, right over the circuit."),
            "rainbow": ("A rainbow after the rain", f"The rain cleared and a rainbow stood over {track} from lap {first}."),
            "earthquake": ("The ground shook", f"A magnitude {item.get('magnitude')} earthquake shook {track} on lap {first}. The track was checked and found sound."),
            "surge": (f"Into the {item.get('name')}", f"The weather was at its worst over {over}: a {item.get('name')}, slower and riskier than anything else all day."),
        }[kind]
        tell("course", title, text, lap=first, weight=90)
    # the weather, when it mattered: the track getting wet, or drying out again
    wet = lambda word: any(key in str(word or "").lower() for key in ("rain", "storm", "drizzle", "downpour", "shower", "snow", "wet", "damp", "flood"))
    for turn in (event for event in race.events if event["kind"] == "weather" and event.get("code") == "change" and event["lap"] >= 1):
        surface = turn["text"].split("TRACK ")[-1].lower() if "TRACK " in turn["text"] else ""
        was, now = turn.get("was") or "", str(turn.get("condition") or "")
        if wet(surface) and not wet(was):
            crashes_after = sum(1 for event in race.events if event["kind"] == "crash" and event["lap"] >= turn["lap"])
            text = f"{now} arrived on lap {turn['lap']} and the track went {surface}"
            text += f": {plural(crashes_after, 'crash')} followed." if crashes_after else ", and nobody put a wheel wrong."
            tell("course", rng.choice(["The weather turned", f"{now} on lap {turn['lap']}"]), text, lap=turn["lap"],
                 weight=40 if any(item["title"] in ("The weather turned", "Drying out") or " on lap " in item["title"] for item in told.get("course", [])) else 75)
        elif wet(was) and not wet(surface):
            tell("course", "Drying out", f"The {was.lower()} cleared on lap {turn['lap']} and the track dried out; the race was there for whoever got the timing right.",
                 lap=turn["lap"], weight=50)

    # the move that won it: the last time the lead changed hands
    changes = [(lap, before, number) for (_, before), (lap, number) in zip(leaders, leaders[1:]) if before != number]
    if changes and changes[-1][2] == winner.number and changes[-1][1] in by_number:
        lap, loser = changes[-1][0], by_number[changes[-1][1]]
        if lap in stop_laps[loser.number]:
            text = f"{winner.name} took the lead when {surname(loser.name)} pitted on lap {lap}, and kept it to the flag."
        else:
            text = rng.choice([f"{winner.name} took the lead from {surname(loser.name)} on lap {lap} and never gave it back.",
                               f"Lap {lap}: {w} past {surname(loser.name)} for the lead, and that was the race."])
        tell("course", rng.choice(["The winning move", f"Lap {lap}: the lead changes for good"]), text, lap=lap, weight=95)

    # every other time the lead changed and stayed changed for a few laps (not a shuffle through the stops)
    led_on = dict(leaders)
    for lap, before, number in changes[:-1] if changes and changes[-1][2] == winner.number else changes:
        if before not in by_number or number not in by_number or any(led_on.get(lap + ahead) != number for ahead in range(STUCK)):
            continue
        taker, loser = by_number[number], by_number[before]
        if lap in stop_laps[loser.number]:
            text = f"{taker.name} took over at the front when {surname(loser.name)} pitted on lap {lap}."
        elif loser.number in out and out[loser.number]["laps"] <= lap:
            text = f"{taker.name} inherited the lead on lap {lap} when {surname(loser.name)} went out."
        else:
            text = rng.choice([f"{taker.name} passed {surname(loser.name)} for the lead on lap {lap}.",
                               f"Lap {lap}: {surname(taker.name)} got by {surname(loser.name)} and into the lead."])
        stayed = next((ahead for ahead in range(1, laps) if led_on.get(lap + ahead) != number), 0)
        text += f" {surname(taker.name)} stayed there for {plural(stayed, 'lap')}."
        tell("course", f"Lap {lap}: {surname(taker.name)} leads", text, lap=lap + 0.2, weight=30 + min(35, round(100 * stayed / laps)))

    # every penalty (a car with several gets them in one post)
    penalised = {}
    for event in race.events:
        if event["kind"] == "penalty" and event.get("car") in by_number and event["lap"] >= 1:
            penalised.setdefault(event["car"], []).append(event)
    for number, given in penalised.items():
        car = by_number[number]
        why = given[0]["text"].replace(car.name, "").strip(" ,")
        if len(given) == 1:
            tell("course", f"Penalty for {surname(car.name)}", f"{car.name} {why}, on lap {given[0]['lap']}.", lap=given[0]["lap"] + 0.4,
                 weight=35 if isinstance(car, AI) else 70)
        else:
            on = ", ".join(str(event["lap"]) for event in given[:-1]) + f" and {given[-1]['lap']}"
            tell("course", f"{len(given)} penalties for {surname(car.name)}",
                 f"{car.name} was penalised {len(given)} times, on laps {on}. The first: {why}.", lap=given[0]["lap"] + 0.4,
                 weight=40 if isinstance(car, AI) else 72)

    # every front-runner who didn't finish: out of the first five, or after leading
    for entry in sorted(out.values(), key=lambda entry: entry["laps"]):
        car, gone = entry["car"], entry["laps"]
        last = next((lapped for lapped in reversed(race.trace) if lapped["lap"] < gone and car.number in lapped["gaps"]), None)
        place = place_on(last, car) if last else None
        if isinstance(car, AI) and place and (place <= 5 or led(car)):
            how = "a crash" if entry["cause"] == "crash" else "a mechanical failure"
            text = f"{car.name} was running {place_text(place)} when {how} ended the race on lap {gone}"
            text += f", after leading {plural(led(car), 'lap')}." if led(car) else "."
            tell("course", rng.choice([f"Heartbreak for {surname(car.name)}", f"{surname(car.name)} out from {place_text(place)}"]), text, lap=gone + 0.3,
                 weight=45 + min(30, round(100 * led(car) / laps)) + (10 if place == 1 else 0))

    # ---- the analysis: what the Stats tab's charts show, in words ----
    # who led
    shares = sorted(((race.laps_led.get(car.number, 0), car) for car in order if race.laps_led.get(car.number, 0)), key=lambda share: -share[0])
    if race.lead_changes and len(shares) > 1:
        named = ", ".join(f"{surname(car.name)} {count}" for count, car in shares[:4])
        tell("lead", plural(race.lead_changes, "lead change"),
             f"The lead changed hands {'once' if race.lead_changes == 1 else 'twice' if race.lead_changes == 2 else f'{race.lead_changes} times'}"
             f" between {len(shares)} drivers. Laps led: {named}"
             + (f", and {len(shares) - 4} more." if len(shares) > 4 else "."), kind="stats")
    else:
        tell("lead", "One leader all day", f"{winner.name} led every lap that counted: nobody else saw the front of this race.", kind="stats")

    # how the stops fell
    times = {0: "didn't stop", 1: "stopped once", 2: "stopped twice"}
    counts = sorted({car.pit_stops for car in running})
    split = ", ".join(f"{sum(1 for car in running if car.pit_stops == count)} {times.get(count, f'stopped {count} times')}" for count in counts)
    names = {"S": "soft", "M": "medium", "H": "hard"}
    stints = race.stints.get(winner.number, [])
    came_out = [str(stint[0] - 1) for stint in stints[1:]]
    on_laps = (" on lap " + came_out[0]) if len(came_out) == 1 else (" on laps " + ", ".join(came_out[:-1]) + " and " + came_out[-1]) if 1 < len(came_out) <= 5 else ""
    if stints and stints[0][2]:
        plan = f"{w} ran {', then '.join(names.get(stint[2], stint[2]) for stint in stints)}" + (f", stopping{on_laps}." if came_out else ", without a stop.")
    else:
        plan = f"{w} made {plural(winner.pit_stops, 'stop')}{on_laps}."
    tell("strategy", rng.choice(["How the stops fell", "The strategy call", "Strategy"]),
         f"Of the {len(running)} finishers, {split}. {plan}", kind="stats")

    # who had the pace, and who was steadiest: each car's laps under green, the stops' laps left out
    clock = lambda entry, number: entry["leader"] + entry["gaps"][number]
    neutral = lambda lap: any(first <= lap <= last for first, last in periods)
    pace = []
    for car in running:
        green = [clock(entry, car.number) - clock(before, car.number) for before, entry in zip(race.trace, race.trace[1:])
                 if entry["lap"] > 1 and car.number in entry["gaps"] and car.number in before["gaps"]
                 and not neutral(entry["lap"]) and entry["lap"] not in stop_laps[car.number]]
        if len(green) >= 5:
            middle = statistics.median(green)
            steady = [lap for lap in green if lap < middle * 1.04]
            pace.append((middle, statistics.stdev(steady) if len(steady) > 1 else 0, car))
    if len(pace) >= 3:
        quick = sorted(pace, key=lambda row: row[0])
        best_pace = quick[0][0]
        text = (f"On race pace (the median lap under green) {quick[0][2].name} was quickest at {race.lap_text(best_pace)}, "
                f"then {surname(quick[1][2].name)} +{race.real(quick[1][0] - best_pace):.2f}s and {surname(quick[2][2].name)} +{race.real(quick[2][0] - best_pace):.2f}s.")
        rank = next((index for index, row in enumerate(quick, start=1) if row[2] is winner), None)
        if rank and rank > 3:
            text += f" {w} won it with the {ordinal(rank)} quickest car on the day."
        elif rank == 1:
            text += " The quickest car won."
        tell("pace", rng.choice(["Who had the pace", "The pace, lap for lap"]), text, kind="stats")
        calm = sorted(pace, key=lambda row: row[1])
        tell("steady", rng.choice([f"{surname(calm[0][2].name)}, the metronome", "Lap after lap"]),
             f"{calm[0][2].name} was the steadiest: green-flag laps within ±{race.real(calm[0][1]):.3f}s of each other. "
             f"{surname(calm[-1][2].name)} was the most up and down, ±{race.real(calm[-1][1]):.3f}s.", kind="stats")

    # the fastest lap
    best = race.fastest_lap or {}
    if best.get("number") in by_number:
        quickest = by_number[best["number"]]
        text = f"{race.lap_text(best['time'])} on lap {best['lap']}"
        text += "." if quickest is winner else f", though it only bought {place_text(finished[quickest.number])}."
        tell("fastest", f"Fastest lap: {surname(quickest.name)}", f"{quickest.name} set the race's quickest lap, {text}")

    # ---- the others: the climber, the one who went backwards, who didn't finish ----
    if running:
        movers = sorted(running, key=lambda car: finished[car.number] - grid(car))
        mover = movers[0]
        gained = grid(mover) - finished[mover.number]
        if gained >= 4 and mover is not winner and isinstance(mover, AI):
            tell("climber", rng.choice([f"{surname(mover.name)}, the climber", "Drive of the day?", f"{surname(mover.name)} through the field"]),
                 rng.choice([f"{mover.name} started {place_text(grid(mover))} and finished {place_text(finished[mover.number])}: {plural(gained, 'place')}, more than anyone made up.",
                             f"Nobody gained more than {mover.name}, {place_text(grid(mover))} on the grid and {place_text(finished[mover.number])} at the flag."]))
        # and anyone else who made up a lot (six places or more)
        for other in movers[1:3]:
            more = grid(other) - finished[other.number]
            if more >= 6 and other is not winner and isinstance(other, AI):
                tell("climber", f"{surname(other.name)} too: +{more}",
                     f"{other.name} came from {place_text(grid(other))} to {place_text(finished[other.number])}, {plural(more, 'place')} made up.", weight=20)
        slider = max(running, key=lambda car: finished[car.number] - grid(car))
        lost = finished[slider.number] - grid(slider)
        if lost >= 4 and isinstance(slider, AI):
            tell("slide", rng.choice([f"A long day for {surname(slider.name)}", "Going backwards"]),
                 f"{slider.name} started {place_text(grid(slider))} and finished {place_text(finished[slider.number])}: {plural(lost, 'place')} lost, more than anyone.")
    if out:
        lines = [f"{entry['car'].name} ({'crash' if entry['cause'] == 'crash' else 'mechanical'}, lap {entry['laps']})"
                 for entry in sorted(out.values(), key=lambda entry: entry["laps"])]
        tell("out", f"{plural(len(lines), 'car')} out", "Out of the race: " + ", ".join(lines) + ".")

    # ---- the finish: the last ten laps between the first two ----
    s2 = surname(second.name)
    if margin is not None and margin < 1:
        tell("finish", rng.choice([f"Decided by {seconds(margin)}s", "Down to the line"]),
             f"{s2} ran {w} all the way to the flag and lost by {seconds(margin)}s"
             + (f", after {plural(race.lead_changes, 'lead change')}." if race.lead_changes else "."))
    elif margin is not None and len(race.trace) > 11 and {winner.number, second.number} <= set(race.trace[-11]["gaps"]):
        then = race.real(race.trace[-11]["gaps"][second.number] - race.trace[-11]["gaps"][winner.number])
        if then < 0:
            text = f"With ten laps left {s2} led {w} by {seconds(-then)}s. {w} got past and won by {seconds(margin)}s."
        elif margin < then * 0.6:
            text = f"{s2} cut the gap from {seconds(then)}s to {seconds(margin)}s over the last ten laps, and ran out of laps."
        elif margin > then * 1.4 and margin - then > 1:
            text = f"{w} pulled away at the end: {seconds(then)}s ahead with ten to go, {seconds(margin)}s at the flag."
        else:
            text = f"The gap sat at about {seconds(margin)}s through the last ten laps: {s2} never got close enough to try."
        tell("finish", rng.choice(["The run to the flag", "The last ten laps"]), text)

    # ---- to close: the awards, and the race in numbers ----
    awards = getattr(race, "awards", None) or []
    if awards:
        also = [f"{award['title']}, {surname(award['who'])}" for award in awards[1:] if award["title"] in ("Hard Charger", "The Closer", "Easy on the Car", "Wooden Spoon")][:3]
        tell("awards", f"{awards[0]['title']}: {surname(awards[0]['who'])}",
             f"{awards[0]['who']} takes it: {awards[0]['detail']}." + (f" Also: {'; '.join(also)}." if also else ""))
    crashes = sum(1 for event in race.events if event["kind"] == "crash")
    figures = [f"{laps} laps", plural(race.lead_changes, "lead change"), plural(sum(car.pit_stops for car in order), "pit stop"),
               plural(len(cautions), sc_word) if cautions else f"no {sc_word}", plural(crashes, "crash") if crashes else "no crashes",
               plural(len(out), "retirement") if out else "everyone at the flag"]
    tell("numbers", f"{track} in numbers", ", ".join(figures) + "."
         + (f" Winning margin: {seconds(margin)}s." if margin is not None else ""), kind="stats")

    # the outlets, in turn, so the same one doesn't tell two stories in a row
    outlets = list(OUTLETS.get(race.mode, OUTLETS["other"]))
    rng.shuffle(outlets)

    # ---- the press conference: the winner on how it was won, second on why it wasn't, third ----
    stops_word = plural(winner.pit_stops, "stop")
    if start == 1 and led(winner) >= 0.8 * laps:
        said = rng.choice(["We had the car today. Got away clean from pole and managed the gap from there.",
                           f"Pole, a clean start, and then it was about looking after the tires. {led(winner)} laps in front, I'll take that."])
    elif winner.pit_stops < median_stops:
        said = rng.choice([f"We made {stops_word} work when most went for {median_stops:g}. Big call from the pit wall, and it won us the race.",
                           f"{stops_word.capitalize()}. Nobody thought the tires would last. They lasted."])
    elif start >= 6:
        said = rng.choice([f"From {place_text(start)}, honestly, I didn't expect to be sitting here.",
                           f"{place_text(start)} on the grid and we still found a way. The car came alive in the race."])
    elif margin is not None and margin < 1:
        said = rng.choice([f"{s2} was in my mirrors the whole last stint. {seconds(margin)}s. I'll take it.",
                           f"That was as close as I ever want it. {seconds(margin)}s at the flag."])
    elif took and took > 1:
        said = rng.choice([f"Getting to the front on lap {took} was the race. After that I just looked after the tires.",
                           f"Once we had the lead on lap {took}, it was ours to lose. We didn't lose it."])
    else:
        said = rng.choice([f"A clean race, {stops_word}, no mistakes. That's how you win at {track}.",
                           "Everything went to plan today. It doesn't happen often, so I'm going to enjoy it."])
    press = [quote(winner, said)]
    if margin is not None:
        tenths = margin / max(1, laps)
        if margin < 1:
            lost_it = rng.choice([f"{seconds(margin)}s. One more lap and I think we had him.", f"So close. {seconds(margin)}s after {laps} laps. That one stings."])
        elif led(second) > led(winner):
            lost_it = rng.choice([f"We led {led(second)} laps and came away second. That one hurts.",
                                  f"{led(second)} laps in front and no trophy for it. We'll look at where it got away."])
        elif second.pit_stops > winner.pit_stops:
            lost_it = f"The extra stop cost us. On pace we were there with {w}, but you can't give away a pit lane."
        elif tenths >= 0.15:
            lost_it = rng.choice([f"{w} had about {tenths:.1f}s a lap on us. P2 was the maximum today.",
                                  f"We didn't have the pace to fight {w}. Second is what the car had in it."])
        else:
            lost_it = rng.choice([f"We were right there with {w} on pace. It came down to track position.",
                                  f"Nothing between us and {w} on lap time. He was ahead when it mattered."])
        press.append(quote(second, lost_it))
    if third.number not in out:
        from_grid = grid(third)
        if from_grid - 3 >= 3:
            podium = rng.choice([f"{place_text(from_grid)} to the podium. I'll take that every single week.",
                                 f"We started {place_text(from_grid)}. A podium from there feels like a win."])
        elif from_grid < 3:
            podium = rng.choice(["Third isn't where we started, so I can't say I'm happy. We'll come back at them.",
                                 "We had the track position and couldn't hold it. The two in front were quicker today."])
        else:
            podium = rng.choice(["A podium's a podium. We didn't have enough for the two in front.",
                                 f"Third at {track}. The team gave me a car that could do it, and I didn't waste it."])
        press.append(quote(third, podium))

    # each player's team, on their race
    debriefs = [debrief(car) for car in sorted((car for car in order if not isinstance(car, AI)), key=lambda car: car.ai_or_player)]

    # the winner's own words, crossing the line
    radio = [{"kind": "radio", "role": "Team radio, crossing the line", "by": winner.name, "number": winner.number,
              "title": "", "text": race.winner_quote}] if getattr(race, "winner_quote", None) else []

    # one star's reaction to close: for what this race had, or one that fits any race
    fields = {"winner": w, "second": s2, "track": track, "laps": laps, "led": led(winner), "start": start,
              "margin": seconds(margin) if margin is not None else "", "crashes": crashes}
    situations = []
    if led(winner) >= 0.8 * laps:
        situations.append("dominant")
    if margin is not None and margin < 1:
        situations.append("close")
    if start >= 6:
        situations.append("comeback")
    if crashes >= 2 and caution:
        situations.append("chaos")
    players = [car for car in order if not isinstance(car, AI)]
    if players:
        best_player = min(players, key=lambda car: finished[car.number])
        fields.update(player=surname(best_player.name), place=finished[best_player.number])
        situations.append("player_good" if finished[best_player.number] <= 5 else "player_bad" if finished[best_player.number] >= 10 else "any")
    lines = [rng.choice(REACTIONS[situation]) for situation in dict.fromkeys(situations) if situation != "any"]
    rng.shuffle(lines)
    lines += rng.sample(REACTIONS["any"], len(REACTIONS["any"]))
    reaction = []
    for key, line in lines:
        try:
            text = line.format(**fields)
        except (KeyError, ValueError):
            continue
        name, handle = STARS[key]
        reaction.append({"kind": "reaction", "role": "Reaction", "by": name, "handle": f"@{handle}", "title": "", "text": text})
        break

    # ---- in the order you'd tell it ----
    course = sorted(told.get("course", []), key=lambda item: item["lap"] or 0)
    order_of = [told.get("headline", []), course, debriefs, told.get("lead", []), told.get("strategy", []), told.get("pace", []),
                told.get("steady", []), told.get("fastest", []), told.get("climber", []), told.get("slide", []), told.get("out", []),
                told.get("finish", []), press, told.get("awards", []), told.get("numbers", []), radio, reaction]
    reel = [item for group in order_of for item in group]
    # a race with more in it than the reel holds: the stories that tell the least give way, one by one
    while len(reel) > MOST:
        least = min((item for item in reel if item.get("weight", 100) < 100), key=lambda item: item["weight"], default=None)
        if least is None:
            break
        reel.remove(least)
    turn = 0
    for index, item in enumerate(reel):
        item.pop("lap", None)
        item.pop("weight", None)
        item["id"] = f"h{index + 1}"
        if "by" not in item:
            item["by"] = outlets[turn % len(outlets)]
            turn += 1
    return reel


def feed_posts(reel):
    """The highlights as the Feed carries them, among everything else said, each marked with the
    highlight it is ("highlight": its id): an outlet's story or analysis as a post, a driver's words
    from the press conference, a team's debrief, the winner's radio, the star's reaction."""
    posts = []
    for item in reel:
        mark = {"highlight": item["id"]}          # (the Feed's own count of things said leaves these out)
        lead = item["title"] and (item["title"] if item["title"].endswith(("?", "!", ".")) else item["title"] + ".")
        if item["kind"] in ("report", "stats"):
            posts.append({**mark, "kind": "social", "group": "media", "who": item["by"], "text": f"{lead} {item['text']}"})
        elif item["kind"] == "press":
            posts.append({**mark, "kind": "press", "who": item["by"], "text": item["text"]})
        elif item["kind"] == "team":
            posts.append({**mark, "kind": "team", "who": item["by"], "slot": item.get("slot"), "text": f"{lead} {item['text']}"})
        elif item["kind"] == "radio":
            posts.append({**mark, "kind": "radio", "who": item["by"], "text": item["text"]})
        elif item["kind"] == "reaction":
            posts.append({**mark, "kind": "social", "group": "star", "who": item["by"], "handle": item["handle"].lstrip("@"), "text": item["text"]})
    return posts
