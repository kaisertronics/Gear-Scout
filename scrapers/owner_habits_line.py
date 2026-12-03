"""One muted Health-page line: what the owner did in the last 7 days (build_next 464).

Counts ads starred (seen.starred_at), opened (ad_opens.last_open, one per ad) and
hidden (hide_reasons.created). Read-only SQL on stored data; no network, no writes.
A count whose table/column is missing is left out; returns '' when nothing to say.
"""
import sqlite3
from datetime import datetime, timedelta, timezone

DB_PATH = "/data/seen_listings.db"

# (verb, table, timestamp column, extra WHERE)
_PIECES = (
    ("starred", "seen", "starred_at", "favorite = 1"),
    ("opened", "ad_opens", "last_open", "1 = 1"),
    ("hid", "hide_reasons", "created", "1 = 1"),
)


def _count(conn, table, col, where, cutoff):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)}
    if col not in cols:
        return None
    # ISO text sorts correctly, with or without a +00:00 suffix
    return conn.execute(
        "SELECT COUNT(*) FROM %s WHERE %s AND %s IS NOT NULL AND %s >= ?" % (table, where, col, col),
        (cutoff,)).fetchone()[0]


def line(db_path=None, now=None) -> str:
    try:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        cutoff = (now - timedelta(days=7)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        conn = sqlite3.connect("file:%s?mode=ro" % (db_path or DB_PATH), uri=True, timeout=5)
        try:
            parts = []
            for verb, table, col, where in _PIECES:
                try:
                    n = _count(conn, table, col, where, cutoff)
                except sqlite3.Error:
                    n = None
                if n is not None:
                    parts.append((verb, n))
        finally:
            conn.close()
        if not parts or not any(n for _, n in parts):
            return ""
        # "ads" only after the first piece: "starred 12 ads, opened 40 and hid 85"
        words = ["%s %d" % (v, n) for v, n in parts]
        words[0] += " ad" if parts[0][1] == 1 else " ads"
        if len(words) == 1:
            text = words[0]
        else:
            text = ", ".join(words[:-1]) + " and " + words[-1]
        return "Last 7 days: you " + text + "."
    except Exception:
        return ""
