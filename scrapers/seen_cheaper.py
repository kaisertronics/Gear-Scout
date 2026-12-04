"""Seen-cheaper note on cards: "Seen at $X before", for models you starred only.

Looks at other ads (different link) of the exact same model (maker + model number)
saved in the last 90 days whose price is between 40% and 85% of this card's price.
Parts, repair, lot and accessory ads are ignored, so are junk prices like $1.
One read-only query, remembered for 30 minutes; nothing is fetched online or saved.
"""
import logging
import re
import threading
import time
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

DAYS = 90
LOW_FRAC = 0.60   # prices under 40% of the ask are junk / parts, not comparable
HIGH_FRAC = 0.85   # must be at least 15% below the ask
KEEP = 40
_TTL = 30 * 60
_cache: dict = {"at": 0.0, "map": {}}

_SKIP = re.compile(
    r"\b(parts?|repairs?|broken|not\s+working|doesn'?t\s+work|dead|faulty|as[- ]is|"
    r"lots?|bundles?|bulk|case\s+only|cases?|cables?|manuals?|knobs?|modules?|"
    r"only\s+the|empty|rack\s*ears?|power\s*supply|psu|wanted|iso|looking\s+for|"
    r"box\s+only|faceplates?|panels?|screws?|tubes?\s+only|replacement)\b", re.I)


def _skippable(title) -> bool:
    return bool(_SKIP.search(str(title or "")))


def compute(fav_titles, rows, now=None) -> dict:
    """fav_titles: starred ad titles. rows: (title, price, url, first_seen).
    -> {model_key: [(price, url), ...]} lowest first, only starred models."""
    from scrapers.enrich import model_key, parse_price
    stars = set()
    for t in fav_titles or []:
        k = model_key(t)
        if k and ":" in k:
            stars.add(k)
    if not stars:
        return {}
    now = now or datetime.now()
    cutoff = (now - timedelta(days=DAYS)).strftime("%Y-%m-%d")
    found: dict = {}
    for title, price, url, first_seen in rows or []:
        if not first_seen or str(first_seen)[:10] < cutoff:
            continue
        if _skippable(title):
            continue
        k = model_key(title)
        if k not in stars:
            continue
        p = parse_price(price)
        if not p or p <= 0:
            continue
        found.setdefault(k, []).append((p, str(url or "")))
    out = {}
    for k, v in found.items():
        v.sort(key=lambda x: x[0])
        out[k] = v[:KEEP]
    return out


_build_lock = threading.Lock()   # one scan at a time
_state_lock = threading.Lock()
_bg_running = False


def _load() -> dict:
    """Never blocks a page: fresh -> the map; otherwise the last map (or {} on a cold
    start) at once, while a background thread refreshes it for the next request."""
    if time.time() - _cache["at"] < _TTL:
        return _cache["map"]
    _start_background()
    return _cache["map"]


def _start_background() -> bool:
    global _bg_running
    with _state_lock:
        if _bg_running:
            return False
        _bg_running = True

    def run():
        global _bg_running
        try:
            _load_blocking()
        finally:
            with _state_lock:
                _bg_running = False
    threading.Thread(target=run, name="seen-cheaper-load", daemon=True).start()
    return True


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
            rows = []
            if favs:
                cutoff = (datetime.now() - timedelta(days=DAYS)).strftime("%Y-%m-%d")
                rows = [tuple(r) for r in conn.execute(
                    "SELECT title, price, url, first_seen FROM seen "
                    "WHERE title IS NOT NULL AND price IS NOT NULL "
                    "AND first_seen IS NOT NULL AND first_seen >= ?", (cutoff,)).fetchall()]
        finally:
            conn.close()
        out = compute(favs, rows)
    except Exception:
        logger.exception("Couldn't work out seen-cheaper notes")
    _cache["at"], _cache["map"] = now, out
    return out


def text_for(low: float) -> str:
    return "Seen at ${:,.0f} before".format(low)


def note_for(listing, stats=None) -> str:
    """The note text, or "" when it doesn't apply. stats is for tests."""
    try:
        if listing.get("sold"):
            return ""
        from scrapers.enrich import model_key, parse_price
        price = parse_price(listing.get("price"))
        if not price or price <= 0:
            return ""
        k = model_key(listing.get("title"))
        if not k or ":" not in k:
            return ""
        stats = _load() if stats is None else stats
        if not stats:
            return ""
        own = str(listing.get("url") or "")
        lo, hi = price * LOW_FRAC, price * HIGH_FRAC
        ok = [p for p, u in stats.get(k, []) if u != own and lo <= p <= hi]
        return text_for(min(ok)) if ok else ""
    except Exception:
        return ""
