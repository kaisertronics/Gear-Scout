"""Item 614: a sold/pending ad that turns live again gets back_on_market_at (only on a real flip).
Run: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_back_on_market_614.py
"""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import store  # noqa: E402

store.DB_PATH = Path(tempfile.mkdtemp()) / "t.db"
with store._conn() as c:
    pass


def L(n, **kw):
    d = dict(global_id=f"g{n}", url=f"https://x.test/{n}", title=f"Neve 1073 {n}", price="$900",
             source_name="Test", sold=None, pending=None, image_url=None, location=None,
             description="", posted_at=None)
    d.update(kw)
    return SimpleNamespace(**d)


def val(n):
    with store._conn() as c:
        return c.execute("SELECT back_on_market_at FROM seen WHERE global_id = ?", (f"g{n}",)).fetchone()[0]


# normal re-sighting: not set
a = L(1)
store.mark_seen(a)
store.mark_seen(a)
assert val(1) is None

# sold -> live: set
b = L(2)
store.mark_seen(b)
with store._conn() as c:
    c.execute("UPDATE seen SET sold = 1, sold_at = 'x' WHERE global_id = 'g2'")
    c.commit()
store.mark_seen(b)
assert val(2) is not None
with store._conn() as c:
    assert c.execute("SELECT sold FROM seen WHERE global_id = 'g2'").fetchone()[0] == 0

# pending -> live: set (set_pending path and card-label path)
d = L(3)
store.mark_seen(d)
store.set_pending(d.url, False)
assert val(3) is None  # was not pending
store.set_pending(d.url, True)
assert val(3) is None
store.set_pending(d.url, False)
assert val(3) is not None

e = L(4, pending=True)
store.mark_seen(e)
with store._conn() as c:
    store._record_status(c, e)
    c.commit()
assert val(4) is None
e.pending = False
with store._conn() as c:
    store._record_status(c, e)
    c.commit()
assert val(4) is not None
print("ok")
