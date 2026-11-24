"""Cheaper-equivalent finder, slice 1 (/starred-new).

For a starred model with no fresh ad under its used value, name ONE sibling model from the
lineage ladder that does have a fresh ad in budget. Stored data only, show-time only: no
network calls, no price rules changed, sends nothing. "Fresh" is whatever scrapers/freshness.py
says (the caller passes ads that already went through it).
"""
import logging
from typing import Callable, Optional

log = logging.getLogger(__name__)

BUDGET_LO = 500
BUDGET_HI = 2000


def find_siblings(starred: list, ads: list, ladder_fn: Callable, value_fn: Callable,
                  limit: int = 3) -> list:
    """Pure function.
    starred: [{"key": model key, "title": str}] (one per starred model)
    ads: fresh, still-for-sale ads [{"key","title","url","price": float}]
    ladder_fn(key) -> lineage_ladder.ladder() result or None
    value_fn(key) -> used value in dollars or None
    Returns [{"model": starred title, "sibling": name, "title","url","price","value"}]."""
    by_key = {}
    for a in ads or []:
        k, p = a.get("key"), a.get("price")
        if k and isinstance(p, (int, float)) and p > 0:
            by_key.setdefault(k, []).append(a)
    out, done = [], set()
    for s in starred or []:
        key = s.get("key")
        if not key or key in done:
            continue
        done.add(key)
        val = value_fn(key)
        if not val:
            continue  # without a used value we can't say "no ad under it"
        if any(a["price"] < val for a in by_key.get(key, [])):
            continue  # this model already has a fresh ad under its value
        lad = ladder_fn(key)
        if not lad:
            continue
        best = None
        for row in lad.get("rows") or []:
            if row.get("key") == key or row.get("current"):
                continue
            sv = row.get("value")
            for a in by_key.get(row.get("key"), []):
                if not (BUDGET_LO <= a["price"] <= BUDGET_HI):
                    continue
                under = bool(sv and a["price"] < sv)
                rank = (0 if under else 1, a["price"])
                if best is None or rank < best[0]:
                    best = (rank, row, a, sv)
        if best:
            _, row, a, sv = best
            out.append({"model": s.get("title") or key, "sibling": row.get("name") or row.get("key"),
                        "title": a.get("title"), "url": a.get("url"), "price": a["price"],
                        "value": sv})
        if len(out) >= limit:
            break
    return out


def for_starred(starred_titles, junk_filter: Optional[Callable] = None, limit: int = 3) -> list:
    """Show-time wrapper: reads stored ads only. Never raises (returns [])."""
    try:
        import sqlite3
        from scrapers import freshness, lineage_ladder, market_value as mv
        from scrapers.enrich import parse_price
        from scrapers.store import _conn
        starred, seen = [], set()
        for t in starred_titles or []:
            k = mv._key(t) if t else None
            if k and k not in seen and not mv.skip_listing(t):
                seen.add(k)
                starred.append({"key": k, "title": t})
        fam = {m for _, members in lineage_ladder.FAMILIES for m, _n in members}
        starred = [s for s in starred if s["key"] in fam]
        if not starred:
            return []
        c = _conn()
        try:
            c.row_factory = sqlite3.Row
            rows = [dict(r) for r in c.execute(
                "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
                "AND duplicate = 0 AND sold = 0 ORDER BY first_seen DESC LIMIT 3000")]
        finally:
            c.close()
        rows = freshness.keep(rows)  # the normal freshness rule, unchanged
        if junk_filter:
            rows = junk_filter(rows)
        ads = []
        for r in rows:
            t = r.get("title") or ""
            k = mv._key(t) if t else None
            if k in fam and not mv.skip_listing(t):
                ads.append({"key": k, "title": t, "url": r.get("url"), "price": parse_price(r.get("price"))})
        idx = mv.index()

        def _val(k):
            v, n = idx.get(k, (None, 0))
            return v if v and n >= mv.MIN_N else None
        return find_siblings(starred, ads, lambda k: lineage_ladder.ladder(k, _val), _val, limit)
    except Exception:
        log.exception("cheaper sibling")
        return []
