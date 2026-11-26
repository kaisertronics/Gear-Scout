"""Push-link redirect (/pl/<id>): uses a temporary database, never the real one."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import store, push_log  # noqa: E402

tmp = tempfile.mkdtemp()
store.DB_PATH = Path(tmp) / "test.db"
store._schema_ready = False

import dashboard  # noqa: E402

store.DB_PATH = Path(tmp) / "test.db"  # in case the import reset it
store._schema_ready = False

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}


def opened(rid):
    conn = push_log._conn()
    try:
        return conn.execute("SELECT opened_at FROM push_log WHERE id=?", (rid,)).fetchone()[0]
    finally:
        conn.close()


good = push_log.log_sent("Price drop test", "https://example.com/ad/1")
r = c.get("/pl/%d" % good, headers=H)
assert r.status_code == 302 and r.headers["Location"] == "https://example.com/ad/1", r.headers
assert opened(good), "push not marked opened"

r = c.get("/pl/999999", headers=H)
assert r.status_code == 302 and r.headers["Location"].rstrip("/").endswith(("", "/")) and r.headers["Location"] in ("/", "http://localhost/"), r.headers["Location"]

for bad_link in ("javascript:alert(1)", "data:text/html,hi", "//evil.com/x", "ftp://x/y"):
    bad = push_log.log_sent("Other test", bad_link)
    r = c.get("/pl/%d" % bad, headers=H)
    assert r.status_code == 302 and r.headers["Location"] in ("/", "http://localhost/"), (bad_link, r.headers["Location"])

none = push_log.log_sent("No link test")
r = c.get("/pl/%d?url=https://evil.com" % none, headers=H)
assert r.headers["Location"] in ("/", "http://localhost/")
print("OK")
