"""Dead-gear count (build_next 286).

How many parts-only / not-working ads (by title, same rule Home uses) were first
seen in the last 7 days, so were kept off Home. Stored data only; no network;
sends nothing; changes no filters or config; never raises.
"""
from datetime import datetime, timedelta, timezone


def _empty() -> dict:
    return {"total": 0, "days": 7, "sources": [], "examples": []}


def dead_gear(conn, now=None, days: int = 7, examples: int = 5) -> dict:
    """Pure (reads only). {"total", "days", "sources": [{source, count}], "examples": [{title, source, price}]}."""
    out = _empty()
    out["days"] = days
    try:
        from scrapers.home_new_filter import is_dead_title
        now = now or datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        rows = conn.execute(
            "SELECT title, source_name, price FROM seen WHERE first_seen >= ? "
            "ORDER BY first_seen DESC", (since,)).fetchall()
        by_src: dict = {}
        total = 0
        ex = []
        for title, src, price in rows:
            if not title or not is_dead_title(title):
                continue
            total += 1
            s = src or "Unknown"
            by_src[s] = by_src.get(s, 0) + 1
            if len(ex) < examples:
                ex.append({"title": str(title)[:90], "source": s, "price": price or ""})
        out["total"] = total
        out["sources"] = [{"source": k, "count": v} for k, v in
                          sorted(by_src.items(), key=lambda kv: (-kv[1], kv[0]))]
        out["examples"] = ex
        return out
    except Exception:
        return _empty()


def find():
    """The count from the real database, or None on any error (card hides)."""
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            return dead_gear(conn)
        finally:
            conn.close()
    except Exception:
        return None
