"""Saved page: gentle note on starred ads opened exactly once, 3+ days ago.

Read-only. Sends nothing, writes nothing (apart from making sure the table exists).
"""
import sqlite3
from datetime import datetime, timedelta, timezone

MIN_DAYS = 3


def _parse(ts):
    d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def notes_for(listings, now=None) -> dict:
    try:
        from scrapers import store
        ids = [l.get("global_id") for l in (listings or []) if l.get("global_id")]
        if not ids:
            return {}
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        out = {}
        with store._conn() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                q = "SELECT global_id, opens, last_open FROM ad_opens WHERE global_id IN (%s)" % ",".join("?" * len(chunk))
                for gid, opens, last_open in conn.execute(q, chunk).fetchall():
                    if opens != 1 or not last_open:
                        continue
                    try:
                        age = now - _parse(last_open)
                    except Exception:
                        continue
                    if age < timedelta(days=MIN_DAYS):
                        continue
                    days = age.days
                    out[gid] = "opened once, %d days ago - still interested?" % days
        return out
    except Exception:
        return {}
