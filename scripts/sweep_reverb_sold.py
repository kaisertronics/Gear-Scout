"""One-time sweep: check every not-sold Reverb ad first seen in the last N days against Reverb's
public API (about 5 per second) and mark the sold/ended ones sold.
  docker exec -w /app gear-scout-dashboard python scripts/sweep_reverb_sold.py [days]"""
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")
from scrapers import live_check
from scrapers.sold_check import _record
from scrapers.store import _conn

days = int(sys.argv[1]) if len(sys.argv) > 1 else 14
cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
with _conn() as conn:
    urls = [u for (u,) in conn.execute(
        "SELECT DISTINCT url FROM seen WHERE url LIKE '%reverb.com/item/%' AND COALESCE(sold,0)=0 AND first_seen >= ?", (cut,))]
print(f"checking {len(urls)} Reverb ads", flush=True)
live_check.HTTP_TIMEOUT = 10
sold = live = unknown = 0
for i, u in enumerate(urls, 1):
    t = time.time()
    g = live_check.check_one(u)
    if g is None:
        unknown += 1
    else:
        _record(u, g)
        sold += bool(g)
        live += not g
    if i % 200 == 0:
        print(f"{i}/{len(urls)} sold so far {sold}", flush=True)
    time.sleep(max(0, 0.2 - (time.time() - t)))
print(f"done: {len(urls)} checked, {sold} sold/ended, {live} still live, {unknown} unclear", flush=True)
