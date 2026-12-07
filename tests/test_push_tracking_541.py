"""Plain script: python3 tests/test_push_tracking_541.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import push_log

orig = push_log._conn
res = push_log.tracking_check()
assert res["ok"] is True, res
assert res["note"].startswith("Tracking works"), res
assert push_log._conn is orig, "real _conn was not restored"

# a broken tag_url must be reported, not crash
orig_tag = push_log.tag_url
push_log.tag_url = lambda u, i: u
try:
    bad = push_log.tracking_check()
finally:
    push_log.tag_url = orig_tag
assert bad["ok"] is False and "broken" in bad["note"], bad
assert push_log._conn is orig

# real database must not see the self-test row
try:
    conn = orig()
    n = conn.execute("SELECT COUNT(*) FROM push_log WHERE title='selftest'").fetchone()[0]
    conn.close()
    assert n == 0, "self-test row leaked into the real database"
except Exception as e:
    if "no such table" not in str(e):
        raise
print("ok")
