""" Fetches the Formula 1 drivers' official photos for their cards, ready to be framed.

Formula 1's own site shows each driver of the season in his race suit, cut out on a transparent
background (formula1.com/en/drivers). This finds those photos for every driver with a 2026 card
(backend/f1_2026.json; a driver no longer on the page is looked for under his last team), and
saves each as a PNG named for the driver as the app wants it (max-verstappen.png). Then
tools/frame_driver_photos.swift frames them alike into frontend/static/images/drivers/.

The photos are Formula One World Championship Limited's, used without a licence: they come down
if Formula 1 asks (docs/DATA.md, Credits and terms).

  python tools/fetch_driver_photos.py <out dir>
"""

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from routes import portrait_slug                 # noqa: E402

PAGE = "https://www.formula1.com/en/drivers"
PHOTO = "https://media.formula1.com/image/upload/c_lfill,w_880/q_auto/v1740000001/common/f1/{season}/{team}/{id}/{season}{team}{id}right.webp"
AGENT = {"User-Agent": "Mozilla/5.0"}
SEASON = 2026
# drivers who started a 2026 race but aren't on the page now: the team they raced for
FORMER = {"yuktsu01": "racingbulls", "estoco01": "haasf1team", "ryohir01": "haasf1team"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as response:
        return response.read()


def driver_id(name):
    """Formula 1's id for a driver: the first three letters of the first and last names, then 01."""
    words = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().split()
    return words[0][:3] + words[-1][:3] + "01"


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    page = get(PAGE).decode("utf-8", "replace")
    teams = {driver: team for team, driver in re.findall(rf"common/f1/{SEASON}/([a-z0-9]+)/([a-z]{{6}}\d\d)/{SEASON}\1\2right\.webp", page)}
    with open(os.path.join(ROOT, "backend", f"f1_{SEASON}.json"), encoding="utf-8") as file:
        names = json.load(file)["profiles"]
    for name in names:
        ident = driver_id(name)
        team = teams.get(ident) or FORMER.get(ident)
        if not team:
            print("not found:", name)
            continue
        webp = os.path.join(out, f"{ident}.webp")
        with open(webp, "wb") as file:
            file.write(get(PHOTO.format(season=SEASON, team=team, id=ident)))
        png = os.path.join(out, f"{portrait_slug(name)}.png")
        subprocess.run(["sips", "-s", "format", "png", webp, "--out", png], check=True, capture_output=True)
        os.remove(webp)
        print(name, "->", os.path.basename(png))
        time.sleep(0.3)


if __name__ == "__main__":
    main()
