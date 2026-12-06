"""
Push roll-up report (build_next 515), read-only: "if we had sent one hourly top-3 summary push instead
of the individual pushes". Uses only the stored push_log table, last 24 hours. Changes nothing about
sending. The push log keeps no deal score, so the top 3 of each hour are the 3 most recent pushes.
"""
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)


def _load_rows(since_iso: str):
    from scrapers import push_log
    conn = push_log._conn()
    try:
        push_log._ensure(conn)
        return conn.execute(
            "SELECT sent_at, title FROM push_log WHERE sent_at >= ? ORDER BY sent_at DESC LIMIT 2000",
            (since_iso,)).fetchall()
    finally:
        conn.close()


def build(hours: int = 24, rows=None, now=None) -> dict:
    """Plain dict: {"hours": [{"hour", "sent", "top": [titles]}], "sent": N, "rollups": M, "empty": bool}.
    `rows` (list of (sent_at_iso, title), newest first) can be passed in for tests."""
    now = now or datetime.now(timezone.utc)
    out = {"hours": [], "sent": 0, "rollups": 0, "empty": True}
    try:
        if rows is None:
            rows = _load_rows((now - timedelta(hours=hours)).isoformat())
        cutoff = now - timedelta(hours=hours)
        buckets: dict = {}
        for sent_at, title in sorted(rows, key=lambda r: r[0] or "", reverse=True):
            try:
                d = datetime.fromisoformat(sent_at)
            except (TypeError, ValueError):
                continue
            d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
            if d < cutoff:
                continue
            buckets.setdefault(d.replace(minute=0, second=0, microsecond=0), []).append(title or "(no title)")
        for h in sorted(buckets, reverse=True):
            titles = buckets[h]
            try:  # the owner reads Los Angeles time, not UTC
                from scrapers.timefmt import local_time
                label = local_time(h.isoformat())
            except Exception:
                label = h.isoformat()[5:16].replace("T", " ") + " UTC"
            out["hours"].append({"hour": h.isoformat(), "label": label, "sent": len(titles), "top": titles[:3]})
        out["sent"] = sum(b["sent"] for b in out["hours"])
        out["rollups"] = len(out["hours"])
        out["empty"] = out["sent"] == 0
    except Exception as e:
        logger.debug("push rollup failed: %s", e)
    return out
