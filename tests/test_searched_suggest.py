"""Tests for scrapers/searched_suggest.py (temp DB, no real data)."""
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers import searched_suggest as ss  # noqa: E402


def _db(rows):
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE search_history (query TEXT, searched_at TEXT)")
    now = datetime.now(timezone.utc).isoformat()
    for q, n in rows:
        for _ in range(n):
            c.execute("INSERT INTO search_history VALUES (?, ?)", (q, now))
    c.commit()
    c.close()
    ss._conn = lambda: sqlite3.connect(path)


def test_kept_and_sorted():
    _db([("Neve 1073", 3), ("  API 512c ", 2), ("Neve 1073 ", 0)])
    assert ss.suggest([]) == [{"term": "neve 1073", "count": 3}, {"term": "api 512c", "count": 2}]


def test_once_dropped():
    _db([("neve 1073", 1)])
    assert ss.suggest([]) == []


def test_already_covered_dropped():
    _db([("neve 1073", 2), ("api 512c", 2), ("ssl g384", 2), ("lynx aurora 16", 2)])
    got = ss.suggest(["Neve, mic", "API 512c", "aurora lynx 16 pro"])
    assert [d["term"] for d in got] == ["ssl g384"]


def test_non_model_like_dropped():
    _db([("$500", 3), ("1200", 3), ("preamp", 3), ("ab", 3), ("x1" * 30, 3)])
    assert ss.suggest([]) == []


def test_limit():
    _db([("model a%d" % i, 2) for i in range(10)])
    assert len(ss.suggest([], limit=4)) == 4


def test_error_returns_empty():
    def boom():
        raise RuntimeError("no db")
    ss._conn = boom
    assert ss.suggest(["x"]) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
