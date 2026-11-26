"""Test for scrapers/seller_bundle.py (item 303) using a temp sqlite db."""
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import store, seller_bundle  # noqa: E402

tmp = Path(tempfile.mkdtemp()) / "t.db"
store.DB_PATH = tmp
now = datetime.now(timezone.utc).isoformat()

TITLES = ["Neumann U87 Ai microphone", "Shure SM7B microphone", "Universal Audio LA-2A compressor",
          "Neve 1073 preamp", "Focusrite ISA 428 preamp"]


def add(i, title, seller, price="900", host="craigslist.org", sold=0, last=None):
    with store._conn() as c:
        c.execute("INSERT INTO seen (global_id, source_name, title, url, price, seller, first_seen, last_seen, sold) "
                  "VALUES (?,?,?,?,?,?,?,?,?)",
                  (f"g{i}", "Craigslist Seattle", title, f"https://seattle.{host}/{i}", price, seller, now, last or now, sold))


n = 0
for t in TITLES[:4]:          # Bob: 4 ads of different models
    add(n, t, "Bob"); n += 1
add(n, "Neumann U87 Ai second mic", "Bob"); n += 1   # same model as first (not counted for U87 card)
add(n, TITLES[0], "Alice"); n += 1                   # Alice: only 2 ads
add(n, TITLES[1], "Alice"); n += 1
add(n, TITLES[0], "Carl"); n += 1                    # Carl: 2 others but one sold, one old
add(n, TITLES[1], "Carl", sold=1); n += 1
add(n, TITLES[2], "Carl", last="2020-01-01T00:00:00+00:00"); n += 1
add(n, "XLR cable 10ft", "Dan", price="10"); n += 1  # accessories are not counted
add(n, "Mogami patch cable", "Dan", price="20"); n += 1
add(n, TITLES[0], "Dan"); n += 1
for i in range(22):                                  # a shop: 22 ads
    add(n, f"Shure SM{57 + i} microphone", "Shop"); n += 1
add(n, TITLES[3], "Eve", host="ebay.com"); n += 1    # same name on another site family
add(n, TITLES[1], "Eve", host="reverb.com"); n += 1
add(n, TITLES[2], "Eve", host="reverb.com"); n += 1

def card(title, seller, host="craigslist.org", price="900"):
    return {"title": title, "seller": seller, "url": f"https://seattle.{host}/x", "price": price}

fails = 0
def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    fails += 0 if ok else 1

b = seller_bundle.bundle_note(card(TITLES[0], "Bob"))
check("Bob has 3 more ads of other models", b is not None and b["n"] == 3 and "3 more ads" in b["text"])
check("Alice (only 1 other) gets nothing", seller_bundle.bundle_note(card(TITLES[0], "Alice")) is None)
check("Carl (sold/old ads not counted) gets nothing", seller_bundle.bundle_note(card(TITLES[0], "Carl")) is None)
check("Dan (accessories not counted) gets nothing", seller_bundle.bundle_note(card(TITLES[0], "Dan")) is None)
check("Shop (20+ ads) gets nothing", seller_bundle.bundle_note(card("Shure SM57 microphone", "Shop")) is None)
check("Eve on Reverb: other site family not mixed in", seller_bundle.bundle_note(card(TITLES[1], "Eve", "reverb.com")) is None)
check("Accessory card gets nothing", seller_bundle.bundle_note(card("XLR cable 10ft", "Bob", price="10")) is None)
check("No seller gets nothing", seller_bundle.bundle_note(card(TITLES[0], "")) is None)
check("Bad input returns None", seller_bundle.bundle_note(None) is None)
print("FAILED" if fails else "ALL OK")
sys.exit(1 if fails else 0)
