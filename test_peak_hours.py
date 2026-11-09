import os
import sqlite3
import tempfile
from datetime import datetime

from scrapers import peak_hours as ph


def make_db(rows):
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE seen (global_id TEXT, first_seen TEXT, favorite INTEGER)")
    for i, (ts, fav) in enumerate(rows):
        c.execute("INSERT INTO seen VALUES (?,?,?)", (str(i), ts, fav))
    c.commit()
    c.close()
    return path


def reset():
    ph._cache.update(at=0.0, db=None, hours=None)
    ph._skipped_last = False


# 1. too little data -> always run
reset()
db = make_db([("2026-11-01T17:00:00+00:00", 1)] * 5)
assert ph.peak_hours(db) == set()
assert all(ph.should_run_tick(datetime(2026, 11, 9, 3, 0, tzinfo=ph.TZ), db) for _ in range(4))

# 2. 30 starred, all seen 17:00 UTC = 09:00 PST (Nov) -> peak {9}
reset()
db = make_db([("2026-11-01T17:00:00+00:00", 1)] * 30 + [("2026-11-01T05:00:00", 0)] * 10)
assert ph.peak_hours(db) == {9}, ph.peak_hours(db)
peak = datetime(2026, 11, 9, 9, 15, tzinfo=ph.TZ)
assert all(ph.should_run_tick(peak, db) for _ in range(4))

# 3. off-peak alternates run/skip
off = datetime(2026, 11, 9, 3, 0, tzinfo=ph.TZ)
res = [ph.should_run_tick(off, db) for _ in range(6)]
assert res == [False, True, False, True, False, True], res

# 4. cached: adding rows does not change result within the hour
c = sqlite3.connect(db)
c.executemany("INSERT INTO seen VALUES (?,?,1)", [("x%d" % i, "2026-11-01T10:00:00") for i in range(100)])
c.commit()
c.close()
assert ph.peak_hours(db) == {9}

# 5. missing DB -> safe
reset()
assert ph.should_run_tick(off, "/nonexistent/x.db") is True
print("OK")
