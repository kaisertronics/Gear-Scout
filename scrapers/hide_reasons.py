"""Remembers WHY the owner hid an ad (one-tap reasons). Store only: nothing here
hides, filters or changes any setting."""
from datetime import datetime

REASONS = {
    "too_pricey": "Too pricey",
    "wrong_brand": "Wrong brand",
    "not_studio": "Not studio gear",
    "bad_seller": "Bad seller",
}


def _ensure(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS hide_reasons ("
        "global_id TEXT, reason TEXT, title TEXT, source TEXT, created TEXT)"
    )


def record_hide_reason(gid, reason):
    """Saves one reason row. Returns False for an unknown reason or empty id."""
    gid = str(gid or "").strip()
    if reason not in REASONS or not gid:
        return False
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        row = conn.execute(
            "SELECT title, source_name FROM seen WHERE global_id = ?", (gid,)
        ).fetchone()
        title = str(row[0] or "") if row else ""
        source = str(row[1] or "") if row else ""
        conn.execute(
            "INSERT INTO hide_reasons (global_id, reason, title, source, created) VALUES (?,?,?,?,?)",
            (gid, reason, title, source, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    return True


def reason_counts():
    """{reason_key: how many times chosen}."""
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        rows = conn.execute(
            "SELECT reason, COUNT(*) FROM hide_reasons GROUP BY reason"
        ).fetchall()
    return {r[0]: r[1] for r in rows}
