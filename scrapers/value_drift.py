"""Favorites (item 469): one muted line per starred model whose used asking price moved 15%+ in 30 days.

"Neumann U87 used prices are up 18% in the last 30 days (about $2,400 now)".

Show-time only: sends nothing, makes no site visits, writes nothing. There is no stored value
history, so drift is worked out from ads already saved: the median asking price of ads first seen
in the last 30 days against the 30-60 days before, same model key (market_value._key), at least
MIN_ADS ads in each window. The one database read runs in a single background thread and the result
is kept in memory for 10 minutes; lines_for() only looks in memory and returns nothing until the
first background run is done, so the page never waits.
"""
from __future__ import annotations

import re
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone

TTL = 600
WINDOW_DAYS = 30
MIN_ADS = 4
MIN_MOVE = 0.15
MAX_MOVE = 0.5
MAX_LINES = 3

_lock = threading.Lock()
_cache = {"at": 0.0, "data": {}, "ok": False}
_busy = [False]


def _ts(v):
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def drift_from_rows(rows, now=None) -> dict:
    """rows: (title, price, first_seen) -> {model key: {"pct", "now", "recent_n", "prior_n"}}
    for models whose median moved MIN_MOVE or more. Pure; no database."""
    from scrapers.enrich import is_accessory_only, is_partial, needs_repair, parse_price
    from scrapers.market_value import _PART_WORDS, _SKIP, _key
    now = now or datetime.now(timezone.utc)
    t30, t60 = now - timedelta(days=WINDOW_DAYS), now - timedelta(days=2 * WINDOW_DAYS)
    recent: dict = {}
    prior: dict = {}
    seen_ads = set()
    for row in rows:
        title, price, first_seen = row[0], row[1], row[2]
        desc = row[3] if len(row) > 3 else None
        if not title or _SKIP.search(title) or _PART_WORDS.search(title) or is_partial(title) \
                or is_accessory_only(title) or needs_repair(title, desc):
            continue
        fs = _ts(first_seen)
        if not fs or fs < t60 or fs > now:
            continue
        v = parse_price(price)
        if not v or v < 25:
            continue
        ad = (re.sub(r"\s+", " ", title.lower()).strip(), round(v))
        if ad in seen_ads:
            continue
        seen_ads.add(ad)
        try:
            k = _key(title)
        except Exception:
            k = None
        if not k:
            continue
        (recent if fs >= t30 else prior).setdefault(k, []).append(v)
    out = {}
    def _trim(vs):  # fantasy asks (over 3x the median) would swing the median
        lim = 3 * statistics.median(vs)
        return [x for x in vs if x <= lim]

    for k, new in recent.items():
        old = prior.get(k, [])
        if len(new) < MIN_ADS or len(old) < MIN_ADS:
            continue
        new, old = _trim(new), _trim(old)
        if len(new) < MIN_ADS or len(old) < MIN_ADS:
            continue
        m_new, m_old = statistics.median(new), statistics.median(old)
        if m_old <= 0:
            continue
        pct = (m_new - m_old) / m_old
        if MIN_MOVE <= abs(pct) <= MAX_MOVE:  # beyond +-50% is a mixed-up model key, not a market move
            out[k] = {"pct": pct, "now": m_new, "recent_n": len(new), "prior_n": len(old)}
    return out


def _compute(now=None) -> dict:
    from scrapers.store import _conn
    now = now or datetime.now(timezone.utc)
    cut = (now - timedelta(days=2 * WINDOW_DAYS)).isoformat()
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT title, price, first_seen, description FROM seen WHERE first_seen >= ? AND price IS NOT NULL"
            " AND duplicate = 0 AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND COALESCE(description, '') NOT LIKE 'Auction%'", (cut,)).fetchall()
    finally:
        conn.close()
    return drift_from_rows(rows, now)


def _refresh():
    try:
        data = _compute()
        with _lock:
            _cache.update(at=time.time(), data=data, ok=True)
    except Exception:
        import logging
        logging.exception("value drift refresh")
        with _lock:
            _cache["at"] = time.time()  # don't retry in a tight loop
    finally:
        _busy[0] = False


def _kick():
    with _lock:
        if _busy[0]:
            return
        _busy[0] = True
    threading.Thread(target=_refresh, name="value-drift", daemon=True).start()


def _cached() -> dict:
    """Memory only. Starts a background refresh when the copy is older than TTL."""
    if time.time() - _cache["at"] >= TTL:  # "at" is also set after a failed run, so no retry loop
        _kick()
    return _cache["data"] if _cache["ok"] else {}


def _money(v) -> str:
    return "${:,.0f}".format(round(v / 10.0) * 10 if v >= 1000 else round(v))


def lines_for(favs, drift=None) -> list:
    """Up to MAX_LINES plain-English lines, biggest moves first, one per starred model."""
    try:
        from scrapers.market_value import _key
        drift = _cached() if drift is None else drift
        if not drift:
            return []
        best = {}
        for l in favs or []:
            title = (l or {}).get("title")
            k = _key(title) if title else None
            if k and k in drift and k not in best:
                best[k] = title
        ranked = sorted(best, key=lambda k: -abs(drift[k]["pct"]))[:MAX_LINES]
        lines = []
        for k in ranked:
            d = drift[k]
            parts = k.split(":")
            name = " ".join([parts[0].replace("-", " ").title()] + [p.upper() if re.search(r"\d", p) else p.title()
                                                                  for p in parts[1:]]).strip()
            word = "up" if d["pct"] > 0 else "down"
            lines.append("%s used prices are %s %d%% in the last 30 days (about %s now)"
                         % (name, word, round(abs(d["pct"]) * 100), _money(d["now"])))
        return lines
    except Exception:
        return []
