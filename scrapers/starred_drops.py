"""Reverb price drops on the owner's most-starred makers, for the 8 AM email.

Stored data only (the local database): no network calls. The makers come from the
starred ads (same helper as starred_arrivals); the ads are Reverb listings whose
price dropped recently and that are still for sale."""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from html import escape

logger = logging.getLogger(__name__)


def drops(cfg: dict, hours: int = 36, cap: int = 5, skip_urls=()) -> list[dict]:
    """Biggest % drop first. Never raises past the caller's try/except."""
    from scrapers.enrich import is_accessory_only, is_not_audio
    from scrapers.price_drops import _dollars, drop_text
    from scrapers.starred_arrivals import _brand, top_brands
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    c = _conn()
    try:
        c.row_factory = sqlite3.Row
        stars = [r[0] for r in c.execute("SELECT title FROM seen WHERE favorite = 1") if r[0]]
        names = {b for b, _ in top_brands(stars)}
        if not names:
            return []
        found = [dict(r) for r in c.execute(
            "SELECT * FROM seen WHERE source_name LIKE '%Reverb%' AND url IS NOT NULL AND url != '' "
            "AND previous_price IS NOT NULL AND price_dropped_at >= ? AND hidden = 0 AND duplicate = 0 "
            "AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 "
            "ORDER BY price_dropped_at DESC LIMIT 400", (cut,))]
    finally:
        c.close()
    skip, out = set(skip_urls), []
    for r in found:
        title = r.get("title") or ""
        if r["url"] in skip or _brand(title) not in names or is_accessory_only(title) or is_not_audio(title):
            continue
        txt = drop_text(r.get("price"), r.get("previous_price"))
        if not txt:
            continue
        old, new = _dollars(r["previous_price"]), _dollars(r["price"])
        r["drop_text"] = txt
        r["_pct"] = (old - new) / old
        out.append(r)
        skip.add(r["url"])
    from scrapers import freshness
    out = freshness.keep(out, live_only=True)  # a cut on an older ad is news, but only if still listed
    out.sort(key=lambda r: -r["_pct"])
    return out[:cap]


def html_block(rows, dash_url: str = "") -> str:
    """A small email section, or '' when there is nothing to show."""
    if not rows:
        return ""
    lines = ""
    for r in rows:
        lines += (f'<div style="padding:4px 0;font-size:14px"><a href="{escape(str(r["url"]))}" '
                  f'style="color:#1e3a5f;font-weight:700;text-decoration:none">{escape(str(r.get("title") or "")[:90])}</a> '
                  f'<span style="color:#166534;font-weight:700">{escape(str(r.get("price") or ""))}</span> '
                  f'<span style="color:#64748b;text-decoration:line-through">{escape(str(r.get("previous_price") or ""))}</span> '
                  f'<span style="color:#b45309">{escape(r.get("drop_text") or "")}</span></div>')
    return ('<div style="padding:12px 0 4px"><div style="font-size:15px;font-weight:700;color:#1e3a5f">'
            'Starred makers dropped</div>' + lines + '</div>')
