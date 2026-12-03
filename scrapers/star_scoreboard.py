"""Star scoreboard (item 435): one muted line on Favorites about how saved ads usually end.

Show-time only. Reads the saved-ad rows already loaded; no network, no database writes.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from statistics import median
from typing import Optional

MIN_SAMPLES = 3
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
    return re.split(r"\s+[—–-]\s+", s, maxsplit=1)[0].strip()


def _is_gone(r: dict, now: datetime) -> bool:
    if r.get("sold") or r.get("pending"):
        return True
    try:
        from scrapers import freshness
        return bool(freshness.why_unbrowsable(r, now))
    except Exception:
        return False


def _days(n: float) -> str:
    n = max(1, int(round(n)))
    return f"{n} day" + ("" if n == 1 else "s")


def site_medians(all_favs, now=None) -> dict:
    """{site: median days from first seen to sold}, only sites with >= MIN_SAMPLES recent sales."""
    try:
        now = now or datetime.now(timezone.utc)
        by_site: dict = {}
        for r in (all_favs or []):
            if not isinstance(r, dict) or not r.get("sold"):
                continue
            a, b = _ts(r.get("first_seen")), _ts(r.get("sold_at"))
            if not a or not b or b < a or (now - b).days > 45:
                continue
            by_site.setdefault(_site(r.get("source_name")), []).append((b - a).total_seconds() / 86400.0)
        return {s: median(v) for s, v in by_site.items() if s and len(v) >= MIN_SAMPLES}
    except Exception:
        return {}


def act_by_note(fav, medians, now=None) -> str:
    """Muted line for a live starred ad; '' if gone, no median for its site, or no usable date."""
    try:
        if not isinstance(fav, dict) or not medians:
            return ""
        now = now or datetime.now(timezone.utc)
        if _is_gone(fav, now):
            return ""
        m = medians.get(_site(fav.get("source_name")))
        start = _ts(fav.get("first_seen")) or _ts(fav.get("starred_at"))
        if not m or not start or start > now:
            return ""
        day = int((now - start).total_seconds() // 86400) + 1
        return f"Ads from this site usually sell in ~{_days(m)}; yours is day {day}."
    except Exception:
        return ""


def line(all_favs, now=None) -> str:
    try:
        favs = [r for r in (all_favs or []) if isinstance(r, dict)]
        if not favs:
            return ""
        now = now or datetime.now(timezone.utc)
        gone = [r for r in favs if _is_gone(r, now)]
        if not gone:
            return ""
        out = f"Of your {len(favs)} saved ads, {len(gone)} {'has' if len(gone) == 1 else 'have'} sold or vanished"
        by_site: dict = {}
        all_days = []
        for r in gone:
            if not r.get("sold"):
                continue
            a, b = _ts(r.get("first_seen")), _ts(r.get("sold_at"))
            if not a or not b or b < a or (now - b).days > 45:
                continue  # only recent sales: old stars were seen long before they sold
            d = (b - a).total_seconds() / 86400.0
            all_days.append(d)
            by_site.setdefault(_site(r.get("source_name")), []).append(d)
        if len(all_days) >= MIN_SAMPLES:
            out += f"; the ones marked sold went in about {_days(median(all_days))} after first seen (middle value)"
        out += "."
        live = [r for r in favs if r not in gone]
        counts: dict = {}
        for r in live:
            s = _site(r.get("source_name"))
            if s and len(by_site.get(s, [])) >= MIN_SAMPLES:
                counts[s] = counts.get(s, 0) + 1
        if counts:
            top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            out += f" Ads from {top} usually sell within ~{_days(median(by_site[top]))}, so decide early."
        return out
    except Exception:
        return ""
