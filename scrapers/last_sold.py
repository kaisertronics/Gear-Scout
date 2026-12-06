"""'Last sold $X (N days ago)' line for Reverb cards.

Newest confirmed Reverb sale of the same model (confirmed_sales table), within 90 days.
All newest-per-model rows come from ONE read-only query, reused for 10 minutes (never per
card). Show-time only, sends nothing, writes nothing."""
import logging
import re
import sqlite3
import threading
import time
from datetime import datetime, timezone
from typing import Optional

log = logging.getLogger(__name__)
CACHE_TTL = 600
MAX_DAYS = 90
_cache: dict = {"at": 0.0, "map": None}
_lock = threading.Lock()


def _parse(at) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(at))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def build_map(sales: list) -> dict:
    """Pure. sales: [(url, title, price, at)]. Returns {model key: {"price", "at", "url"}} (newest sale)."""
    from scrapers import market_value as mv
    from scrapers.enrich import is_accessory_only, is_partial
    valid: dict = {}
    for url, title, price, at in sales or []:
        if not title or not isinstance(price, (int, float)) or price <= 0:
            continue
        if mv._SKIP.search(title) or is_partial(title) or is_accessory_only(title) or mv.skip_listing(title):
            continue
        d = _parse(at)
        k = mv._key(title)
        if not k or d is None:
            continue
        valid.setdefault(k, []).append({"price": int(round(price)), "at": d, "url": url})
    out: dict = {}
    for k, rows in valid.items():
        if len(rows) >= 3:
            # Drop junk sales (e.g. a $29 sale of a ~$159 pedal) before picking the newest.
            ps = sorted(r["price"] for r in rows)
            n = len(ps)
            med = ps[n // 2] if n % 2 else (ps[n // 2 - 1] + ps[n // 2]) / 2
            kept = [r for r in rows if 0.4 * med <= r["price"] <= 2.5 * med]
            rows = kept or rows
        best = None
        for r in rows:
            if best is None or r["at"] > best["at"]:
                best = r
        out[k] = best
    return out


def _load_rows() -> list:
    from scrapers.store import DB_PATH
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    try:
        try:
            return [tuple(r) for r in conn.execute("SELECT url, title, price, at FROM confirmed_sales")]
        except sqlite3.Error:  # table not created yet
            return []
    finally:
        conn.close()


_state_lock = threading.Lock()
_bg_running = False


def _map() -> dict:
    """Never blocks a page: fresh -> the map; otherwise the last map (or {} on a cold start,
    so cards omit the line) at once while ONE background thread rebuilds it."""
    global _bg_running
    if _cache["map"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["map"]
    with _state_lock:
        start = not _bg_running
        if start:
            _bg_running = True
    if start:
        def run():
            global _bg_running
            try:
                _map_blocking()
            except Exception:
                log.exception("last sold background build")
            finally:
                with _state_lock:
                    _bg_running = False
        threading.Thread(target=run, name="last-sold-load", daemon=True).start()
    return _cache["map"] or {}


def _map_blocking() -> dict:
    """The full build, waiting for it. Only for background threads / warmers."""
    if _cache["map"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["map"]
    with _lock:
        if _cache["map"] is not None and time.time() - _cache["at"] < CACHE_TTL:
            return _cache["map"]
        try:
            m = build_map(_load_rows())
        except Exception:
            log.exception("last sold")
            return _cache["map"] or {}
        _cache.update(at=time.time(), map=m)
        return m


def last_sold(title: Optional[str], url: Optional[str] = None) -> Optional[dict]:
    """{"price": int, "days": int} for the newest sale of this model within 90 days, else None.
    None too when `url` is that very sale."""
    try:
        if not title:
            return None
        from scrapers import market_value as mv
        k = mv._key(title)
        if not k:
            return None
        from scrapers.enrich import is_accessory_only, is_partial
        if mv._SKIP.search(title) or is_partial(title) or is_accessory_only(title) or mv.skip_listing(title):
            return None
        rec = _map().get(k)
        if not rec:
            return None
        if url and rec["url"] == url:
            return None
        days = (datetime.now(timezone.utc) - rec["at"]).days
        if days > MAX_DAYS:
            return None
        return {"price": rec["price"], "days": max(days, 0)}
    except Exception:
        return None
