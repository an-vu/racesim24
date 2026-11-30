""" The race's highlights, for the finished screen: the best of the Feed, the posts that say what
the race was really about and why it ended as it did. Three points of view, each worked out from
what happened (the grid, the laps led, the stops, the crashes and safety cars, the weather, the
retirements), so no two races read alike:

  report    an outlet's story: how it was won, the turning point, the climber, who didn't finish
  press     a driver in the press conference afterwards: the winner on how, second on why not
  team      each player's team debrief: what worked, and what cost time, in figures

and one star's reaction to close. The Feed carries them too, among everything else said.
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
MOST = 9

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
    return f"{count} {word}{'' if count == 1 else 's'}"


def seconds(value):
    """A margin as a timing screen writes it: 0.004 (a photo finish), 0.32, 7.3."""
    return f"{value:.3f}" if value < 0.1 else f"{value:.2f}" if value < 10 else f"{value:.1f}"


def span(value):
    """A stretch of time lost or won: 48.8s, or 3m 12s past a minute and a half."""
    return f"{value:.1f}s" if value < 90 else f"{int(value // 60)}m {int(value % 60):02d}s"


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
        list: {"kind": "report", "press", "team" or "reaction", "by": who says it, "role": what
        they are, "title": the headline (none on a quote), "text": a sentence or two}; a driver's
        or a player's carries the car's "number", a player's team its "slot".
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
    told = []

    def tell(title, text):
        told.append({"kind": "report", "role": "Report", "title": title, "text": text})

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

    # 1. How the winner won it
    winner, second = order[0], order[1]
    w, start = surname(winner.name), grid(winner)
    margin = race.real(second.total_race_time - winner.total_race_time) if second.number not in out else None
    took = next((lap for lap, number in leaders if number == winner.number), None)
    if start == 1 and led(winner) >= 0.8 * laps:
        title = rng.choice([f"{w} wins from pole, never headed", f"Lights to flag for {w}", f"{w} owns {track}"])
    elif start == 1:
        title = rng.choice([f"{w} turns pole into the win", f"{w} does it from the front"])
    elif start >= 6:
        title = rng.choice([f"{w} wins from {place_text(start)}", f"From {place_text(start)} to the top step: {w}"])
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
    if margin is not None:
        sentence += f" {surname(second.name)} was {seconds(margin)}s back at the flag." if margin < 10 else f" {surname(second.name)} finished {seconds(margin)}s behind."
    tell(title, sentence)

    # 2. A finish decided by a second or less
    if margin is not None and margin < 1:
        tell(rng.choice([f"Decided by {seconds(margin)}s", "Down to the line"]),
             f"{surname(second.name)} ran {w} all the way to the flag and lost by {seconds(margin)}s"
             + (f", after {plural(race.lead_changes, 'lead change')}." if race.lead_changes else "."))
    elif race.lead_changes >= 4:
        tell(f"{plural(race.lead_changes, 'lead change')}", f"The lead changed hands {race.lead_changes} times before {w} made it stick.")

    # 3. The turning point: the first safety car, and whether it changed who led
    caution = next((event for event in race.events if event["kind"] == "control" and event.get("code") == "sc_out" and event["lap"] >= 1), None)
    if caution:
        lap = caution["lap"]
        crash = next((event for event in race.events if event["kind"] == "crash" and event["lap"] == lap), None)
        who = by_number.get(crash["car"]).name if crash and crash["car"] in by_number else None
        before = next((number for at, number in reversed(leaders) if at < lap), None)
        after = next((number for at, number in leaders if at >= lap + 3), None)
        text = (f"{who} crashed on lap {lap} and brought out the safety car" if who else f"The safety car came out on lap {lap}")
        if before and after and before != after and after in by_number:
            text += f"; when it pulled in, {surname(by_number[after].name)} was leading."
        else:
            text += ", bunching the field up again."
        tell(rng.choice([f"Lap {lap} changed the race", "The turning point", "Safety car"]), text)

    # 4. The weather, when it mattered: the track getting wet, or drying out again
    wet = lambda word: any(key in str(word or "").lower() for key in ("rain", "storm", "drizzle", "downpour", "shower", "snow", "wet", "damp", "flood"))
    for turn in (event for event in race.events if event["kind"] == "weather" and event.get("code") == "change" and event["lap"] >= 1):
        surface = turn["text"].split("TRACK ")[-1].lower() if "TRACK " in turn["text"] else ""
        was, now = turn.get("was") or "", str(turn.get("condition") or "")
        if wet(surface) and not wet(was):
            crashes_after = sum(1 for event in race.events if event["kind"] == "crash" and event["lap"] >= turn["lap"])
            text = f"{now} arrived on lap {turn['lap']} and the track went {surface}"
            text += f": {plural(crashes_after, 'crash')} followed." if crashes_after else ", and nobody put a wheel wrong."
            tell(rng.choice(["The weather turned", f"{now} on lap {turn['lap']}"]), text)
            break
        if wet(was) and not wet(surface):
            tell("Drying out", f"The {was.lower()} cleared on lap {turn['lap']} and the track dried out; the race was there for whoever got the timing right.")
            break

    # 5. (the players' races are their teams' to tell: see debrief, below)
    turning = len(told)                  # the stories so far: how it was won, and what turned it

    # 6. The climber of the day
    mover = max(running, key=lambda car: grid(car) - finished[car.number])
    gained = grid(mover) - finished[mover.number]
    if gained >= 4 and mover is not winner and isinstance(mover, AI):
        tell(rng.choice([f"{surname(mover.name)}, the climber", "Drive of the day?", f"{surname(mover.name)} through the field"]),
             rng.choice([f"{mover.name} started {place_text(grid(mover))} and finished {place_text(finished[mover.number])}: {plural(gained, 'place')}, more than anyone made up.",
                         f"Nobody gained more than {mover.name}, {place_text(grid(mover))} on the grid and {place_text(finished[mover.number])} at the flag."]))

    # 7. The fastest lap
    best = race.fastest_lap or {}
    if best.get("number") in by_number:
        quick = by_number[best["number"]]
        text = f"{race.lap_text(best['time'])} on lap {best['lap']}"
        text += "." if quick is winner else f", though it only bought {place_text(finished[quick.number])}."
        tell(f"Fastest lap: {surname(quick.name)}", f"{quick.name} set the race's quickest lap, {text}")

    # 8. Who didn't make it to the flag
    if out:
        lines = [f"{entry['car'].name} ({'crash' if entry['cause'] == 'crash' else 'mechanical'}, lap {entry['laps']})"
                 for entry in sorted(out.values(), key=lambda entry: entry["laps"])]
        tell(f"{plural(len(lines), 'car')} out", "Out of the race: " + ", ".join(lines) + ".")

    # the outlets, in turn, so the same one doesn't tell two stories in a row
    outlets = list(OUTLETS.get(race.mode, OUTLETS["other"]))
    rng.shuffle(outlets)
    for index, item in enumerate(told):
        item["by"] = outlets[index % len(outlets)]

    # the press conference: the winner on how it was won, second on why it wasn't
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
        said = rng.choice([f"{surname(second.name)} was in my mirrors the whole last stint. {seconds(margin)}s. I'll take it.",
                           f"That was as close as I ever want it. {seconds(margin)}s at the flag."])
    elif took and took > 1:
        said = rng.choice([f"Getting to the front on lap {took} was the race. After that I just looked after the tires.",
                           f"Once we had the lead on lap {took}, it was ours to lose. We didn't lose it."])
    else:
        said = rng.choice([f"A clean race, {stops_word}, no mistakes. That's how you win at {track}.",
                           "Everything went to plan today. It doesn't happen often, so I'm going to enjoy it."])
    press = [quote(winner, said)]
    if margin is not None:
        s2 = surname(second.name)
        tenths = margin / max(1, laps)
        if margin < 1:
            lost = rng.choice([f"{seconds(margin)}s. One more lap and I think we had him.", f"So close. {seconds(margin)}s after {laps} laps. That one stings."])
        elif led(second) > led(winner):
            lost = rng.choice([f"We led {led(second)} laps and came away second. That one hurts.",
                               f"{led(second)} laps in front and no trophy for it. We'll look at where it got away."])
        elif second.pit_stops > winner.pit_stops:
            lost = f"The extra stop cost us. On pace we were there with {w}, but you can't give away a pit lane."
        elif tenths >= 0.15:
            lost = rng.choice([f"{w} had about {tenths:.1f}s a lap on us. P2 was the maximum today.",
                               f"We didn't have the pace to fight {w}. Second is what the car had in it."])
        else:
            lost = rng.choice([f"We were right there with {w} on pace. It came down to track position.",
                               f"Nothing between us and {w} on lap time. He was ahead when it mattered."])
        press.append(quote(second, lost))

    # each player's team, on their race
    debriefs = [debrief(car) for car in sorted((car for car in order if not isinstance(car, AI)), key=lambda car: car.ai_or_player)]

    # in the order the race is best understood: how it was won and the winner on it, the players'
    # debriefs, what turned the race, second place's view, then the rest of the stories
    reel = told[:1] + press[:1] + debriefs + told[1:turning] + press[1:] + told[turning:]
    reel = reel[:MOST]

    # one star's reaction to close: for what this race had, or one that fits any race
    fields = {"winner": w, "second": surname(second.name), "track": track, "laps": laps, "led": led(winner), "start": start,
              "margin": seconds(margin) if margin is not None else "", "crashes": sum(1 for event in race.events if event["kind"] == "crash")}
    situations = []
    if led(winner) >= 0.8 * laps:
        situations.append("dominant")
    if margin is not None and margin < 1:
        situations.append("close")
    if start >= 6:
        situations.append("comeback")
    if fields["crashes"] >= 2 and caution:
        situations.append("chaos")
    players = [car for car in order if not isinstance(car, AI)]
    if players:
        best_player = min(players, key=lambda car: finished[car.number])
        fields.update(player=surname(best_player.name), place=finished[best_player.number])
        situations.append("player_good" if finished[best_player.number] <= 5 else "player_bad" if finished[best_player.number] >= 10 else "any")
    lines = [rng.choice(REACTIONS[situation]) for situation in dict.fromkeys(situations) if situation != "any"]
    rng.shuffle(lines)
    lines += rng.sample(REACTIONS["any"], len(REACTIONS["any"]))
    for key, line in lines:
        try:
            text = line.format(**fields)
        except (KeyError, ValueError):
            continue
        name, handle = STARS[key]
        reel.append({"kind": "reaction", "role": "Reaction", "by": name, "handle": f"@{handle}", "title": "", "text": text})
        break
    return reel


def feed_posts(reel):
    """The highlights as the Feed carries them, among everything else said: an outlet's story as a
    post, a driver's words from the press conference, a team's debrief."""
    posts = []
    mark = {"highlight": True}           # so the Feed's own count of things said leaves these out
    for item in reel:
        lead = item["title"] and (item["title"] if item["title"].endswith(("?", "!", ".")) else item["title"] + ".")
        if item["kind"] == "report":
            posts.append({**mark, "kind": "social", "group": "media", "who": item["by"], "text": f"{lead} {item['text']}"})
        elif item["kind"] == "press":
            posts.append({**mark, "kind": "press", "who": item["by"], "text": item["text"]})
        elif item["kind"] == "team":
            posts.append({**mark, "kind": "team", "who": item["by"], "slot": item.get("slot"), "text": f"{lead} {item['text']}"})
    return posts
