"""Order Facebook region searches so regions with more starred ads go first."""
import logging
import sqlite3
from typing import Dict, Optional

logger = logging.getLogger(__name__)


def region_star_counts(db_path=None) -> Dict[str, int]:
    """Starred (favorite=1) listing counts per 'FB Marketplace...' source name."""
    if db_path is None:
        from scrapers.store import DB_PATH
        db_path = DB_PATH
    conn = sqlite3.connect(str(db_path), timeout=30)
    try:
        rows = conn.execute(
            "SELECT source_name, COUNT(*) FROM seen "
            "WHERE favorite = 1 AND source_name LIKE 'FB Marketplace%' "
            "GROUP BY source_name"
        ).fetchall()
    finally:
        conn.close()
    return {r[0]: int(r[1]) for r in rows}


def reorder_regions(fb_idx, sources, stars: Dict[str, int]):
    """Return fb_idx with only region-type items re-sorted (most stars first).

    Region items keep the slots that region items already occupied; other
    Facebook types stay exactly where they were. Nothing added or removed.
    """
    region_pos = [p for p, i in enumerate(fb_idx)
                  if sources[i].get("type") == "facebook_marketplace_region"]
    ordered = sorted((fb_idx[p] for p in region_pos),
                     key=lambda i: -stars.get(sources[i]["name"], 0))
    out = list(fb_idx)
    for p, i in zip(region_pos, ordered):
        out[p] = i
    return out
