"""Show-time "drive or ship" line for a local-pickup card.

Gas estimate = round trip miles x a flat rate. Next to it, the cheapest SHIPPED ad
(Reverb / eBay, shipping known) of the same model (scrapers.enrich.model_key) that
is still for sale, as price + shipping. Reads only listings already in the
database, cached 10 minutes. No site visits, no writes, no schema changes.
Any problem returns ''.
"""
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers import bg_cache

RATE_PER_MILE = 0.20
MAX_AGE_DAYS = 3        # a shipped ad counts if it was seen still listed this recently
CACHE_SECONDS = 600
MAX_DRIVE_MILES = 300   # beyond this the card shows no gas figure
_cache = {"at": 0.0, "index": {}}
_lock = threading.Lock()


def gas_cost(distance_miles, rate: float = RATE_PER_MILE):
    """Round-trip gas in dollars, or None when the distance is unknown."""
    if isinstance(distance_miles, bool) or not isinstance(distance_miles, (int, float)) or distance_miles < 0:
        return None
    return 2 * distance_miles * rate


def shipped_site(source_name) -> str:
    """'Reverb' / 'eBay' for sources that ship with buyer protection, else ''."""
    s = str(source_name or "").lower()
    if "reverb" in s:
        return "Reverb"
    if "ebay" in s:
        return "eBay"
    return ""


def cheapest_shipped(rows):
    """From (price, shipping, source_name) rows of one model: the lowest price+shipping
    as {'price','ship','total','site'}; rows without a known price or shipping are skipped."""
    best = None
    for price, ship, source in rows:
        site = shipped_site(source)
        ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if not site or not ok(price) or price <= 0 or not ok(ship) or ship < 0:
            continue
        total = price + ship
        if best is None or total < best["total"]:
            best = {"price": price, "ship": ship, "total": total, "site": site}
    return best


def _build() -> dict:
    from scrapers.enrich import model_key, parse_price
    from scrapers.store import _conn
    since = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).isoformat()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT title, price, shipping, source_name FROM seen WHERE shipping IS NOT NULL"
            " AND price IS NOT NULL AND (LOWER(source_name) LIKE '%reverb%' OR LOWER(source_name) LIKE '%ebay%')"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(hidden, 0) = 0 AND COALESCE(duplicate, 0) = 0"
            " AND COALESCE(last_seen, first_seen, '') >= ?", (since,)).fetchall()
    groups = {}
    for title, price, ship, source in rows:
        key = model_key(title)
        if key:
            groups.setdefault(key, []).append((parse_price(price), ship, source))
    out = {}
    for key, rs in groups.items():
        best = cheapest_shipped(rs)
        if best:
            out[key] = best
    return out


def format_line(distance_miles, best) -> str:
    """The card text from a distance and the cheapest shipped ad (or None)."""
    gas = gas_cost(distance_miles)
    if gas is None:
        return ""
    if distance_miles > MAX_DRIVE_MILES:
        # too far to drive: no gas figure; only the shipped alternative, if any
        if not best:
            return "Too far to drive — ask about shipping"
        line = "Too far to drive"
    else:
        line = f"Drive ~${gas:,.0f} gas round trip"
    if best:
        price = f"${best['price']:,.0f}"
        if best["ship"]:
            line += f" · or shipped: {price} + ${best['ship']:,.0f} on {best['site']}"
        else:
            line += f" · or shipped: {price} with free shipping on {best['site']}"
    return line


def _refresh() -> None:
    now = time.time()
    idx = _build()
    with _lock:
        _cache.update(at=now, index=idx)


_build_lock = threading.Lock()   # one full scan at a time
_bg_running = False


def _refresh_blocking() -> None:
    """The full scan, waiting for it. Only for background threads / the start-up pre-warm."""
    with _build_lock:
        if _cache.get("at"):
            return
        _refresh()


def _load_index() -> dict:
    """Never blocks a page. Cold start: starts ONE background build and returns {} for now
    (the card shows the gas line without the 'or shipped' part). Afterwards: the cached
    index, refreshed in the background when stale."""
    global _bg_running
    if _cache.get("at"):
        bg_cache.refresh_if_stale(_cache, CACHE_SECONDS, _refresh)
        with _lock:
            return _cache["index"]
    with _lock:
        start = not _bg_running
        if start:
            _bg_running = True
    if start:
        def run():
            global _bg_running
            try:
                _refresh_blocking()
            except Exception:
                pass
            finally:
                with _lock:
                    _bg_running = False
        threading.Thread(target=run, name="drive-ship-load", daemon=True).start()
    return {}


def drive_or_ship(listing, index=None) -> str:
    """The line for a local-pickup listing that has a distance, else ''."""
    try:
        if not hasattr(listing, "get"):
            return ""
        if shipped_site(listing.get("source_name")):
            return ""
        gas = gas_cost(listing.get("distance"))
        if gas is None:
            return ""
        best = None
        from scrapers.enrich import model_key
        key = model_key(listing.get("title"))
        if key:
            if index is None:
                index = _load_index()
            best = index.get(key)
        return format_line(listing.get("distance"), best)
    except Exception:
        return ""
