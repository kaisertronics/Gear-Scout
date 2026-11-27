"""Hide-pattern learner, slice 1: words and sellers that show up in many ads
you hid but almost never in ads you starred. Suggestions only; read-only.
Nothing is hidden, no settings are written."""
from __future__ import annotations

import logging
import re
import threading
import time

MIN_HIDDEN = 5      # must appear in at least this many hidden ads
MAX_STARRED = 1     # and in at most this many starred ads
MAX_SHOWN = 12
_CACHE_SECS = 3600
_STOP = frozenset("""a an and the for with of in on at to from by or new used mint
excellent great good condition like very free shipping ship shipped obo offer offers
only w w/ no not is it as this that you your pair set lot one two item sale sold
pro audio studio gear black white silver red blue rack inch free local pickup
works working tested original box case power cable cables used. brand vintage
rare nice clean great shape stock open look looks excellent. just listed
compressor compressors limiter equalizer preamp preamps pre-amp microphone microphones condenser
dynamic ribbon speaker speakers monitor monitors interface mixer console amplifier amp module
channel channels series stereo mono tube vintage recording""".split())

_lock = threading.Lock()
_cache: dict = {"at": 0.0, "data": {"words": [], "sellers": []}}


def _words(title: str) -> set:
    out = set()
    for w in re.findall(r"[a-z0-9][a-z0-9'+-]*", (title or "").lower()):
        w = w.strip("'-+")
        if len(w) < 4 or w in _STOP or w.isdigit():
            continue
        out.add(w)
    return out


def _compute() -> dict:
    from scrapers.store import _conn
    hw: dict = {}
    sw: dict = {}
    hs: dict = {}
    ss: dict = {}
    c = _conn()
    try:
        rows = c.execute(
            "SELECT title, seller, source_name, hidden, favorite FROM seen "
            "WHERE hidden = 1 OR favorite = 1").fetchall()
    finally:
        c.close()
    for title, seller, src, hidden, fav in rows:
        words = _words(title)
        key = (str(src or ""), str(seller or "").strip())
        if hidden:
            for w in words:
                hw[w] = hw.get(w, 0) + 1
            if key[1]:
                hs[key] = hs.get(key, 0) + 1
        if fav:
            for w in words:
                sw[w] = sw.get(w, 0) + 1
            if key[1]:
                ss[key] = ss.get(key, 0) + 1
    words = sorted(((w, n, sw.get(w, 0)) for w, n in hw.items()
                    if n >= MIN_HIDDEN and sw.get(w, 0) <= MAX_STARRED),
                   key=lambda x: (-x[1], x[0]))[:MAX_SHOWN]
    sellers = sorted(((k, n, ss.get(k, 0)) for k, n in hs.items()
                      if n >= MIN_HIDDEN and ss.get(k, 0) <= MAX_STARRED),
                     key=lambda x: (-x[1], x[0]))[:MAX_SHOWN]
    return {
        "words": [{"word": w, "hidden": n, "starred": s} for w, n, s in words],
        "sellers": [{"source": k[0], "seller": k[1], "hidden": n, "starred": s}
                    for k, n, s in sellers],
    }


def candidate_words(title: str, n: int = 2) -> list:
    """Up to n words from this title that show up in more ads you hid than ads
    you starred (best first). Empty if none stand out. Read-only."""
    words = _words(title)
    if not words:
        return []
    try:
        from scrapers.store import _conn
        hw: dict = {}
        sw: dict = {}
        c = _conn()
        try:
            rows = c.execute(
                "SELECT title, hidden, favorite FROM seen "
                "WHERE hidden = 1 OR favorite = 1").fetchall()
        finally:
            c.close()
        for t, hidden, fav in rows:
            for w in _words(t) & words:
                if hidden:
                    hw[w] = hw.get(w, 0) + 1
                if fav:
                    sw[w] = sw.get(w, 0) + 1
    except Exception:
        logging.exception("Couldn't pick hide words")
        return []
    ranked = sorted(((w, n_h) for w, n_h in hw.items() if n_h > sw.get(w, 0)),
                    key=lambda x: (-x[1], x[0]))
    return [w for w, _ in ranked if len(w) <= 30][:n]


def suggestions() -> dict:
    """{'words': [...], 'sellers': [...]}, cached an hour; empty on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        data = _compute()
    except Exception:
        logging.exception("Couldn't learn hide patterns")
        data = {"words": [], "sellers": []}
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data


_top_lock = threading.Lock()
_top_cache: dict = {"at": 0.0, "limit": None, "data": []}


def _compute_top(limit: int) -> list:
    from scrapers.store import _conn
    hw: dict = {}
    sw: dict = {}
    c = _conn()
    try:
        rows = c.execute(
            "SELECT title, hidden, favorite FROM seen "
            "WHERE hidden = 1 OR favorite = 1").fetchall()
    finally:
        c.close()
    for title, hidden, fav in rows:
        words = _words(title)  # a set: each word counts once per ad
        if hidden:
            for w in words:
                hw[w] = hw.get(w, 0) + 1
        if fav:
            for w in words:
                sw[w] = sw.get(w, 0) + 1
    ranked = sorted(((w, n) for w, n in hw.items() if n >= 3),
                    key=lambda x: (-x[1], x[0]))[:limit]
    return [{"word": w, "hidden": n, "starred": sw.get(w, 0)} for w, n in ranked]


def top_hidden_words(limit: int = 15) -> list:
    """Most common title words in ads you hid (in at least 3 of them), with how
    many starred ads also have the word. Cached an hour; [] on any error."""
    with _top_lock:
        if _top_cache["limit"] == limit and time.time() - _top_cache["at"] < _CACHE_SECS:
            return _top_cache["data"]
    try:
        data = _compute_top(limit)
    except Exception:
        logging.exception("Couldn't count hidden-ad words")
        return []
    with _top_lock:
        _top_cache.update(at=time.time(), limit=limit, data=data)
    return data


def preview_counts(conn, words, source: str = "", seller: str = "", days: int = 30) -> dict:
    """Read-only dry run for the 'Hide more like this?' buttons: how many ads
    seen in the last `days` days each word (or the seller) would have hidden,
    and how many of those are starred. Never raises; failures give zeros.
    Words are matched with the same rule the real hide list uses."""
    words = [str(w) for w in (words or []) if str(w).strip()]
    out = {"word_counts": {w: {"total": 0, "starred": 0} for w in words},
           "seller_count": {"total": 0, "starred": 0}}
    try:
        from datetime import datetime, timedelta, timezone
        from scrapers.enrich import exclude_match
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        if words:
            rows = conn.execute(
                "SELECT title, favorite FROM seen WHERE first_seen >= ?", (cutoff,)).fetchall()
            for title, fav in rows:
                for w in words:
                    try:
                        hit = exclude_match(title, [w])
                    except Exception:
                        hit = False
                    if hit:
                        c = out["word_counts"][w]
                        c["total"] += 1
                        if fav:
                            c["starred"] += 1
        if seller and source:
            r = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(CASE WHEN favorite = 1 THEN 1 ELSE 0 END), 0) "
                "FROM seen WHERE first_seen >= ? AND source_name = ? AND seller = ?",
                (cutoff, source, seller)).fetchone()
            out["seller_count"] = {"total": int(r[0] or 0), "starred": int(r[1] or 0)}
    except Exception:
        logging.exception("Couldn't build hide dry run")
    return out
