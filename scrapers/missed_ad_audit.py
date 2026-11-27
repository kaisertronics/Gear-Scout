"""Missed-ad audit, slice 1 (build_next 322): ads you starred or opened that Gear Scout had
first found 12+ hours EARLIER than the moment you acted on them. Grouped by site, so a slow
site stands out. Read-only report from saved data: no network calls, sends and posts nothing.

Note: Gear Scout saves only the LAST time you opened an ad, so for opened-only ads the delay
can read a little long; starred ads use the saved star time."""
import sqlite3
import statistics
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

MIN_DELAY_HOURS = 12.0
_TTL = 1800
NO_DATA_NOTE = ("Nothing to report yet. When you star or open an ad that Gear Scout found "
                "12 or more hours earlier, the site it came from will show up here.")


def _parse(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def summarize(rows: list, min_hours: float = MIN_DELAY_HOURS, examples: int = 3) -> dict:
    """Pure. rows: dicts with source_name, title, url, first_seen, and starred_at and/or
    opened_at (ISO text). The earlier of the two action times is used.
    Returns {"ok", "note", "total", "sources": [{"name", "count", "median_hours",
    "median_text", "examples": [{"title", "url", "hours"}]}]} slowest-median first."""
    groups: dict = {}
    for r in rows or []:
        found = _parse(r.get("first_seen"))
        acts = [a for a in (_parse(r.get("starred_at")), _parse(r.get("opened_at"))) if a]
        if not found or not acts:
            continue
        hours = (min(acts) - found).total_seconds() / 3600
        if hours < min_hours:
            continue
        groups.setdefault(r.get("source_name") or "Unknown site", []).append(
            (hours, r.get("title") or "(no title)", r.get("url") or ""))
    sources = []
    for name, items in groups.items():
        items.sort(reverse=True)
        med = statistics.median(h for h, _, _ in items)
        sources.append({
            "name": name, "count": len(items), "median_hours": round(med, 1),
            "median_text": _hours_text(med),
            "examples": [{"title": t[:90], "url": u, "hours": round(h, 1)} for h, t, u in items[:examples]],
        })
    sources.sort(key=lambda s: (-s["median_hours"], -s["count"], s["name"]))
    total = sum(s["count"] for s in sources)
    if not total:
        return {"ok": False, "note": NO_DATA_NOTE, "total": 0, "sources": []}
    return {"ok": True, "note": "", "total": total, "sources": sources}


def _hours_text(h: float) -> str:
    if h < 48:
        return "about %d hours" % round(h)
    return "about %.1f days" % (h / 24)


def find(days: int = 30, limit: int = 400, db_path: Optional[str] = None) -> dict:
    """Reads at most `limit` recently starred/opened ads from the last `days` days. Never raises."""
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
            rows = {}
            if "starred_at" in cols:
                for r in conn.execute(
                        "SELECT global_id, source_name, title, url, first_seen, starred_at FROM seen "
                        "WHERE starred_at >= ? ORDER BY starred_at DESC LIMIT ?", (cutoff, limit)):
                    rows[r["global_id"]] = dict(r)
            if "ad_opens" in tables:
                for r in conn.execute(
                        "SELECT s.global_id, s.source_name, s.title, s.url, s.first_seen, o.last_open AS opened_at "
                        "FROM ad_opens o JOIN seen s ON s.global_id = o.global_id "
                        "WHERE o.last_open >= ? ORDER BY o.last_open DESC LIMIT ?", (cutoff, limit)):
                    rows.setdefault(r["global_id"], dict(r))["opened_at"] = r["opened_at"]
            val = summarize(list(rows.values()))
        if db_path:
            conn.close()
    except Exception:
        pass
    return val


_cache: dict = {"at": 0.0, "val": summarize([])}


def cached_report() -> dict:
    if time.time() - _cache["at"] < _TTL:
        return _cache["val"]
    _cache.update(at=time.time(), val=find())
    return _cache["val"]
