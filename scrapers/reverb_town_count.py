"""Health helper: how many stored Reverb ads have no town yet (read-only, stored data only)."""
import logging
import sqlite3

_DEFAULT = {"total": 0, "no_town": 0, "with_town": 0}


def count_from_conn(conn) -> dict:
    row = conn.execute(
        "SELECT COUNT(*), SUM(CASE WHEN COALESCE(location, '') = '' THEN 1 ELSE 0 END)"
        " FROM seen WHERE source_name LIKE 'Reverb%'").fetchone()
    total = int(row[0] or 0)
    no_town = int(row[1] or 0)
    return {"total": total, "no_town": no_town, "with_town": total - no_town}


def report(cfg=None) -> dict:
    """Safe default on any error. Opens the database read-only."""
    try:
        from scrapers.store import DB_PATH
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=1)
        try:
            return count_from_conn(conn)
        finally:
            conn.close()
    except Exception:
        logging.exception("Couldn't count Reverb ads without a town")
        return dict(_DEFAULT)
