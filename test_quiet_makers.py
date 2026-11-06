from datetime import datetime, timezone
from scrapers import quiet_makers as Q

now = datetime(2026, 11, 6, tzinfo=timezone.utc)
rows = [{"title": "Vanguard V13", "first_seen": f"2026-09-0{i}T00:00:00+00:00"} for i in range(1, 5)]
rows += [{"title": "Peluso 22 251", "first_seen": f"2026-11-0{i}T00:00:00+00:00"} for i in range(1, 5)]
rows += [{"title": "Serrano 47", "first_seen": "2026-09-01T00:00:00+00:00"}]
out = Q.pick(rows, now)
assert [m["maker"] for m in out] == ["Vanguard"], out
assert out[0]["last_seen"] == "2026-09-04"
print("live:", Q.find())

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("GET /", r.status_code, b"quiet-makers" in r.data)
assert r.status_code == 200
