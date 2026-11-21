"""Saved page: "Similar ads on Reverb dropped price within 7 days about 30% of the time (based on 12 ads)".

Show-time only: sends nothing, makes no site visits. The rates are worked out in ONE background
thread (read-only SQLite, two queries, short pauses to keep the load low) and kept in memory,
refreshed at most every 6 hours. At page load lines_for() only looks things up in that
in-memory table; if it is not ready yet nothing is shown and the page never waits.
"Similar" = same site and same maker/model key. Nothing is shown for fewer than 5 similar ads."""
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

MIN_ADS = 5
WINDOW = timedelta(days=7)
REFRESH_SECONDS = 6 * 3600
RETRY_SECONDS = 30 * 60  # after a failed build

_lock = threading.Lock()
_rates = {}          # {(site, key): (dropped, total)}
_ready = False
_built_at = 0.0      # monotonic time of the last successful build
_next_try = 0.0      # monotonic time before which no new build is started
_running = False


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _key(title):
    try:
        from scrapers.enrich import model_key
        return (model_key(title or "") or "").split("|")[0] or None
    except Exception:
        return None


def _site(source_name):
    """'Reverb — All Used' and 'Reverb — Gear Flip' are both Reverb; 'Craigslist — Austin' is
    Craigslist. Grouping by site (not by each search) gives enough ads to say something."""
    return str(source_name or "").split(" — ")[0].strip() or None


def _open_ro():
    from scrapers.store import DB_PATH
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10)


def compute_rates(conn=None, pause=0.0) -> dict:
    """Scan the stored ads once. Returns {(site, key): (dropped, total)} for every site/model.
    An ad counts as dropped if a later recorded price is lower than its first one and was
    seen within 7 days of when the ad was first seen. Only ads with price history count."""
    own = conn is None
    if own:
        conn = _open_ro()
    try:
        hist = {}
        n = 0
        for gid, at, value in conn.execute(
                "SELECT global_id, at, value FROM price_history WHERE value IS NOT NULL "
                "ORDER BY at, rowid"):
            hist.setdefault(gid, []).append((_ts(at), value))
        ads = {}
        for gid, site, title, first in conn.execute(
                "SELECT global_id, source_name, title, first_seen FROM seen"):
            site = _site(site)
            if gid not in hist or not site:
                continue
            k = _key(title)
            if k:
                ads[gid] = ((site, k), _ts(first))
            n += 1
            if pause and n % 500 == 0:
                time.sleep(pause)
        out = {}
        for gid, (sk, first) in ads.items():
            pts = hist[gid]
            first = first or pts[0][0]
            base = pts[0][1]
            dropped = any(v < base and t and first and t <= first + WINDOW for t, v in pts[1:])
            d, c = out.get(sk, (0, 0))
            out[sk] = (d + (1 if dropped else 0), c + 1)
        return out
    finally:
        if own:
            conn.close()


def _build():
    global _rates, _ready, _built_at, _next_try, _running
    try:
        res = compute_rates(pause=0.05)
        with _lock:
            _rates, _ready = res, True
            _built_at = time.monotonic()
            _next_try = _built_at + REFRESH_SECONDS
    except Exception:
        with _lock:
            _next_try = time.monotonic() + RETRY_SECONDS
    finally:
        with _lock:
            _running = False


def kick():
    """Start a background build if none is running and the table is missing or older than
    6 hours. Returns immediately."""
    global _running
    with _lock:
        if _running or time.monotonic() < _next_try:
            return
        _running = True
    try:
        threading.Thread(target=_build, name="drop-odds", daemon=True).start()
    except Exception:
        with _lock:
            _running = False


def lines_for(listings) -> dict:
    """{global_id: text}. Dict lookups only: never touches the database, never waits."""
    try:
        kick()
        with _lock:
            ready, rates = _ready, _rates
        if not ready or not rates:
            return {}
        out = {}
        for l in listings or []:
            site = _site(l.get("source_name"))
            k = _key(l.get("title"))
            if not (site and k):
                continue
            d, n = rates.get((site, k), (0, 0))
            if n >= MIN_ADS:
                out[l.get("global_id")] = (
                    f"Similar ads on {site} dropped price within 7 days "
                    f"about {round(100 * d / n)}% of the time (based on {n} ads)")
        return out
    except Exception:
        return {}
