import time
from scrapers import seen_cheaper as sc

sc._cache["at"] = 0.0
sc._cache["map"] = {}
t = time.time()
r = sc._load()
dt = time.time() - t
print("first call %.3fs -> %r" % (dt, r))
assert dt < 0.5 and r == {}, "first call must be fast and empty"
t = time.time()
for _ in range(50):
    sc._load()
assert time.time() - t < 0.5
deadline = time.time() + 600
while time.time() < deadline and sc._cache["at"] == 0.0:
    time.sleep(0.2)
assert sc._cache["at"] > 0, "background load never finished"
t = time.time()
r2 = sc._load()
print("after bg: %d models, call %.3fs" % (len(r2), time.time() - t))
assert time.time() - t < 0.5
assert sc.note_for({"title": "x", "price": "100"}) == ""
print("OK")
