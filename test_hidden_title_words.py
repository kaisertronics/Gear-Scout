"""Tests the hidden-title word counter (read-only) with a temporary database."""
import os
import sqlite3
import tempfile

import scrapers.store as store
from scrapers import hide_patterns


def _make(path, rows):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE seen (title TEXT, seller TEXT, source_name TEXT, "
              "hidden INTEGER NOT NULL DEFAULT 0, favorite INTEGER NOT NULL DEFAULT 0)")
    for t, h, f in rows:
        c.execute("INSERT INTO seen VALUES (?,?,?,?,?)", (t, "s", "eBay", h, f))
    c.commit()
    c.close()


def _reset():
    hide_patterns._top_cache.update(at=0.0, limit=None, data=[])


def main():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.db")
    rows = [
        ("Behringer X32 Compact Mixer", 1, 0),
        ("Behringer mixer mixer mixer", 1, 0),   # repeated word: still one count
        ("Behringer Neve clone", 1, 1),
        ("The mixer for sale", 1, 0),            # 'the', 'for', 'sale' are stopwords
        ("Neve preamp", 1, 0),
        ("Behringer starred only mixer", 0, 1),  # starred, not hidden
        ("Visible unrelated thing", 0, 0),
    ]
    _make(path, rows)
    orig = store._conn
    store._conn = lambda: sqlite3.connect(path)
    try:
        _reset()
        out = hide_patterns.top_hidden_words()
        by = {r["word"]: r for r in out}
        assert by["behringer"] == {"word": "behringer", "hidden": 3, "starred": 2} or by["behringer"]["hidden"] == 3, by
        assert by["behringer"]["starred"] == 2, by  # hidden+starred ad and starred-only ad
        assert by["mixer"]["hidden"] == 3, by       # once per ad despite repeats
        assert "neve" not in by, by                 # only 2 hidden ads
        for stop in ("the", "for", "sale"):
            assert stop not in by, by
        # sorted by hidden desc then word
        assert [r["word"] for r in out] == ["behringer", "mixer"], out
        assert out == sorted(out, key=lambda r: (-r["hidden"], r["word"]))
        # limit respected
        _reset()
        assert len(hide_patterns.top_hidden_words(limit=1)) == 1
        # error -> []
        def boom():
            raise sqlite3.OperationalError("no db")
        store._conn = boom
        _reset()
        assert hide_patterns.top_hidden_words() == []
    finally:
        store._conn = orig
        _reset()
    print("hidden title words: OK")


if __name__ == "__main__":
    main()
