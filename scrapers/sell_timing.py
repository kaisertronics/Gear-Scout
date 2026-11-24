"""Sell-side timing: for a model you own, which calendar month has historically fetched
the highest median sold price. Stored data only (confirmed_sales); no network, sends
nothing, changes no rules."""
import calendar
import statistics
import time
from collections import defaultdict
from typing import Optional

MIN_SOLD = 5
_cache = {"at": 0.0, "by_key": None}


def best_month(sold_rows) -> Optional[dict]:
    """sold_rows: [(price, 'YYYY-MM-...' date string), ...]. Returns
    {"month": 3, "name": "March", "median": 1200, "n": 7} or None when there are
    under 5 usable prices or they all fall in a single month."""
    by_month = defaultdict(list)
    n = 0
    for row in sold_rows or []:
        try:
            price, at = row[0], str(row[1] or "")
            price = float(price)
            month = int(at[5:7])
        except (TypeError, ValueError, IndexError):
            continue
        if price <= 0 or not 1 <= month <= 12:
            continue
        by_month[month].append(price)
        n += 1
    if n < MIN_SOLD or len(by_month) < 2:
        return None
    # Highest median wins; on a tie the month with more sales, then the earlier month.
    month = max(by_month, key=lambda m: (statistics.median(by_month[m]), len(by_month[m]), -m))
    return {"month": month, "name": calendar.month_name[month],
            "median": round(statistics.median(by_month[month])), "n": n}


def _by_key() -> dict:
    """{model key: [(price, date), ...]} from stored sold prices, cached 30 minutes."""
    if _cache["by_key"] is not None and time.time() - _cache["at"] < 1800:
        return _cache["by_key"]
    from scrapers import market_value as mv
    from scrapers.enrich import is_accessory_only, is_partial
    from scrapers.store import _conn
    with _conn() as conn:
        mv._ensure_sales(conn)
        sales = conn.execute("SELECT title, price, at FROM confirmed_sales WHERE price IS NOT NULL AND at IS NOT NULL").fetchall()
    out: dict = {}
    for title, price, at in sales:
        if title and price and not mv._SKIP.search(title) and not mv.skip_listing(title) \
                and not is_partial(title) and not is_accessory_only(title):
            k = mv._key(title)
            if k:
                out.setdefault(k, []).append((price, at))
    _cache.update(at=time.time(), by_key=out)
    return out


def hint_for(title: str) -> Optional[str]:
    """One plain-English line for an owned item, or None (never raises)."""
    try:
        from scrapers import market_value as mv
        k = mv._key(title or "")
        if not k:
            return None
        b = best_month(_by_key().get(k))
        if not b:
            return None
        return (f"Sold prices for this model have run highest in {b['name']} "
                f"(median ${b['median']:,} that month; {b['n']} sold prices in all).")
    except Exception:
        return None
