"""Once a day: gets TCGplayer market prices from TCGCSV and writes prices.json for the card scanner.

If anything looks wrong it stops without touching prices.json, so the scanner keeps the last good prices.
No passwords or keys are used here.
"""
import json, os, sys, time, urllib.request
from datetime import datetime

SOURCE = os.environ.get("PRICE_SOURCE", "https://tcgcsv.com")


def get(path):
    for wait in (5, 30, 90, None):
        try:
            r = urllib.request.Request(SOURCE + path, headers={"User-Agent": "MazUndergroundScanner/1.0"})
            with urllib.request.urlopen(r, timeout=60) as f:
                return f.read().decode("utf-8")
        except Exception as e:
            if wait is None:
                sys.exit(f"Could not get {path}: {e}")
            time.sleep(wait if "PRICE_SOURCE" not in os.environ else 0)


def main():
    cards = json.load(open("card-map.json"))
    old = json.load(open("prices.json"))
    stamp = get("/last-updated.txt").strip()
    datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S%z")
    if stamp == old["stamp"] and cards["lib"] == old["lib"]:
        return print("Already up to date:", stamp)
    market = {}
    for cat, group in cards["groups"]:
        for r in json.loads(get(f"/tcgplayer/{cat}/{group}/prices")).get("results") or []:
            m = r.get("marketPrice")
            if isinstance(m, (int, float)) and m > 0:
                market.setdefault(r["productId"], []).append(round(m * 100))
        time.sleep(0.2)
    out = []
    for ids in cards["cards"]:
        v = [m for i in ids for m in market.get(i, [])]
        out.append([min(v), max(v)] if v else 0)
    now, before = sum(map(bool, out)), sum(map(bool, old["p"]))
    if now < before * 0.9:
        sys.exit(f"Only {now} cards have prices, down from {before}. Keeping the old prices.")
    with open("prices.tmp", "w") as f:
        json.dump({"stamp": stamp, "p": out, "lib": cards["lib"]}, f, separators=(",", ":"))
    os.replace("prices.tmp", "prices.json")
    print(f"Updated: {now} cards have prices, from {stamp}")


main()
