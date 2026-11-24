import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

from scrapers import opened_once, store

now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)


def iso(days):
    return (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S+00:00")


mem = sqlite3.connect(":memory:")
mem.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
rows = [("a", 1, iso(5)), ("b", 1, iso(1)), ("c", 2, iso(9))]
mem.executemany("INSERT INTO ad_opens VALUES (?,?,?)", rows)


class Wrap:
    def __enter__(self):
        return mem

    def __exit__(self, *a):
        return False


store._conn = lambda: Wrap()
L = [{"global_id": g} for g in ("a", "b", "c", "zzz")]
n = opened_once.notes_for(L, now=now)
assert n.get("a") == "opened once, 5 days ago - still interested?", n
assert "b" not in n and "c" not in n and "zzz" not in n, n


def boom():
    raise RuntimeError("x")


store._conn = boom
assert opened_once.notes_for(L, now=now) == {}
print("ok")
