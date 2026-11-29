""" Builds backend/driver_places.json: where each driver is from, as a point on the globe, for the
home screen's Drivers tab, and the middle of every country, for the players (who have a flag).

The places: a Cup driver's hometown from their profile, a Formula 1 driver's birthplace (listed
below), a film driver's hometown from the film. They're turned into coordinates by OpenStreetMap's
Nominatim (one request a second, as it asks); the countries' middles come from the mledoze/countries
dataset on GitHub (ODbL).

Run it from the repository root:  python tools/build_driver_places.py
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.drivers import FICTIONAL, PROFILES  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "driver_places.json")
AGENT = {"User-Agent": "driver-places-build/1.0 (python-urllib)"}
# Where the Formula 1 drivers were born (their profiles only say the country)
BORN = {"Max Verstappen": "Hasselt, Belgium", "Lewis Hamilton": "Stevenage, England", "Lando Norris": "Bristol, England",
        "Charles Leclerc": "Monte Carlo, Monaco", "Oscar Piastri": "Melbourne, Australia", "Carlos Sainz": "Madrid, Spain",
        "George Russell": "King's Lynn, England", "Sergio Pérez": "Guadalajara, Mexico", "Fernando Alonso": "Oviedo, Spain",
        "Nico Hülkenberg": "Emmerich am Rhein, Germany", "Yuki Tsunoda": "Sagamihara, Japan", "Lance Stroll": "Montreal, Canada",
        "Pierre Gasly": "Rouen, France", "Esteban Ocon": "Évreux, France"}
# Film towns that aren't on a map: the real place they're drawn from
STAND_INS = {"Radiator Springs, Arizona": "Seligman, Arizona"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as response:
        return json.load(response)


def locate(place):
    """A place's coordinates, [lat, lon], from Nominatim; None if it can't find it."""
    query = urllib.parse.urlencode({"q": STAND_INS.get(place, place), "format": "json", "limit": 1})
    found = get(f"https://nominatim.openstreetmap.org/search?{query}")
    time.sleep(1.1)
    return [round(float(found[0]["lat"]), 3), round(float(found[0]["lon"]), 3)] if found else None


def main():
    places = {}
    for name, profile in PROFILES.items():
        places[name] = BORN.get(name) or profile.get("hometown") or profile["country"]
    for name, film in FICTIONAL.items():
        if film.get("hometown"):         # a film that doesn't say where they're from: they go by their country
            places[name] = film["hometown"]
    drivers = {}
    for name, place in sorted(places.items()):
        coords = locate(place)
        drivers[name] = {"place": place, "coords": coords}
        print(f"{name}: {place} {coords}")
    countries = {row["cca2"]: [round(row["latlng"][0], 2), round(row["latlng"][1], 2)]
                 for row in get("https://raw.githubusercontent.com/mledoze/countries/master/countries.json") if row.get("latlng")}
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump({"drivers": drivers, "countries": countries}, file, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{len(drivers)} drivers, {len(countries)} countries")


if __name__ == "__main__":
    main()
