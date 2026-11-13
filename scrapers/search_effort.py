"""Read-only "Search effort" report for /health: for each Telex term, how many stored ads it
matched in the last DAYS days versus how many you starred and how many you hid. A term with lots
of hits and no stars is probably too loose. It only suggests; it never changes a search, the
config or any data.

There is no stored link from a listing to the Telex term that found it (telex_state keeps only
term / searched_at / found / new per term, and seen has no term column), so, like
term_hit_rate.py and non_audio_report.py, the term behind an ad is worked out by matching the
ad's title against the Wanted matchers (wanted.match)."""
import logging
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)
DAYS = 30
FLAG_MIN_HITS = 50       # this many hits and no stars = "lots of hits, you never starred one"
MAX_ROWS = 3000          # newest ads only: matching every title against every term is slow
LIMIT = 25
CACHE_SECONDS = 6 * 3600
FLAG_NOTE = "lots of hits, you never starred one - maybe loosen or drop"

_cache: dict = {"at": 0.0, "rows": [], "running": False}


def build(rows, match_fn, flag_min=FLAG_MIN_HITS, limit=LIMIT) -> list[dict]:
    """Pure. rows: listing dicts (title, favorite, hidden...). match_fn(row) -> list of Telex
    terms the ad matches. Returns [{term, hits, stars, hides, note}], flagged terms first, then
    most hits. Never raises on a bad row."""
    stats: dict[str, list[int]] = {}
    for r in rows or []:
        try:
            terms = match_fn(r) or []
        except Exception:
            continue
        star = 1 if r.get("favorite") else 0
        hide = 1 if r.get("hidden") else 0
        for t in set(terms):
            s = stats.setdefault(t, [0, 0, 0])
            s[0] += 1
            s[1] += star
            s[2] += hide
    out = [{"term": t, "hits": h, "stars": st, "hides": hd,
            "note": FLAG_NOTE if h >= flag_min and st == 0 else ""}
           for t, (h, st, hd) in stats.items()]
    out.sort(key=lambda e: (not e["note"], -e["hits"], e["term"]))
    return out[:limit]


def build_report(cfg: dict) -> list[dict]:
    """Reads the database (read-only) for the last DAYS days. [] on any error."""
    try:
        from scrapers import wanted
        from scrapers.store import DB_PATH
        ms = wanted.matchers(cfg)
        since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
        try:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute(
                "SELECT title, price, source_name, favorite, hidden FROM seen "
                "WHERE first_seen > ? AND url IS NOT NULL AND COALESCE(duplicate, 0) = 0 "
                "ORDER BY first_seen DESC LIMIT ?", (since, MAX_ROWS))]
        finally:
            conn.close()
        return build(rows, lambda r: wanted.match(r.get("title"), r.get("price"), ms, r.get("source_name")))
    except Exception:
        logger.debug("search_effort: report failed", exc_info=True)
        return []


def cached_report(cfg: dict) -> list[dict]:
    """What the Health page shows. Never blocks: the (slow) report is built in a background
    thread at most every CACHE_SECONDS; until it's ready, nothing shows."""
    if not _cache["running"] and time.time() - _cache["at"] > CACHE_SECONDS:
        _cache["running"] = True

        def work():
            try:
                _cache["rows"] = build_report(cfg)
            except Exception:
                pass
            finally:
                _cache["at"] = time.time()
                _cache["running"] = False
        threading.Thread(target=work, daemon=True, name="search-effort").start()
    return list(_cache["rows"])
