"""Gone-fast report (build_next 326): ads you starred or opened that later sold or disappeared,
and how many hours passed between Gear Scout first finding them and the sold mark. Grouped by
site. Read-only report from saved data: no network calls, sends and posts nothing."""
import sqlite3
import statistics
from datetime import datetime, timedelta, timezone
from typing import Optional

NO_DATA_NOTE = ("Nothing yet. When an ad you starred or opened sells or disappears, "
                "the site it came from will show up here.")


def _parse(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _hours_text(h: float) -> str:
    if h < 48:
        n = max(1, round(h))
        return "about %d hour%s" % (n, "" if n == 1 else "s")
    return "about %.1f days" % (h / 24)


def summarize(rows: list, examples: int = 3) -> dict:
    """Pure. rows: dicts with source_name, title, url, first_seen, sold_at (ISO text).
    Returns {"ok", "note", "total", "sources": [{"name", "count", "median_hours",
    "median_text", "examples": [{"title", "url", "hours"}]}]}, fastest-median first."""
    groups: dict = {}
    for r in rows or []:
        found = _parse(r.get("first_seen"))
        sold = _parse(r.get("sold_at"))
        if not found or not sold:
            continue
        hours = (sold - found).total_seconds() / 3600
        if hours < 0:
            continue
        groups.setdefault(r.get("source_name") or "Unknown site", []).append(
            (hours, r.get("title") or "(no title)", r.get("url") or ""))
    sources = []
    for name, items in groups.items():
        items.sort()
        med = statistics.median(h for h, _, _ in items)
        sources.append({
            "name": name, "count": len(items), "median_hours": round(med, 1),
            "median_text": _hours_text(med),
            "examples": [{"title": t[:90], "url": u, "hours": round(h, 1)} for h, t, u in items[:examples]],
        })
    sources.sort(key=lambda s: (s["median_hours"], -s["count"], s["name"]))
    total = sum(s["count"] for s in sources)
    if not total:
        return {"ok": False, "note": NO_DATA_NOTE, "total": 0, "sources": []}
    return {"ok": True, "note": "", "total": total, "sources": sources}


def find(days: int = 30, limit: int = 1000, db_path: Optional[str] = None) -> dict:
    """Sold ads (sold_at in the last `days` days) that you starred or opened. Never raises."""
    val = summarize([])
    try:
        if db_path:
            conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True)
        else:
            from scrapers.store import _conn
            conn = _conn()
        with conn:
            conn.row_factory = sqlite3.Row
            cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
            if "sold_at" in cols:
                touched = []
                if "starred_at" in cols:
                    touched.append("s.starred_at IS NOT NULL")
                if "favorite" in cols:
                    touched.append("COALESCE(s.favorite, 0) = 1")
                if "ad_opens" in tables:
                    touched.append("s.global_id IN (SELECT global_id FROM ad_opens)")
                if touched:
                    rows = conn.execute(
                        "SELECT s.source_name, s.title, s.url, s.first_seen, s.sold_at FROM seen s "
                        "WHERE s.sold = 1 AND s.sold_at >= ? AND (" + " OR ".join(touched) + ") "
                        "ORDER BY s.sold_at DESC LIMIT ?", (cutoff, limit)).fetchall()
                    val = summarize([dict(r) for r in rows])
        if db_path:
            conn.close()
    except Exception:
        pass
    return val
