"""Stolen-photo tag (slice 1): an ad whose stored photo address is also on an OLDER ad
from a DIFFERENT seller gets a small warning tag. Stored data only; tag only (no hiding).
One query builds a photo -> [(first_seen, seller, id)] map, cached ~10 minutes.
(scrapers/deal_checks.stolen_photos is the older, undated check used by flips/mics;
this one adds the 'older ad' rule and is cheap per card.) Never raises."""
import logging
import sqlite3
import time

from scrapers.deal_checks import _PLACEHOLDER

logger = logging.getLogger(__name__)

LABEL = "photo also used by an older ad (check seller)"
MAX_ADS = 5          # a photo on more ads than this is a stock/placeholder image
TTL = 600            # seconds the map is reused

_cache = {"t": 0.0, "map": None}


def _key(url):
    u = str(url or "").strip().split("?")[0].rstrip("/")
    if not u or u.lower() in ("none", "null", "nan") or _PLACEHOLDER.search(u):
        return ""
    return u


def _norm_seller(s):
    return " ".join(str(s or "").lower().split())


def build_map(conn) -> dict:
    """{photo key: [(first_seen, seller, id), ...]} for photos on 2..MAX_ADS ads."""
    out = {}
    for gid, url, img, seller, first in conn.execute(
            "SELECT global_id, url, image_url, seller, first_seen FROM seen "
            "WHERE image_url IS NOT NULL AND image_url != ''"):
        k = _key(img)
        if k:
            out.setdefault(k, []).append((first or "", _norm_seller(seller), gid or url or ""))
    return {k: v for k, v in out.items() if 1 < len(v) <= MAX_ADS}


def get_map(db_path=None, force=False) -> dict:
    now = time.time()
    if not force and _cache["map"] is not None and now - _cache["t"] < TTL:
        return _cache["map"]
    try:
        if db_path is None:
            from scrapers.store import DB_PATH
            db_path = DB_PATH
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1)
        try:
            m = build_map(conn)
        finally:
            conn.close()
        _cache.update(t=now, map=m)
    except Exception:
        logger.exception("stolen-photo map failed")
        _cache.update(t=now, map=_cache["map"] or {})
    return _cache["map"]


def tag(listing, photo_map=None):
    """The warning text, or None. Needs this ad's seller and first-seen date and an
    older ad with a different known seller on the same photo."""
    try:
        if not isinstance(listing, dict):
            return None
        k = _key(listing.get("image_url"))
        if not k:
            return None
        m = photo_map if photo_map is not None else get_map()
        rows = m.get(k)
        if not rows:
            return None
        me = str(listing.get("global_id") or listing.get("url") or "")
        mine = None
        for first, seller, ident in rows:
            if me and ident == me:
                mine = (first, seller)
        seller = _norm_seller(listing.get("seller")) or (mine[1] if mine else "")
        first = (mine[0] if mine else "") or str(listing.get("first_seen") or "")
        if not seller or not first:
            return None
        for ofirst, oseller, ident in rows:
            if ident == me or not oseller or oseller == seller or not ofirst:
                continue
            if ofirst < first:
                return LABEL
        return None
    except Exception:
        return None
