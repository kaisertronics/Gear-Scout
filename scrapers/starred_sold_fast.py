"""Starred ads that sold fast (item 466): one muted line on Favorites.

Counts starred ads marked sold within 3 days of being starred, by site. Stored data only:
read-only query, no network, no writes, never raises.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

WINDOW_DAYS = 3
_SITES = (("Facebook", r"^(?:FB\b|Facebook)"), ("Reverb", r"^Reverb"), ("eBay", r"^eBay"),
          ("Craigslist", r"^Craigslist"), ("OfferUp", r"^OfferUp"), ("Kijiji", r"^Kijiji"))


def _ts(v) -> Optional[datetime]:
    if not v:
        return None
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except Exception:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _site(source_name) -> str:
    s = (source_name or "").strip()
    for name, pat in _SITES:
        if re.match(pat, s, re.I):
            return name
    return re.split(r"\s+[—–-]\s+", s, maxsplit=1)[0].strip() or "Other"


def compute(conn) -> Optional[dict]:
    """{"total": n, "by_site": {site: n}} or None when there are no such cases."""
    try:
        rows = conn.execute(
            "SELECT source_name, starred_at, sold_at FROM seen"
            " WHERE COALESCE(favorite, 0) = 1 AND COALESCE(sold, 0) = 1"
            " AND starred_at IS NOT NULL AND sold_at IS NOT NULL").fetchall()
        by_site: dict = {}
        for r in rows:
            a, b = _ts(r[1]), _ts(r[2])
            if not a or not b:
                continue
            gap = (b - a).total_seconds() / 86400.0
            if 0 <= gap <= WINDOW_DAYS:
                s = _site(r[0])
                by_site[s] = by_site.get(s, 0) + 1
        total = sum(by_site.values())
        return {"total": total, "by_site": by_site} if total >= 1 else None
    except Exception:
        return None


def line(conn) -> str:
    try:
        d = compute(conn)
        if not d:
            return ""
        parts = [f"{s} {n}" for s, n in sorted(d["by_site"].items(), key=lambda kv: (-kv[1], kv[0]))]
        n = d["total"]
        return (f"{n} of your starred ads sold within {WINDOW_DAYS} days of you starring "
                f"{'it' if n == 1 else 'them'} ({', '.join(parts)}).")
    except Exception:
        return ""
