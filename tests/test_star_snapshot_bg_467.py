"""Item 467 slice 4: star_snapshot's first-use backfill never makes a page wait.
Uses a throwaway database file (never the real one)."""
import os
import sqlite3
import sys
import tempfile
import time
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import star_snapshot as ss


def _wait(pred, secs=5.0):
    end = time.time() + secs
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.02)
    return False


def run():
    bad = []
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE seen (url TEXT, global_id TEXT, title TEXT, price TEXT, source_name TEXT, "
              "description TEXT, image_url TEXT, starred_at TEXT, first_seen TEXT, favorite INTEGER)")
    c.execute("INSERT INTO seen VALUES ('http://x/1','g1','Neve 1073','$900','craigslist','d','a|b',NULL,'2026-01-01',1)")
    c.commit()
    c.close()

    class Store:
        def _conn(self):
            return sqlite3.connect(path)

    st = Store()
    real_backfill = ss._backfill

    def slow_backfill(conn):
        time.sleep(1.0)
        real_backfill(conn)
    ss._backfill = slow_backfill
    ss._backfilled.clear()

    t = time.time()
    first = ss.get_snapshot("http://x/1", st)
    if time.time() - t > 0.5:
        bad.append(("page-path lookup waited for the backfill", round(time.time() - t, 2)))
    if first is not None:
        bad.append(("cold lookup should return nothing yet", first))
    # a second call while the thread runs must not start another one or block
    t = time.time()
    ss.get_snapshot("http://x/1", st)
    if time.time() - t > 0.5:
        bad.append(("second lookup blocked", None))
    if not _wait(lambda: path in ss._backfilled and not ss._bg_running, 6):
        bad.append(("background backfill never finished", None))
    got = ss.get_snapshot("http://x/1", st)
    if not got or got.get("title") != "Neve 1073" or got.get("image_url") != "a":
        bad.append(("after backfill the copy should be there", got))

    # a caller-owned connection stays synchronous
    ss._backfilled.clear()
    ss._backfill = real_backfill
    conn = sqlite3.connect(path)
    conn.execute("DELETE FROM star_snapshots")
    conn.commit()
    if not ss.get_snapshot("http://x/1", conn):
        bad.append(("own-connection call should backfill at once", None))
    conn.close()
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
