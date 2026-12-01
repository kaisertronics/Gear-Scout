"""Small grey note on eBay auction cards: a current bid isn't a price (item 393).

Pure show-time logic: uses fields already on the card, makes no network calls,
sends nothing.
"""
import re
import time
from datetime import datetime

NOTE = "auction: bids usually climb toward the comp"
SOON_SECS = 3 * 24 * 3600
UNDER_PCT = 30


def _end_ts(description):
    m = re.search(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", description or "")
    if not m:
        return None
    try:
        from zoneinfo import ZoneInfo
        end = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/Los_Angeles"))
        return int(end.timestamp())
    except Exception:
        return None


def note_for(l, now=None):
    """Return the note text, or "" when it doesn't apply."""
    try:
        if not l or not l.get("is_auction") or l.get("sold"):
            return ""
        if "ebay" not in str(l.get("source_name") or l.get("source") or "").lower():
            return ""
        now = time.time() if now is None else now
        left = l.get("auction_left")
        ts = left.get("ts") if isinstance(left, dict) else _end_ts(l.get("description"))
        if ts is not None and ts - now <= 0:
            return ""  # already ended
        if ts is not None and ts - now < SOON_SECS:
            return NOTE
        comp = l.get("comp")
        pct = comp.get("pct") if isinstance(comp, dict) else None
        if pct is not None and float(pct) > UNDER_PCT:
            return NOTE
    except Exception:
        return ""
    return ""
