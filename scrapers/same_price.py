"""Seller-asks-same-price tag: the price has not moved in 14+ days on the site.

Show-time only, stored data only. history = [(at, value), ...] oldest first, as
returned by scrapers.store.price_history_for. first_seen is the ISO time Gear
Scout first found the ad.
"""
from datetime import datetime, timezone

MIN_DAYS = 14
TEXT = "Price unchanged 14+ days, room to offer"


def _days_since(first_seen, now=None):
    if not first_seen:
        return None
    try:
        dt = datetime.fromisoformat(str(first_seen).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return (now - dt).total_seconds() / 86400.0


def label(history, first_seen, now=None) -> str:
    """Tag text, or "" when the ad is too new or its price ever changed."""
    days = _days_since(first_seen, now)
    if days is None or days < MIN_DAYS:
        return ""
    vals = set()
    for row in history or []:
        try:
            v = float(row[1])
        except (TypeError, ValueError, IndexError):
            continue
        if v > 0:
            vals.add(v)
    if len(vals) > 1:
        return ""
    return TEXT
