"""Tests for scrapers/outboard_ladder.py (run from the folder that holds scrapers/)."""
from scrapers import outboard_ladder as L

CASES = [
    ("Universal Audio 1176LN Limiting Amplifier", ("1176", "reissue")),
    ("UREI 1176 Blackface Rev D vintage", ("1176", "original")),
    ("Urei 1176 Bluestripe Rev A", ("1176", "original")),
    ("Warm Audio WA76 Discrete Compressor", ("1176", "clone")),
    ("Purple Audio MC77 limiting amp", ("1176", "clone")),
    ("Heritage Audio HA-76 compressor", ("1176", "clone")),
    ("Universal Audio 1176 reissue rackmount", ("1176", "reissue")),
    ("1176 compressor rack", ("1176", "unclear")),
    ("Teletronix LA-2A vintage leveling amplifier", ("LA-2A", "original")),
    ("Universal Audio LA-2A Classic Leveling Amplifier", ("LA-2A", "reissue")),
    ("Warm Audio WA-2A Tube Opto Compressor", ("LA-2A", "clone")),
    ("Pendulum OLA-2 compressor", ("LA-2A", "clone")),
    ("LA-2A style opto compressor clone", ("LA-2A", "clone")),
    ("Fairchild 670 stereo compressor 1950s", ("Fairchild", "original")),
    ("Fairchild style 670 clone compressor", ("Fairchild", "clone")),
    ("Fairchild 660 reissue compressor limiter", ("Fairchild", "reissue")),
    ("Neve 1073 preamp", None),
    ("", None),
]

bad = 0
for title, want in CASES:
    got = L.classify(title)
    ok = got == want
    bad += not ok
    print(("ok   " if ok else "FAIL ") + repr(title) + " -> " + str(got) + ("" if ok else " wanted " + str(want)))

rows = [
    {"title": "UREI 1176 Blackface Rev D", "price": "$3,800", "url": "http://a/1", "source_name": "Reverb"},
    {"title": "Universal Audio 1176LN", "price": "$2,000", "url": "http://a/2", "source_name": "eBay"},
    {"title": "Universal Audio 1176LN", "price": "$1,800", "url": "http://a/3"},
    {"title": "Warm Audio WA76", "price": 700, "url": "http://a/4"},
    {"title": "Warm Audio WA76", "price": 700, "url": "http://a/4"},
    {"title": "Neve 1073", "price": 900, "url": "http://a/5"},
    {"title": "Warm Audio WA-2A", "price": "$800", "url": "http://a/6"},
    {"title": "Fairchild 670", "price": "", "url": "http://a/7"},
]
lad = L.build(rows, lambda t: (2000, 5) if "LN" in t else (None, 0))
models = [x["model"] for x in lad]
bad += models != ["1176", "LA-2A"]
print("models", models)
t1176 = {t["tier"]: t for t in lad[0]["tiers"]}
bad += [t["tier"] for t in lad[0]["tiers"]] != ["original", "reissue", "clone"]
bad += t1176["reissue"]["count"] != 2 or t1176["reissue"]["low"] != 1800 or t1176["reissue"]["used"] != 2000
bad += t1176["reissue"]["ads"][0]["price"] != 1800 or t1176["reissue"]["ads"][0]["vs_used"] != 10
bad += t1176["clone"]["count"] != 1  # duplicate url collapsed
bad += L.build([], None) != []
bad += L.build(None, None) != []
print("FAILURES:", bad)
raise SystemExit(1 if bad else 0)
