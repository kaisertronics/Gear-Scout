"""Item 365: network blips on /health. Pure checks plus a page render. Writes nothing."""
import sys

sys.path.insert(0, "/tmp/gs")
from scrapers import network_blips as nb

assert nb.is_network_error("HTTPSConnectionPool: NameResolutionError: Failed to resolve 'api.reverb.com'")
assert nb.is_network_error("Max retries exceeded with url")
assert not nb.is_network_error("selector .price not found")
assert not nb.is_network_error(None)

rows = [
    ("Reverb", "2026-11-29T16:51:00+00:00"),
    ("eBay", "2026-11-29T16:52:30+00:00"),
    ("Reverb", "2026-11-29T16:54:00+00:00"),
    ("Craigslist", "2026-11-28T10:00:00+00:00"),   # lone failure: not a blip
    ("eBay", "2026-11-27T03:00:00+00:00"),
    ("Reverb", "2026-11-27T03:02:00+00:00"),
    ("Reverb", "2026-11-27T05:00:00+00:00"),       # far away, alone
]
b = nb.cluster(rows)
assert len(b) == 2, b
assert b[0]["sources"] == ["Reverb", "eBay"] or b[0]["sources"] == ["eBay", "Reverb"]
assert b[1]["sources"] == ["Reverb", "eBay"] or b[1]["sources"] == ["eBay", "Reverb"]
assert b[1]["start"].minute == 51 and b[1]["end"].minute == 54
assert nb.cluster([]) == []

# Page renders (read-only GET, test header).
import dashboard
dashboard.app.config["TESTING"] = True
with dashboard.app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/health", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    assert b"Network blips" in r.data
print("test_blips_365 OK")
