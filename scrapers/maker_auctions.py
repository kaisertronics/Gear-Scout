"""Starred-maker auction-ending list: live auctions from the boutique clone makers
the owner stars (scrapers.clone_makers.MAKERS) that end in the next 24 hours,
soonest first. Read-only: uses the auctions already stored in the listings table
("Auction · current bid ... ends ..." in the description). No network calls,
sends nothing, changes no price rule."""
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Optional

HOURS = 24
LIMIT = 8


def pick(rows: list, now: Optional[datetime] = None) -> list:
    """Pure. rows need title, url, description. Soonest ending first, one per link."""
    from scrapers.clone_makers import MAKERS, maker_of
    from scrapers.mic_focus import _auction_end
    from scrapers.quiet_auctions import bid_count
    now = now or datetime.now(timezone.utc)
    out, seen = [], set()
    for r in rows:
        end = _auction_end(r.get("description") or "")
        k = maker_of(r.get("title"))
        if not k or not end or not (now < end <= now + timedelta(hours=HOURS)) or r.get("url") in seen:
            continue
        seen.add(r.get("url"))
        out.append(dict(r, maker=MAKERS[k][0],
                        auction_end={"ends": end.isoformat(), "bids": bid_count(r.get("description"))}))
    out.sort(key=lambda r: r["auction_end"]["ends"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers.enrich import exclude_match, is_not_audio, title_says_sold
    from scrapers.store import _conn
    args = ["%vanguard%", "%peluso%", "%audioscape%", "%audio scape%", "%advanced audio%", "%united%", "%serrano%",
            "%silent%arts%", "%se electronics%", "%vr1%", "%vr2%", "%voodoo%", "%ut47%", "%ut 47%", "%ut67%", "%ut 67%",
            "%ut87%", "%ut 87%"]
    like = " OR ".join(["LOWER(title) LIKE ?"] * len(args))
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE description LIKE 'Auction%' AND hidden = 0 AND duplicate = 0"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0"
            f" AND (country IS NULL OR country IN ('US', 'CA')) AND ({like}) ORDER BY first_seen DESC LIMIT 300", args)]
    exclude = cfg.get("exclude_words") or []
    rows = [r for r in rows if not exclude_match(r.get("title") or "", exclude) and not is_not_audio(r.get("title") or "")
            and not title_says_sold(r.get("title") or "")]
    return pick(rows, now)
