"""Tests hide-reason memory against a temporary database (never the real one)."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scrapers.store as store

tmp = tempfile.mkdtemp()
store.DB_PATH = Path(tmp) / "t.db"
store._schema_ready = False

from scrapers.hide_reasons import record_hide_reason, reason_counts
import dashboard

assert record_hide_reason("abc", "too_pricey")
assert record_hide_reason("abd", "too_pricey")
assert not record_hide_reason("abc", "bogus")
assert not record_hide_reason("", "bad_seller")
assert reason_counts() == {"too_pricey": 2}, reason_counts()

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
r = c.post("/listing/hide_reason", data={"global_id": "x1", "reason": "wrong_brand"}, headers=H)
assert r.status_code == 200, r.status_code
r = c.post("/listing/hide_reason", data={"global_id": "x1", "reason": "nope"}, headers=H)
assert r.status_code == 400
r = c.post("/listing/hide_reason", data={"reason": "bad_seller"}, headers=H)
assert r.status_code == 400
assert reason_counts() == {"too_pricey": 2, "wrong_brand": 1}, reason_counts()
for p in ("/", "/mics"):
    assert c.get(p, headers=H).status_code == 200, p
print("hide reasons OK")
