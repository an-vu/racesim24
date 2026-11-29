""" Fetches a portrait of every real driver for the driver cards, from Wikimedia Commons.

For each driver in backend/driver_profiles.json, it takes the lead photo of their Wikipedia
article, but only when that photo is on Wikimedia Commons (so it's freely licensed), as a
small thumbnail. It saves the photos to frontend/static/images/drivers/ and who took each one
and under what licence to backend/driver_portraits.json; the cards show that credit.

Run it from the repository's root: python tools/fetch_driver_portraits.py
"""

import html
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILES = os.path.join(ROOT, "backend", "driver_profiles.json")
OUT_DIR = os.path.join(ROOT, "frontend", "static", "images", "drivers")
CREDITS = os.path.join(ROOT, "backend", "driver_portraits.json")
AGENT = {"User-Agent": "driver-portrait-fetch/1.0 (python-urllib)"}
WIDTH = 320                      # pixels: plenty for a card
MAX_BYTES = 2_000_000

# Wikipedia's titles where they aren't just the name
TITLES = {"George Russell": "George Russell (racing driver)", "Carlos Sainz": "Carlos Sainz Jr.",
          "Alexander Albon": "Alexander Albon", "Chris Buescher": "Chris Buescher"}


PAUSE = 2.0                      # seconds between drivers, to go easy on Wikimedia


def fetch(url):
    """The bytes at an address; on "too many requests", waits and tries again, longer each time."""
    for wait in (5, 15, 45, 90):
        try:
            request = urllib.request.Request(url, headers=AGENT)
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            time.sleep(wait)
    raise RuntimeError("Wikimedia kept saying too many requests")


def get_json(url):
    return json.loads(fetch(url))


def lead_image(name):
    """The Commons file name of the lead photo of the driver's Wikipedia article, or None."""
    title = TITLES.get(name, name)
    for attempt in (title, f"{name} (racing driver)"):
        summary = get_json("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(attempt.replace(" ", "_")))
        if summary.get("type") == "disambiguation" or "driver" not in (summary.get("description") or "").lower():
            continue
        source = (summary.get("originalimage") or {}).get("source", "").split("?")[0]   # without tracking text
        if "/wikipedia/commons/" not in source:
            return None              # no photo, or one that isn't freely licensed
        parts = source.split("/")
        # .../commons/a/ab/File.jpg, or a thumbnail: .../commons/thumb/a/ab/File.jpg/1200px-File.jpg
        return urllib.parse.unquote(parts[-2] if "/thumb/" in source else parts[-1])
    return None


def plain(text):
    """Commons's credit fields are HTML: the text of them."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text or ""))).strip()


def file_info(file_name):
    """The thumbnail's address and the photo's credit, from the Commons file page."""
    query = urllib.parse.urlencode({"action": "query", "titles": f"File:{file_name}", "prop": "imageinfo",
                                    "iiprop": "url|extmetadata", "iiurlwidth": WIDTH, "format": "json"})
    pages = get_json(f"https://commons.wikimedia.org/w/api.php?{query}")["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise LookupError(f"no file page for {file_name}")
    info = page["imageinfo"][0]
    meta = info.get("extmetadata", {})
    field = lambda key: plain((meta.get(key) or {}).get("value"))
    return {"thumb": info["thumburl"], "page": info["descriptionurl"], "author": field("Artist") or "Unknown",
            "license": field("LicenseShortName") or "see source", "license_url": field("LicenseUrl")}


def is_image(path):
    with open(path, "rb") as file:
        start = file.read(8)
    return start.startswith(b"\xff\xd8\xff") or start.startswith(b"\x89PNG")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("é", "e").replace("ü", "u")).strip("-")


def main():
    with open(PROFILES, encoding="utf-8") as file:
        drivers = sorted(json.load(file))
    os.makedirs(OUT_DIR, exist_ok=True)
    download_dir = tempfile.mkdtemp(prefix="portraits-")     # downloads land here first, apart from everything else
    credits, missing = {}, []
    for name in drivers:
        time.sleep(PAUSE)
        try:
            file_name = lead_image(name)
            if not file_name:
                missing.append(name)
                continue
            info = file_info(file_name)
            extension = ".png" if info["thumb"].lower().endswith(".png") else ".jpg"
            target = os.path.join(download_dir, slug(name) + extension)
            with open(target, "wb") as out:
                out.write(fetch(info["thumb"]))
            if os.path.getsize(target) > MAX_BYTES or not is_image(target):
                missing.append(name)
                continue
            shutil.move(target, os.path.join(OUT_DIR, os.path.basename(target)))
            credits[name] = {"file": f"images/drivers/{os.path.basename(target)}", "author": info["author"],
                             "license": info["license"], "license_url": info["license_url"], "source": info["page"]}
            print(f"{name}: {info['license']} · {info['author'][:60]}")
        except Exception as error:          # one driver's trouble shouldn't stop the rest
            print(f"{name}: skipped ({error})", file=sys.stderr)
            missing.append(name)
    with open(CREDITS, "w", encoding="utf-8") as file:
        json.dump(credits, file, ensure_ascii=False, indent=1, sort_keys=True)
    shutil.rmtree(download_dir, ignore_errors=True)
    print(f"{len(credits)} portraits, missing: {', '.join(missing) or 'none'}")


if __name__ == "__main__":
    main()
