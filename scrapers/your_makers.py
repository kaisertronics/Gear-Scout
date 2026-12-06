"""Home strip "Your makers, fresh": the newest ads from the makers the owner has starred most.

A maker qualifies with 2+ starred ads (the star list comes from scrapers.taste_score.star_titles,
cached 5 minutes; the maker of a title is scrapers.enrich.canonical_brand). Ads the owner
hid or already starred are skipped. Read-only on saved data: no network calls, sends nothing,
changes no price rule. Freshness is NOT decided here: Home runs the result through the same
shared junk filter and scrapers/freshness.py as every other strip. This only narrows the
candidates to the last few days so the query stays small."""
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

MIN_STARS = 2
DAYS = 4        # candidate window only; freshness.py still has the last word
LIMIT = 8


def qualifying_makers(star_titles: list, brand_of: Optional[Callable] = None) -> dict:
    """Pure. {brand: star count} for brands with at least MIN_STARS starred ads."""
    if brand_of is None:
        from scrapers.enrich import canonical_brand as brand_of
    counts = Counter()
    for t in star_titles or []:
        try:
            b = brand_of(t)
        except Exception:
            b = None
        if b:
            counts[b] += 1
    return {b: n for b, n in counts.items() if n >= MIN_STARS}


def pick(rows: list, makers: dict, brand_of: Optional[Callable] = None, limit: int = LIMIT) -> list:
    """Pure. Ads from qualifying makers, not hidden / starred / sold, one per link.
    Makers with more stars first, then newest first."""
    if not makers:
        return []
    if brand_of is None:
        from scrapers.enrich import canonical_brand as brand_of
    out, seen = [], set()
    for r in rows or []:
        if r.get("hidden") or r.get("favorite") or r.get("sold") or r.get("duplicate"):
            continue
        url = r.get("url")
        if not url or url in seen:
            continue
        try:
            b = brand_of(r.get("title"))
        except Exception:
            b = None
        if b not in makers:
            continue
        seen.add(url)
        out.append((makers[b], str(r.get("posted_at") or r.get("first_seen") or ""), dict(r, maker=b)))
    out.sort(key=lambda x: (x[0], x[1]), reverse=True)
    # take turns between makers (most-starred first) so one maker can't fill the whole strip
    groups: dict = {}
    for _, _, r in out:
        groups.setdefault(r["maker"], []).append(r)
    mixed = []
    while any(groups.values()):
        for g in groups.values():
            if g:
                mixed.append(g.pop(0))
    return mixed[:limit]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers.enrich import exclude_match, is_not_audio, title_says_sold
    from scrapers.store import _conn
    from scrapers.taste_score import star_titles
    makers = qualifying_makers(star_titles())
    if not makers:
        return []
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=DAYS)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE first_seen >= ? AND hidden = 0 AND duplicate = 0 AND COALESCE(sold, 0) = 0"
            " AND COALESCE(pending, 0) = 0 AND favorite = 0 AND (country IS NULL OR country IN ('US', 'CA'))"
            " ORDER BY first_seen DESC LIMIT 1500", [since])]
    exclude = (cfg or {}).get("exclude_words") or []
    rows = [r for r in rows if not exclude_match(r.get("title") or "", exclude) and not is_not_audio(r.get("title") or "")
            and not title_says_sold(r.get("title") or "")]
    # a few extra so the shared junk / freshness filters can still leave up to LIMIT
    return pick(rows, makers, limit=LIMIT * 3)
