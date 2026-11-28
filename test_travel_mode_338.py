import os
import tempfile
from datetime import date, timedelta

from scrapers import travel_mode as tm
from scrapers import local_deals

d = tempfile.mkdtemp()
p = os.path.join(d, "travel.json")
today = date.today()
fut = (today + timedelta(days=5)).isoformat()

assert tm.get(p) is None                      # missing
assert tm.set("90210", fut, p)
assert tm.get(p) == {"zip": "90210", "until": fut}
assert tm.get(p, today=today + timedelta(days=6)) is None   # expired
assert not tm.set("9021", fut, p) and not tm.set("90210", "nope", p)
assert not tm.set("90210", (today - timedelta(days=1)).isoformat(), p)
with open(p, "w") as f:
    f.write("{bad")
assert tm.get(p) is None                      # malformed

# area() switches zip while travelling, keeps radius
os.environ["GEARSCOUT_TRAVEL_FILE"] = p
cfg = {"local_zip": "98026", "local_radius_miles": 40}
assert local_deals.area(cfg) == {"zip": "98026", "radius": 40}
assert tm.set("10001", fut)
assert local_deals.area(cfg) == {"zip": "10001", "radius": 40}
tm.clear()
assert tm.get() is None
assert local_deals.area(cfg)["zip"] == "98026"
tm.clear()  # clearing twice is fine
print("OK")
