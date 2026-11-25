"""Meet-up bands: sorts local pickup ads into distance bands from home (read-only, pure).

group(listings, home_zip) -> ordered list of bands:
    {"key", "label", "items": [listing dicts with "meetup_miles" added]}
Empty bands are left out. The caller does the freshness / junk filtering first; this
only places each ad by its town. Inside a band the newest post comes first."""
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional

# (key, label, upper limit in miles, exclusive); the last two are catch-alls.
BANDS = [("near", "Under 15 miles", 15), ("mid", "15 to 40 miles", 40),
         ("far", "40 to 100 miles", 100), ("farther", "Farther than 100 miles", None)]
UNKNOWN = ("unknown", "Unknown place")


def _when(r: dict) -> datetime:
    for k in ("posted_at", "first_seen"):
        try:
            d = datetime.fromisoformat(str(r.get(k)))
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            continue
    return datetime.min.replace(tzinfo=timezone.utc)


def band_key(miles: Optional[float]) -> str:
    if miles is None:
        return UNKNOWN[0]
    for key, _label, top in BANDS:
        if top is None or miles < top:
            return key
    return BANDS[-1][0]


def group(listings, home_zip: str, dist: Optional[Callable] = None) -> list:
    """dist(home_zip, location) -> miles or None; defaults to scrapers.geo.distance_miles."""
    if dist is None:
        from scrapers.geo import distance_miles as dist
    buckets = {k: [] for k, _l, _t in BANDS}
    buckets[UNKNOWN[0]] = []
    seen = set()
    for l in listings or []:
        url = l.get("url")
        if url:
            if url in seen:
                continue
            seen.add(url)
        try:
            miles = dist(home_zip, l.get("location")) if home_zip else None
        except Exception:
            miles = None
        buckets[band_key(miles)].append(dict(l, meetup_miles=miles))
    out = []
    for key, label in [(k, lb) for k, lb, _t in BANDS] + [UNKNOWN]:
        rows = sorted(buckets[key], key=_when, reverse=True)
        if rows:
            out.append({"key": key, "label": label, "items": rows})
    return out


_CACHE: dict = {}
_LOCK = threading.Lock()


def cached_bands(key, build: Callable, ttl: float = 600, now: Callable = time.time) -> list:
    """Show-time cache for the unsorted bands. build() -> bands; reused for ttl seconds per key.
    The sort functions below return new band dicts, so cached bands are never changed."""
    t = now()
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and t - hit[0] < ttl:
            return hit[1]
    value = build()
    with _LOCK:
        _CACHE[key] = (now(), value)
        for k in [k for k, v in _CACHE.items() if t - v[0] >= ttl * 6]:
            _CACHE.pop(k, None)
    return value


def clear_cache() -> None:
    with _LOCK:
        _CACHE.clear()


def sort_cheapest_delivered(bands, delivered) -> list:
    """New bands, same groups; inside each band the cheapest delivered ad (price plus listed
    shipping) comes first. delivered(ad) -> number or None; no-price ads go last, ties keep order."""
    out = []
    for b in bands or []:
        def key(l):
            try:
                v = delivered(l)
            except Exception:
                v = None
            return (v is None, v if v is not None else 0)
        out.append(dict(b, items=sorted(b.get("items") or [], key=key)))
    return out


def sort_most_cuts(bands, cuts) -> list:
    """New bands, same groups; inside each band the ad with the most price cuts comes first.
    cuts(ad) -> number of cuts; stable, so ties (and errors, counted as 0) keep their order."""
    out = []
    for b in bands or []:
        def key(l):
            try:
                return -(cuts(l) or 0)
            except Exception:
                return 0
        out.append(dict(b, items=sorted(b.get("items") or [], key=key)))
    return out


def sort_room_to_offer(bands, flag) -> list:
    """New bands, same groups; inside each band ads where flag(ad) is truthy come first.
    Stable, so order is otherwise kept; errors count as False."""
    out = []
    for b in bands or []:
        def key(l):
            try:
                return 0 if flag(l) else 1
            except Exception:
                return 1
        out.append(dict(b, items=sorted(b.get("items") or [], key=key)))
    return out
