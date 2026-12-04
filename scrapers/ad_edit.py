"""'Edited: was $X' note for STARRED ads whose seller changed the price or title (tag only, show-time).

Uses only saved data: no network calls, nothing sent, hidden or deleted.
- Price: the price_history table already records every price a listing has had
  (written by scrapers/store.py when a re-scrape sees a different price).
- Title: store.mark_seen keeps the saved title and remembers a different title
  from a re-scrape in the seen.edited_title column.
The starred ads' price lists are cached for 5 minutes (same idea as maybe_sold.py).
"""
import re
import time

_cache: dict = {"at": 0.0, "map": {}}


def _norm(t):
    t = re.sub(r"^\W*just listed\b", "", str(t or "").lower())  # Facebook adds/drops this teaser on its own
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def titles_differ(old, new) -> bool:
    """True when two titles differ by more than case, spacing or punctuation."""
    return bool(_norm(old)) and bool(_norm(new)) and _norm(old) != _norm(new)


def was_value(values):
    """From a price list (oldest first): the price before the latest change, or None."""
    vals = [v for v in (values or []) if v is not None]
    if len(vals) < 2 or abs(vals[-1] - vals[-2]) < 0.5:
        return None
    return vals[-2]


def _load_map(force=False):
    if not force and _cache["at"] and time.time() - _cache["at"] < 300:
        return _cache["map"]
    if not force:  # never blocks a page: built in the background ({} on a cold start)
        from scrapers import bg_cache
        return bg_cache.get("ad-edit-map", lambda: _load_map(True), 300, {})
    from scrapers.store import _conn
    series: dict = {}
    with _conn() as conn:
        for gid, value in conn.execute(
                "SELECT h.global_id, h.value FROM price_history h JOIN seen s ON s.global_id = h.global_id"
                " WHERE s.favorite = 1 AND h.value IS NOT NULL ORDER BY h.at, h.rowid"):
            series.setdefault(gid, []).append(value)
    out = {g: w for g, w in ((g, was_value(v)) for g, v in series.items()) if w is not None}
    _cache.update(at=time.time(), map=out)
    return out


def edit_note(l, force=False):
    """Short note text for a starred listing dict, or None."""
    try:
        if not l.get("favorite"):
            return None
        was = _load_map(force).get(l.get("global_id"))
        if was is not None:
            return "Edited: was ${:,.0f}".format(was)
        if titles_differ(l.get("title"), l.get("edited_title")):
            return "Edited: title changed"
        return None
    except Exception:
        return None
