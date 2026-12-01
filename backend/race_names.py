""" Module naming each race like a real event: "Italian Grand Prix", "Coca-Cola 400", "Pumpkin Spice 6 Hours"

A race's title is picked from the ones that fit it: the kind of race, the track and the kind of
place it is, the real date it's run on (the month, the season there, the day of the week, a
holiday), the time it starts, and the weather. The pick is only half random. Each track has its
own short list for every occasion, the same one every time, so an event comes back: the second
time the title is run at a track it's the 2nd running (backend.leaderboard keeps the count).

Half the sponsors are real brands and half are made up. Formula 1 gets the circuit's real Grand
Prix on an ordinary day and an invented one when the day has something to it.
"""

import hashlib
import random
from datetime import date, timedelta

from backend.tracks import MADE_UP, TRACK_BY_ID

KM_PER_MILE = 1.609344
SHORT_LIST = 3            # the titles a track keeps for one occasion; a race gets one of them

# What a {race} is called in each kind of race; anywhere else it's the distance, as in "Daytona 500"
RACE_WORDS = {"f1": "Grand Prix", "endurance": "6 Hours"}

# How often a race is named for each thing about it, when there's a title for it. They're asked
# in this order, and the first yes names the race; a race nothing else names gets the track's
# main event.
CHANCES = (("holiday", 0.6), ("weather", 0.55), ("time", 0.35), ("weekday", 0.2), ("season", 0.3), ("place", 0.3))
PLAIN_WEATHER = 0.15      # the chance for a blue-sky day or an ordinary afternoon to name the race
SPONSORED = 0.3           # how many of a track's plain titles (its main events, its own names) get a sponsor in front

REAL_SPONSORS = [
    "Apple", "Coca-Cola", "Pepsi", "Popeyes", "McDonald's", "Taco Bell", "Wendy's", "KFC", "Chick-fil-A", "Waffle House",
    "Buc-ee's", "Costco", "IKEA", "LEGO", "Nintendo", "PlayStation", "Xbox", "Red Bull", "Monster Energy", "Gatorade",
    "Mountain Dew", "Dr Pepper", "Sprite", "Heineken 0.0", "Rolex", "TAG Heuer", "Pirelli", "Goodyear", "Michelin", "Bridgestone",
    "Shell", "Mobil 1", "Castrol", "Sunoco", "DHL", "FedEx", "UPS", "Amazon", "Netflix", "Spotify",
    "YouTube", "Twitch", "Discord", "Oreo", "Doritos", "Cheez-It", "Pringles", "Skittles", "M&M's",
    "Snickers", "Reese's", "Haribo", "Nutella", "Tabasco", "Heinz", "Home Depot", "Bass Pro Shops", "Craftsman", "DeWalt",
    "WD-40", "NAPA", "AutoZone", "Pennzoil", "Valvoline", "STP", "Visa", "Mastercard", "Crocs", "Nike",
    "Adidas", "Liquid Death", "Casio", "Sony", "Samsung", "GoPro", "Dunkin'", "Starbucks", "Krispy Kreme", "Little Caesars",
    "Domino's", "Pizza Hut", "Subway", "Arby's", "Whataburger", "In-N-Out", "Trader Joe's", "7-Eleven", "Wawa", "Hot Wheels",
]

# Made up for RS24: nobody sells these
PARODY_SPONSORS = [
    "Fizzly Cola", "Nitro Noodle", "Pit Stop Pizza", "Lug Nut Cereal", "Burnout Burger", "Dad's Garage Root Beer",
    "Apex Mattress", "Slipstream Shampoo", "Oversteer Insurance", "Blue Flag Airlines", "Kerb Appeal Realty",
    "Gravel Trap Granola", "Box Box Storage", "Full Send Couriers", "Marbles Chewing Gum", "Lollipop Man Candy",
    "DRS Deodorant", "Tire Fire Hot Sauce", "Backmarker Bank", "Lap Dog Pet Food", "Dirty Air Purifiers",
    "Yellow Flag Lemonade", "Chicane Chicken", "Grip & Rip Tape", "Flatspot Donuts", "Pole Sitter Chairs",
    "Checkered Past Law", "Safety Car Rentals", "Lift & Coast Elevators", "Hairpin Salon", "Paddock Club Sandwich",
    "Loose Wheel Bakery", "Tow & Go Roadside", "Formation Nap Mattress", "Red Mist Energy", "Purple Sector Grape Soda",
    "Brake Check Dental", "Rubber Side Down Tires", "Turn One Travel", "Parc Fermé Parking", "Jump Start Coffee",
    "Podium Protein", "Splash & Dash Car Wash", "Overcut Barbers", "Stint Mints", "Fuel Mix Smoothies",
    "Black Flag Pest Control", "Wet Line Umbrellas", "Slick Nick's Used Cars", "Monocoque Luggage", "Downforce Gym",
    "Torque Tacos", "Camber Cameras", "Halo-Halo Ice Cream", "Kerbside Kebabs", "Pit Lane Pretzels",
    "Blistered Tire BBQ", "Grandstand Grills", "Second Place Trophies", "Photo Finish Film", "Team Orders Takeout",
    "Plank Wear Flooring", "Porpoise Pool Supply", "Undercut Hair Gel", "Green Flag Lawn Care", "Marshal's Post Office",
    "Understeer Driving School", "Late Apex Alarm Clocks", "Drafty Windows & Doors", "Tank Slapper Fishing", "Snap Oversteer Crackers",
    "Scrubbed Set Laundry", "Out Lap Outfitters", "Dry Line Dry Cleaning", "Heel-Toe Shoes", "Big One Bail Bonds",
    "Tear-Off Tissues", "Catch Fence Fencing", "Pace Car Wash", "Spotter's Binoculars", "Restart Zone Fitness",
    "Lucky Dog Kennels", "Choose Cone Ice Cream", "Wave Around Surf Shop", "Stage Break Coffee", "Free Pass Parking",
    "Short Pit Shorts", "Long Run Sneakers", "Clean Air Fresheners", "Double File Cabinets", "Overtake Out Pizza",
]

# The real Grand Prix at each circuit
GRANDS_PRIX = {
    "monaco": "Monaco Grand Prix", "silverstone": "British Grand Prix", "spa": "Belgian Grand Prix",
    "monza": "Italian Grand Prix", "suzuka": "Japanese Grand Prix", "interlagos": "São Paulo Grand Prix",
    "nurburgring": "German Grand Prix", "cota": "United States Grand Prix", "singapore": "Singapore Grand Prix",
    "lasvegas": "Las Vegas Grand Prix", "baku": "Azerbaijan Grand Prix", "zandvoort": "Dutch Grand Prix",
    "yasmarina": "Abu Dhabi Grand Prix", "bahrain": "Bahrain Grand Prix",
    "albertpark": "Australian Grand Prix", "shanghai": "Chinese Grand Prix", "jeddah": "Saudi Arabian Grand Prix",
    "miami": "Miami Grand Prix", "montreal": "Canadian Grand Prix", "barcelona": "Barcelona-Catalunya Grand Prix",
    "redbullring": "Austrian Grand Prix", "hungaroring": "Hungarian Grand Prix", "mexicocity": "Mexico City Grand Prix",
    "lusail": "Qatar Grand Prix", "imola": "Emilia Romagna Grand Prix",
}

# The real Cup race at each track (a second one for a night race), and the real long race
CUP_RACES = {"daytona": "Daytona 500", "indianapolis": "Brickyard 400", "bristol": "Food City 500",
             "martinsville": "Xfinity 500", "cota": "EchoPark Automotive Grand Prix"}
CUP_NIGHT_RACES = {"bristol": "Bass Pro Shops Night Race"}
LONG_RACES = {"spa": "6 Hours of Spa-Francorchamps", "interlagos": "6 Hours of São Paulo", "cota": "Lone Star Le Mans",
              "indianapolis": "Battle on the Bricks", "nurburgring": "6 Hours of Nürburgring", "silverstone": "6 Hours of Silverstone",
              "monza": "6 Hours of Monza", "suzuka": "6 Hours of Suzuka", "daytona": "6 Hours of Daytona"}

STREETS = {"monaco", "singapore", "lasvegas", "baku", "shuto", "jeddah", "miami", "albertpark", "melbourne", "montreal"}
US_STATES = {"Alabama", "Arizona", "California", "Delaware", "Florida", "Georgia", "Illinois", "Indiana", "Iowa", "Kansas",
             "Kentucky", "Michigan", "Missouri", "Nevada", "New Hampshire", "New York", "North Carolina", "Ohio", "Pennsylvania",
             "South Carolina", "Tennessee", "Texas", "Virginia", "Wisconsin"}

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SEASONS = ("winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn", "autumn", "winter")
OPPOSITE = {"winter": "summer", "summer": "winter", "spring": "autumn", "autumn": "spring"}
HOLIDAYS = ("newyear", "groundhog", "valentine", "leapday", "piday", "stpatrick", "aprilfools", "easter", "taxday", "earthday",
            "cinco", "mothers", "memorial", "fathers", "juneteenth", "solstice", "july4", "laborday", "friday13", "halloween",
            "muertos", "veterans", "thanksgiving", "blackfriday", "cybermonday", "christmaseve", "christmas", "boxingday", "nye")
# Holidays kept in America only, and the one kept everywhere but there
AMERICAN = {"groundhog", "taxday", "memorial", "juneteenth", "july4", "laborday", "veterans", "thanksgiving"}
ELSEWHERE = {"boxingday"}
WEATHERS = {"Sunny": ("clear",), "Rain": ("rain",), "Downpour": ("rain",), "Thunderstorm": ("storm",), "Hail": ("storm",),
            "Typhoon": ("typhoon", "storm"), "Snow": ("snow",), "Blizzard": ("snow",), "Fog": ("fog",), "Sandstorm": ("sand",),
            "Heatwave": ("heat",)}
WEATHER_TAGS = {"clear", "rain", "storm", "typhoon", "snow", "fog", "sand", "heat", "cold"}
TIME_TAGS = ("midnight", "night", "twilight", "sunrise", "morning", "day")
PLACE_TAGS = {"street", "desert", "frozen", "tropic", "oval", "short", "super", "road"}

# The titles, by what a race has to be for one to fit: every word of the key has to be true of
# the race ("halloween night" is a Halloween race after dark, "@monza" a race at Monza, "stock"
# a NASCAR race, or a Sandbox one at an oval or in America). {race} is "Grand Prix", "6 Hours" or the distance; {n} is always
# the distance, so a title with it is never a Grand Prix.
POOL = {
    # ---- any day, anywhere ----
    "": [
        "{sponsor} {race}", "{sponsor} {place} {race}", "{place} {race}", "{sponsor} {race} at {place}",
        "{sponsor} Classic {race}", "{sponsor} Legends {race}", "{sponsor} Champions {race}", "{sponsor} Challenge {race}",
        "{place} Invitational {race}", "{place} Heritage {race}", "{place} Open {race}", "Founders {race}",
        "Full Throttle {race}", "Redline {race}", "Checkered Flag {race}", "Photo Finish {race}", "Flat Out {race}",
        "Last Lap {race}", "Golden Helmet {race}", "Blue Ribbon {race}", "Iron Driver {race}", "{sponsor} Speed Week {race}",
        "Green Flag {race}", "Pole Position {race}", "Wide Open {race}", "Pit Wall {race}", "Grandstand {race}",
        "Slipstream {race}", "Apex {race}", "Victory Lane {race}", "Hall of Fame {race}", "Pioneers {race}",
        "Diamond Jubilee {race}", "Centennial {race}", "Horizon {race}", "Fan Appreciation {race}", "Driver's Choice {race}",
        "{sponsor} Showdown {race}", "{sponsor} Shootout {race}", "{sponsor} Clash {race}", "{sponsor} Duel {race}",
        "{sponsor} Trophy {race}", "{sponsor} Cup {race}", "World Series of Speed {race}", "No Lifting {race}",
        "Send It {race}", "Rear-View Mirror {race}", "Late Braker {race}", "Clean Air {race}", "Track Record {race}",
    ],
    "stock": [
        "{sponsor} Thunder {n}", "Rubbin' Is Racin' {n}", "Bump & Run {n}", "Hot Laps {n}", "Good Ol' Boys {n}",
        "Checkers or Wreckers {n}", "Boogity {n}", "Trading Paint {n}", "Drafting Partners {n}", "Lug Nut {n}",
        "Four Tires and Fuel {n}", "Lucky Dog {n}", "Green-White-Checkered {n}", "Wave Around {n}", "Loose Is Fast {n}",
        "Dirty Air {n}", "Short Pit {n}", "Splash and Go {n}", "Three Wide {n}", "Door to Door {n}",
        "{sponsor} Fan Zone {n}", "{sponsor} Family Four-Pack {n}", "Tailgate {n}", "Infield {n}", "Catch Can {n}",
    ],
    "oval stock": [
        "Turn Left {n}", "Four Turns {n}", "High Line {n}", "Banking On It {n}", "Around and Around {n}",
        "Outside Groove {n}", "Wall Rider {n}", "Tri-Oval {n}", "Left Turn Only {n}",
    ],
    "short stock": ["Bullring {n}", "Short Track Showdown {n}", "Beatin' and Bangin' {n}", "Fender Bender {n}", "Bumper Car {n}",
                    "Chrome Horn {n}"],
    "super stock": ["Superspeedway {n}", "The Big One {n}", "Pack Racing {n}", "Restrictor Plate {n}", "Tandem Draft {n}",
                    "Thirty Wide {n}"],
    "f1": [
        "{sponsor} {place} Grand Prix", "Grand Prix of {place}", "{sponsor} Grand Prix of {place}", "Grand Prix de {place}",
        "{place} Sprint Grand Prix", "Anniversary Grand Prix", "{sponsor} Anniversary Grand Prix", "Paddock Club Grand Prix",
        "Lights Out Grand Prix", "Parc Fermé Grand Prix", "Purple Sector Grand Prix", "Box Box Grand Prix",
        "Constructors' Grand Prix", "Pole to Flag Grand Prix", "Track Limits Grand Prix", "Tire Whisperer Grand Prix",
        "Undercut Grand Prix", "One-Stop Grand Prix", "Smooth Operator Grand Prix", "Driver of the Day Grand Prix",
    ],
    "endurance": [
        "6 Hours of {place}", "{sponsor} 6 Hours of {place}", "{place} 6 Hours", "{place} Six Hours", "Petit {place} 6 Hours",
        "{place} Into the Night Classic", "{sponsor} Endurance Classic", "{place} 360", "Long One at {place}",
        "Double Stint Classic", "{sponsor} Triple Stint Trophy", "Headlights On 6 Hours", "Dusk Patrol 6 Hours",
        "Driver Change Classic", "Golden Hour 6 Hours", "Night Shift 6 Hours", "{place} Marathon",
        "Half a Dozen Hours of {place}", "Prototype & GT Challenge", "Multiclass Mayhem at {place}", "Traffic Jam 6 Hours",
        "Slow Zone Classic", "Sunset to Starlight at {place}", "Thousand Kilometres of {place}", "Pit Stop Marathon",
        "{sponsor} Six Hour Sprint", "Last Stint Classic",
    ],

    # ---- the time it starts ----
    "sunrise": [
        "Sunrise {race}", "Dawn Patrol {race}", "Crack of Dawn {race}", "First Light {race}", "Daybreak {race}",
        "Rooster {race}", "Early Shift {race}", "Dew Point {race}", "Up With the Sun {race}", "{sponsor} Sunrise {race}",
    ],
    "morning": [
        "Breakfast Club {race}", "Morning Glory {race}", "Early Bird {race}", "Rise & Shine {race}", "First Coffee {race}",
        "Brunch {race}", "Morning Warm-Up {race}", "Eleven O'Clock {race}", "Before Lunch {race}", "Pancake {race}",
        "Alarm Clock {race}", "{sponsor} Breakfast {race}",
    ],
    "day": [
        "Matinee {race}", "High Noon {race}", "Lunch Break {race}", "Siesta {race}", "Daylight {race}", "Sunscreen {race}",
        "Tea Time {race}", "Long Lunch {race}", "Afternoon Special {race}", "{sponsor} Afternoon {race}",
    ],
    "twilight": [
        "Twilight {race}", "Sunset {race}", "Golden Hour {race}", "Dusk {race}", "{sponsor} Sundown {race}",
        "Magic Hour {race}", "Last Light {race}", "Long Shadows {race}", "Day Into Night {race}", "Happy Hour {race}",
        "After Work {race}", "Rush Hour {race}", "Blue Hour {race}", "Sundowner {race}", "Dinner Bell {race}",
        "Low Sun {race}", "Visor Down {race}", "{sponsor} Sunset {race}",
    ],
    "night": [
        "Under the Lights {race}", "{sponsor} Night {race}", "Floodlight {race}", "Headlights {race}", "Starlight {race}",
        "Moonlight {race}", "Neon {race}", "After Dark {race}", "Night Shift {race}", "Night Owl {race}",
        "Prime Time {race}", "Late Show {race}", "Lights Out {race}", "Nocturne {race}", "Glow in the Dark {race}",
        "Bright Lights {race}", "Stargazer {race}", "Full Beam {race}", "{place} Night {race}", "{sponsor} After Dark {race}",
        "Evening News {race}", "Lamp Post {race}",
    ],
    "night stock": ["{place} Night Race", "{sponsor} Night Race", "Sparks Fly {n}", "Glowing Rotors {n}"],
    "midnight": [
        "Midnight {race}", "{sponsor} Midnight {race}", "Midnight Oil {race}", "Midnight Snack {race}", "Witching Hour {race}",
        "Graveyard Shift {race}", "Insomniac {race}", "Night Bus {race}", "Last Call {race}", "Past Your Bedtime {race}",
        "Red Eye {race}", "Third Shift {race}", "Sleepless in {place} {race}", "Moon Over {place} {race}", "Late Late {race}",
        "One More Lap {race}",
    ],

    # ---- the day of the week ----
    "fri": ["Casual Friday {race}", "TGIF {race}", "Friday Feeling {race}", "Out of Office {race}", "Payday {race}"],
    "fri night": ["Friday Night Lights {race}", "Friday Night Fights {race}"],
    "sat": ["Saturday Showdown {race}", "Saturday Special {race}", "Weekend Warrior {race}", "Chores Can Wait {race}"],
    "sat night": ["Saturday Night Special {race}", "Saturday Night Thunder {race}", "Saturday Night Fever {race}"],
    "sun": ["Sunday Best {race}", "Sunday Drive {race}", "Sunday Funday {race}", "Race Day Sunday {race}", "Sunday Roast {race}",
            "Sunday Scaries {race}", "Sunday Service {race}"],
    "mon": ["Blue Monday {race}", "Case of the Mondays {race}", "Manic Monday {race}", "Back to Work {race}"],
    "mon night": ["Monday Night {race}"],
    "tue": ["Taco Tuesday {race}", "Tuesday Test Day {race}", "Twofer Tuesday {race}"],
    "wed": ["Hump Day {race}", "Midweek {race}", "Wednesday Night Special {race}"],
    "thu": ["Thirsty Thursday {race}", "Throwback Thursday {race}", "Almost Friday {race}"],

    # ---- the season there, and the month ----
    "spring": [
        "Spring Classic {race}", "Spring Fling {race}", "Spring Break {race}", "Daffodil {race}", "Spring Forward {race}",
        "Allergy Season {race}", "Bloom {race}", "Thaw {race}", "First Green {race}", "Cherry Blossom {race}",
        "{sponsor} Spring {race}",
    ],
    "summer": [
        "Summer Classic {race}", "Midsummer {race}", "Dog Days {race}", "Heat Haze {race}", "Sunburn {race}",
        "Lemonade Stand {race}", "Cookout {race}", "Popsicle {race}", "Road Trip {race}", "Beach Day {race}",
        "{sponsor} Summer {race}",
    ],
    "summer night": ["Summer Nights {race}", "Firefly {race}", "Drive-In {race}"],
    "autumn": [
        "Fall Classic {race}", "Harvest {race}", "Autumn Leaves {race}", "Pumpkin Spice {race}", "Sweater Weather {race}",
        "Homecoming {race}", "Leaf Peeper {race}", "Cider Mill {race}", "Bonfire {race}", "Hayride {race}",
        "{sponsor} Fall {race}",
    ],
    "autumn night": ["Harvest Moon {race}", "Campfire {race}"],
    "winter": [
        "Winter Classic {race}", "Frostbite {race}", "Snowbird {race}", "Hot Cocoa {race}", "Polar {race}",
        "Icebreaker {race}", "Cabin Fever {race}", "Off-Season {race}", "Winter Warm-Up {race}", "Mittens {race}",
        "Deep Freeze {race}", "{sponsor} Winter {race}",
    ],
    "jan": ["New Year's Resolution {race}", "January Thaw {race}", "Dry January {race}", "Season Opener {race}"],
    "feb": ["Speedweeks {race}", "February Freeze {race}", "Shortest Month {race}"],
    "mar": ["Mad March {race}", "Ides of March {race}", "Spring Training {race}", "In Like a Lion {race}"],
    "apr": ["April Showers {race}", "Tax Return {race}", "Spring Cleaning {race}"],
    "may": ["Month of May {race}", "May Flowers {race}", "Graduation Day {race}", "Maypole {race}"],
    "jun": ["June Bug {race}", "School's Out {race}", "Wedding Season {race}"],
    "jul": ["Firecracker {race}", "July Jamboree {race}", "Midsummer Classic {race}"],
    "aug": ["August Heat {race}", "Summer Break {race}", "Back to School Sale {race}"],
    "sep": ["September Showdown {race}", "Back to School {race}", "Playoff Push {race}", "Last Day of Summer {race}"],
    "oct": ["Oktoberfest {race}", "October Classic {race}", "Rocktober {race}", "Pumpkin Patch {race}"],
    "nov": ["November Finale {race}", "Final Round {race}", "Leftovers {race}", "Championship Decider {race}"],
    "dec": ["December Dash {race}", "Off-Season Special {race}", "Holiday Lights {race}", "Year in Review {race}",
            "Ugly Sweater {race}"],

    # ---- holidays ----
    "newyear": ["New Year's Day {race}", "Hangover {race}", "Resolution {race}", "First Race of the Year {race}",
                "Auld Lang Syne {race}"],
    "groundhog": ["Groundhog Day {race}", "Same Race Again {race}", "Six More Weeks {race}", "Déjà Vu {race}"],
    "valentine": ["Valentine's Day {race}", "Sweetheart {race}", "Love Tap {race}", "Heartbreaker {race}", "Be Mine {race}",
                  "Roses Are Red {race}"],
    "leapday": ["Leap Day {race}", "Once Every Four Years {race}", "February 29th {race}"],
    "piday": ["Pi Day {race}", "Apple Pie {race}", "Full Circle {race}", "Irrational {race}"],
    "stpatrick": ["St. Patrick's Day {race}", "Shamrock {race}", "Lucky Charm {race}", "Pot of Gold {race}", "Emerald {race}",
                  "Four-Leaf Clover {race}"],
    "aprilfools": ["April Fools' {race}", "Just Kidding {race}", "Whoopee Cushion {race}", "Gotcha {race}",
                   "Not a Real Race {race}"],
    "easter": ["Easter {race}", "Easter Egg Hunt {race}", "Bunny Hop {race}", "Jelly Bean {race}", "Spring Bonnet {race}"],
    "taxday": ["Tax Day {race}", "Write-Off {race}", "Audit {race}", "Deduction {race}"],
    "earthday": ["Earth Day {race}", "Recycled Rubber {race}", "Go Green Flag {race}", "Tree Hugger {race}"],
    "cinco": ["Cinco de Mayo {race}", "Fiesta {race}", "Salsa Verde {race}", "Guacamole Is Extra {race}"],
    "mothers": ["Mother's Day {race}", "Call Your Mom {race}", "Breakfast in Bed {race}", "Mom Said Slow Down {race}"],
    "memorial": ["Memorial Day {race}", "Memorial Weekend Classic {race}", "Greatest Weekend in Racing {race}",
                 "Long Weekend {race}", "Stars & Stripes {race}"],
    "fathers": ["Father's Day {race}", "Dad Joke {race}", "World's Okayest Dad {race}", "Grill Master {race}",
                "Lawn Mower {race}"],
    "juneteenth": ["Juneteenth {race}", "Freedom Day {race}"],
    "solstice": ["Summer Solstice {race}", "Longest Day {race}", "Midsummer Night's {race}"],
    "july4": ["Fourth of July {race}", "Independence Day {race}", "Star-Spangled {race}", "Sparkler {race}",
              "Bottle Rocket {race}", "Bald Eagle {race}", "Red, White & Blue {race}"],
    "laborday": ["Labor Day {race}", "Labor Day Classic {race}", "Day Off {race}", "Last Cookout {race}",
                 "White After Labor Day {race}"],
    "friday13": ["Friday the 13th {race}", "Unlucky 13 {race}", "Black Cat {race}", "Broken Mirror {race}", "Bad Luck {race}",
                 "Triskaidekaphobia {race}"],
    "halloween": ["Halloween {race}", "Trick or Treat {race}", "Monster Mash {race}", "Haunted {race}", "Pumpkin Smash {race}",
                  "Full-Size Candy Bar {race}", "Graveyard {race}", "Jack-o'-Lantern {race}", "Ghost Car {race}", "Boo {race}"],
    "halloween night": ["Fright Night {race}", "Things That Go Bump {race}"],
    "muertos": ["Día de Muertos {race}", "Marigold {race}", "Sugar Skull {race}"],
    "veterans": ["Veterans Day {race}", "Salute to Service {race}"],
    "thanksgiving": ["Thanksgiving {race}", "Turkey Trot {race}", "Turkey Day {race}", "Gobble Gobble {race}",
                     "Second Helping {race}", "Gravy Boat {race}", "Food Coma {race}", "Cranberry Sauce {race}"],
    "blackfriday": ["Black Friday {race}", "Doorbuster {race}", "Half Off {race}", "Everything Must Go {race}",
                    "Limited Stock {race}"],
    "cybermonday": ["Cyber Monday {race}", "Add to Cart {race}", "Free Shipping {race}", "Promo Code {race}",
                    "Out of Stock {race}"],
    "christmaseve": ["Christmas Eve {race}", "Night Before Christmas {race}", "Last-Minute Shopping {race}"],
    "christmas": ["Christmas {race}", "Jingle Bell {race}", "Sleigh Ride {race}", "Reindeer Games {race}", "Mistletoe {race}",
                  "Stocking Stuffer {race}", "Naughty List {race}", "North Pole {race}", "Gingerbread {race}"],
    "christmas night": ["Silent Night {race}"],
    "boxingday": ["Boxing Day {race}", "Gift Receipt {race}", "Returns Counter {race}"],
    "nye": ["New Year's Eve {race}", "Countdown {race}", "Ball Drop {race}", "Last Race of the Year {race}", "Champagne {race}",
            "Midnight Kiss {race}"],

    # ---- the weather ----
    "rain": [
        "Rain Dance {race}", "Umbrella {race}", "Puddle Jumper {race}", "Aquaplane {race}", "Wet Line {race}",
        "Rain Master {race}", "Spray {race}", "Singin' in the Rain {race}", "Rain Check {race}", "Windshield Wiper {race}",
        "Soggy Bottom {race}", "Regenmeister {race}", "Standing Water {race}", "Poncho {race}", "Rain Tires {race}",
        "{sponsor} Rain or Shine {race}",
    ],
    "rain tropic": ["Monsoon {race}", "Rainy Season {race}"],
    "storm": [
        "Thunder {race}", "Thunderstruck {race}", "Lightning Strike {race}", "Storm Chaser {race}", "Red Flag Weather {race}",
        "Tempest {race}", "Rolling Thunder {race}", "Storm Front {race}", "Hailstone {race}", "Weather Delay {race}",
        "Electric {race}", "Batten Down {race}",
    ],
    "typhoon": ["Typhoon {race}", "Eye of the Storm {race}", "Hold On Tight {race}", "Category Five {race}"],
    "snow": [
        "Snowball {race}", "Snow Day {race}", "Winter Wonderland {race}", "Blizzard {race}", "Snowplow {race}",
        "Ice Racer {race}", "Whiteout {race}", "Snow Angel {race}", "Studded Tire {race}", "Avalanche {race}",
        "Black Ice {race}", "Yeti {race}", "Ski Lift {race}", "Sled Dog {race}", "Snowed In {race}",
    ],
    "fog": [
        "Fog Bowl {race}", "Pea Soup {race}", "Low Visibility {race}", "Ghost Ship {race}", "Mist {race}", "Foghorn {race}",
        "Can't See a Thing {race}", "Fog Lights {race}", "Lighthouse {race}", "Into the Grey {race}", "Where's Turn One {race}",
    ],
    "sand": [
        "Sandstorm {race}", "Dust Devil {race}", "Shifting Sands {race}", "Sandblaster {race}", "Dust Bowl {race}",
        "Haboob {race}", "Sand in the Gears {race}", "Grit {race}", "Sirocco {race}", "Brownout {race}",
    ],
    "heat": [
        "Heatwave {race}", "Scorcher {race}", "Meltdown {race}", "Fry an Egg {race}", "Triple Digits {race}",
        "Sunstroke {race}", "Cool Suit {race}", "Hot Asphalt {race}", "Inferno {race}", "Blister {race}", "Sauna {race}",
        "Heat Index {race}",
    ],
    "cold": ["Cold Tires {race}", "Frost Warning {race}", "Brass Monkey {race}", "Goosebumps {race}", "See Your Breath {race}",
             "Thermal Underwear {race}", "Cold Snap {race}"],
    "clear": ["Blue Sky {race}", "Sunshine {race}", "Not a Cloud {race}", "Perfect Conditions {race}", "Bluebird {race}",
              "Sunny Side Up {race}", "Clear Skies {race}", "Postcard {race}"],

    # ---- the kind of place ----
    "street": [
        "Streets of {place} {race}", "Downtown {race}", "City Limits {race}", "Concrete Canyon {race}", "Manhole Cover {race}",
        "Parking Meter {race}", "Jaywalk {race}", "Boulevard {race}", "Main Street {race}", "Traffic Light {race}",
        "Guardrail {race}", "No Run-Off {race}",
    ],
    "street night": ["City Lights {race}", "Skyline {race}"],
    "desert": [
        "Desert {race}", "Oasis {race}", "Desert Rose {race}", "Dune Runner {race}", "Mirage {race}", "Sand & Stars {race}",
        "High Desert {race}", "Hourglass {race}", "Caravan {race}",
    ],
    "desert night": ["Desert Nights {race}", "Thousand Stars {race}"],
    "frozen": ["Arctic {race}", "Glacier {race}", "Permafrost {race}", "Long Underwear {race}"],
    "tropic": ["Tropical {race}", "Humidity {race}", "Palm Tree {race}", "Mango {race}"],

    # ---- one track's own ----
    "@daytona": ["World Center of Racing {race}", "Beach & Road {race}", "High Banks {race}"],
    "@indianapolis": ["Yard of Bricks {race}", "Gasoline Alley {race}", "Kiss the Bricks {race}", "Bottle of Milk {race}"],
    "@bristol": ["Thunder Valley {race}", "Last Great Colosseum {race}", "World's Fastest Half-Mile {race}"],
    "@martinsville": ["Paperclip {race}", "Grandfather Clock {race}", "Famous Hot Dog {race}"],
    "@monaco": ["Harbour {race}", "Casino Square {race}", "Yacht Club {race}"],
    "@silverstone": ["Airfield {race}", "British Summer {race}", "Home of Racing {race}"],
    "@spa": ["Eau Rouge {race}", "Ardennes {race}", "Four Seasons {race}"],
    "@monza": ["Temple of Speed {race}", "Tifosi {race}", "Parabolica {race}"],
    "@suzuka": ["130R {race}", "Ferris Wheel {race}", "Crossover {race}"],
    "@interlagos": ["Samba {race}", "Between the Lakes {race}"],
    "@nurburgring": ["Eifel {race}", "Green Hell {race}"],
    "@cota": ["Lone Star {race}", "Keep Austin Fast {race}", "Texas-Sized {race}"],
    "@singapore": ["Marina Bay {race}", "Lion City {race}"],
    "@lasvegas": ["Jackpot {race}", "High Roller {race}", "What Happens in Vegas {race}", "Double Down {race}"],
    "@baku": ["Caspian {race}", "Castle Section {race}", "Land of Fire {race}"],
    "@zandvoort": ["Orange Army {race}", "Dunes {race}", "North Sea {race}"],
    "@yasmarina": ["Season Finale {race}", "Sunset to Starlight {race}"],
    "@bahrain": ["Sakhir {race}", "Pearl of the Gulf {race}"],
    "@albertpark": ["Lakeside {race}", "Down Under {race}", "Black Swan {race}"],
    "@shanghai": ["Dragon {race}", "Pearl of the Orient {race}"],
    "@jeddah": ["Corniche {race}", "Red Sea {race}"],
    "@miami": ["Sunshine State {race}", "Art Deco {race}", "South Beach {race}"],
    "@montreal": ["Wall of Champions {race}", "Île Notre-Dame {race}", "Poutine {race}"],
    "@barcelona": ["Catalan {race}", "Tapas {race}"],
    "@redbullring": ["Styrian {race}", "Alpine Meadow {race}"],
    "@hungaroring": ["Danube {race}", "Goulash {race}"],
    "@mexicocity": ["Foro Sol {race}", "High Altitude {race}", "Lucha Libre {race}"],
    "@lusail": ["Desert Lights {race}", "Pearl Diver {race}"],
    "@imola": ["Tamburello {race}", "Santerno {race}"],
    "@redbullring f1": ["Styrian Grand Prix"],
    "@mexicocity f1": ["Mexican Grand Prix"],
    "@imola f1": ["San Marino Grand Prix"],
    "@nurburgring f1": ["Eifel Grand Prix", "Luxembourg Grand Prix", "European Grand Prix"],
    "@bahrain f1": ["Sakhir Grand Prix"],
    "@silverstone f1": ["70th Anniversary Grand Prix"],
    "@lasvegas f1": ["Caesars Palace Grand Prix"],
    "@baku f1": ["Grand Prix of Europe"],
    "@interlagos f1": ["Brazilian Grand Prix"],
    "@shuto": ["Shuto Expressway {race}", "Tokyo After Dark {race}", "Rainbow Bridge {race}", "Bayshore {race}",
               "Inner Loop {race}"],
    "@lofoten": ["Fjord {race}", "Northern Lights {race}", "Stockfish {race}", "Arctic Circle {race}"],
    "@lofoten summer": ["Midnight Sun {race}"],
    "@dunesea": ["Dune Sea {race}", "Sahara {race}", "Merzouga {race}", "Erg Chebbi {race}"],
    "@hagiang": ["Mã Pí Lèng {race}", "Heaven's Gate {race}", "Rice Terrace {race}", "Easy Rider {race}", "Karst {race}"],
    "@hagiang autumn": ["Buckwheat Flower {race}"],
    "@outback": ["Outback {race}", "Thunderdome {race}", "Red Centre {race}", "Kangaroo Crossing {race}", "Didgeridoo {race}"],
}


def steady(*parts):
    """A number that is always the same for the same things: how a track keeps its own events."""
    return int(hashlib.sha256("|".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:12], 16)


def easter(year):
    """Easter Sunday that year."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    j, k = c // 4, c % 4
    m = (a + 11 * h) // 319
    r = (2 * e + 2 * j - k - h + m + 32) % 7
    month = (h - m + r + 90) // 25
    return date(year, month, (h - m + r + month + 19) % 32)


def nth_weekday(year, month, weekday, nth):
    """The nth Monday (weekday 0) and so on of a month; the last one with nth -1."""
    if nth > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (nth - 1))
    last = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def holidays(day):
    """The holidays a date falls on, by their names in the pool."""
    found = []
    fixed = {(1, 1): "newyear", (2, 2): "groundhog", (2, 14): "valentine", (2, 29): "leapday", (3, 14): "piday",
             (3, 17): "stpatrick", (4, 1): "aprilfools", (4, 15): "taxday", (4, 22): "earthday", (5, 5): "cinco",
             (6, 19): "juneteenth", (6, 20): "solstice", (6, 21): "solstice", (7, 3): "july4", (7, 4): "july4",
             (11, 1): "muertos", (11, 2): "muertos", (11, 11): "veterans", (12, 24): "christmaseve", (12, 26): "boxingday",
             (12, 31): "nye"}
    if (day.month, day.day) in fixed:
        found.append(fixed[(day.month, day.day)])
    if day.weekday() == 4 and day.day == 13:
        found.append("friday13")
    sunday = easter(day.year)
    if timedelta(days=-2) <= day - sunday <= timedelta(days=1):
        found.append("easter")
    if day == nth_weekday(day.year, 5, 6, 2):
        found.append("mothers")
    if day == nth_weekday(day.year, 6, 6, 3):
        found.append("fathers")
    if timedelta(days=0) <= nth_weekday(day.year, 5, 0, -1) - day <= timedelta(days=2):
        found.append("memorial")
    if timedelta(days=0) <= nth_weekday(day.year, 9, 0, 1) - day <= timedelta(days=2):
        found.append("laborday")
    if day.month == 10 and day.day >= 25:
        found.append("halloween")
    thanksgiving = nth_weekday(day.year, 11, 3, 4)
    for name, after in (("thanksgiving", 0), ("blackfriday", 1), ("cybermonday", 4)):
        if day == thanksgiving + timedelta(days=after):
            found.append(name)
    if day.month == 12 and 20 <= day.day <= 25:
        found.append("christmas")
    return found


def facts(track, mode, day=None, start_time=None, condition=None, temperature=None):
    """Everything true of a race that a title can ask for, as the pool's words."""
    words = {"", mode, "@" + track["id"]}
    american = track["location"].split(", ")[-1] in US_STATES
    oval = track["series"] == "Oval"
    # stock car talk suits NASCAR anywhere, and a Sandbox race at an oval or in America
    if mode == "nascar" or (mode == "sandbox" and (oval or american)):
        words.add("stock")
    words.add("oval" if oval else "road")
    if oval:
        words.add("short" if track["km"] < 1.7 else "super" if track["km"] >= 3.2 else "mid")
    extremes = track.get("extremes", {})
    if track["series"] == "Street" or track["id"] in STREETS:
        words.add("street")
    if extremes.get("Sandstorm", 0) >= 5:
        words.add("desert")
    if "Blizzard" in extremes:
        words.add("frozen")
    if "Typhoon" in extremes or track["temperature"][0] >= 75:
        words.add("tropic")
    if day is not None:
        season = SEASONS[day.month - 1]
        words |= {MONTHS[day.month - 1], WEEKDAYS[day.weekday()], OPPOSITE[season] if track["coords"][0] < 0 else season}
        words |= {name for name in holidays(day) if name not in (ELSEWHERE if american else AMERICAN)}
    if start_time is not None and mode != "endurance":       # a long race runs through every time of day
        words.add("sunrise" if 4 * 60 <= start_time < 8 * 60 else "morning" if start_time < 12 * 60 else "day" if start_time < 17 * 60 else
                  "twilight" if start_time < 19 * 60 + 30 else "night")
        if start_time >= 22 * 60 + 30 or start_time < 4 * 60:
            words |= {"night", "midnight"}
    words |= set(WEATHERS.get(condition, ()))
    if temperature is not None and temperature < 40:
        words.add("cold")
    if temperature is not None and temperature > 95:
        words.add("heat")
    return words


def kind_of(key):
    """What sort of occasion a pool key is about, and the word that names it (the holiday, the weather...)."""
    words = key.split()
    for kind, names in (("holiday", HOLIDAYS), ("weather", WEATHER_TAGS), ("time", TIME_TAGS),
                        ("weekday", WEEKDAYS), ("season", MONTHS + ("spring", "summer", "autumn", "winter"))):
        for name in names:
            if name in words:
                return kind, name
    if any(word in PLACE_TAGS or word.startswith("@") for word in words):
        return "place", ""
    return "base", ""


def fits(template, key, mode):
    """Whether a title suits the kind of race: a Grand Prix is called one, a long race says how long."""
    if mode in ("f1", "endurance"):
        return "{n}" not in template and ("{race}" in template or mode in key.split())
    return True


def distance(track, laps):
    """The number in a title like "Daytona 500": laps at a short oval, else miles in America and kilometres elsewhere."""
    if track["series"] in ("Oval", "Figure 8") and track["km"] < 1.7:
        return laps
    far = track["km"] * laps
    if track["location"].split(", ")[-1] in US_STATES or track["series"] in ("Oval", "Figure 8"):
        far /= KM_PER_MILE
    step = 50 if far >= 175 else 25
    return max(step, round(far / step) * step)


def sponsor_for(*parts):
    """A sponsor that is always the same for the same event: a real brand or a made-up one, half and half."""
    names = PARODY_SPONSORS if steady("side", *parts) % 2 else REAL_SPONSORS
    return names[steady("name", *parts) % len(names)]


def real_event(track_id, mode, kind, words):
    """The real race there, for the track's main event (and Bristol's night race)."""
    if mode == "nascar" and kind == "time" and "night" in words and track_id in CUP_NIGHT_RACES:
        return CUP_NIGHT_RACES[track_id]
    if kind != "base":
        return None
    return {"f1": GRANDS_PRIX, "nascar": CUP_RACES, "endurance": LONG_RACES}.get(mode, {}).get(track_id)


def title_for(track_id, mode, laps, day=None, start_time=None, condition=None, temperature=None, rng=random):
    """
    The title of a race.

    Args:
        track_id (str): The track. mode (str): "sandbox", "f1", "nascar" or "endurance".
        laps (int): The race's length, for the number in a title like "Coca-Cola 400".
        day (date, optional): The real day it's run on. start_time (int, optional): Minutes after
            midnight at the track. condition (str, optional): The weather at the start.
            temperature (int, optional): The air, in Fahrenheit.
        rng: Chooses what about the race names it, and which of the track's few events for
            that occasion this one is.

    Returns:
        str: The title, without "the" in front.
    """
    track = TRACK_BY_ID[track_id]
    words = facts(track, mode, day, start_time, condition, temperature)
    found = {}                                  # kind of occasion -> its word -> [(template, key)]
    for key, templates in POOL.items():
        if all(word in words for word in key.split()):
            kind, name = kind_of(key)
            for template in templates:
                if fits(template, key, mode):
                    found.setdefault(kind, {}).setdefault(name, []).append((template, key))
    chosen = "base"
    for kind, chance in CHANCES:
        plain = kind in ("weather", "time") and set(found.get(kind, {})) <= {"clear", "day"}
        if kind in found and rng.random() < (PLAIN_WEATHER if plain else chance):
            chosen = kind
            break
    real = real_event(track_id, mode, chosen, words)
    if real:
        return real
    if chosen not in found:
        return f"{track['short']} {RACE_WORDS.get(mode) or distance(track, laps)}"
    # the occasion's first word in the pool's own order: a holiday before the weekend it falls on
    order = {"holiday": HOLIDAYS, "time": TIME_TAGS}.get(chosen)
    name = next((word for word in order if word in found[chosen]), None) if order else None
    if name is None:
        name = sorted(found[chosen], key=lambda word: steady(track_id, mode, chosen, word))[0] if chosen != "base" else ""
    # the track's own few for this occasion, the same ones every time; this race is one of them
    listed = sorted(found[chosen][name], key=lambda pair: steady(track_id, mode, chosen, name, pair[0]))[:SHORT_LIST]
    template = rng.choice(listed)[0]
    # a sponsor in front of a plain title only: a title that's a joke about the day reads oddly with a brand on it
    if "{sponsor}" not in template and chosen in ("base", "place") and steady("sponsored", track_id, mode, template) % 100 < SPONSORED * 100:
        template = "{sponsor} " + template
    race = RACE_WORDS.get(mode) or str(distance(track, laps))
    return template.format(sponsor=sponsor_for(track_id, mode, template), place=track["short"], race=race,
                           n=distance(track, laps))


def running_text(running):
    """"inaugural" for an event's first race, else "4th running of the"."""
    if running <= 1:
        return "inaugural"
    tail = "th" if 10 <= running % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(running % 10, "th")
    return f"{running}{tail} running of the"


def every_title():
    """Every title in the pool as written, and the real events: what there is to pick from."""
    return [template for templates in POOL.values() for template in templates] + \
        sorted(set(GRANDS_PRIX.values()) | set(CUP_RACES.values()) | set(CUP_NIGHT_RACES.values()) | set(LONG_RACES.values()))
