import sys
import time
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import meetup_bands as mb

MILES = {"Near, WA": 5, "Edge, WA": 15, "Mid, WA": 30, "Far, WA": 90, "Away, OR": 250}


def dist(zip_code, loc):
    return MILES.get(loc)


def L(url, loc, day):
    return {"url": url, "location": loc, "posted_at": "2026-11-%02dT12:00:00+00:00" % day}


rows = [L("a", "Near, WA", 18), L("b", "Near, WA", 20), L("c", "Edge, WA", 19), L("d", "Mid, WA", 19),
        L("e", "Far, WA", 19), L("f", "Away, OR", 19), L("g", None, 19), L("h", "Nowhere, ZZ", 19), L("a", "Near, WA", 18)]
out = mb.group(rows, "98026", dist)
keys = [b["key"] for b in out]
assert keys == ["near", "mid", "far", "farther", "unknown"], keys
by = {b["key"]: [x["url"] for x in b["items"]] for b in out}
assert by["near"] == ["b", "a"], by          # newest first, duplicate link dropped
assert by["mid"] == ["c", "d"], by           # exactly 15 miles belongs to the 15-40 band
assert by["unknown"] == ["g", "h"] or sorted(by["unknown"]) == ["g", "h"], by
assert out[0]["items"][0]["meetup_miles"] == 5
# empty bands are left out; no home zip puts everything in Unknown
assert [b["key"] for b in mb.group([L("x", "Mid, WA", 19)], "98026", dist)] == ["mid"]
assert [b["key"] for b in mb.group([L("x", "Mid, WA", 19)], "", dist)] == ["unknown"]
assert mb.group([], "98026", dist) == [] and mb.group(None, "98026", dist) == []
# a failing distance lookup doesn't break the page
def boom(z, l):
    raise ValueError("x")
assert [b["key"] for b in mb.group([L("x", "Mid, WA", 19)], "98026", boom)] == ["unknown"]
# real place lookup works for a nearby town
near = mb.group([L("n", "Maple Valley, WA", 19)], "98026")
print("Maple Valley band:", [b["key"] for b in near])
print("unit tests ok")

# Page check (inside the container)
try:
    import dashboard
except Exception as e:
    print("skipping page check:", e)
    sys.exit(0)
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}
for path in ("/meetup", "/meetup", "/", "/mics"):
    t = time.time()
    r = c.get(path, headers=h)
    print(path, r.status_code, round(time.time() - t, 2), "s")
    assert r.status_code == 200, path
    if path == "/meetup":
        assert b"Meet-up bands" in r.data
        print("cards:", r.data.count(b"listing-card"))
t = time.time()
assert c.get("/meetup", headers=h).status_code == 200 and time.time() - t < 3, "warm /meetup too slow"
print("all ok")
