import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers import star_backfill


def _db():
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE seen (global_id TEXT PRIMARY KEY, favorite INTEGER, starred_at TEXT)")
    c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
    c.executemany("INSERT INTO seen VALUES (?,?,?)", [
        ("a", 1, None),                       # fill
        ("b", 1, ""),                         # fill
        ("c", 1, "2026-11-01T00:00:00+00:00"),  # keep
        ("d", 1, None),                       # no open row: stay empty
        ("e", 0, None),                       # not starred: untouched
    ])
    c.executemany("INSERT INTO ad_opens VALUES (?,?,?)", [
        ("a", 2, "2026-12-01T00:00:00+00:00"), ("b", 1, "2026-12-02T00:00:00+00:00"),
        ("c", 1, "2026-12-03T00:00:00+00:00"), ("e", 1, "2026-12-04T00:00:00+00:00"),
    ])
    c.commit()
    return c


def test_backfill():
    c = _db()
    assert star_backfill.backfill(c) == 2
    got = dict(c.execute("SELECT global_id, starred_at FROM seen"))
    assert got["a"] == "2026-12-01T00:00:00+00:00", got
    assert got["b"] == "2026-12-02T00:00:00+00:00", got
    assert got["c"] == "2026-11-01T00:00:00+00:00", got
    assert not got["d"] and not got["e"], got
    assert star_backfill.backfill(c) == 0  # idempotent
    assert c.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 5


def test_no_table_is_safe():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE seen (global_id TEXT, favorite INTEGER, starred_at TEXT)")
    assert star_backfill.backfill(c) == 0


if __name__ == "__main__":
    test_backfill()
    test_no_table_is_safe()
    print("ok")
