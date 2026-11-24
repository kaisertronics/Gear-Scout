"""Buy-list auction board: live eBay auctions ending in the next 24 hours whose
title matches the owner's buy list (finder_rows.BUYLIST), soonest first, with the
current bid, time left and a suggested max bid (~70% of the used value, only when a
used value is known). Read-only: stored auctions only. No network calls, sends
nothing, changes no price rule."""
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

HOURS = 24
LIMIT = 40
BID_PCT = 0.70


def _fmt_left(delta: timedelta) -> str:
    mins = max(int(delta.total_seconds() // 60), 0)
    return f"{mins // 60}h {mins % 60:02d}m" if mins >= 60 else f"{mins}m"


def pick(rows: list, now: Optional[datetime] = None, used_of: Optional[Callable] = None) -> list:
    """Pure. rows need title, url, description (+ price). Buy-list titles only,
    ending within HOURS, soonest first, one per link. used_of(title) -> used value or None."""
    from scrapers.finder_rows import BUYLIST
    from scrapers.mic_focus import _auction_end
    from scrapers.quiet_auctions import bid_count
    now = now or datetime.now(timezone.utc)
    out, seen = [], set()
    for r in rows:
        end = _auction_end(r.get("description") or "")
        if (not end or not BUYLIST.search(r.get("title") or "") or r.get("url") in seen
                or not (now < end <= now + timedelta(hours=HOURS))):
            continue
        seen.add(r.get("url"))
        used = None
        if used_of:
            try:
                used = used_of(r.get("title") or "")
            except Exception:
                used = None
        max_bid = round(used * BID_PCT / 5) * 5 if used and used > 0 else None
        out.append(dict(r, ends=end.isoformat(), time_left=_fmt_left(end - now),
                        bids=bid_count(r.get("description")), used_value=used, max_bid=max_bid))
    out.sort(key=lambda r: r["ends"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers.enrich import exclude_match, is_accessory_only, is_not_audio, title_says_sold
    from scrapers.store import _conn

    def used_of(title):
        from scrapers import market_value
        return market_value.value(title)[0]

    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE description LIKE 'Auction%' AND hidden = 0 AND duplicate = 0"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0"
            " AND (country IS NULL OR country IN ('US', 'CA')) ORDER BY first_seen DESC LIMIT 600")]
    exclude = cfg.get("exclude_words") or []
    rows = [r for r in rows if not exclude_match(r.get("title") or "", exclude) and not is_not_audio(r.get("title") or "")
            and not is_accessory_only(r.get("title")) and not title_says_sold(r.get("title") or "")]
    return pick(rows, now, used_of)
