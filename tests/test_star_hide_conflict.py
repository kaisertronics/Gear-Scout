"""Item 599. Plain script: python3 tests/test_star_hide_conflict.py
A starred ad that is also hidden stays on Favorites; hiding never hides another
starred copy; starring stamps starred_at when empty. Uses a temp database."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import store

tmp = tempfile.mkdtemp()
store.DB_PATH = Path(tmp) / "t.db"
store._schema_ready = False


def add(gid, url, fav=0, hidden=0, starred_at=None):
    with store._conn() as c:
        c.execute("INSERT INTO seen (global_id, source_name, title, url, price, first_seen, favorite, hidden, starred_at) "
                  "VALUES (?,?,?,?,?,?,?,?,?)",
                  (gid, "Craigslist", "Neve 1073 " + gid, url, "$900", "2026-12-10T00:00:00+00:00", fav, hidden, starred_at))
        c.commit()


def row(gid):
    with store._conn() as c:
        return c.execute("SELECT favorite, hidden, starred_at FROM seen WHERE global_id = ?", (gid,)).fetchone()


# 1. starred + hidden still listed on Favorites
add("a", "https://x.test/a", fav=1, hidden=1)
add("b", "https://x.test/b", fav=0, hidden=1)
add("c", "https://x.test/c", fav=1, hidden=0)
ids = {r["global_id"] for r in store.favorite_listings(limit=50)}
assert ids == {"a", "c"}, ids

# 2. starring stamps starred_at when empty (new star, and already-starred with empty stamp)
store.set_favorite("b", True)
assert row("b")[2]
assert row("a")[2] is None
store.set_favorite("a", True)  # already a favorite, stamp empty
assert row("a")[2]
stamp = row("a")[2]
store.set_favorite("a", True)  # not overwritten
assert row("a")[2] == stamp
store.set_favorite("a", False)
assert row("a")[2] == stamp  # kept after un-star

# 3. hiding one copy never hides a starred copy of the same link
add("d1", "https://x.test/same", fav=0)
add("d2", "https://x.test/same", fav=1)
store.set_hidden("d1", True)
assert row("d1")[1] == 1
assert row("d2")[1] == 0, "starred copy must stay unhidden"
print("ok")
