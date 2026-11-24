import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import lineage_ladder
from scrapers.cheaper_sibling import find_siblings

VALUES = {"neumann:u87": 2800, "neumann:u87ai": 2600, "warm-audio:wa87": 900, "united:ut87": 1000}
val = VALUES.get
lad = lambda k: lineage_ladder.ladder(k, val)
starred = [{"key": "neumann:u87", "title": "Neumann U87"}]


def ad(k, p, t="x"):
    return {"key": k, "title": t, "url": "http://u/" + k, "price": p}


fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


r = find_siblings(starred, [ad("warm-audio:wa87", 750), ad("united:ut87", 1200)], lad, val)
check("names the sibling under its value", len(r) == 1 and r[0]["sibling"] == "Warm Audio WA-87" and r[0]["price"] == 750)
r = find_siblings(starred, [ad("neumann:u87", 2000), ad("warm-audio:wa87", 750)], lad, val)
check("starred model has ad under value -> nothing", r == [])
r = find_siblings(starred, [ad("warm-audio:wa87", 300), ad("united:ut87", 2500)], lad, val)
check("out-of-budget siblings ignored", r == [])
r = find_siblings(starred, [], lad, val)
check("no ads -> nothing", r == [])
r = find_siblings(starred, [ad("warm-audio:wa87", 800)], lad, lambda k: None)
check("no used value -> nothing", r == [])
r = find_siblings([{"key": "shure:sm7b", "title": "SM7B"}], [ad("warm-audio:wa87", 800)], lad, lambda k: 400)
check("model not in a family -> nothing", r == [])
r = find_siblings(starred, [ad("warm-audio:wa87", 950), ad("united:ut87", 900)], lad, val)
check("prefers sibling under its value", len(r) == 1 and r[0]["sibling"] == "United UT87")
print("FAILED" if fails else "ALL OK")
sys.exit(1 if fails else 0)
