"""Stale-comp flag for starred ads: a small note when the newest sale/market
comp for that model is over 90 days old. Pure helpers on stored data only:
no network, no database, sends nothing. No stored date = no note (never guess).
"""
from datetime import datetime, timezone

STALE_DAYS = 90
NOTE = "value is based on old sales"


def is_stale(newest_iso, now=None, days=STALE_DAYS) -> bool:
    """True only when newest_iso parses and is more than `days` old."""
    if not newest_iso:
        return False
    try:
        dt = datetime.fromisoformat(str(newest_iso).strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = now or datetime.now(timezone.utc)
        return (now - dt).total_seconds() > days * 86400
    except Exception:
        return False


def notes_for(listings, newest_for, now=None) -> dict:
    """{global_id: NOTE} for listings whose model's newest comp is stale.
    newest_for(title) returns an ISO date string or None."""
    out = {}
    for l in listings or []:
        gid = (l or {}).get("global_id")
        if not gid:
            continue
        try:
            iso = newest_for(l.get("title"))
        except Exception:
            iso = None
        if is_stale(iso, now):
            out[gid] = NOTE
    return out
