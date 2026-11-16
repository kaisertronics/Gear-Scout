"""Price-cut timing per model: how long do sellers wait before dropping the price?

For every listing whose price_history shows a first price and a later LOWER
price, count the days between the two. A model with MIN_SAMPLES+ such listings
gets the median, e.g. "Sellers of this model usually cut in ~6 days."
Listings that never dropped are not counted (we only know when cuts happen).

Reads the local DB only (no network, no writes) and is cached in memory for
an hour, so page loads stay fast. Same model keys as price_history
(enrich.model_key).
"""
import logging
import time
from datetime import datetime, timezone
from statistics import median
from typing import Optional

logger = logging.getLogger(__name__)

MIN_SAMPLES = 5
_TTL = 60 * 60
_cache: dict = {"at": 0.0, "out": None}


def _ts(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def first_cut_days(points: list) -> Optional[float]:
    """points = [(at, value)] for one listing -> days from its first price to its
    first lower price, or None when it never dropped."""
    pts = sorted((t, v) for t, v in ((_ts(a), v) for a, v in points) if t and v)
    if len(pts) < 2:
        return None
    t0, v0 = pts[0]
    for t, v in pts[1:]:
        if v < v0:
            return max((t - t0).total_seconds() / 86400, 0.0)
    return None


def compute(rows: list, model_key) -> dict:
    """rows = [(global_id, title, at, value)] -> {model_key: {days, n}} for models
    with MIN_SAMPLES+ listings that were cut."""
    per_listing: dict = {}
    titles: dict = {}
    for gid, title, at, value in rows:
        per_listing.setdefault(gid, []).append((at, value))
        titles[gid] = title
    per_model: dict = {}
    for gid, pts in per_listing.items():
        d = first_cut_days(pts)
        if d is None:
            continue
        mk = model_key(titles[gid] or "")
        if mk:
            per_model.setdefault(mk, []).append(d)
    out = {}
    for mk, ds in per_model.items():
        if len(ds) >= MIN_SAMPLES:
            out[mk] = {"days": max(1, round(median(ds))), "n": len(ds)}
    return out


def build() -> dict:
    from scrapers.enrich import model_key
    from scrapers.store import _conn
    with _conn() as conn:
        rows = conn.execute(
            "SELECT h.global_id, s.title, h.at, h.value FROM price_history h"
            " JOIN seen s ON s.global_id = h.global_id WHERE h.value IS NOT NULL").fetchall()
    return compute(rows, model_key)


def timings() -> dict:
    """build(), cached for an hour; never raises ({} on trouble)."""
    if _cache["out"] is not None and time.time() - _cache["at"] < _TTL:
        return _cache["out"]
    try:
        out = build()
    except Exception:
        logger.exception("Price-cut timing failed")
        return {}
    _cache["out"], _cache["at"] = out, time.time()
    return out


def line(t: Optional[dict]) -> str:
    """One muted plain-English sentence, or '' when there is no timing."""
    if not t:
        return ""
    d = t["days"]
    return f"Sellers of this model usually cut in ~{d} day{'s' if d != 1 else ''} ({t['n']} price cuts seen)."
