"""Read-only report for /health: recent Home-eligible ads whose used-value comparison gear (the model
market_value.py would price them against) shares no maker or model word with the ad's title.
Stored data only: no network, nothing is written, nothing is hidden or changed."""
import logging
import re
import threading
import time
import zlib
from datetime import datetime, timedelta, timezone

_STOP = frozenset((
    "the", "and", "for", "with", "of", "in", "on", "to", "a", "an", "or", "by", "new", "used", "mint",
    "audio", "pro", "pair", "lot", "module", "pedal", "plugin", "rack", "series", "mk", "mkii",
    "vintage", "great", "free", "shipping", "condition", "excellent", "works", "tested", "only",
))

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()


def _words(text):
    out = set()
    for w in re.split(r"[^a-z0-9]+", (text or "").lower()):
        if len(w) >= 2 and w not in _STOP:
            out.add(w)
    return out


def _comp_name(title):
    """The comp key market_value.py uses for this title (e.g. "neumann:u87ai"), or None."""
    from scrapers import market_value
    return market_value._key(title)


def _price(r):
    try:  # stored prices are text like "$1,313.03"
        from scrapers.price_num import parse_price
        return float(parse_price(r.get("price")) or 0)
    except Exception:
        return 0.0


def _sample(rows, sample=20):
    """Dedupe by title and take up to `sample` rows, highest price first (ties by a stable hash).
    Returns [(title, price_text)]. Skips bad rows."""
    items = []
    seen = set()
    for r in rows or []:
        try:
            if not isinstance(r, dict):
                continue
            t = r.get("title")
            if not isinstance(t, str) or not t.strip() or t.strip().lower() in seen:
                continue
            seen.add(t.strip().lower())
            items.append((-_price(r), zlib.crc32(t.encode("utf-8", "ignore")), t.strip(), r.get("price")))
        except Exception:
            continue
    items.sort(key=lambda x: (x[0], x[1]))
    return [(t, price) for _, _, t, price in items[:sample]]


def _unrelated(title, comp):
    """True when comp has maker/model words and none of them appear in the title."""
    cw = _words(comp)
    if not cw:
        return False
    tw = _words(title)
    collapsed = re.sub(r"[^a-z0-9]+", "", title.lower())
    return not any(w in tw or w in collapsed for w in cw)


def find(rows, limit=10, sample=20, comp_of=None):
    """rows: listing dicts with "title" and "price". Samples up to `sample` (highest price first,
    ties by a stable hash of the title), looks up each one's comp name and returns
    [{"title","comp","price"}] (up to `limit`) where title and comp share no maker/model word.
    Never raises on a bad item. comp_of(title) can be swapped in for tests."""
    comp_of = comp_of or _comp_name
    out = []
    for t, price in _sample(rows, sample):
        try:
            comp = comp_of(t)
            if not comp or not isinstance(comp, str):
                continue
            if not _unrelated(t, comp):
                continue
            out.append({"title": t, "comp": comp, "price": price})
            if len(out) >= limit:
                break
        except Exception:
            continue
    return out


def audit(rows, sample=20, comp_of=None):
    """The same sample find() checks, all of it: [{"title","price","comp","unrelated"}].
    No comp -> comp "" and unrelated False. Never raises."""
    try:
        comp_of = comp_of or _comp_name
        out = []
        for t, price in _sample(rows, sample):
            try:
                comp = comp_of(t)
                if not comp or not isinstance(comp, str):
                    comp = ""
                out.append({"title": t, "price": price if price is not None else "", "comp": comp,
                            "unrelated": bool(comp) and _unrelated(t, comp)})
            except Exception:
                continue
        return out
    except Exception:
        return []


_audit_cache: dict = {"at": 0.0, "data": []}


def _recent_rows(hours):
    from scrapers import wanted
    from scrapers import non_audio_report
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    return [r for r in wanted.recent_rows(days=3)
            if (r.get("first_seen") or "") >= cutoff and not non_audio_report.reason(r)]


def audit_report(cfg=None, hours=48):
    """Cached 15 minutes (separate cache). [] on any error."""
    with _lock:
        if time.time() - _audit_cache["at"] < _CACHE_SECS:
            return _audit_cache["data"]
    try:
        data = audit(_recent_rows(hours))
    except Exception:
        logging.exception("Couldn't build the comp audit list")
        return []
    with _lock:
        _audit_cache.update(at=time.time(), data=data)
    return data


def report(cfg=None, hours=48):
    """Cached 15 minutes. Uses recent first-seen ads that pass the studio-gear check (what Home
    would show). [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        from scrapers import non_audio_report
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        rows = [r for r in wanted.recent_rows(days=3)
                if (r.get("first_seen") or "") >= cutoff and not non_audio_report.reason(r)]
        data = find(rows)
    except Exception:
        logging.exception("Couldn't build the comp sanity check")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
