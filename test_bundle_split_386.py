"""Test for the bundle-lot split price (item 386). Run from the project folder."""
import sys

sys.path.insert(0, ".")
from scrapers import bundle_split as bs

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


VALUES = {"u87": 2500.0, "737": 1200.0, "fatso": 1800.0, "3124": 2000.0}


def val(part):
    low = part.lower()
    for k, v in VALUES.items():
        if k in low:
            return v, 5
    return None, 0


def key(part):
    low = part.lower()
    for k in VALUES:
        if k in low:
            return "x:" + k
    return None


a = {"title": "Neumann U87 + Avalon 737sp bundle", "price": "$3,200"}
b = {"title": "Empirical Labs Fatso EL7X and API 3124+", "price": "$3,500"}
c = {"title": "Neumann U87 microphone", "price": "$1,900"}

check("U87 + 737 bundle",
      bs.bundle_note(a, val, key) == "Bundle: parts are worth about $3,700 together (ask $3,200)")
check("Fatso and API 3124+",
      bs.bundle_note(b, val, key) == "Bundle: parts are worth about $3,800 together (ask $3,500)")
check("non-bundle title gives None", bs.bundle_note(c, val, key) is None)
check("unknown part value gives None",
      bs.bundle_note({"title": "Neumann U87 + Banana Box", "price": "$100"}, val, key) is None)
check("same model twice gives None",
      bs.bundle_note({"title": "Neumann U87 + Neumann U87", "price": "$100"}, val, key) is None)
check("sold ad gives None", bs.bundle_note(dict(a, sold=1), val, key) is None)
check("no price gives None", bs.bundle_note({"title": a["title"]}, val, key) is None)
check("bad input never raises", bs.bundle_note(None, val, key) is None)
check("real helpers on a plain title never raise",
      bs.bundle_note({"title": "Shure SM7B", "price": "$300"}) is None)

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
