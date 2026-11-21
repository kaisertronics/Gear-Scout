"""Saved page: "Another Genelec 8030 from a different seller: $450 (link)" under a starred studio
monitor or audio interface, so the owner can look for a matching second unit.

Show-time only: sends nothing, makes no site visits. Everything is worked out from ads already
stored, in ONE background thread (read-only SQLite, one query, short pauses) and kept in memory,
refreshed at most every 3 hours. At page load note_for()/notes_for() only look in that in-memory
table; if it is not ready yet nothing is shown and the page never waits.

A second unit must be: the same model key (scrapers/enrich.model_key), from another seller,
not a pair or a lot of several items, and pass scrapers/freshness.why_stale unchanged
(not sold, pending or hidden; posted recently; seen live in the last 24 hours)."""
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

REFRESH_SECONDS = 3 * 3600
RETRY_SECONDS = 30 * 60
CANDIDATE_DAYS = 10  # cheap pre-filter only; the freshness rule decides

_lock = threading.Lock()
_notes = {}          # {starred global_id: {"title", "price", "url", "source"}}
_ready = False
_next_try = 0.0
_running = False

_MONITOR = re.compile(
    r"\b(?:atc|adam(?:\s+audio)?|genelec|focal|yamaha\s+hs\d|krk|neumann\s+kh|kh\s?\d{2,3}|dynaudio|"
    r"pmc|barefoot|eve\s+audio|ynaudio|jbl\s+(?:lsr|305|308|306)|mackie\s+hr|presonus\s+eris|"
    r"studio\s+monitors?|nearfield|near-field|powered\s+monitors?|active\s+monitors?)\b", re.I)
_INTERFACE = re.compile(
    r"\b(?:rme|apollo|antelope|audio\s+interface|interface|babyface|fireface|ufx|motu|"
    r"apogee|focusrite|clarett|scarlett|volt|topping|lynx|prism|orion|zen\s+(?:go|q|studio)|"
    r"universal\s+audio|ua\s+(?:apollo|volt)|audient|id\d{1,2})\b", re.I)


def kind(title):
    """'monitor', 'interface' or None for an ad title."""
    t = title or ""
    if _MONITOR.search(t) and not re.search(r"\binterface\b", t, re.I):
        return "monitor"
    if _INTERFACE.search(t):
        return "interface"
    return None


def _ts(v):
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _who(r):
    return (r.get("seller") or "").strip().lower() or (r.get("location") or "").split(" @")[0].strip().lower()


def _different_seller(a, b):
    wa, wb = _who(a), _who(b)
    if wa and wb:
        return wa != wb
    return (a.get("source_name") or "") != (b.get("source_name") or "")


def _is_multi(title):
    try:
        from scrapers.home_new_filter import default_pair_pred
        from scrapers.mixed_lot import lot_of_several, mixed_lot
        return bool(default_pair_pred(title) or lot_of_several(title) or mixed_lot(title))
    except Exception:
        return True  # when unsure, don't pair up


def _key(title):
    try:
        from scrapers.enrich import model_key
        return model_key(title or "") or None
    except Exception:
        return None


def _price(p):
    try:
        from scrapers.enrich import parse_price
        v = parse_price(p)
        return v if v and v > 0 else None
    except Exception:
        return None


_COLS = ("global_id", "source_name", "title", "url", "price", "seller", "location", "first_seen",
         "posted_at", "last_seen", "confirmed_live_at", "sold", "pending", "hidden", "description", "favorite")


def compute(conn, now=None, relist_first=None, pause=0.0) -> dict:
    """{starred global_id: {title, price, url, source}} for starred monitors/interfaces that have
    a matching unit from another seller among fresh saved ads. Read-only."""
    from scrapers.freshness import why_stale
    now = now or datetime.now(timezone.utc)
    relist_first = {} if relist_first is None else relist_first
    since = (now - timedelta(days=CANDIDATE_DAYS)).isoformat()
    sql = (f"SELECT {', '.join(_COLS)} FROM seen WHERE title IS NOT NULL AND url IS NOT NULL "
           "AND (favorite = 1 OR (COALESCE(hidden,0) = 0 AND COALESCE(sold,0) = 0 AND COALESCE(pending,0) = 0 "
           "AND COALESCE(duplicate,0) = 0 AND first_seen >= ?))")
    stars, pool = [], {}
    n = 0
    for rec in conn.execute(sql, (since,)):
        r = dict(zip(_COLS, rec))
        n += 1
        if pause and n % 300 == 0:
            time.sleep(pause)
        k = kind(r["title"])
        if not k:
            continue
        if r.get("favorite"):
            stars.append(r)
        key = _key(r["title"])
        if not key or _is_multi(r["title"]):
            continue
        r["_key"] = key
        pool.setdefault(key, []).append(r)
    out = {}
    for s in stars:
        key = _key(s["title"])
        if not key or _is_multi(s["title"]):
            continue
        best = None
        for c in pool.get(key, ()):
            if c["global_id"] == s["global_id"] or c["url"] == s["url"]:
                continue
            if not _different_seller(s, c):
                continue
            if why_stale(c, now, False, relist_first, telex=False):
                continue
            p = _price(c.get("price"))
            if p is None:
                continue
            if best is None or p < best[0]:
                best = (p, c)
        if best:
            p, c = best
            out[s["global_id"]] = {"title": c["title"], "price": p, "url": c["url"],
                                   "source": str(c.get("source_name") or "").split(" — ")[0]}
    return out


def _build():
    global _notes, _ready, _next_try, _running
    try:
        from scrapers import freshness
        from scrapers.store import DB_PATH
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10)
        try:
            first = freshness._first_seen_by_sig()
            res = compute(conn, relist_first=first, pause=0.02)
        finally:
            conn.close()
        with _lock:
            _notes, _ready = res, True
            _next_try = time.monotonic() + REFRESH_SECONDS
    except Exception:
        with _lock:
            _next_try = time.monotonic() + RETRY_SECONDS
    finally:
        with _lock:
            _running = False


def kick():
    global _running
    with _lock:
        if _running or time.monotonic() < _next_try:
            return
        _running = True
    try:
        threading.Thread(target=_build, name="pair-up", daemon=True).start()
    except Exception:
        with _lock:
            _running = False


def lines_for(listings) -> dict:
    """{global_id: {text, url}} for starred ads. Dict lookups only; never waits."""
    try:
        kick()
        with _lock:
            ready, notes = _ready, _notes
        if not ready or not notes:
            return {}
        out = {}
        for l in listings or []:
            n = notes.get(l.get("global_id"))
            if n:
                out[l.get("global_id")] = {
                    "text": f"Another {n['title'][:60]} from a different seller: ${n['price']:,.0f}"
                            + (f" on {n['source']}" if n["source"] else ""),
                    "url": n["url"]}
        return out
    except Exception:
        return {}
