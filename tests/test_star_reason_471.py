"""Item 471: star-reason memory. Stored only; never touches ranking."""
import sqlite3

from scrapers import star_reason as SR


def _db():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE seen (global_id TEXT PRIMARY KEY, favorite INTEGER NOT NULL DEFAULT 0)")
    c.executemany("INSERT INTO seen VALUES (?, ?)", [("a", 1), ("b", 1), ("c", 0), ("d", 1)])
    c.commit()
    return c


def test_set_read_toggle_and_replace():
    c = _db()
    assert SR.set_reason("a", "price", c)
    assert SR.reasons_for(["a", "b"], c) == {"a": "price"}
    assert SR.set_reason("a", "rare", c)  # replaces
    assert SR.reasons_for(["a"], c) == {"a": "rare"}
    assert SR.set_reason("a", "rare", c)  # same tap again clears
    assert SR.reasons_for(["a"], c) == {}


def test_rejects_bad_input():
    c = _db()
    assert not SR.set_reason("", "price", c)
    assert not SR.set_reason("a", "bogus", c)
    assert SR.reasons_for([], c) == {}


def test_summary_counts_only_starred():
    c = _db()
    assert SR.summary(c) is None
    SR.set_reason("a", "price", c)
    SR.set_reason("b", "price", c)
    SR.set_reason("d", "parts", c)
    SR.set_reason("c", "brand", c)  # not starred any more: not counted
    s = SR.summary(c)
    assert s["tagged"] == 3 and s["stars"] == 3
    assert s["text"] == "Price 2, Parts 1"


def test_does_not_delete_or_change_ads():
    c = _db()
    SR.set_reason("a", "price", c)
    assert c.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 4


def test_dashboard_wiring():
    src = open("dashboard.py").read()
    assert '"/listing/star-reason", methods=["POST"]' in src
    assert "star_reason_line=" in src
