"""Hunt page timing log: /hunt logs "hunt page built in X.XXs (warm|cold)". Read-only.

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_hunt_timing.py
"""
import logging
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard as D  # noqa: E402


class _Grab(logging.Handler):
    def __init__(self):
        super().__init__(logging.INFO)
        self.msgs = []

    def emit(self, record):
        self.msgs.append(record.getMessage())


grab = _Grab()
D.app.logger.addHandler(grab)
D.app.logger.setLevel(logging.INFO)

c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

D._finder_cache.pop("hunt_board", None)
r1 = c.get("/hunt", headers=H)
r2 = c.get("/hunt", headers=H)
lines = [m for m in grab.msgs if m.startswith("hunt page built in")]
print(lines)
assert r1.status_code == 200 and r2.status_code == 200
assert len(lines) == 2
assert lines[0].endswith("(cold)"), lines[0]
assert lines[1].endswith("(warm)"), lines[1]
print("ok")
