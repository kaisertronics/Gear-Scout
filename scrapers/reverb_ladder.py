"""Reverb listing-age ladder. Reverb ads that have been up for a month or more, are still for
sale, sit in the owner's budget and are priced at or under their used value. Sellers who
have waited this long often take a lower offer, so each row carries a fair offer to make.

  pick   - pure: rows -> ladder rows (value / support lookups are passed in)
  ladder - the Home list (one read of the listings table, never raises)
Draft only: sends nothing, no network. The offer is ~10% under the ask, rounded to $5,
never under 70% of the used value (and never above the ask)."""
import logging
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

MIN_DAYS = 30
MIN_PRICE = 500
MAX_PRICE = 2000
DISCOUNT = 0.90
FLOOR = 0.70          # of the used value
LIMIT = 12
_JUNK = re.compile(r"\b(?:for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|"
                   r"empty\s+box|boxes?\s+only|manual|cable|case|stand)\b", re.I)


def offer_for(ask: float, used: float) -> int:
    """~10% under the ask (to $5), never under 70% of the used value, never above the ask."""
    amt = round(ask * DISCOUNT / 5) * 5
    floor = -(-used * FLOOR // 5) * 5
    return int(min(max(amt, floor), ask))


def _days(first_seen, now: datetime) -> Optional[int]:
    try:
        d = datetime.fromisoformat(str(first_seen).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return (now - d).days
    except Exception:
        return None


def pick(rows: list, now: datetime, value_of: Callable, supported: Callable, limit: int = LIMIT) -> list:
    from scrapers.enrich import parse_price
    from scrapers.market_value import skip_listing
    out, seen = [], set()
    for r in rows:
        try:
            title, url = r.get("title") or "", r.get("url")
            if not url or url in seen or not str(r.get("source_name") or "").startswith("Reverb"):
                continue
            if r.get("hidden") or r.get("sold") or r.get("pending") or r.get("duplicate"):
                continue
            days = _days(r.get("first_seen"), now)
            if days is None or days < MIN_DAYS:
                continue
            if skip_listing(title) or _JUNK.search(title):
                continue
            ask = parse_price(r.get("price"))
            if not ask or "C$" in (r.get("price") or "") or not (MIN_PRICE <= ask <= MAX_PRICE):
                continue
            used = value_of(title, r.get("description"))
            if not used or not supported(title) or ask > used:
                continue
            seen.add(url)
            out.append({"title": title, "url": url, "price": round(ask), "days_listed": days,
                        "used": round(used), "offer": offer_for(ask, used),
                        "note": f"Listed {days} days — sellers who wait this long often take less"})
        except Exception:
            continue
    out.sort(key=lambda x: -x["days_listed"])
    return out[:limit]


def ladder(limit: int = LIMIT) -> list:
    """Never raises; [] on any problem."""
    try:
        from scrapers import market_value as mv
        from scrapers.store import _conn
        now = datetime.now(timezone.utc)
        cutoff = (now - timedelta(days=MIN_DAYS)).isoformat()
        with _conn() as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM seen WHERE source_name LIKE 'Reverb%' AND first_seen <= ? AND hidden = 0"
                " AND duplicate = 0 AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0"
                " AND price IS NOT NULL AND price != '' ORDER BY first_seen LIMIT 3000", (cutoff,))]
        return pick(rows, now, lambda t, d: mv.value(t, d)[0], lambda t: not mv.value_support(t)["thin"], limit)
    except Exception:
        logging.exception("Reverb ladder failed")
        return []
