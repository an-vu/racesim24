""" The three numbers the simulation races every driver with, as their driver card shows them.

Each driver has a base lap (pace), a passing rating and a defending rating. A lap starts from
the base lap and gets slower as the tires wear; how hard the car is pushed, the compound and
the weather move it; and a car within 0.4 s of the car ahead loses a random bit of time each
lap, up to a most that its passing and the defending of the car ahead set (Race.max_dirty_air).

For the card each number becomes a score out of 99, a rank in the field (the AI drivers), and
what it's worth in seconds on a 90-second lap (the engine runs laps of ENGINE_LAP seconds; a
race scales them to the track's real lap).
"""

from backend.car import PUSH_LEVELS
from backend.cup import DEFENDING, PASSING, SKILL_GAP
from backend.modes import ENGINE_LAP
from backend.race import CRASH_CHANCE_IN_1000

PLAYER = (30.5, 22.45, -10.65)     # the players' cars: the quickest base lap there is, and good racecraft
REFERENCE_LAP = 90.0               # seconds: the engine's numbers are shown on a lap this long
FORM = (0.001, 0.030)              # an AI driver's form on the day: added to their base lap each race, by draw
GAP = 0.4                          # seconds (engine): closer than this to the car ahead, a car is in its dirty air


def real(seconds):
    """Engine seconds as seconds on the reference lap."""
    return seconds * REFERENCE_LAP / ENGINE_LAP


def most_lost(passing, defending):
    """The most a car can lose in a lap stuck behind another, at the same push (engine seconds; see Race.max_dirty_air)."""
    return min(0.8, max(0.05, 0.5 - 0.02 * (passing + defending)))


def scores(lap, passing, defending):
    """The three ratings out of 99: the quickest base lap is 99, each thousandth slower a point less."""
    clamp = lambda value: max(1, min(99, round(value)))
    return {"pace": clamp(99 - 1000 * (lap - 30.5)), "passing": clamp(50 + 4.5 * (passing - 15)),
            "defending": clamp(50 + 4 * (-defending - 9))}


def card(numbers, field, player=False):
    """
    What a driver card shows of someone's ratings.

    Args:
        numbers (tuple): their (base lap, passing, defending).
        field (dict): name -> (base lap, passing, defending) of every AI driver, for the ranks
            and the averages.
        player (bool): a player's car (ranked among the AI drivers, not out of them).

    Returns:
        dict: for "pace", "passing" and "defending": the score, the number the engine uses,
        the rank among the AI drivers ("rank" of "of"), and what it's worth in seconds:
        pace: "gap" a lap to the quickest base lap (and the field's "best" and "worst"); passing: "lost", the most lost a lap
        stuck behind an average defender, with the field's range ("best", "worst");
        defending: "costs", the most an average passer loses a lap stuck behind them, and the
        range. "form": the most a driver's form on the day adds a lap (the players' as well).
    """
    lap, passing, defending = numbers
    others = [values for values in field.values() if values != numbers] if not player else list(field.values())
    of = len(others) + 1
    average_passing = sum(values[1] for values in field.values()) / len(field)
    average_defending = sum(values[2] for values in field.values()) / len(field)
    rounded = lambda seconds: round(real(seconds), 2)
    score = scores(lap, passing, defending)
    quickest = min([values[0] for values in field.values()] + [lap])
    return {
        "pace": {"score": score["pace"], "value": lap, "rank": 1 + sum(values[0] < lap for values in others), "of": of,
                 "gap": rounded(lap - quickest),
                 # the field's range, as seconds a lap off the quickest: best (0) to worst
                 "best": 0.0, "worst": rounded(max([values[0] for values in field.values()] + [lap]) - quickest)},
        "passing": {"score": score["passing"], "value": passing, "rank": 1 + sum(values[1] > passing for values in others), "of": of,
                    "lost": rounded(most_lost(passing, average_defending)),
                    "best": rounded(min(most_lost(values[1], average_defending) for values in field.values())),
                    "worst": rounded(max(most_lost(values[1], average_defending) for values in field.values()))},
        "defending": {"score": score["defending"], "value": defending, "rank": 1 + sum(values[2] < defending for values in others), "of": of,
                      "costs": rounded(most_lost(average_passing, defending)),
                      "best": rounded(max(most_lost(average_passing, values[2]) for values in field.values())),
                      "worst": rounded(min(most_lost(average_passing, values[2]) for values in field.values()))},
        "form": rounded(FORM[1]),
        "reference_lap": REFERENCE_LAP,
        "race": RACE,
        # every AI driver's scores, for the card's strips (where this one sits among them)
        "field": {key: sorted(scores(*values)[key] for values in field.values()) for key in ("pace", "passing", "defending")},
    }


# What else decides a race, the same for everyone, in the reference lap's seconds
RACE = {"push": round(real(PUSH_LEVELS[3].pace - PUSH_LEVELS[5].pace), 2),            # flat out against the middle level, a lap
        "push_wear": round(100 * (PUSH_LEVELS[5].wear / PUSH_LEVELS[3].wear - 1)),     # and how much faster the tires go, %
        "gap": round(real(GAP), 1),                                                      # how close is in the dirty air
        "crash": round(100 * (CRASH_CHANCE_IN_1000 + 1) / 1001)}                         # a crash on a lap, %


def cup_card(numbers, field, model, player=False):
    """
    A card's ratings in NASCAR mode (backend/cup.py): the same scores and ranks among the 2026
    roster, but passing and defending as the Cup model races them, as time within SKILL_GAP of
    the car ahead: "gain" is what this passer makes up a lap on an average defender, "holds"
    what an average passer loses a lap behind this defender (both on the reference lap; the
    field's "best" and "worst" with them). "cup" says how the model works, for the card's words.
    """
    out = card(numbers, field, player)
    settings = model.get("settings") or {}
    skill = settings.get("skill") or 0
    gain = lambda passing: round(skill / 100 * (passing - PASSING[0]) / PASSING[1] * REFERENCE_LAP, 3)
    hold = lambda defending: round(skill / 100 * (DEFENDING[0] - defending) / DEFENDING[1] * REFERENCE_LAP, 3)
    out["passing"].update(gain=gain(numbers[1]), best=max(gain(v[1]) for v in field.values()), worst=min(gain(v[1]) for v in field.values()))
    out["defending"].update(holds=hold(numbers[2]), best=max(hold(v[2]) for v in field.values()),
                            worst=min(hold(v[2]) for v in field.values()))
    out["form"] = round(model["form_sd_pct"] / 100 * REFERENCE_LAP, 2)
    # pace out of 99 across the roster (the quickest 99, the slowest 40): the 2026 laps spread about
    # 1% either side of 30.5 s, where the usual scale stops at 99
    laps = [values[0] for values in field.values()]
    quickest, slowest = min(laps), max(laps)
    pace_score = lambda lap: max(1, min(99, round(99 - 59 * (lap - quickest) / ((slowest - quickest) or 1))))
    out["pace"]["score"] = pace_score(numbers[0])
    out["field"]["pace"] = sorted(pace_score(lap) for lap in laps)
    out["cup"] = {"season": model["season"], "skill_pct": skill, "gap": SKILL_GAP, "form_pct": model["form_sd_pct"],
                  "tire_pct": model["tire_pct_per_10_laps"]["oval"], "qualifying_pct": model["qualifying"]["qualifying_sd_pct"],
                  "ladder": settings.get("push") == "balanced", "noise": bool(settings.get("noise")),
                  "wrecks_per_100_laps": round(100 * model["params"]["oval"]["wreck_per_green_lap"], 2),
                  "retire_in_wreck_pct": round(100 * model["params"]["oval"]["retire_in_wreck"])}
    return out


def f1_card(numbers, field, model, player=False, driver=None):
    """
    A card's ratings in Formula 1 mode (backend/f1sim.py): only the two that passed for Formula 1
    (docs/F1_RATINGS.md). "pace" is the base lap (race pace), "qualifying" the lap over one lap
    (the team's pace plus the qualifying gap to the teammate); each out of 99 across the 2026
    roster (the quickest 99, the slowest 40), with its rank and what it's worth on the reference
    lap. numbers: (base lap, one-lap lap); field: name -> the same for every roster driver;
    driver: the roster entry, for the gaps to his teammate. "keys" lists the ratings shown, in
    order: the car and the driver (the two parts of race pace, "pace", which the card gives under
    the driver) and qualifying; "f1" says how the model works, for the card's words.
    """
    others = list(field.values()) if player else [values for values in field.values() if values != numbers]

    def rated(index):
        value = numbers[index]
        values = [values[index] for values in field.values()] + [value]
        quickest, slowest = min(values), max(values)
        score = lambda lap: max(1, min(99, round(99 - 59 * (lap - quickest) / ((slowest - quickest) or 1))))
        return {"score": score(value), "value": value, "rank": 1 + sum(v[index] < value for v in others), "of": len(others) + 1,
                "gap": round(real(value - quickest), 2), "best": 0.0, "worst": round(real(slowest - quickest), 2)}, \
            sorted(score(values[index]) for values in field.values())

    pace, pace_field = rated(0)
    qualifying, qualifying_field = rated(1)
    teammate = lambda pct: round(pct / 100 * REFERENCE_LAP, 2) if driver else None
    rates = model["rates"]
    pace["teammate"] = teammate(driver["gap_pct"]) if driver else None
    qualifying["teammate"] = teammate(driver["quali_gap_pct"]) if driver else None
    # the radar's three corners: race pace in its two parts, the car (the team's pace) and the
    # driver (his gap to his teammate), and qualifying; a player's car is the field's middle in both
    roster = model["drivers"]
    split = {"car": [d["team_pace_pct"] for d in roster], "driver": [d["gap_pct"] for d in roster]}
    middle = lambda values: sorted(values)[len(values) // 2]
    own = {"car": driver["team_pace_pct"] if driver else middle(split["car"]),
           "driver": driver["gap_pct"] if driver else middle(split["driver"])}
    radar_field = {"qualifying": qualifying_field}
    parts = {}
    seconds = lambda pct: round(pct / 100 * REFERENCE_LAP, 2)          # a share of a lap, on the reference lap
    for key, values in split.items():
        quickest, slowest = min(values), max(values)
        score = lambda pct: max(1, min(99, round(99 - 59 * (pct - quickest) / ((slowest - quickest) or 1))))
        rest = list(values) if player else [v for v in values if v != own[key]] + [own[key]] * (values.count(own[key]) - 1)
        parts[key] = {"score": score(own[key]), "rank": 1 + sum(v < own[key] for v in rest), "of": len(rest) + 1,
                      # the car: seconds off the quickest team; the driver: seconds against his teammate
                      "gap": seconds(own[key] - quickest), "teammate": seconds(own[key]),
                      "best": seconds(quickest), "worst": seconds(slowest)}
        radar_field[key] = sorted(score(v) for v in values)
    return {"keys": ["car", "driver", "qualifying"], "pace": pace, "qualifying": qualifying,
            "car": parts["car"], "driver": parts["driver"],
            "form": round(model["form_sd_pct"] / 100 * REFERENCE_LAP, 2),
            "reference_lap": REFERENCE_LAP, "race": RACE,
            "field": {"pace": pace_field, "qualifying": qualifying_field, "car": radar_field["car"], "driver": radar_field["driver"]},
            "f1": {"season": model["season"], "through": model["through"], "form_pct": model["form_sd_pct"],
                   "tire_pct": model["tire_pct_per_10_laps"], "qualifying_pct": model["qualifying"]["qualifying_sd_pct"],
                   "sc_per_100_laps": round(100 * rates["sc"], 2), "vsc_per_100_laps": round(100 * rates["vsc"], 2),
                   "retire_per_100_laps_pct": round(100 * 100 * rates["dnf"], 1), "crash_share_pct": round(100 * rates["crash_share"]),
                   "gap": round(real(GAP), 1)}}
