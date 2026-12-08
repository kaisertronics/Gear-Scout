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


def _worded(l):
    """Same note, plus the comp figure when the card has one (item 434)."""
    comp = l.get("comp")
    ref = comp.get("ref") if isinstance(comp, dict) else None
    if ref:
        return f"auction: current bid is not the price; bids usually climb toward the comp (~{ref})"
    return NOTE


def still_bidding(l, now=None):
    """True for a live auction with more than an hour left (item 535).

    A current bid is not a final price, so these stay out of Best deals.
    Unknown end time on an auction counts as still bidding.
    """
    try:
        if not l or l.get("sold"):
            return False
        is_auc = l.get("is_auction")
        if is_auc is None:
            from scrapers.freshness import is_auction
            is_auc = is_auction(l)
        if not is_auc:
            return False
        now = time.time() if now is None else now
        left = l.get("auction_left")
        ts = left.get("ts") if isinstance(left, dict) else _end_ts(l.get("description"))
        if ts is None:
            return True
        return ts - now > 3600
    except Exception:
        return False


JUST_STARTED_PCT = 90  # bid under 10% of the comp


def just_started(l, now=None):
    """True for a live eBay auction whose bid is under 10% of the comp (item 556).

    That bid is an opening bid, not a price, so the card shows a small chip and
    drops steal / % under / deal styling. Show-time only.
    """
    try:
        if not l or not l.get("is_auction") or l.get("sold"):
            return False
        if "ebay" not in str(l.get("source_name") or l.get("source") or "").lower():
            return False
        comp = l.get("comp")
        pct = comp.get("pct") if isinstance(comp, dict) else None
        if pct is None or float(pct) < JUST_STARTED_PCT:
            return False
        now = time.time() if now is None else now
        left = l.get("auction_left")
        ts = left.get("ts") if isinstance(left, dict) else _end_ts(l.get("description"))
        return not (ts is not None and ts - now <= 0)
    except Exception:
        return False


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
            return _worded(l)
        comp = l.get("comp")
        pct = comp.get("pct") if isinstance(comp, dict) else None
        if pct is not None and float(pct) > UNDER_PCT:
            return _worded(l)
    except Exception:
        return ""
    return ""
