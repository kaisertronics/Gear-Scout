"""Too-pricey comeback note: for a model the owner hid with the reason "Too pricey",
when a fresh ad of the same model shows up 20% or more below the lowest price
the owner passed at, the card says "You passed at $X, this one is $Y".

Show-time only. Reads the database read-only, remembers the answer for 5
minutes, never hides or unhides anything and sends nothing.
"""
import logging
import time
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

MIN_DROP = 0.20      # new ask must be at least 20% under the price passed at
MIN_PRICE = 50.0     # ignore tiny/placeholder prices
FRESH_DAYS = 7       # only fresh ads get the note
_TTL = 5 * 60
_cache: dict = {"at": 0.0, "map": {}, "gids": frozenset()}


def compute(rows) -> tuple:
    """rows: (global_id, title, price) of ads hidden as too pricey ->
    ({model_key: lowest price passed at}, frozenset of those ad ids)."""
    from scrapers.enrich import model_key, parse_price
    best: dict = {}
    gids = set()
    for gid, title, price in rows:
        gids.add(str(gid))
        k = model_key(title)
        p = parse_price(price)
        if not k or ":" not in k or not p or p < MIN_PRICE:
            continue
        if k not in best or p < best[k]:
            best[k] = p
    return best, frozenset(gids)


def _load():
    """Never blocks a page: first use after a restart builds in the background (no note meanwhile)."""
    if time.time() - _cache["at"] < _TTL:
        return _cache["map"], _cache["gids"]
    from scrapers import bg_cache
    return bg_cache.get("pricey-comeback", _load_blocking, _TTL, ({}, frozenset()))


def _load_blocking():
    now = time.time()
    if now - _cache["at"] < _TTL:
        return _cache["map"], _cache["gids"]
    best, gids = {}, frozenset()
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            rows = []
            if "hide_reasons" in names:
                rows = conn.execute(
                    "SELECT s.global_id, s.title, s.price FROM seen s WHERE s.hidden = 1 AND s.global_id IN "
                    "(SELECT global_id FROM hide_reasons WHERE reason = 'too_pricey')").fetchall()
        finally:
            conn.close()
        best, gids = compute(rows)
    except Exception:
        logger.exception("Couldn't learn too-pricey hides")
    _cache["at"], _cache["map"], _cache["gids"] = now, best, gids
    return best, gids


def _fresh(first_seen) -> bool:
    try:
        dt = datetime.fromisoformat(str(first_seen).replace("Z", "+00:00"))
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - dt).total_seconds() <= FRESH_DAYS * 86400


def note_for(listing, passed=None, gids=None) -> str:
    """The note text, or "" when it doesn't apply. passed/gids are for tests."""
    try:
        if listing.get("hidden"):
            return ""
        if passed is None:
            passed, gids = _load()
        if not passed:
            return ""
        if str(listing.get("global_id")) in (gids or ()):
            return ""
        if not _fresh(listing.get("posted_at") or listing.get("first_seen")):
            return ""
        from scrapers.enrich import model_key, parse_price
        k = model_key(listing.get("title"))
        old = passed.get(k) if k else None
        new = parse_price(listing.get("price"))
        if not old or not new or new < MIN_PRICE:
            return ""
        if new > old * (1 - MIN_DROP):
            return ""
        return "You passed at ${:,.0f}, this one is ${:,.0f}".format(old, new)
    except Exception:
        return ""
