"""Favorites page: "Down $120 (10%) since you starred it". Show-time only, from stored price history.

The database does not record the day an ad was starred, so unless a listing carries a
"starred_at" time, the baseline is the first price we ever saw and the line says
"since it was first listed" instead (never claims more than we know)."""
from datetime import datetime, timezone

from scrapers.price_drops import _dollars, drop_text


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def line(listing, history) -> str:
    """history: [(at, value), ...] oldest first. '' when no drop or not enough data."""
    pts = [(a, v) for a, v in (history or []) if v]
    if not pts:
        return ""
    now = _dollars(listing.get("price"))
    if now is None:
        now = pts[-1][1]
    starred = _ts(listing.get("starred_at")) if listing.get("starred_at") else None
    base = pts[0][1]
    since = "since it was first listed"
    if starred:
        since = "since you starred it"
        before = [v for a, v in pts if (_ts(a) or starred) <= starred]
        if before:
            base = before[-1]
    text = drop_text(now, base)
    return f"{text[0].upper()}{text[1:]} {since}" if text else ""


def lines_for(listings, history_by_id) -> dict:
    out = {}
    for l in listings or []:
        try:
            t = line(l, history_by_id.get(l.get("global_id")))
        except Exception:
            t = ""
        if t:
            out[l.get("global_id")] = t
    return out
