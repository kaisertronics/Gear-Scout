"""Starred page note: "lowest seen: $X" for a starred mic, from prices stored for the same model.

Show-time only. Reads the local database once for the whole page (one query, cached for
10 minutes), sends nothing. A note appears only when a different ad of the same model
(same brand + model key, not a lot or pair, price at least 40% of this card's ask) was
seen cheaper than this card's current price, within the last 180 days.
"""
import re
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Optional

from scrapers.enrich import is_lot, model_key, parse_price

DAYS = 180
MIN_FRACTION = 0.40
CACHE_SECONDS = 600
_PAIR_RE = re.compile(r"\b(?:pair|matched|stereo (?:pair|set)|set of \d|\d\s*x\b|x\s*\d\b|\(\s*2\s*\)|2 mics?)\b", re.I)
_cache = {}


def _is_multi(title) -> bool:
    return bool(title) and (is_lot(title) or bool(_PAIR_RE.search(title)))


def _price(v) -> Optional[float]:
    if isinstance(v, (int, float)):
        return float(v) if v > 0 else None
    p = parse_price(v)
    return p if p and p > 0 else None


def _alnum(s) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _fmt(x: float) -> str:
    return "${:,.0f}".format(x)


def notes_from_rows(cards: list, rows: list, now: Optional[datetime] = None, key_fn=model_key) -> dict:
    """cards = starred mic listing dicts (global_id, url, title, price).
    rows = stored ads (url, title, price, first_seen). Returns {global_id: "lowest seen: $X"}."""
    now = now or datetime.now()
    cutoff = now - timedelta(days=DAYS)
    wanted = {}
    for c in cards or []:
        ask = _price(c.get("price"))
        k = key_fn(c.get("title")) if ask else None
        if k and c.get("global_id") and not _is_multi(c.get("title")):
            wanted[c["global_id"]] = (k, ask, c.get("url"))
    if not wanted:
        return {}
    keys = {k for k, _, _ in wanted.values()}
    # Cheap pre-check so model_key (slow) only runs on titles that could match: the title,
    # letters and digits only, must contain the first 3 characters of some wanted model.
    heads = {_alnum(k.split(":", 1)[-1].split("|")[0])[:3] for k in keys}
    heads.discard("")
    best = {}  # model key -> [(price, url)]
    for r in rows or []:
        p = _price(r.get("price"))
        if not p:
            continue
        flat = _alnum(r.get("title"))
        if heads and not any(h in flat for h in heads):
            continue
        fs = r.get("first_seen")
        if fs:
            try:
                if datetime.fromisoformat(str(fs)[:19]) < cutoff:
                    continue
            except ValueError:
                pass
        title = r.get("title")
        if _is_multi(title):
            continue
        k = key_fn(title)
        if k in keys:
            best.setdefault(k, []).append((p, r.get("url")))
    out = {}
    for gid, (k, ask, url) in wanted.items():
        cands = [p for p, u in best.get(k, []) if u != url and p >= ask * MIN_FRACTION]
        if cands and min(cands) < ask - 0.5:
            out[gid] = "lowest seen: " + _fmt(min(cands))
    return out


def _is_mic(title) -> bool:
    try:
        from scrapers import mic_focus
        t = mic_focus.classify(title or "")
        return bool(t) and not t.get("outboard")
    except Exception:
        return False


def _load_rows(db_path: str) -> list:
    cutoff = (datetime.now() - timedelta(days=DAYS)).isoformat()
    conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
    try:
        cur = conn.execute(
            "SELECT url, title, price, first_seen FROM seen "
            "WHERE price IS NOT NULL AND price != '' AND title IS NOT NULL "
            "AND (first_seen IS NULL OR first_seen >= ?)", (cutoff,))
        return [{"url": a, "title": b, "price": c, "first_seen": d} for a, b, c, d in cur]
    finally:
        conn.close()


def rows_cached(db_path: str = "/data/seen_listings.db", max_age: float = CACHE_SECONDS) -> list:
    """The 180-day price rows (the slow database scan), kept for max_age seconds apart from the
    page notes, so starring an ad (which changes the notes) does not rescan the table (item 616).
    Same rows as _load_rows; the background warm-up refreshes them with a small max_age."""
    hit = _cache.get("rows")
    if hit and hit[0] == db_path and time.time() - hit[1] < max_age:
        return hit[2]
    rows = _load_rows(db_path)
    _cache["rows"] = (db_path, time.time(), rows)
    return rows


def build(listings: list, db_path: str = "/data/seen_listings.db") -> dict:
    """One batched pass for the whole page, cached 10 minutes. Never raises."""
    try:
        cards = [l for l in listings or [] if _is_mic(l.get("title"))]
        if not cards:
            return {}
        sig = tuple(sorted((c.get("global_id") or "", str(c.get("price"))) for c in cards))
        hit = _cache.get("v")
        if hit and hit[0] == sig and time.time() - hit[1] < CACHE_SECONDS:
            return hit[2]
        out = notes_from_rows(cards, rows_cached(db_path))
        _cache["v"] = (sig, time.time(), out)
        return out
    except Exception:
        return {}
