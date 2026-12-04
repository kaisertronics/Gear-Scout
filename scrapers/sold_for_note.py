"""Sold-for note on cards: for a model you starred, "Last 3 sold ads of this model: $X-$Y".

Uses ads already saved as sold (seen.sold = 1, newest sold_at first, up to 3 with a
real price). Needs at least 2. One read-only query, remembered for 30 minutes;
nothing is fetched online and nothing is sent.
"""
import logging
import threading
import time

logger = logging.getLogger(__name__)

MAX_ADS = 3
MIN_ADS = 2
_TTL = 30 * 60
_cache: dict = {"at": 0.0, "map": {}}


def compute(fav_titles, sold_rows) -> dict:
    """fav_titles: starred ad titles. sold_rows: (title, price, sold_at).
    -> {model_key: [prices, newest sold first, up to MAX_ADS]} for starred models
    with MIN_ADS+ priced sold ads."""
    from scrapers.enrich import model_key, parse_price
    stars = set()
    for t in fav_titles or []:
        k = model_key(t)
        if k and ":" in k:
            stars.add(k)
    if not stars:
        return {}
    found: dict = {}
    for title, price, sold_at in sold_rows or []:
        k = model_key(title)
        if k not in stars:
            continue
        p = parse_price(price)
        if not p or p <= 0:
            continue
        found.setdefault(k, []).append((str(sold_at or ""), p))
    out = {}
    for k, v in found.items():
        v.sort(key=lambda x: x[0], reverse=True)
        prices = [p for _, p in v[:MAX_ADS]]
        if len(prices) >= MIN_ADS:
            out[k] = prices
    return out


_build_lock = threading.Lock()   # one scan at a time
_state_lock = threading.Lock()
_bg_running = False


def _load() -> dict:
    """Never blocks a page: fresh -> the map; otherwise the last map (or {} on a cold
    start, so cards just omit the note) at once, while a background thread refreshes it."""
    global _bg_running
    if time.time() - _cache["at"] < _TTL:
        return _cache["map"]
    with _state_lock:
        start = not _bg_running
        if start:
            _bg_running = True
    if start:
        def run():
            global _bg_running
            try:
                _load_blocking()
            except Exception:
                logger.exception("sold-for background load failed")
            finally:
                with _state_lock:
                    _bg_running = False
        threading.Thread(target=run, name="sold-for-load", daemon=True).start()
    return _cache["map"]


def _load_blocking() -> dict:
    """The full scan, waiting for it. Only for background threads / warmers."""
    with _build_lock:
        if time.time() - _cache["at"] < _TTL:
            return _cache["map"]
        return _scan()


def _scan() -> dict:
    now = time.time()
    out: dict = {}
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            favs = [r[0] for r in conn.execute(
                "SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL").fetchall()]
            rows = [tuple(r) for r in conn.execute(
                "SELECT title, price, sold_at FROM seen "
                "WHERE sold = 1 AND sold_at IS NOT NULL AND price IS NOT NULL").fetchall()]
        finally:
            conn.close()
        out = compute(favs, rows)
    except Exception:
        logger.exception("Couldn't work out sold-for notes")
    _cache["at"], _cache["map"] = now, out
    return out


def text_for(prices: list) -> str:
    lo, hi = min(prices), max(prices)
    rng = "${:,.0f}".format(lo) if round(lo) == round(hi) else "${:,.0f}-${:,.0f}".format(lo, hi)
    return "Last {} sold ads of this model: {}".format(len(prices), rng)


def note_for(listing, stats=None) -> str:
    """The note text, or "" when it doesn't apply. stats is for tests."""
    try:
        if listing.get("sold"):
            return ""
        stats = _load() if stats is None else stats
        if not stats:
            return ""
        from scrapers.enrich import model_key
        k = model_key(listing.get("title"))
        prices = stats.get(k) if k else None
        return text_for(prices) if prices else ""
    except Exception:
        return ""
