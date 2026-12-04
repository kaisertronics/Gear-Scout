"""Sold-nearby note on Local cards: "similar one sold 3 days ago".

When another ad of the same model from a local-pickup site (Facebook Marketplace,
Craigslist, OfferUp...) was marked sold, or went pending, in the last 14 days, the
Local card gets a muted line so the owner knows how fast to move. Saved data only:
one read-only query, built into a dict by model key and remembered for 30 minutes.
Nothing is fetched online and nothing is sent.
"""
import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

DAYS = 14
_TTL = 30 * 60
_cache: dict = {"at": 0.0, "map": {}}


def _is_local_pickup(source_name) -> bool:
    """Same sites the dashboard treats as pick-up-yourself."""
    return bool(re.match(r"(?:FB |Facebook|Craigslist|OfferUp|Kijiji|seattle group)", source_name or ""))


def _when(value):
    try:
        d = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def compute(rows, now=None) -> dict:
    """rows: (url, title, when) for local ads that sold / went pending.
    -> {model_key: (newest_when_datetime, url)} for events inside the last DAYS days."""
    from scrapers.enrich import model_key
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=DAYS)
    out: dict = {}
    for url, title, when in rows or []:
        d = _when(when)
        if d is None or d < cutoff or d > now + timedelta(hours=1):
            continue
        k = model_key(title)
        if not k or ":" not in k:
            continue
        if k not in out or d > out[k][0]:
            out[k] = (d, url)
    return out


_build_lock = threading.Lock()   # one scan at a time
_state_lock = threading.Lock()
_bg_running = False


def _load() -> dict:
    """Never blocks a page: fresh -> the map; otherwise the last map (or {} on a cold
    start, so cards omit the note) at once, while a background thread refreshes it."""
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
                logger.exception("sold-nearby background load failed")
            finally:
                with _state_lock:
                    _bg_running = False
        threading.Thread(target=run, name="sold-nearby-load", daemon=True).start()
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
            since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
            raw = conn.execute(
                "SELECT url, title, source_name, sold, sold_at, last_seen FROM seen "
                "WHERE title IS NOT NULL AND ((sold = 1 AND sold_at >= ?) OR (pending = 1 AND last_seen >= ?))",
                (since, since)).fetchall()
        finally:
            conn.close()
        rows =[(r[0], r[1], r[4] if r[3] else r[5]) for r in raw if _is_local_pickup(r[2] or "")]
        out = compute(rows)
    except Exception:
        logger.exception("Couldn't work out sold-nearby notes")
    _cache["at"], _cache["map"] = now, out
    return out


def text_for(days: int) -> str:
    if days <= 0:
        return "similar one sold today"
    if days == 1:
        return "similar one sold 1 day ago"
    return "similar one sold {} days ago".format(days)


def note_for(listing, stats=None, now=None) -> str:
    """The note text, or "" when it doesn't apply. stats/now are for tests."""
    try:
        if listing.get("sold") or listing.get("pending"):
            return ""
        if not _is_local_pickup(listing.get("source_name") or ""):
            return ""
        stats = _load() if stats is None else stats
        if not stats:
            return ""
        from scrapers.enrich import model_key
        k = model_key(listing.get("title"))
        hit = stats.get(k) if k else None
        if not hit or hit[1] == listing.get("url"):
            return ""
        now = now or datetime.now(timezone.utc)
        return text_for(max(0, (now - hit[0]).days))
    except Exception:
        return ""
