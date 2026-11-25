"""Dry-spell explainer (build_next 280).

If nothing has been starred for 7+ days, say in plain English whether the
number of fresh ads, their typical price, or the number of hides changed versus
the week before. Stored data only; sends nothing; never raises.
"""
import re
import statistics
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

_TTL = 600
_cache: dict = {"at": 0.0, "val": None}


def _parse(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def price_value(p) -> Optional[float]:
    """'$1,250.00' -> 1250.0; anything unreadable -> None."""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(p or ""))
    if not m:
        return None
    try:
        v = float(m.group(0).replace(",", ""))
    except ValueError:
        return None
    return v if v > 0 else None


def _dir(now_v, before_v, tol=0.10) -> str:
    """'up', 'down' or 'same' (within 10 percent)."""
    if before_v == 0 and now_v == 0:
        return "same"
    if before_v == 0:
        return "up"
    r = (now_v - before_v) / before_v
    return "up" if r > tol else "down" if r < -tol else "same"


def explain(last_star, now, fresh_now, fresh_before, hides_now, hides_before,
            price_now=None, price_before=None) -> Optional[str]:
    """Pure. last_star: ISO text of the newest star (or None). Returns None when
    there is nothing to say (starred in the last 7 days, or never starred)."""
    ls = _parse(last_star)
    if ls is None:
        return None
    days = (now - ls).days
    if days < 7:
        return None
    parts = ["No stars in %d days." % days,
             "Fresh ads: %d this week vs %d before (%s)." % (
                 fresh_now, fresh_before, _dir(fresh_now, fresh_before))]
    if price_now and price_before:
        parts.append("Typical price: $%d vs $%d (%s)." % (
            round(price_now), round(price_before), _dir(price_now, price_before)))
    parts.append("Hides: %d vs %d (%s)." % (hides_now, hides_before, _dir(hides_now, hides_before)))
    return " ".join(parts)


def _compute() -> Optional[str]:
    from scrapers.store import _conn
    now = datetime.now(timezone.utc)
    w1 = (now - timedelta(days=7)).isoformat()
    w2 = (now - timedelta(days=14)).isoformat()
    with _conn() as conn:
        row = conn.execute("SELECT MAX(starred_at) FROM seen WHERE starred_at IS NOT NULL "
                           "AND starred_at != '' AND favorite = 1").fetchone()
        last = row[0] if row else None
        if _parse(last) is None or (now - _parse(last)).days < 7:
            return None
        rows = conn.execute("SELECT first_seen, price FROM seen WHERE first_seen >= ? "
                            "AND COALESCE(duplicate, 0) = 0", (w2,)).fetchall()
        hrows = conn.execute("SELECT created FROM hidden_keys WHERE created >= ?", (w2,)).fetchall()
    cur, prev, pc, pp = 0, 0, [], []
    for fs, pr in rows:
        v = price_value(pr)
        if fs >= w1:
            cur += 1
            if v:
                pc.append(v)
        else:
            prev += 1
            if v:
                pp.append(v)
    hn = sum(1 for (c,) in hrows if c and c >= w1)
    hb = sum(1 for (c,) in hrows if c and c < w1)
    return explain(last, now, cur, prev, hn, hb,
                   statistics.median(pc) if pc else None,
                   statistics.median(pp) if pp else None)


def find() -> Optional[str]:
    """Cached 10 minutes. Never raises."""
    if time.time() - _cache["at"] < _TTL:
        return _cache["val"]
    try:
        val = _compute()
    except Exception:
        val = None
    _cache.update(at=time.time(), val=val)
    return val
