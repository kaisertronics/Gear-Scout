"""Sold or removed saved ads (item 316). Starred ads that dropped off the page get a
small panel showing the saved copy (item 313). Stored data only: no network, nothing
sent, nothing changed. build() never raises."""
import logging

MAX_ITEMS = 12


def _g(row, key):
    try:
        v = row[key]
    except Exception:
        return None
    return None if v in (None, "") else v


def _photo(v):
    if v is None:
        return None
    return str(v).split("|")[0].split("\n")[0].strip() or None


def build(all_favs, kept):
    """Dropped ads (all_favs minus kept), up to 12, as dicts for the template."""
    try:
        kept_ids = set()
        kept_urls = set()
        for k in (kept or []):
            if _g(k, "global_id"):
                kept_ids.add(_g(k, "global_id"))
            if _g(k, "url"):
                kept_urls.add(_g(k, "url"))
        out = []
        snap_get = None
        try:
            from scrapers.star_snapshot import get_snapshot as snap_get
        except Exception:
            snap_get = None
        for row in (all_favs or []):
            if len(out) >= MAX_ITEMS:
                break
            try:
                gid, url = _g(row, "global_id"), _g(row, "url")
                if (gid and gid in kept_ids) or (url and url in kept_urls):
                    continue
                snap = None
                if snap_get and url:
                    try:
                        snap = snap_get(url)
                    except Exception:
                        snap = None
                snap = snap or {}

                def pick(*keys):
                    for src in (snap, row):
                        for key in keys:
                            v = _g(src, key)
                            if v is not None:
                                return v
                    return None

                out.append({
                    "title": str(pick("title") or "Saved ad"),
                    "price": pick("price"),
                    "source": pick("source", "source_name"),
                    "image_url": _photo(pick("image_url")),
                    "url": url or _g(snap, "url"),
                    "global_id": gid or _g(snap, "global_id"),
                    "label": "sold or removed",
                })
            except Exception:
                logging.getLogger(__name__).exception("sold snapshot row")
        return out
    except Exception:
        logging.getLogger(__name__).exception("sold snapshots")
        return []
