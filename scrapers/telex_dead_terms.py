"""Read-only report for /health: Telex List entries with no fresh ad (first seen) in the last 30
days, with the date of the newest ad we ever stored for them (or "never"), so dead search terms are
visible. Stored data only: no network, nothing is written, nothing is hidden or changed."""
import logging
import threading
import time
from datetime import datetime, timedelta, timezone

_CACHE_SECS = 3600
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()


def _day(s):
    try:
        d = datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def find(entries, matches, days=30, limit=30, now=None):
    """entries: Telex List entries as typed (a few hold several comma-separated terms).
    matches: [(term, first_seen_iso)] for stored ads. Returns [{"term","last"}] for entries whose
    newest ad is older than `days` (last = YYYY-MM-DD or "never"), never-seen first, then oldest
    first, capped at `limit`. Never raises on a bad item."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    newest = {}
    for m in matches or []:
        try:
            t, fs = m
            d = _day(fs)
            if isinstance(t, str) and d and (t.lower() not in newest or d > newest[t.lower()]):
                newest[t.lower()] = d
        except Exception:
            continue
    out = []
    for e in entries or []:
        try:
            if not isinstance(e, str):
                continue
            parts = [p.strip().lower() for p in e.split(",") if p.strip()]
            if not parts:
                continue
            ds = [newest[p] for p in parts if p in newest]
            last = max(ds) if ds else None
            if last is None or last < cutoff:
                out.append({"term": str(e).strip(), "last": last.strftime("%Y-%m-%d") if last else "never"})
        except Exception:
            continue
    out.sort(key=lambda r: (r["last"] != "never", r["last"]))
    return out[:limit]


def report(cfg=None, days=30):
    """Cached 1 hour. Matches stored ads from the last 180 days to each Telex term with the same
    matcher the Feed uses. [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        cfg = cfg or {}
        entries = [str(t).strip() for t in cfg.get("telex_list") or [] if str(t).strip()]
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        ms = wanted.matchers(cfg)
        # Pass 1: ads first seen in the last `days` days (cheap); terms that match are alive.
        matches = []
        for r in wanted.recent_rows(days=days):
            if (r.get("first_seen") or "") >= cutoff:
                for t in wanted.match(r.get("title"), r.get("price"), ms, r.get("source_name")):
                    matches.append((t, r.get("first_seen")))
        dead = find(entries, matches, days=days, limit=10 ** 6)
        if dead:
            # Pass 2: only for the dead terms, look further back (120 days) for their newest ad.
            names = {p.strip().lower() for d in dead for p in d["term"].split(",")}
            ms2 = [m for m in ms if m[0].lower() in names]
            for r in wanted.recent_rows(days=120):
                if (r.get("first_seen") or "") < cutoff:
                    for t in wanted.match(r.get("title"), r.get("price"), ms2, r.get("source_name")):
                        matches.append((t, r.get("first_seen")))
        data = find(entries, matches, days=days)
    except Exception:
        logging.exception("Couldn't build the dead Telex terms check")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
