"""Return-window clock (show-time only, nothing saved).

For things the owner marked "I bought this": how long the seller's return
window probably is, and a "test by" date (bought date + window - 2 day margin).
"""
from datetime import datetime, timedelta, timezone

MARGIN_DAYS = 2


def window_for(source) -> tuple:
    """(days, plain-English note). days is 0 when there are no returns."""
    s = str(source or "").lower()
    if "reverb" in s:
        return 14, "Reverb: depends on the seller. 14 days if they accept returns, so check the listing."
    if "ebay" in s:
        return 30, "eBay: usually 30 days when the listing allows returns, so check the listing."
    if "facebook" in s or "craigslist" in s or "marketplace" in s:
        return 0, "Local cash sale: no returns. Test it before you pay."
    return 0, "Return policy unknown. Test it as soon as it arrives."


def clock(source, bought_at, now=None) -> dict:
    """Returns {days, note, test_by (date or None), days_left (int or None)}."""
    days, note = window_for(source)
    out = {"days": days, "note": note, "test_by": None, "days_left": None}
    try:
        at = datetime.fromisoformat(str(bought_at).replace("Z", "+00:00"))
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
    except Exception:
        return out
    now = now or datetime.now(timezone.utc)
    if days <= 0:
        # No window: "test by" is just the day it arrives, bought date + 2.
        test_by = (at + timedelta(days=MARGIN_DAYS)).date()
    else:
        test_by = (at + timedelta(days=max(days - MARGIN_DAYS, 0))).date()
    out["test_by"] = test_by
    out["days_left"] = (test_by - now.date()).days
    return out


def open_clocks(items, now=None, limit=10) -> list:
    """Clocks for unsold 'bought' entries, soonest deadline first."""
    rows = []
    for f in items or []:
        if f.get("status") != "bought":
            continue
        c = clock(f.get("source"), f.get("at"), now)
        if c["test_by"] is None:
            continue
        c.update(title=f.get("title") or "Your buy", url=f.get("url") or "",
                 source=f.get("source") or "")
        rows.append(c)
    rows.sort(key=lambda r: r["test_by"])
    return rows[:limit]
