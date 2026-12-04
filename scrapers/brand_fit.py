"""Brand fit: brands you star more than you hide get a small "Good fit" mark
on cards, and rank first inside the Home "New since you last looked" strip.

Show-time only: it never hides or removes anything and never touches the
freshness rules. Read-only on the database; the score table is cached 10 minutes."""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Iterable, Optional

MIN_STARS = 2     # at least this many starred ads of the brand (real evidence)
MIN_NET = 2       # and stars minus hides at least this
_CACHE_SECS = 600

_lock = threading.Lock()
_cache: dict = {"at": 0.0, "scores": {}}


def compute_scores(rows: Iterable[tuple], brand_of: Callable[[Optional[str]], Optional[str]]) -> dict[str, int]:
    """rows are (title, favorite, hidden). Returns {brand: net} for brands with
    clearly positive fit (enough stars and net score)."""
    stars: dict[str, int] = {}
    hides: dict[str, int] = {}
    for title, fav, hid in rows:
        b = brand_of(title)
        if not b:
            continue
        if fav:
            stars[b] = stars.get(b, 0) + 1
        if hid and not fav:
            hides[b] = hides.get(b, 0) + 1
    out = {}
    for b, s in stars.items():
        net = s - hides.get(b, 0)
        if s >= MIN_STARS and net >= MIN_NET:
            out[b] = net
    return out


def brand_scores() -> dict[str, int]:
    """{good-fit brand: net score}, cached 10 minutes. Never blocks a page: the first use after
    a restart builds in the background ({} meanwhile, so no "Good fit" mark yet)."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["scores"]
    from scrapers import bg_cache
    return bg_cache.get("brand-fit-scores", brand_scores_blocking, _CACHE_SECS, {})


def brand_scores_blocking() -> dict[str, int]:
    """The full build, waiting for it. For background threads / warmers."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["scores"]
    scores = _cache["scores"]
    try:
        from scrapers.enrich import canonical_brand
        from scrapers.store import _conn
        c = _conn()
        try:
            rows = c.execute("SELECT title, favorite, hidden FROM seen WHERE favorite = 1 OR hidden = 1").fetchall()
        finally:
            c.close()
        scores = compute_scores(rows, canonical_brand)
    except Exception:
        logging.exception("Couldn't compute brand fit")
    with _lock:
        _cache.update(at=time.time(), scores=scores)
    return scores


def fit_score(listing, scores: Optional[dict] = None, brand_of: Optional[Callable] = None) -> int:
    """Net fit score for this ad's brand (0 when not a good-fit brand)."""
    try:
        scores = brand_scores() if scores is None else scores
        if not scores or not hasattr(listing, "get"):
            return 0
        if brand_of is None:
            from scrapers.enrich import canonical_brand as brand_of
        return scores.get(brand_of(listing.get("title")), 0)
    except Exception:
        return 0


def fit_label(listing, scores: Optional[dict] = None, brand_of: Optional[Callable] = None) -> Optional[str]:
    """'Good fit' text for a card, or None."""
    return "Good fit" if fit_score(listing, scores, brand_of) > 0 else None


def best_fit_first(items: list, scores: Optional[dict] = None, brand_of: Optional[Callable] = None) -> list:
    """Stable sort, best-fit brands first; otherwise keeps the existing order.
    Never drops or adds anything."""
    scores = brand_scores() if scores is None else scores
    if not scores:
        return list(items)
    return sorted(items, key=lambda l: -fit_score(l, scores, brand_of))
