"""Read-only report for /health (build_next 622): which Telex terms are behind recent ads that
are really household items (lamps, lighting, furniture, decor). A brand-only Telex term that
collides with a household item shows up here. Stored data only: no network, nothing is written,
nothing is hidden or changed."""
import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "hours": None, "data": []}
_lock = threading.Lock()

_FURNITURE = re.compile(
    r"(?<![a-z0-9])(?:sofas?|couch(?:es)?|loveseats?|sectionals?|ottomans?|armchairs?|recliners?|dressers?"
    r"|night\s?stands?|bookcases?|book\s?shelf|book\s?shelves|bookshelf|coffee\s+tables?|end\s+tables?"
    r"|side\s+tables?|dining\s+(?:table|chairs?|set)|credenza|sideboard|china\s+cabinet|wall\s+art"
    r"|wall\s+decor|home\s+decor|decor|vases?|area\s+rug|throw\s+pillows?|candle\s+holders?|figurines?)"
    r"(?![a-z0-9])", re.I)
_AUDIO = re.compile(
    r"(?<![a-z0-9])(?:mics?|microphones?|pre-?amps?|compressors?|interfaces?|monitors?|mixers?|eq|"
    r"amplifiers?|synth(?:esizers?)?|reverb|console)(?![a-z0-9])", re.I)


def kind(l):
    """"lighting", "furniture/decor" or "" for one stored ad."""
    from scrapers import odd_gear as og
    t = l.get("title") or ""
    if not t:
        return ""
    try:
        if og.is_lighting_decor(l):
            return "lighting"
    except Exception:
        pass
    if _FURNITURE.search(t) and not _AUDIO.search(t):
        return "furniture/decor"
    return ""


def build(rows, match_fn, hours=72, limit=15, examples=1, now=None):
    """rows: stored listings (dicts). match_fn(row) -> list of Telex terms it matches.
    Groups ads first seen in the last `hours` hours (not starred) that are household items by
    Telex term: [{"term","count","examples":[titles],"kinds":[..]}], most ads first.
    Never raises on a bad row."""
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(hours=hours)).isoformat()
    groups: dict = {}
    seen_ads = set()
    for r in rows or []:
        try:
            if (r.get("first_seen") or "") < cutoff or r.get("favorite"):
                continue
            k = kind(r)
            if not k:
                continue
            terms = match_fn(r) or []
            if not terms:
                continue
            key = ((r.get("title") or "").lower().strip(), r.get("price"))
            if key in seen_ads:
                continue
            seen_ads.add(key)
            for term in terms:
                g = groups.setdefault(term, {"term": term, "count": 0, "examples": [], "kinds": []})
                g["count"] += 1
                if len(g["examples"]) < examples:
                    g["examples"].append(r.get("title") or "")
                if k not in g["kinds"]:
                    g["kinds"].append(k)
        except Exception:
            logging.exception("housewares guard: skipped a row")
    out = sorted(groups.values(), key=lambda g: (-g["count"], g["term"]))
    return out[:limit]


def report(cfg, hours=72, limit=15):
    """Cached 15 minutes. [] on any error."""
    with _lock:
        if _cache["hours"] == hours and time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        ms = wanted.matchers(cfg)
        data = build(wanted.recent_rows(days=4),
                     lambda r: wanted.match(r.get("title"), r.get("price"), ms, r.get("source_name")),
                     hours=hours, limit=limit)
    except Exception:
        logging.exception("Couldn't build the housewares guard")
        return []
    with _lock:
        _cache.update(at=time.time(), hours=hours, data=data)
    return data
