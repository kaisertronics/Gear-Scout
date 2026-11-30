"""Test for the sold-for note (item 370). Run from the project folder."""
import sys

sys.path.insert(0, ".")
from scrapers import sold_for_note as sf
from scrapers.enrich import model_key

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


favs = ["Avalon 737SP preamp", "Neve 1073 preamp"]
rows = [
    ("Avalon 737SP tube preamp", "$1,500", "2026-11-01"),
    ("Avalon 737SP", "$1,700", "2026-11-05"),
    ("Avalon 737SP compressor", "$1,600", "2026-11-10"),
    ("Avalon 737SP old", "$900", "2026-10-01"),     # 4th, oldest: not used
    ("Avalon 737SP free", "$0", "2026-11-20"),       # ignored
    ("Neve 1073 preamp", "$2,000", "2026-11-02"),    # only 1 priced
    ("Neve 1073", "", "2026-11-03"),                 # no price
    ("Distressed LA-2A", "$1,000", "2026-11-04"),    # not starred
    ("Distressed LA-2A leveler", "$1,100", "2026-11-05"),
]
stats = sf.compute(favs, rows)
k = model_key("Avalon 737SP")
print("stats:", stats)
check("Avalon: 3 newest prices, newest first", stats.get(k) == [1600.0, 1700.0, 1500.0])
check("Neve with 1 priced ad gives nothing", model_key("Neve 1073 preamp") not in stats)
check("unstarred model gives nothing", model_key("Distressed LA-2A") not in stats)
check("no stars gives nothing", sf.compute([], rows) == {})
check("text", sf.text_for([1600.0, 1700.0, 1500.0]) == "Last 3 sold ads of this model: $1,500-$1,700")
check("text with 2", sf.text_for([900.0, 1000.0]).startswith("Last 2 sold ads"))
check("note for a live ad", sf.note_for({"title": "Avalon 737SP for sale"}, stats).startswith("Last 3"))
check("sold ad gets no note", sf.note_for({"title": "Avalon 737SP", "sold": 1}, stats) == "")
check("other model gets no note", sf.note_for({"title": "Banana"}, stats) == "")
check("bad input never raises", sf.note_for(None, stats) == "")

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
