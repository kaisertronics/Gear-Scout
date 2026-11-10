"""Tests the hide-rule dry run counts (read-only) with a temporary in-memory database."""
import sqlite3
from datetime import datetime, timedelta, timezone

from scrapers.hide_patterns import preview_counts


def _db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE seen (global_id TEXT, title TEXT, seller TEXT, source_name TEXT, "
                 "first_seen TEXT, favorite INTEGER NOT NULL DEFAULT 0)")
    now = datetime.now(timezone.utc)
    rows = [
        ("1", "Neumann U87 mic", "bob", "Craigslist", now - timedelta(days=1), 0),
        ("2", "Neumann U87 vintage", "bob", "Craigslist", now - timedelta(days=5), 1),
        ("3", "Samick guitar", "bob", "eBay", now - timedelta(days=2), 0),
        ("4", "Old U87 ad", "bob", "Craigslist", now - timedelta(days=60), 1),
        ("5", "Shure SM7B", "amy", "Craigslist", now - timedelta(days=3), 0),
    ]
    for r in rows:
        conn.execute("INSERT INTO seen VALUES (?,?,?,?,?,?)", (r[0], r[1], r[2], r[3], r[4].isoformat(), r[5]))
    return conn


def main():
    conn = _db()
    out = preview_counts(conn, ["u87", "mic", "nothing"], "Craigslist", "bob")
    wc = out["word_counts"]
    assert wc["u87"] == {"total": 2, "starred": 1}, wc
    assert wc["mic"] == {"total": 1, "starred": 0}, wc  # whole word: not "Samick"
    assert wc["nothing"] == {"total": 0, "starred": 0}, wc
    assert out["seller_count"] == {"total": 2, "starred": 1}, out["seller_count"]
    # No seller given -> zeros; nothing was saved.
    assert preview_counts(conn, [], "", "")["seller_count"] == {"total": 0, "starred": 0}
    assert conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 5
    # Failure (bad connection) gives zeros, no exception.
    bad = preview_counts(None, ["u87"], "Craigslist", "bob")
    assert bad["word_counts"]["u87"] == {"total": 0, "starred": 0}
    assert bad["seller_count"] == {"total": 0, "starred": 0}
    print("hide dry run: OK")


if __name__ == "__main__":
    main()
