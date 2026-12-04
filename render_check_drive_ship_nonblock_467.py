"""Cold drive_or_ship() must not block; shipped part appears once the background build ends."""
import sys
import time
sys.path.insert(0, "/tmp/gs")
from scrapers import drive_or_ship as D
from scrapers import price_trend as P

BEST = {"price": 850, "ship": 40, "total": 890, "site": "Reverb"}


def fake_build():
    time.sleep(3)
    return {"neve:1073": BEST}


D._build = fake_build
import scrapers.enrich as E
E.model_key = lambda t: "neve:1073"
L = {"title": "Neve 1073", "source_name": "Craigslist", "distance": 30}

t = time.time()
a = D.drive_or_ship(L)
b = D.drive_or_ship(L)
dt = time.time() - t
assert dt < 1, f"blocked {dt:.2f}s"
assert a.startswith("Drive ~$12") and "shipped" not in a, a
assert b == a
for _ in range(100):
    if D._cache["at"]:
        break
    time.sleep(0.1)
assert "or shipped: $850 + $40 on Reverb" in D.drive_or_ship(L), D.drive_or_ship(L)

# price_trend: same behaviour
P._build = lambda: (time.sleep(3) or {})
t = time.time()
P._load_index()
assert time.time() - t < 1, "price_trend blocked"
print("OK drive_or_ship + price_trend non-blocking")
