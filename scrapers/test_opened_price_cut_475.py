import sqlite3
import sys
import tempfile
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers import store, opened_price_cut


def test_notes(monkeypatch=None):
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
    c.execute("CREATE TABLE price_history (global_id TEXT, at TEXT, value REAL)")
    c.executemany("INSERT INTO ad_opens VALUES (?,?,?)", [
        ("a", 3, "2026-12-02T00:00:00+00:00"),  # dropped 100 of 1000
        ("b", 1, "2026-12-02T00:00:00+00:00"),  # opened once
        ("c", 2, "2026-12-02T00:00:00+00:00"),  # drop too small ($5)
        ("d", 2, "2026-12-02T00:00:00+00:00"),  # under 5% ($20 of 1000)
        ("e", 2, "2026-12-02T00:00:00+00:00"),  # no history before open
    ])
    c.executemany("INSERT INTO price_history VALUES (?,?,?)", [
        ("a", "2026-12-01T00:00:00+00:00", 1000), ("a", "2026-12-03T00:00:00+00:00", 900),
        ("b", "2026-12-01T00:00:00+00:00", 1000), ("b", "2026-12-03T00:00:00+00:00", 500),
        ("c", "2026-12-01T00:00:00+00:00", 50), ("c", "2026-12-03T00:00:00+00:00", 45),
        ("d", "2026-12-01T00:00:00+00:00", 1000), ("d", "2026-12-03T00:00:00+00:00", 980),
        ("e", "2026-12-03T00:00:00+00:00", 100),
    ])
    c.commit()
    c.close()
    orig = store._conn
    store._conn = lambda: sqlite3.connect(path)
    try:
        ls = [{"global_id": g} for g in "abcde"]
        out = opened_price_cut.notes_for(ls)
        assert out == {"a": "price dropped $100 since you opened it"}, out
        assert opened_price_cut.notes_for([]) == {}
    finally:
        store._conn = orig


def test_error_returns_empty():
    orig = store._conn
    def boom():
        raise RuntimeError("x")
    store._conn = boom
    try:
        assert opened_price_cut.notes_for([{"global_id": "a"}]) == {}
    finally:
        store._conn = orig


if __name__ == "__main__":
    test_notes()
    test_error_returns_empty()
    print("ok")
