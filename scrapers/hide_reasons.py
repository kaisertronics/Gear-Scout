"""Remembers WHY the owner hid an ad (one-tap reasons). Store only: nothing here
hides, filters or changes any setting."""
from datetime import datetime

REASONS = {
    "too_pricey": "Too pricey",
    "bad_comp": "Used value looks wrong",
    "sold_gone": "Already sold / removed",
    "old_ad": "Old ad / seen it before",
    "duplicate": "Duplicate",
    "wrong_item": "Not what I search for",
    "wrong_brand": "Wrong brand",
    "wrong_model": "Right brand, wrong model",
    "clone": "Clone / cheap copy",
    "accessory": "Only a part or accessory",
    "broken": "Broken / needs repair",
    "condition": "Poor condition",
    "not_studio": "Not studio gear",
    "too_far": "Too far / pickup only",
    "bad_seller": "Bad seller",
    "scam": "Looks like a scam",
    "own_it": "I already have one",
    "not_interested": "Just not interested",
    "other": "Other",
}


def _ensure(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS hide_reasons ("
        "global_id TEXT, reason TEXT, title TEXT, source TEXT, created TEXT)"
    )
    if "note" not in [c[1] for c in conn.execute("PRAGMA table_info(hide_reasons)")]:
        conn.execute("ALTER TABLE hide_reasons ADD COLUMN note TEXT")


def record_hide_reason(gid, reason, note=""):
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
            "INSERT INTO hide_reasons (global_id, reason, title, source, created, note) VALUES (?,?,?,?,?,?)",
            (gid, reason, title, source, datetime.now().isoformat(timespec="seconds"), str(note or "")[:300]),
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
