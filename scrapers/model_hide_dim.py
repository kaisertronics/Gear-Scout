"""Model-level hide dimmer: models (maker + model, e.g. "peluso:p12") that the
owner has hidden 3+ times and never starred get shown dimmed (never hidden) on
Home, even when the maker itself is one the owner likes.

Display only; reads the DB read-only and caches the result for 10 minutes.
Reuses the existing "price-dim" card look.
"""
import logging
import time

logger = logging.getLogger(__name__)

MIN_HIDES = 3
_TTL = 10 * 60
_cache: dict = {"at": 0.0, "keys": frozenset()}

TOOLTIP = "Dimmed: you've hidden this model several times"


def compute(rows) -> frozenset:
    """rows: (title, hidden, favorite) tuples -> model keys hidden >= MIN_HIDES
    times and never starred."""
    from scrapers.enrich import model_key
    hides: dict = {}
    starred: set = set()
    for title, hidden, fav in rows:
        if not (hidden or fav):
            continue
        k = model_key(title)
        if not k:
            continue
        if fav:
            starred.add(k)
        if hidden:
            hides[k] = hides.get(k, 0) + 1
    return frozenset(k for k, n in hides.items() if n >= MIN_HIDES and k not in starred)


def keys() -> frozenset:
    now = time.time()
    if now - _cache["at"] < _TTL:
        return _cache["keys"]
    result = frozenset()
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            rows = conn.execute(
                "SELECT title, hidden, favorite FROM seen WHERE hidden = 1 OR favorite = 1").fetchall()
        finally:
            conn.close()
        result = compute(rows)
    except Exception:
        logger.exception("Couldn't learn hidden models")
    _cache["at"], _cache["keys"] = now, result
    return result


def is_dim(listing, model_keys=None) -> bool:
    """True if this card's model is in the hidden-3+-never-starred set."""
    ks = keys() if model_keys is None else model_keys
    if not ks or listing.get("favorite"):
        return False
    from scrapers.enrich import model_key
    k = model_key(listing.get("title"))
    return bool(k and k in ks)
