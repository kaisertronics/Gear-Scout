"""'In your usual price range' (build_next 501): display only, sends nothing.

From the ads you starred, learn each maker's price band (25th-75th percentile, needs 3+
starred ads for that maker), then list fresh live ads from the same makers inside the band.
"""
from __future__ import annotations

import logging
import re
from typing import Callable, Iterable, Optional

MIN_STARS = 3
MAX_SHOWN = 8
CANDIDATE_LIMIT = 600  # newest rows only, one indexed query


def _price(p) -> float:
    if p is None or isinstance(p, bool):
        return 0.0
    if isinstance(p, (int, float)):
        return float(p) if p > 0 else 0.0
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(p))
    try:
        return float(m.group(0).replace(",", "")) if m else 0.0
    except ValueError:
        return 0.0


def _pct(vals: list, q: float) -> float:
    vals = sorted(vals)
    k = (len(vals) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def bands(starred: Iterable[dict], brand_of: Callable[[Optional[str]], Optional[str]]) -> dict:
    """{maker: (low, high)} from starred ads with a price; makers with < MIN_STARS are left out."""
    by: dict = {}
    for r in starred:
        p = _price(r.get("price"))
        b = brand_of(r.get("title"))
        if p > 0 and b:
            by.setdefault(b, []).append(p)
    return {b: (_pct(v, 0.25), _pct(v, 0.75)) for b, v in by.items() if len(v) >= MIN_STARS}


def pick(candidates: Iterable[dict], band_map: dict, brand_of: Callable, exclude_urls: set,
         is_fresh: Callable[[dict], bool], limit: int = MAX_SHOWN) -> list:
    """Fresh, unstarred, unhidden ads whose price is inside their maker's band."""
    out = []
    for r in candidates:
        if len(out) >= limit:
            break
        if r.get("url") in exclude_urls or r.get("favorite") or r.get("hidden"):
            continue
        b = brand_of(r.get("title"))
        band = band_map.get(b) if b else None
        p = _price(r.get("price"))
        if not band or p <= 0 or not (band[0] <= p <= band[1]):
            continue
        if not is_fresh(r):
            continue
        out.append({"url": r.get("url"), "title": r.get("title"), "price": p, "maker": b,
                    "source_name": r.get("source_name"), "low": round(band[0]), "high": round(band[1])})
    return out


def in_band(listing: dict, band_map: dict, brand_of: Callable) -> bool:
    """True when the ad's price is inside its maker's starred-ads band. No band/price -> False."""
    try:
        if not band_map or not isinstance(listing, dict):
            return False
        b = brand_of(listing.get("title"))
        band = band_map.get(b) if b else None
        p = _price(listing.get("price"))
        return bool(band) and p > 0 and band[0] <= p <= band[1]
    except Exception:
        return False


_BAND_CACHE: dict = {"t": 0.0, "map": {}}
_BAND_TTL = 600  # seconds; stars change rarely


def cached_bands() -> dict:
    """Per-maker bands from starred ads, rebuilt at most every 10 minutes (one small query)."""
    import time
    if time.time() - _BAND_CACHE["t"] < _BAND_TTL:
        return _BAND_CACHE["map"]
    try:
        from scrapers.enrich import canonical_brand
        from scrapers.store import favorite_listings
        _BAND_CACHE["map"] = bands(favorite_listings(limit=300), canonical_brand)
    except Exception:
        logging.exception("usual range bands")
        _BAND_CACHE["map"] = {}
    _BAND_CACHE["t"] = time.time()
    return _BAND_CACHE["map"]


def tag_usual_range(items: list, band_map: Optional[dict] = None, brand_of: Optional[Callable] = None) -> None:
    """Show-time flag: sets usual_range True/False on each card dict (in place). Never raises."""
    try:
        bm = cached_bands() if band_map is None else band_map
        if brand_of is None:
            from scrapers.enrich import canonical_brand as brand_of
        for x in items or []:
            if isinstance(x, dict):
                x["usual_range"] = in_band(x, bm, brand_of)
    except Exception:
        logging.exception("usual range tag")


def panel(starred: list) -> list:
    """Page-time entry point. Any failure shows nothing."""
    try:
        from scrapers import freshness as FR
        from scrapers.enrich import canonical_brand
        from scrapers.store import recent_listings
        bm = bands(starred, canonical_brand)
        if not bm:
            return []
        rows = recent_listings(limit=CANDIDATE_LIMIT)
        fresh = {r.get("url") for r in FR.keep(rows)}
        return pick(rows, bm, canonical_brand, {s.get("url") for s in starred},
                    lambda r: r.get("url") in fresh)
    except Exception:
        logging.exception("sweet spot panel")
        return []


# --- Home "New since you last looked" ordering (Nov 7). Home imports sweet_first from here;
# --- the item-501 rewrite above had dropped it, so Home logged an error on every build.
LOW, HIGH = 300, 950


def is_mic_or_preamp(item: dict) -> bool:
    """A real mic (mic_focus.classify, outboard targets excluded) or a preamp / strip ad (preamp_lane)."""
    title = item.get("title") or ""
    try:
        from scrapers import mic_focus, preamp_lane
        t = mic_focus.classify(title)
        if t and not t.get("outboard"):
            return True
        return preamp_lane.is_lane_title(title)
    except Exception:
        return False


def in_sweet_spot(item: dict) -> bool:
    from scrapers.enrich import parse_price
    try:
        p = parse_price(item.get("price"))
    except Exception:
        return False
    if p is None or not (LOW <= p <= HIGH):
        return False
    return is_mic_or_preamp(item)


def sweet_first(items: list, listed_fn: Callable, is_sweet: Optional[Callable] = None) -> list:
    """Reorder items (already newest first). Days keep their order; inside a day the sweet-spot
    items go first. Returns a new list; on any problem returns the items unchanged."""
    try:
        is_sweet = is_sweet or in_sweet_spot
        days, order = {}, []
        for it in items:
            day = str(listed_fn(it) or "")[:10]
            if day not in days:
                days[day] = ([], [])
                order.append(day)
            days[day][0 if is_sweet(it) else 1].append(it)
        out = []
        for day in order:
            out.extend(days[day][0])
            out.extend(days[day][1])
        return out if len(out) == len(items) else list(items)
    except Exception:
        return list(items)
