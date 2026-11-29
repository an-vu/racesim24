""" Module providing driver names: the real drivers the AI cars are, and names for the
players mixed from racing legends and pop culture icons """

import random

# The AI cars are real drivers: the 2024 NASCAR Cup season's numbers are in ai_car_info.csv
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

# Icons from car culture, racing films, Hollywood, TV, manga and anime, and games:
# (first name, last name, from). A few only have one name or the other (None).
ICONS = [
    # Fast & Furious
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
    # Racing and car films and TV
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
    # Car culture, for real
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
    ("Keanu", "Reeves", "Hollywood"),
    ("Jeremy", "Clarkson", "Top Gear"),
    ("Richard", "Hammond", "Top Gear"),
    ("James", "May", "Top Gear"),
    ("Stig", None, "Top Gear"),
    # Hollywood and TV
    ("James", "Bond", "007"),
    ("Ethan", "Hunt", "Mission: Impossible"),
    ("Jason", "Bourne", "Bourne"),
    ("John", "Wick", "John Wick"),
    ("John", "McClane", "Die Hard"),
    ("Tony", "Stark", "Iron Man"),
    ("Bruce", "Wayne", "Batman"),
    ("Peter", "Parker", "Spider-Man"),
    ("Indiana", "Jones", "Indiana Jones"),
    ("Han", "Solo", "Star Wars"),
    ("Luke", "Skywalker", "Star Wars"),
    ("Darth", "Vader", "Star Wars"),
    ("Ferris", "Bueller", "Ferris Bueller's Day Off"),
    ("Jack", "Sparrow", "Pirates of the Caribbean"),
    ("Rocky", "Balboa", "Rocky"),
    ("Ellen", "Ripley", "Alien"),
    ("Sarah", "Connor", "The Terminator"),
    ("Tyler", "Durden", "Fight Club"),
    ("Pete", "Mitchell", "Top Gun"),
    ("Tom", "Kazansky", "Top Gun"),
    ("Ace", "Ventura", "Ace Ventura"),
    ("Austin", "Powers", "Austin Powers"),
    ("Forrest", "Gump", "Forrest Gump"),
    ("Vito", "Corleone", "The Godfather"),
    ("Tony", "Montana", "Scarface"),
    ("Walter", "White", "Breaking Bad"),
    ("Jesse", "Pinkman", "Breaking Bad"),
    ("Tommy", "Shelby", "Peaky Blinders"),
    ("Homer", "Simpson", "The Simpsons"),
    ("Rick", "Sanchez", "Rick and Morty"),
    ("Barbie", None, "Barbie"),
    # Manga and anime
    ("Takumi", "Fujiwara", "Initial D"),
    ("Bunta", None, "Initial D"),
    ("Keisuke", "Takahashi", "Initial D"),
    ("Itsuki", "Takeuchi", "Initial D"),
    ("Akio", "Asakura", "Wangan Midnight"),
    ("Sonoshee", "McLaren", "Redline"),
    ("Shotaro", "Kaneda", "Akira"),
    ("Tetsuo", "Shima", "Akira"),
    ("Naruto", "Uzumaki", "Naruto"),
    ("Sasuke", "Uchiha", "Naruto"),
    ("Kakashi", "Hatake", "Naruto"),
    ("Goku", None, "Dragon Ball"),
    ("Vegeta", None, "Dragon Ball"),
    ("Luffy", None, "One Piece"),
    ("Zoro", None, "One Piece"),
    ("Eren", "Yeager", "Attack on Titan"),
    ("Levi", "Ackerman", "Attack on Titan"),
    ("Light", "Yagami", "Death Note"),
    ("Spike", "Spiegel", "Cowboy Bebop"),
    ("Faye", "Valentine", "Cowboy Bebop"),
    ("Jet", "Black", "Cowboy Bebop"),
    ("Shinji", "Ikari", "Evangelion"),
    ("Jotaro", "Kujo", "JoJo's Bizarre Adventure"),
    ("Dio", "Brando", "JoJo's Bizarre Adventure"),
    ("Satoru", "Gojo", "Jujutsu Kaisen"),
    ("Yuji", "Itadori", "Jujutsu Kaisen"),
    ("Tanjiro", "Kamado", "Demon Slayer"),
    ("Izuku", "Midoriya", "My Hero Academia"),
    ("Katsuki", "Bakugo", "My Hero Academia"),
    ("Ichigo", "Kurosaki", "Bleach"),
    ("Edward", "Elric", "Fullmetal Alchemist"),
    ("Roy", "Mustang", "Fullmetal Alchemist"),
    ("Gon", "Freecss", "Hunter x Hunter"),
    ("Killua", "Zoldyck", "Hunter x Hunter"),
    ("Denji", None, "Chainsaw Man"),
    ("Saitama", None, "One-Punch Man"),
    ("Ash", "Ketchum", "Pokémon"),
    ("Char", "Aznable", "Gundam"),
    ("Arsène", "Lupin", "Lupin the Third"),
    ("Daisuke", "Jigen", "Lupin the Third"),
    ("Motoko", "Kusanagi", "Ghost in the Shell"),
    # Games
    ("Bill", "Overbeck", "Left 4 Dead"),
    ("Zoey", None, "Left 4 Dead"),
    ("Francis", None, "Left 4 Dead"),
    ("Louis", None, "Left 4 Dead"),
    ("Coach", None, "Left 4 Dead 2"),
    ("Ellis", None, "Left 4 Dead 2"),
    ("Rochelle", None, "Left 4 Dead 2"),
    ("Gordon", "Freeman", "Half-Life"),
    ("Alyx", "Vance", "Half-Life"),
    ("Chell", None, "Portal"),
    ("Carl", "Johnson", "GTA San Andreas"),
    ("Tommy", "Vercetti", "GTA Vice City"),
    ("Niko", "Bellic", "GTA IV"),
    ("Franklin", "Clinton", "GTA V"),
    ("Trevor", "Philips", "GTA V"),
    ("Lamar", "Davis", "GTA V"),
    ("Arthur", "Morgan", "Red Dead Redemption 2"),
    ("John", "Marston", "Red Dead Redemption"),
    ("Razor", "Callahan", "Need for Speed: Most Wanted"),
    ("Reiko", "Nagase", "Ridge Racer"),
    ("Captain", "Falcon", "F-Zero"),
    ("Sweet", "Tooth", "Twisted Metal"),
    ("Luigi", None, "Mario Kart"),
    ("Bowser", None, "Mario Kart"),
    ("Wario", None, "Mario Kart"),
    ("Sonic", None, "Sonic the Hedgehog"),
    ("Crash", "Bandicoot", "Crash Bandicoot"),
    ("Lara", "Croft", "Tomb Raider"),
    ("Nathan", "Drake", "Uncharted"),
    ("Joel", "Miller", "The Last of Us"),
    ("Ellie", "Williams", "The Last of Us"),
    ("Kratos", None, "God of War"),
    ("Geralt", None, "The Witcher"),
    ("Johnny", "Silverhand", "Cyberpunk 2077"),
    (None, "Shepard", "Mass Effect"),
    ("Samus", "Aran", "Metroid"),
    ("Solid", "Snake", "Metal Gear Solid"),
    ("Revolver", "Ocelot", "Metal Gear Solid"),
    ("Kazuma", "Kiryu", "Yakuza"),
    ("Goro", "Majima", "Yakuza"),
    ("Leon", "Kennedy", "Resident Evil"),
    ("Jill", "Valentine", "Resident Evil"),
    ("Albert", "Wesker", "Resident Evil"),
    ("Ken", "Masters", "Street Fighter"),
    ("Chun-Li", None, "Street Fighter"),
    ("Johnny", "Cage", "Mortal Kombat"),
    ("Jin", "Kazama", "Tekken"),
    ("Heihachi", "Mishima", "Tekken"),
    ("Max", "Payne", "Max Payne"),
    ("Duke", "Nukem", "Duke Nukem"),
    ("Marcus", "Fenix", "Gears of War"),
    ("Cloud", "Strife", "Final Fantasy VII"),
    ("Tifa", "Lockhart", "Final Fantasy VII"),
    ("Noctis", None, "Final Fantasy XV"),
    ("John", "Price", "Call of Duty"),
    ("Soap", "MacTavish", "Call of Duty"),
    ("Simon", "Riley", "Call of Duty"),
]


def _unique(names):
    """The names in order, each once, leaving out the blanks."""
    return list(dict.fromkeys(name for name in names if name))


FIRST_NAMES = _unique([first for first, _, _ in LEGENDS + ICONS])
LAST_NAMES = _unique([last for _, last, _ in LEGENDS + ICONS])


def random_names(count, rng=random, taken=()):
    """
    Makes up names for the players by pairing any first name with any last name, from the
    racing legends and the pop culture icons alike. Now and then the two match and a real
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
