"""Test for the careful seen-cheaper note (item 388). Run from the project folder."""
import sys
from datetime import datetime

sys.path.insert(0, ".")
from scrapers import seen_cheaper as sc

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


now = datetime(2026, 11, 30)
favs = ["Avalon 737SP preamp"]
rows = [
    ("Avalon 737SP tube preamp", "$1,000", "u-good", "2026-11-01"),
    ("Avalon 737SP", "$1", "u-junk", "2026-11-02"),
    ("Avalon 737SP for parts", "$900", "u-parts", "2026-11-03"),
    ("Avalon 737SP lot of 2", "$800", "u-lot", "2026-11-03"),
    ("Avalon 737SP preamp", "$1,190", "u-below", "2026-11-04"),   # under 60% of $2,000
    ("Avalon 737SP preamp", "$1,200", "u-floor", "2026-11-04"),   # exactly 60% of $2,000
    ("Avalon 737SP preamp", "$1,200", "u-old", "2026-05-01"),   # too old
    ("Avalon 737SP preamp", "$1,900", "u-close", "2026-11-05"), # not 15% lower
    ("Avalon 737SP preamp", "$1,000", "u-own", "2026-11-06"),
    ("Neve 1073 preamp", "$1,000", "u-neve", "2026-11-06"),     # not starred
]
stats = sc.compute(favs, rows, now)
print("stats:", stats)
ask = {"title": "Avalon 737SP preamp", "price": "$2,000", "url": "u-own"}

check("happy path lowest qualifying", sc.note_for(ask, stats) == "Seen at $1,200 before")
check("non-starred model gives nothing", sc.compute([], rows, now) == {}
      and sc.note_for({"title": "Neve 1073 preamp", "price": "$2,000", "url": "x"}, stats) == "")
check("$1 junk ignored", sc.note_for({"title": "Avalon 737SP preamp", "price": "$2,000", "url": "x"},
                                     {next(iter(stats)): [(1.0, "u-junk")]}) == "")
check("parts and lots ignored", sc._skippable("Avalon 737SP for parts") and sc._skippable("lot of 2")
      and not any(u in ("u-parts", "u-lot") for _, u in next(iter(stats.values()))))
check("under 60% ignored", sc.note_for({"title": "Avalon 737SP preamp", "price": "$2,000", "url": "x"},
                                       {next(iter(stats)): [(1190.0, "u-below")]}) == "")
check("exactly 60% counts", sc.note_for({"title": "Avalon 737SP preamp", "price": "$2,000", "url": "x"},
                                        {next(iter(stats)): [(1200.0, "u-floor")]}) == "Seen at $1,200 before")
k = next(iter(stats))
check("own url excluded", sc.note_for(ask, {k: [(1000.0, "u-own")]}) == "")
check("less than 15% lower ignored", sc.note_for({"title": "Avalon 737SP preamp", "price": "$1,000", "url": "x"},
                                                 {k: [(900.0, "u-a")]}) == "")
check("old ads (over 90 days) dropped", all(u != "u-old" for _, u in stats[k]))
check("sold card gets nothing", sc.note_for({**ask, "sold": 1, "url": "x"}, stats) == "")
check("bad input never raises", sc.note_for(None, stats) == "")

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
