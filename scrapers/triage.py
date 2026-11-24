"""Quick look (/triage): one newest fresh ad at a time.

Stored data only (the local database): no network calls. Every ad goes through
scrapers/freshness.keep (never loosened) and the caller's shared junk filter."""
from __future__ import annotations

import logging
from typing import Callable, Optional

_BATCH = 300


def _load(limit: int = _BATCH) -> list:
    from scrapers.store import _conn
    import sqlite3
    c = _conn()
    try:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND sold = 0 AND favorite = 0 "
            "ORDER BY first_seen DESC LIMIT ?", (limit,))]
    finally:
        c.close()


def next_ad(skip_ids=None, filter_fn: Optional[Callable] = None) -> Optional[dict]:
    """The newest fresh, unhidden, unstarred, unsold ad not in skip_ids, or None.
    filter_fn(items) is the shared junk filter. Never raises."""
    try:
        skip = {s for s in (skip_ids or []) if s}
        rows = [r for r in _load() if r.get("global_id") not in skip]
        if not rows:
            return None
        from scrapers import freshness
        rows = freshness.keep(rows)  # the normal freshness rule, unchanged
        if filter_fn:
            rows = filter_fn(rows)
        rows = [r for r in rows if r.get("global_id") not in skip]
        rows.sort(key=lambda r: r.get("first_seen") or "", reverse=True)
        return rows[0] if rows else None
    except Exception:
        logging.exception("Quick look failed")
        return None
