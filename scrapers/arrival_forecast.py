"""How often ads from a maker turn up: the median days between ads priced under
$1,300 (by the date Gear Scout first saw each one), and how long since the last.
Stored data only: no network calls, sends nothing, changes no rule."""
from __future__ import annotations

import statistics
import time
from datetime import datetime, timezone
from typing import Optional

MAX_PRICE = 1300
MIN_ADS = 4
_TTL = 3600
_cache: dict = {"at": 0.0, "val": None}


def _when(s) -> Optional[datetime]:
    if isinstance(s, datetime):
        return s if s.tzinfo else s.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def forecast(ads, now: Optional[datetime] = None) -> Optional[dict]:
    """Pure. ads = list of (first_seen, price). Only ads with a real price under
    $1,300 count. Returns None if fewer than 4 qualify, else
    {"every_days": median gap in days, "last_seen_days": whole days since the newest, "n": count, "text": plain line}."""
    now = _when(now) if now else datetime.now(timezone.utc)
    times = []
    for item in ads or []:
        try:
            fs, price = item
            p = float(price)
        except (TypeError, ValueError):
            continue
        t = _when(fs)
        if t is None or not (0 < p < MAX_PRICE):
            continue
        times.append(t)
    if len(times) < MIN_ADS:
        return None
    times.sort()
    gaps = [(b - a).total_seconds() / 86400 for a, b in zip(times, times[1:])]
    every = statistics.median(gaps)
    last = max(0, (now - times[-1]).days)
    n_every = max(1, round(every))
    ago = "today" if last == 0 else ("1 day ago" if last == 1 else f"{last} days ago")
    text = (f"usually every {n_every} day{'' if n_every == 1 else 's'}, last seen {ago}")
    return {"every_days": round(every, 1), "last_seen_days": last, "n": len(times), "text": text}


def for_brands(brands) -> dict:
    """{brand: forecast dict} for the given brand names, from the saved listings
    (one cheap query, cached for an hour). Brands with too few ads are left out."""
    key = tuple(sorted(brands or []))
    v = _cache["val"]
    if v is not None and v[0] == key and time.time() - _cache["at"] < _TTL:
        return v[1]
    from scrapers.enrich import canonical_brand, parse_price
    from scrapers.store import _conn
    groups: dict = {b: [] for b in key}
    with _conn() as conn:
        for title, price, fs in conn.execute(
                "SELECT title, price, first_seen FROM seen WHERE title IS NOT NULL AND first_seen IS NOT NULL"):
            b = canonical_brand(title)
            if b in groups:
                groups[b].append((fs, parse_price(price)))
    out = {}
    for b, rows in groups.items():
        f = forecast(rows)
        if f:
            out[b] = f
    _cache.update(at=time.time(), val=(key, out))
    return out
