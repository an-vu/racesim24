""" Module providing driver names: the real drivers the AI cars are, and names for the
players mixed from racing legends and car culture icons """

import random

# The AI cars are real drivers: the 2024 NASCAR Cup season's numbers are in datasets/ai_car_info.csv
# under these codes, and they race under their own names.
REAL_DRIVERS = {
    "HAM": "Denny Hamlin",
    "TRU": "Martin Truex Jr.",
    "BYR": "William Byron",
    "BEL": "Christopher Bell",
    "LAR": "Kyle Larson",
    "BLA": "Ryan Blaney",
    "RED": "Tyler Reddick",
    "GIB": "Ty Gibbs",
    "ELL": "Chase Elliott",
    "LOG": "Joey Logano",
    "BUE": "Chris Buescher",
    "CHA": "Ross Chastain",
    "KES": "Brad Keselowski",
    "NEM": "John Hunter Nemechek",
}

# In Formula 1 mode they are Formula 1 drivers: the top fourteen of the 2024 championship, with
# their own numbers (datasets/f1_car_info.csv). Their ratings there are estimates from the order they
# finished that season in, not measured figures like the Cup drivers'.
F1_DRIVERS = {
    "VER": "Max Verstappen",
    "NOR": "Lando Norris",
    "LEC": "Charles Leclerc",
    "PIA": "Oscar Piastri",
    "SAI": "Carlos Sainz",
    "RUS": "George Russell",
    "HAM": "Lewis Hamilton",
    "PER": "Sergio Pérez",
    "ALO": "Fernando Alonso",
    "GAS": "Pierre Gasly",
    "HUL": "Nico Hülkenberg",
    "TSU": "Yuki Tsunoda",
    "STR": "Lance Stroll",
    "OCO": "Esteban Ocon",
}

# Not part of a surname
SUFFIXES = {"jr", "jr.", "sr", "sr.", "ii", "iii"}


def surname(name):
    """A driver's last name: "Martin Truex Jr." is Truex, "Lara Hunt" is Hunt, "Senna" is Senna."""
    words = [word for word in name.split() if word.lower() not in SUFFIXES] or name.split()
    return words[-1] if words else name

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

# Icons from car culture: racing and car films and TV, the people who built the cars, car manga,
# and racing titles (plus Left 4 Dead, by request). (first name, last name, from). A few only have
# one name or the other (None).
ICONS = [
    ("Dominic", "Toretto", "Fast & Furious"),
    ("Brian", "O'Conner", "Fast & Furious"),
    ("Letty", "Ortiz", "Fast & Furious"),
    ("Roman", "Pearce", "Fast & Furious"),
    ("Tej", "Parker", "Fast & Furious"),
    ("Han", "Lue", "Fast & Furious"),
    ("Sean", "Boswell", "Fast & Furious"),
    ("Luke", "Hobbs", "Fast & Furious"),
    ("Deckard", "Shaw", "Fast & Furious"),
    ("Gisele", "Yashar", "Fast & Furious"),
    ("Dante", "Reyes", "Fast & Furious"),
    ("Johnny", "Tran", "Fast & Furious"),
    ("Lightning", "McQueen", "Cars"),
    ("Doc", "Hudson", "Cars"),
    ("Sally", "Carrera", "Cars"),
    ("Strip", "Weathers", "Cars"),
    ("Chick", "Hicks", "Cars"),
    ("Jackson", "Storm", "Cars"),
    ("Cruz", "Ramirez", "Cars"),
    ("Francesco", "Bernoulli", "Cars"),
    ("Ricky", "Bobby", "Talladega Nights"),
    ("Cal", "Naughton", "Talladega Nights"),
    ("Jean", "Girard", "Talladega Nights"),
    ("Cole", "Trickle", "Days of Thunder"),
    ("Rowdy", "Burns", "Days of Thunder"),
    ("Speed", "Racer", "Speed Racer"),
    ("Memphis", "Raines", "Gone in 60 Seconds"),
    (None, "Rockatansky", "Mad Max"),
    ("Furiosa", None, "Mad Max"),
    ("Nux", None, "Mad Max"),
    ("Michael", "Knight", "Knight Rider"),
    ("Marty", "McFly", "Back to the Future"),
    ("Emmett", "Brown", "Back to the Future"),
    ("Buford", "Justice", "Smokey and the Bandit"),
    ("Bo", "Duke", "The Dukes of Hazzard"),
    ("Daisy", "Duke", "The Dukes of Hazzard"),
    ("Frank", "Martin", "The Transporter"),
    ("Baby", None, "Baby Driver"),
    ("Optimus", "Prime", "Transformers"),
    ("Bumblebee", None, "Transformers"),
    ("Ken", "Miles", "Le Mans"),
    ("Carroll", "Shelby", "Shelby"),
    ("Enzo", "Ferrari", "Ferrari"),
    ("Ferruccio", "Lamborghini", "Lamborghini"),
    ("Ferdinand", "Porsche", "Porsche"),
    ("Soichiro", "Honda", "Honda"),
    ("Smokey", "Yunick", "NASCAR"),
    ("Travis", "Pastrana", "Rally"),
    ("Vaughn", "Gittin", "Drifting"),
    ("Chip", "Foose", "Hot rods"),
    ("Steve", "McQueen", "Hollywood"),
    ("Paul", "Newman", "Hollywood"),
    ("Paul", "Walker", "Hollywood"),
    ("Vin", "Diesel", "Hollywood"),
    ("Jeremy", "Clarkson", "Top Gear"),
    ("Richard", "Hammond", "Top Gear"),
    ("James", "May", "Top Gear"),
    ("Stig", None, "Top Gear"),
    ("James", "Bond", "007"),
    ("Takumi", "Fujiwara", "Initial D"),
    ("Bunta", None, "Initial D"),
    ("Keisuke", "Takahashi", "Initial D"),
    ("Itsuki", "Takeuchi", "Initial D"),
    ("Akio", "Asakura", "Wangan Midnight"),
    ("Sonoshee", "McLaren", "Redline"),
    ("Bill", "Overbeck", "Left 4 Dead"),
    ("Zoey", None, "Left 4 Dead"),
    ("Francis", None, "Left 4 Dead"),
    ("Louis", None, "Left 4 Dead"),
    ("Coach", None, "Left 4 Dead 2"),
    ("Ellis", None, "Left 4 Dead 2"),
    ("Rochelle", None, "Left 4 Dead 2"),
    ("Carl", "Johnson", "GTA San Andreas"),
    ("Tommy", "Vercetti", "GTA Vice City"),
    ("Niko", "Bellic", "GTA IV"),
    ("Franklin", "Clinton", "GTA V"),
    ("Trevor", "Philips", "GTA V"),
    ("Lamar", "Davis", "GTA V"),
    ("Razor", "Callahan", "Need for Speed: Most Wanted"),
    ("Reiko", "Nagase", "Ridge Racer"),
    ("Captain", "Falcon", "F-Zero"),
    ("Sweet", "Tooth", "Twisted Metal"),
    ("Luigi", None, "Mario Kart"),
    ("Bowser", None, "Mario Kart"),
    ("Wario", None, "Mario Kart"),
    ("Mia", "Toretto", "Fast & Furious"),
    ("Jakob", "Toretto", "Fast & Furious"),
    ("Owen", "Shaw", "Fast & Furious"),
    ("Elena", "Neves", "Fast & Furious"),
    ("Megan", "Ramsey", "Fast & Furious"),
    ("Suki", None, "Fast & Furious"),
    ("Vince", None, "Fast & Furious"),
    ("Takashi", None, "Fast & Furious"),
    ("Hector", None, "Fast & Furious"),
    ("Cipher", None, "Fast & Furious"),
    ("Mater", None, "Cars"),
    ("Ramone", None, "Cars"),
    ("Fillmore", None, "Cars"),
    ("Guido", None, "Cars"),
    ("Racer", "X", "Speed Racer"),
    ("Trixie", None, "Speed Racer"),
    ("Frank", "Bullitt", "Bullitt"),
    ("Jimmy", "Kowalski", "Vanishing Point"),
    ("Charlie", "Croker", "The Italian Job"),
    ("Stuntman", "Mike", "Death Proof"),
    ("J.J.", "McClure", "The Cannonball Run"),
    ("Jim", "Douglas", "Herbie"),
    ("Maggie", "Peyton", "Herbie"),
    ("Tobey", "Marshall", "Need for Speed"),
    ("Dick", "Dastardly", "Wacky Races"),
    ("Penelope", "Pitstop", "Wacky Races"),
    ("Jann", "Mardenborough", "Gran Turismo"),
    ("Kazunori", "Yamauchi", "Gran Turismo"),
    ("Lee", "Iacocca", "Ford v Ferrari"),
    ("Henry", "Ford", "Ford"),
    ("Reese", "Bobby", "Talladega Nights"),
    ("Harry", "Hogge", "Days of Thunder"),
    ("Russ", "Wheeler", "Days of Thunder"),
    ("Kip", "Raines", "Gone in 60 Seconds"),
    ("Randall", "Raines", "Gone in 60 Seconds"),
    ("Calvin", "Master", "Gone in 60 Seconds"),
    ("Devon", "Miles", "Knight Rider"),
    ("Biff", "Tannen", "Back to the Future"),
    ("Cledus", "Snow", "Smokey and the Bandit"),
    ("Luke", "Duke", "The Dukes of Hazzard"),
    ("Cooter", "Davenport", "The Dukes of Hazzard"),
    ("Doc", "Miles", "Baby Driver"),
    ("Bruce", "McLaren", "McLaren"),
    ("Colin", "Chapman", "Lotus"),
    ("Ettore", "Bugatti", "Bugatti"),
    ("Horacio", "Pagani", "Pagani"),
    ("Christian", "Koenigsegg", "Koenigsegg"),
    ("Akio", "Toyoda", "Toyota"),
    ("Karl", "Benz", "Mercedes-Benz"),
    ("Gottlieb", "Daimler", "Mercedes-Benz"),
    ("Louis", "Chevrolet", "Chevrolet"),
    ("Walter", "Chrysler", "Chrysler"),
    ("Giotto", "Bizzarrini", "Ferrari"),
    ("Gordon", "Murray", "McLaren F1"),
    ("Adrian", "Newey", "Formula 1"),
    ("Ross", "Brawn", "Formula 1"),
    ("Roger", "Penske", "Team Penske"),
    ("Chip", "Ganassi", "IndyCar"),
    ("Rick", "Hendrick", "NASCAR"),
    ("Jay", "Leno", "Jay Leno's Garage"),
    ("Chris", "Harris", "Top Gear"),
    ("Sabine", "Schmitz", "Nürburgring"),
    ("Ryan", "Tuerck", "Drifting"),
    ("Chris", "Forsberg", "Drifting"),
    ("Daigo", "Saito", "Drifting"),
    ("Rod", "Millen", "Pikes Peak"),
    ("Tanner", "Foust", "Rallycross"),
    ("Akira", "Nakai", "RWB"),
    ("Magnus", "Walker", "Porsche"),
    ("Dai", "Yoshihara", "Drifting"),
    ("Ryosuke", None, "Initial D"),
    ("Kyoichi", "Sudo", "Initial D"),
    ("Natsuki", "Mogi", "Initial D"),
    ("Tatsuya", None, "Wangan Midnight"),
    ("Reina", "Akikawa", "Wangan Midnight"),
    ("Kanata", "Rivington", "MF Ghost"),
    ("Taira", "Capeta", "Capeta"),
    ("Needles", "Kane", "Twisted Metal"),
    ("John", "Tanner", "Driver"),
    ("Toad", None, "Mario Kart"),
    ("Yoshi", None, "Mario Kart"),
    ("Rachel", "Teller", "Need for Speed"),
    ("Eddie", None, "Need for Speed"),
    ("Samurai", "Goroh", "F-Zero"),
    ("Jody", "Summer", "F-Zero"),
]


def _unique(names):
    """The names in order, each once, leaving out the blanks."""
    return list(dict.fromkeys(name for name in names if name))


FIRST_NAMES = _unique([first for first, _, _ in LEGENDS + ICONS])
LAST_NAMES = _unique([last for _, last, _ in LEGENDS + ICONS])


def random_names(count, rng=random, taken=()):
    """
    Makes up names for the players by pairing any first name with any last name, from the
    racing legends and the car culture icons alike. Now and then the two match and a real
    legend (or Dominic Toretto) joins the race.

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
        name = f"{FIRST_NAMES[rng.randrange(len(FIRST_NAMES))]} {LAST_NAMES[rng.randrange(len(LAST_NAMES))]}"
        if name in used:
            continue
        used.add(name)
        names.append(name)
    return names


# A player's team, made up from racing talk: "Late Brake Racing", "Dirty Air Speed Shop"
TEAM_WORDS = ["Late Brake", "Redline", "Apex", "Full Lock", "Slipstream", "Heel-Toe", "Lift-Off", "Blue Flag",
              "Pit Wall", "Night Shift", "Overcut", "Undercut", "Dirty Air", "Box Box", "Flat Out", "Sideways", "Last Lap",
              "Green Flag", "Tire Smoke", "Backmarker", "Kerb Hopper", "Rev Limiter", "Turbo Lag", "Short Shift", "Rumble Strip",
              "Fuel Saving", "Push Mode", "Two Tires", "Track Limits", "Chicane", "Parc Fermé", "Burnout", "Rolling Start"]
TEAM_KINDS = ["Racing", "Motorsport", "Autosport", "Racing Team", "Garage", "Speed Shop", "Works", "GP", "Competition"]


def random_team(rng=random):
    """A made-up team for a player."""
    return f"{rng.choice(TEAM_WORDS)} {rng.choice(TEAM_KINDS)}"
