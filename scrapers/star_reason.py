"""Star-reason memory (item 471). A one-tap "why did I star this?" on starred ads:
price / brand / rare / parts. Stored in its own small table. Only remembered and
summarised on Health: it never changes ranking, sends nothing, deletes nothing.
Every public function swallows its own errors."""
import logging
import sqlite3
from datetime import datetime, timezone

REASONS = (("price", "Price"), ("brand", "Brand"), ("rare", "Rare"), ("parts", "Parts"))
_KEYS = {k for k, _ in REASONS}
_SCHEMA = ("CREATE TABLE IF NOT EXISTS star_reasons ("
           "global_id TEXT PRIMARY KEY, reason TEXT NOT NULL, set_at TEXT)")


def _open(conn=None):
    if isinstance(conn, sqlite3.Connection):
        return conn, False
    from scrapers import store
    return store._conn(), True


def set_reason(global_id, reason, conn=None) -> bool:
    """Remembers the reason for a star. Tapping the same reason again clears it.
    Returns True when something was saved or cleared."""
    if not global_id or reason not in _KEYS:
        return False
    c = None
    own = False
    try:
        c, own = _open(conn)
        c.execute(_SCHEMA)
        row = c.execute("SELECT reason FROM star_reasons WHERE global_id = ?", (global_id,)).fetchone()
        if row and row[0] == reason:
            c.execute("DELETE FROM star_reasons WHERE global_id = ?", (global_id,))
        else:
            c.execute("INSERT OR REPLACE INTO star_reasons (global_id, reason, set_at) VALUES (?, ?, ?)",
                      (global_id, reason, datetime.now(timezone.utc).isoformat()))
        c.commit()
        return True
    except Exception:
        logging.exception("star reason save failed")
        return False
    finally:
        if own and c is not None:
            c.close()


def reasons_for(global_ids, conn=None) -> dict:
    """{global_id: reason} for the given ads (one small query)."""
    ids = [g for g in (global_ids or []) if g]
    if not ids:
        return {}
    c = None
    own = False
    try:
        c, own = _open(conn)
        c.execute(_SCHEMA)
        out = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            q = "SELECT global_id, reason FROM star_reasons WHERE global_id IN (%s)" % ",".join("?" * len(part))
            out.update({g: r for g, r in c.execute(q, part)})
        return out
    except Exception:
        logging.exception("star reason read failed")
        return {}
    finally:
        if own and c is not None:
            c.close()


def summary(conn=None):
    """Health line: how many starred ads have a reason, and the split. None when nothing yet."""
    c = None
    own = False
    try:
        c, own = _open(conn)
        c.execute(_SCHEMA)
        rows = c.execute(
            "SELECT r.reason, COUNT(*) FROM star_reasons r JOIN seen s ON s.global_id = r.global_id "
            "WHERE s.favorite = 1 GROUP BY r.reason").fetchall()
        total_stars = c.execute("SELECT COUNT(*) FROM seen WHERE favorite = 1").fetchone()[0]
        counts = {r: n for r, n in rows}
        n = sum(counts.values())
        if not n:
            return None
        labels = dict(REASONS)
        parts = [(labels[k], counts[k]) for k, _ in REASONS if counts.get(k)]
        parts.sort(key=lambda x: -x[1])
        return {"tagged": n, "stars": total_stars, "parts": parts,
                "text": ", ".join("%s %d" % p for p in parts)}
    except Exception:
        logging.exception("star reason summary failed")
        return None
    finally:
        if own and c is not None:
            c.close()
