"""Shown-ads memory (item 607, slice 1).

Remembers which ads the Home page showed and when (ad id, time, strip name only),
so ads you scrolled past can later be told apart from ads you never saw.
Keeps only the last 14 days; older rows of this table are pruned on every write.
Sends nothing and touches no other table.
"""
import sqlite3
from datetime import datetime, timedelta, timezone

KEEP_DAYS = 14
DEDUPE_HOURS = 1


def _open(db):
    """db may be an open connection or a path. Returns (conn, we_opened_it)."""
    if isinstance(db, sqlite3.Connection):
        return db, False
    return sqlite3.connect(str(db), timeout=3), True


def _ensure(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS home_shown (
        ad_id TEXT NOT NULL,
        shown_at TEXT NOT NULL,
        strip TEXT)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_home_shown_ad ON home_shown(ad_id, shown_at)")


def prune(db, now=None):
    """Delete this table's rows older than 14 days. Returns how many were removed."""
    now = now or datetime.now(timezone.utc)
    cut = (now - timedelta(days=KEEP_DAYS)).isoformat()
    conn, own = _open(db)
    try:
        _ensure(conn)
        n = conn.execute("DELETE FROM home_shown WHERE shown_at < ?", (cut,)).rowcount
        conn.commit()
        return n
    finally:
        if own:
            conn.close()


def record_shown(db, ids, now=None, strip=""):
    """Log ads shown on Home. `ids` is a list of ids or a dict {id: strip}.
    An id already logged within the last hour is skipped. Returns rows written."""
    now = now or datetime.now(timezone.utc)
    pairs = list(ids.items()) if isinstance(ids, dict) else [(i, strip) for i in ids]
    pairs = [(str(i), s or "") for i, s in dict(pairs).items() if i]
    if not pairs:
        return 0
    recent = (now - timedelta(hours=DEDUPE_HOURS)).isoformat()
    stamp = now.isoformat()
    conn, own = _open(db)
    try:
        _ensure(conn)
        have = set()
        for i in range(0, len(pairs), 500):
            chunk = [p[0] for p in pairs[i:i + 500]]
            q = ",".join("?" * len(chunk))
            have.update(r[0] for r in conn.execute(
                f"SELECT DISTINCT ad_id FROM home_shown WHERE shown_at >= ? AND ad_id IN ({q})",
                [recent] + chunk))
        rows = [(i, stamp, s) for i, s in pairs if i not in have]
        if rows:
            conn.executemany("INSERT INTO home_shown(ad_id, shown_at, strip) VALUES (?,?,?)", rows)
        conn.execute("DELETE FROM home_shown WHERE shown_at < ?",
                     ((now - timedelta(days=KEEP_DAYS)).isoformat(),))
        conn.commit()
        return len(rows)
    finally:
        if own:
            conn.close()
