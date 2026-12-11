"""Item 590: strip tag stored with ad_opens. Uses a temp DB only."""
import os, sys, sqlite3, tempfile
from pathlib import Path
sys.path.insert(0, os.getcwd())
from scrapers import store

tmp = Path(tempfile.mkdtemp()) / "t.db"
store.DB_PATH = tmp
# old-style table without the strip column
c = sqlite3.connect(tmp)
c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
c.execute("INSERT INTO ad_opens VALUES ('old', 1, '2020-01-01T00:00:00+00:00')")
c.commit(); c.close()

assert store.clean_strip("local") == "local"
assert store.clean_strip("evil;drop") == "other"
assert store.clean_strip("") == ""
assert store.record_open("a1", "local") == 1
assert store.record_open("a2", "bogus") == 1
assert store.record_open("a3") == 1
c = sqlite3.connect(tmp)
rows = dict(c.execute("SELECT global_id, strip FROM ad_opens"))
assert rows == {"old": None, "a1": "local", "a2": "other", "a3": None}, rows
c.close()
store.record_open("old", "deals")
store.record_open("old", "")  # inside 10 min: ignored, still fine
c = sqlite3.connect(tmp)
assert dict(c.execute("SELECT global_id, strip FROM ad_opens"))["old"] == "deals"
c.close()
print("store OK")

# pages still render
import dashboard
cl = dashboard.app.test_client()
with cl.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
for p in ["/", "/deals", "/steals", "/second-chance"]:
    r = cl.get(p, headers=H, follow_redirects=True)
    print(p, r.status_code)
    assert r.status_code == 200, p
r = cl.post("/listing/opened", data={"global_id": "x", "s": "local"}, headers=H)
assert r.status_code == 204
print("ALL OK")
