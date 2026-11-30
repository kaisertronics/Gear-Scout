"""Test for the too-pricey comeback note (item 368). Run from the project folder."""
import sys
from datetime import datetime, timezone, timedelta

sys.path.insert(0, ".")
from scrapers import pricey_comeback as pc
from scrapers.enrich import model_key

now = datetime.now(timezone.utc)
fresh = (now - timedelta(days=1)).isoformat()
old = (now - timedelta(days=30)).isoformat()

rows = [
    ("h1", "Avalon 737SP preamp compressor EQ", "$2,000"),
    ("h2", "Avalon 737SP channel strip", "$1,800"),
    ("h3", "Some unknown thing with no model", "$900"),
]
passed, gids = pc.compute(rows)
k = model_key("Avalon 737SP preamp")
print("model key:", k, "passed:", passed)
fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


check("model learned at lowest price", k in passed and passed[k] == 1800)


def ad(title, price, first_seen=fresh, gid="n1", **kw):
    d = {"title": title, "price": price, "first_seen": first_seen, "global_id": gid}
    d.update(kw)
    return d


t = pc.note_for(ad("Avalon 737SP tube channel strip", "$1,400"), passed, gids)
check("20%+ under shows note", t == "You passed at $1,800, this one is $1,400")
check("exactly 20% under shows", pc.note_for(ad("Avalon 737SP", "$1,440"), passed, gids) != "")
check("only 10% under: no note", pc.note_for(ad("Avalon 737SP", "$1,620"), passed, gids) == "")
check("old ad: no note", pc.note_for(ad("Avalon 737SP", "$1,000", first_seen=old), passed, gids) == "")
check("different model: no note", pc.note_for(ad("Avalon 747SP", "$500"), passed, gids) == "")
check("different maker: no note", pc.note_for(ad("Neve 1073 preamp", "$500"), passed, gids) == "")
check("the hidden ad itself: no note", pc.note_for(ad("Avalon 737SP", "$1,000", gid="h1"), passed, gids) == "")
check("hidden ad: no note", pc.note_for(ad("Avalon 737SP", "$1,000", hidden=1), passed, gids) == "")
check("no price: no note", pc.note_for(ad("Avalon 737SP", None), passed, gids) == "")
check("nothing learned: no note", pc.note_for(ad("Avalon 737SP", "$1,000"), {}, frozenset()) == "")

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
