"""Read-only report for /health: which Telex terms are behind recent Home "New" ads that the
studio-gear check says are not audio (power tools, camera rigs, aviation intercoms...).
Brand-only terms that collide with other hobbies show up at the top. Stored data only: no
network, nothing is written, nothing is hidden or changed."""
import logging
import threading
import time
from datetime import datetime, timedelta, timezone

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "hours": None, "data": []}
_lock = threading.Lock()


def reason(l):
    """Plain-English reason the studio-gear check would drop this ad, or "" when it passes."""
    from scrapers import odd_gear as og
    from scrapers.enrich import is_not_audio
    t = l.get("title")
    if og.is_power_tool(l):
        return "power tool"
    if is_not_audio(t):
        return "not audio"
    checks = (og.is_odd_gear, og.is_field_recorder, og.is_small_hobby_mixer, og.is_headphone_or_single_speaker,
              og.is_conference_mic, og.is_mic_shell, og.is_handheld_vocal_mic, og.is_guitar_amp_gear,
              og.is_mic_accessory, og.is_hobby_junk, og.is_guitar_body)
    for fn in checks:
        try:
            if fn(l):
                return "odd gear"
        except Exception:
            continue
    return ""


def build(rows, match_fn, hours=24, limit=15, examples=2, now=None):
    """rows: stored listings (dicts). match_fn(row) -> list of Telex terms it matches.
    Groups ads first seen in the last `hours` hours (not starred) that fail the studio-gear
    check by Telex term: [{"term", "count", "examples": [titles], "reasons": [..]}], most
    ads first. Never raises on a bad row."""
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(hours=hours)).isoformat()
    groups: dict = {}
    seen_ads = set()
    for r in rows or []:
        try:
            if (r.get("first_seen") or "") < cutoff or r.get("favorite"):
                continue
            why = reason(r)
            if not why:
                continue
            terms = match_fn(r) or []
            if not terms:
                continue
            key = ((r.get("title") or "").lower().strip(), r.get("price"))
            if key in seen_ads:
                continue
            seen_ads.add(key)
            for term in terms:
                g = groups.setdefault(term, {"term": term, "count": 0, "examples": [], "reasons": []})
                g["count"] += 1
                if len(g["examples"]) < examples:
                    g["examples"].append(r.get("title") or "")
                if why not in g["reasons"]:
                    g["reasons"].append(why)
        except Exception:
            logging.exception("non-audio report: skipped a row")
    out = sorted(groups.values(), key=lambda g: (-g["count"], g["term"]))
    return out[:limit]


def report(cfg, hours=24, limit=15):
    """Cached 15 minutes. [] on any error."""
    with _lock:
        if _cache["hours"] == hours and time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        ms = wanted.matchers(cfg)
        data = build(wanted.recent_rows(days=2),
                     lambda r: wanted.match(r.get("title"), r.get("price"), ms, r.get("source_name")),
                     hours=hours, limit=limit)
    except Exception:
        logging.exception("Couldn't build the non-audio report")
        return []
    with _lock:
        _cache.update(at=time.time(), hours=hours, data=data)
    return data
