""" Module providing driver names, mixed from racing legends """

import random

# 50 legends from every kind of racing: (first name, last name, known for)
LEGENDS = [
    # Formula 1
    ("Ayrton", "Senna", "Formula 1"),
    ("Michael", "Schumacher", "Formula 1"),
    ("Lewis", "Hamilton", "Formula 1"),
    ("Juan Manuel", "Fangio", "Formula 1"),
    ("Alain", "Prost", "Formula 1"),
    ("Niki", "Lauda", "Formula 1"),
    ("Jim", "Clark", "Formula 1"),
    ("Jackie", "Stewart", "Formula 1"),
    ("Sebastian", "Vettel", "Formula 1"),
    ("Max", "Verstappen", "Formula 1"),
    ("Fernando", "Alonso", "Formula 1"),
    ("Kimi", "Räikkönen", "Formula 1"),
    ("Nigel", "Mansell", "Formula 1"),
    ("Stirling", "Moss", "Formula 1"),
    ("Gilles", "Villeneuve", "Formula 1"),
    ("Graham", "Hill", "Formula 1"),
    ("Jack", "Brabham", "Formula 1"),
    ("Mika", "Häkkinen", "Formula 1"),
    ("Nelson", "Piquet", "Formula 1"),
    ("James", "Hunt", "Formula 1"),
    # NASCAR
    ("Richard", "Petty", "NASCAR"),
    ("Dale", "Earnhardt", "NASCAR"),
    ("Jeff", "Gordon", "NASCAR"),
    ("Jimmie", "Johnson", "NASCAR"),
    ("David", "Pearson", "NASCAR"),
    ("Cale", "Yarborough", "NASCAR"),
    ("Darrell", "Waltrip", "NASCAR"),
    ("Tony", "Stewart", "NASCAR"),
    ("Bobby", "Allison", "NASCAR"),
    ("Junior", "Johnson", "NASCAR"),
    # IndyCar
    ("A.J.", "Foyt", "IndyCar"),
    ("Mario", "Andretti", "IndyCar"),
    ("Rick", "Mears", "IndyCar"),
    ("Al", "Unser", "IndyCar"),
    ("Hélio", "Castroneves", "IndyCar"),
    ("Scott", "Dixon", "IndyCar"),
    ("Dario", "Franchitti", "IndyCar"),
    # Rally
    ("Sébastien", "Loeb", "Rally"),
    ("Colin", "McRae", "Rally"),
    ("Walter", "Röhrl", "Rally"),
    ("Carlos", "Sainz", "Rally"),
    ("Tommi", "Mäkinen", "Rally"),
    ("Michèle", "Mouton", "Rally"),
    ("Ken", "Block", "Rally"),
    # Endurance and motorcycles
    ("Tom", "Kristensen", "Le Mans"),
    ("Jacky", "Ickx", "Le Mans"),
    ("Valentino", "Rossi", "MotoGP"),
    # Japan
    ("Keiichi", "Tsuchiya", "Drifting"),
    ("Satoru", "Nakajima", "Formula 1"),
    ("Takuma", "Sato", "IndyCar"),
]

FIRST_NAMES = [first for first, _, _ in LEGENDS]
LAST_NAMES = [last for _, last, _ in LEGENDS]


def random_names(count, rng=random, taken=()):
    """
    Makes up driver names by pairing a random legend's first name with a random legend's
    last name. Now and then the two match and a real legend joins the race.

    Args:
        count (int): How many names to make.
        rng: Source of randomness (anything with randrange), for tests.
        taken (iterable of str): Names already in use, e.g. the players' names.

    Returns:
        list of str: `count` different names, none of them in `taken`.
    """
    used = set(taken)
    names = []
    while len(names) < count:
        name = f"{FIRST_NAMES[rng.randrange(len(LEGENDS))]} {LAST_NAMES[rng.randrange(len(LEGENDS))]}"
        if name in used:
            continue
        used.add(name)
        names.append(name)
    return names
