"""Plain-words reply-speed tag for a seller ("usually replies within a day").

Pure and stored-data only: reads the owner's offer log (offers.json, via
scrapers/offer_log.py), uses each offer's "at" (sent) and "replied_at" times,
sends nothing, makes no network calls. One timed reply is enough here (the
fuller chip in scrapers/seller_reply.py wants two). No reply times stored for
that seller: None (nothing shown). Never raises.
"""
from datetime import datetime
from typing import Optional


def _ts(v) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None


def _hours(o) -> Optional[float]:
    a, b = _ts(o.get("at")), _ts(o.get("replied_at"))
    if not a or not b:
        return None
    try:
        h = (b - a).total_seconds() / 3600
    except TypeError:  # naive vs aware
        return None
    return h if 0 <= h < 24 * 60 else None


def speed_hours(items, seller, source=None) -> Optional[float]:
    """Typical (median) hours this seller took to reply, or None if unknown."""
    try:
        sel = str(seller or "")[:60]
        if not sel.strip():
            return None
        src = str(source or "").split(" — ")[0][:60]
        hrs = sorted(h for h in (
            _hours(o) for o in (items or [])
            if isinstance(o, dict) and o.get("seller") == sel
            and (not src or o.get("source") == src)
            and o.get("reply") in ("accepted", "countered", "declined"))
            if h is not None)
        if not hrs:
            return None
        m = len(hrs) // 2
        return hrs[m] if len(hrs) % 2 else (hrs[m - 1] + hrs[m]) / 2
    except Exception:
        return None


def speed_tag(items, seller, source=None) -> Optional[str]:
    """'usually replies within a day' style text, or None."""
    h = speed_hours(items, seller, source)
    if h is None:
        return None
    if h < 1:
        return "usually replies within an hour"
    if h <= 6:
        return "usually replies within a few hours"
    if h <= 24:
        return "usually replies within a day"
    if h <= 72:
        return "usually replies within a few days"
    return "usually slow to reply"
