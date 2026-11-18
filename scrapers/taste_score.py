"""Taste lookalike score: how much a fresh ad looks like the gear you starred.

Uses the words and makers your starred (favorited) ads share. Show-time only:
it just changes the ORDER inside each day group on Home's "New since you last
looked" strip. It never hides, adds or removes anything and never touches the
freshness rules. Read-only on the database; the star profile is cached 5 minutes."""
from __future__ import annotations

import logging
import re
import threading
import time
from typing import Callable, Iterable, Optional

_CACHE_SECS = 300
_lock = threading.Lock()
_cache: dict = {"at": 0.0, "titles": []}

_STOP = {
    "the", "and", "for", "with", "w/", "new", "used", "mint", "excellent", "great", "good", "condition",
    "free", "shipping", "ship", "obo", "trade", "sale", "selling", "pair", "set", "like", "very", "from",
    "only", "in", "of", "to", "a", "an", "or", "box", "case", "no", "yes", "cond", "rare", "nice", "works",
}


def _words(title) -> set:
    toks = re.findall(r"[a-z0-9][a-z0-9\-]*", str(title or "").lower())
    return {t for t in toks if len(t) >= 3 and t not in _STOP and not t.isdigit()}


def _brand(title, brand_of: Optional[Callable]) -> Optional[str]:
    try:
        if brand_of is None:
            from scrapers.enrich import canonical_brand as brand_of
        return brand_of(title)
    except Exception:
        return None


def score(title, star_titles: Iterable, brand_of: Optional[Callable] = None) -> int:
    """0-100: how closely this title matches words and makers shared by the starred titles.
    0 when there are no stars or nothing in common."""
    try:
        stars = [t for t in (star_titles or []) if t]
        mine = _words(title)
        if not stars or not mine:
            return 0
        n = len(stars)
        sets = [_words(t) for t in stars]
        total = 0.0
        for w in mine:
            df = sum(1 for s in sets if w in s)
            total += df / n
        total = min(total, 2.0)  # a couple of strong shared words is already a strong match
        pts = 30.0 * total
        b = _brand(title, brand_of)
        if b:
            same = sum(1 for t in stars if _brand(t, brand_of) == b)
            pts += 40.0 * min(1.0, 2.0 * same / n) if same else 0.0
        return max(0, min(100, int(round(pts))))
    except Exception:
        return 0


def star_titles() -> list:
    """Titles of starred ads, cached a few minutes."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["titles"]
    titles = _cache["titles"]
    try:
        from scrapers.store import _conn
        c = _conn()
        try:
            rows = c.execute("SELECT title FROM seen WHERE favorite = 1").fetchall()
        finally:
            c.close()
        titles = [r[0] for r in rows if r and r[0]]
    except Exception:
        logging.exception("Couldn't read starred titles for taste score")
    with _lock:
        _cache.update(at=time.time(), titles=titles)
    return titles


def tag_taste_badges(items: list, titles: Optional[list] = None, threshold: int = 80) -> list:
    """Return copies of items; those scoring >= threshold get taste_badge=True.
    Show-time only: nothing is hidden or reordered."""
    stars = star_titles() if titles is None else titles
    if not stars:
        return items
    out = []
    for x in items:
        try:
            if score(x.get("title"), stars) >= threshold:
                x = dict(x)
                x["taste_badge"] = True
        except Exception:
            logging.exception("taste badge score failed")
        out.append(x)
    return out


_keys_cache: dict = {"at": 0.0, "keys": frozenset()}


def _model_part(title) -> Optional[str]:
    try:
        from scrapers.enrich import model_key
        return (model_key(title) or "").split("|")[0] or None
    except Exception:
        return None


def starred_model_keys() -> frozenset:
    """Model keys of every starred ad (even ones no longer listed), cached 5 minutes."""
    with _lock:
        if time.time() - _keys_cache["at"] < _CACHE_SECS:
            return _keys_cache["keys"]
    keys = _keys_cache["keys"]
    try:
        keys = frozenset(k for k in (_model_part(t) for t in star_titles()) if k)
    except Exception:
        logging.exception("Couldn't build starred model keys")
    with _lock:
        _keys_cache.update(at=time.time(), keys=keys)
    return keys


def tag_starred_model(items: list, keys=None, key_of: Optional[Callable] = None) -> list:
    """Return copies of items whose model matches a model you starred before get
    starred_model=True. Ads that are themselves starred are skipped. Show-time only:
    nothing is hidden, added or reordered. Any problem -> items unchanged."""
    try:
        ks = starred_model_keys() if keys is None else keys
        if not ks:
            return items
        kf = key_of or _model_part
        out = []
        for x in items:
            try:
                if not x.get("favorite") and kf(x.get("title")) in ks:
                    x = dict(x)
                    x["starred_model"] = True
            except Exception:
                logging.exception("starred model tag failed")
            out.append(x)
        return out
    except Exception:
        return items


def taste_first(items: list, listed_fn: Callable, titles: Optional[list] = None,
                brand_of: Optional[Callable] = None) -> list:
    """Items arrive newest first. Days keep their order; inside each day the best lookalikes go
    first (stable: ties keep the existing order). No stars or any problem -> order unchanged."""
    try:
        titles = star_titles() if titles is None else titles
        if not titles:
            return list(items)
        days, order = {}, []
        for it in items:
            day = str(listed_fn(it) or "")[:10]
            if day not in days:
                days[day] = []
                order.append(day)
            days[day].append(it)
        out = []
        for day in order:
            out.extend(sorted(days[day], key=lambda l: -score(l.get("title"), titles, brand_of)))
        return out if len(out) == len(items) else list(items)
    except Exception:
        return list(items)
