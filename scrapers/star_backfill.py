"""Star-date backfill: starred ads with no starred_at get one from ad_opens.

Fills empty starred_at only (never overwrites a date), deletes nothing, and is
safe to run repeatedly. ad_opens keeps one row per ad, so its last_open is the
only open time on record. It is the best stand-in for the star date.
"""
import logging

logger = logging.getLogger(__name__)


def backfill(conn=None) -> int:
    """Returns how many ads got a star date. Never raises."""
    own = False
    try:
        if conn is None:
            from scrapers.store import _conn
            conn = _conn()
            own = True
        has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ad_opens'").fetchone()
        if not has:
            return 0
        cur = conn.execute(
            "UPDATE seen SET starred_at = (SELECT MIN(o.last_open) FROM ad_opens o "
            "WHERE o.global_id = seen.global_id AND o.last_open IS NOT NULL AND o.last_open != '') "
            "WHERE COALESCE(favorite, 0) = 1 AND (starred_at IS NULL OR starred_at = '') "
            "AND EXISTS (SELECT 1 FROM ad_opens o WHERE o.global_id = seen.global_id "
            "AND o.last_open IS NOT NULL AND o.last_open != '')")
        n = cur.rowcount or 0
        conn.commit()
        if n:
            logger.info("Star-date backfill: filled %d starred ads from their first open", n)
        return n
    except Exception:
        logger.exception("Star-date backfill failed (ignored)")
        return 0
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
