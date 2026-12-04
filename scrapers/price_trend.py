"""Show-time "used price up N% in 60 days" note for a listing card.

Per model (market_value._key): the median of prices first seen in the last 60 days
against the median of the 60 days before that (saved asks from the seen table plus
confirmed sold prices). Needs 4+ prices in each window and a rise of 15%+. Prices
under 40% of the model's overall median are junk (parts, wanted posts) and ignored.
Reads only the local database, cached 30 minutes in the background. Sends nothing,
no network calls. Any problem returns ''.
"""
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers import bg_cache

WINDOW_DAYS = 60
MIN_PER_WINDOW = 4
MIN_RISE = 0.15
JUNK_FRACTION = 0.40
CACHE_SECONDS = 1800
_cache = {"at": 0.0, "index": {}}
_lock = threading.Lock()


def rise_percent(rows):
    """rows = [(age_days, price)]. Percent rise of the recent window's median over the
    prior window's, or None when there is not enough data or the rise is under 15%."""
    clean = [(a, p) for a, p in rows
             if isinstance(p, (int, float)) and not isinstance(p, bool) and p > 0
             and isinstance(a, (int, float)) and 0 <= a < 2 * WINDOW_DAYS]
    if len(clean) < 2 * MIN_PER_WINDOW:
        return None
    overall = statistics.median(p for _, p in clean)
    kept = [(a, p) for a, p in clean if p >= JUNK_FRACTION * overall]
    recent = [p for a, p in kept if a < WINDOW_DAYS]
    prior = [p for a, p in kept if a >= WINDOW_DAYS]
    if len(recent) < MIN_PER_WINDOW or len(prior) < MIN_PER_WINDOW:
        return None
    before = statistics.median(prior)
    if before <= 0:
        return None
    rise = statistics.median(recent) / before - 1
    if rise < MIN_RISE:
        return None
    return round(rise * 100)


def format_line(pct) -> str:
    if not pct:
        return ""
    return f"Used price up {pct}% in 60 days"


def _build() -> dict:
    from scrapers.enrich import parse_price
    from scrapers.market_value import _key, skip_listing
    from scrapers.store import _conn
    now = datetime.now(timezone.utc)
    cut = (now - timedelta(days=2 * WINDOW_DAYS)).isoformat()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT title, price, first_seen FROM seen WHERE first_seen >= ? AND price IS NOT NULL"
            " AND COALESCE(duplicate, 0) = 0 AND price NOT LIKE 'C$%'"
            " AND COALESCE(description, '') NOT LIKE 'Auction%'", (cut,)).fetchall()
        try:
            rows += conn.execute("SELECT title, price, at FROM confirmed_sales WHERE at >= ?", (cut,)).fetchall()
        except Exception:
            pass  # table not created yet
    groups: dict = {}
    seen_ads = set()
    for title, price, when in rows:
        if not title or skip_listing(title):
            continue
        v = float(price) if isinstance(price, (int, float)) else parse_price(price)
        if not v or v < 25:
            continue
        ad = (" ".join(title.lower().split()), round(v))
        if ad in seen_ads:
            continue
        seen_ads.add(ad)
        try:
            dt = datetime.fromisoformat(str(when).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        key = _key(title)
        if key:
            groups.setdefault(key, []).append(((now - dt).total_seconds() / 86400, v))
    out = {}
    for key, rs in groups.items():
        pct = rise_percent(rs)
        if pct:
            out[key] = pct
    return out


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
    """Never blocks a page. Cold start: ONE background build, {} meanwhile (no note yet).
    Afterwards: the cached index, refreshed in the background when stale."""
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
        threading.Thread(target=run, name="price-trend-load", daemon=True).start()
    return {}


def price_trend(listing, index=None) -> str:
    """The note for a listing whose model's used price is rising, else ''."""
    try:
        if not hasattr(listing, "get"):
            return ""
        from scrapers.market_value import _key
        key = _key(listing.get("title") or "")
        if not key:
            return ""
        if index is None:
            index = _load_index()
        return format_line(index.get(key))
    except Exception:
        return ""
