"""
"Same item sold before at $X": a Reverb ad whose main photo is the photo of an
ad we already recorded as SOLD (confirmed_sales). Show-time tag only, stored
data only, no network. Never hides or reorders anything.
"""
import logging
import re

from scrapers.deal_checks import _PLACEHOLDER, _MAX_SELLERS, _img_key

logger = logging.getLogger(__name__)


def _is_reverb(r) -> bool:
    return bool(re.search(r"reverb", f"{r.get('source_name') or ''} {r.get('url') or ''}", re.I))


def _chunks(seq, n=400):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def sold_photo_match(conn, rows) -> dict:
    """{url: sold price} for Reverb rows whose photo matches a different, sold ad.
    Never raises."""
    try:
        mine: dict = {}  # image key -> set of this page's urls
        for r in rows:
            img = _img_key(r.get("image_url"))
            if r.get("url") and img and _is_reverb(r) and not _PLACEHOLDER.search(img):
                mine.setdefault(img, set()).add(r["url"])
        if not mine:
            return {}
        # one pass over sold ads that have a photo (small table)
        sold: dict = {}  # image key -> list of (sold_url, price, at)
        for url, price, at, img in conn.execute(
                "SELECT c.url, c.price, c.at, s.image_url FROM confirmed_sales c"
                " JOIN seen s ON s.url = c.url"
                " WHERE s.image_url IS NOT NULL AND s.image_url != ''"):
            k = _img_key(img)
            if k in mine and not _PLACEHOLDER.search(k) and price:
                sold.setdefault(k, []).append((url, price, at))
        if not sold:
            return {}
        # stock photos: the picture sits on too many different sellers' ads
        keys = list(sold)
        owners: dict = {}
        for chunk in _chunks(keys, 100):
            cond = " OR ".join("instr(image_url, ?) = 1" for _ in chunk)
            for img, seller, src, url in conn.execute(
                    "SELECT image_url, seller, source_name, url FROM seen"
                    f" WHERE duplicate = 0 AND ({cond})", chunk):
                k = _img_key(img)
                if k in sold:
                    who = (seller or "").strip().lower() or f"{(src or '').lower()}|{url}"
                    owners.setdefault(k, set()).add(who)
        out: dict = {}
        for k, urls in mine.items():
            if k not in sold or len(owners.get(k, ())) > _MAX_SELLERS:
                continue
            for u in urls:
                cands = [(at or "", p) for su, p, at in sold[k] if su != u]
                if cands:
                    out[u] = max(cands)[1]  # most recent sale
        return out
    except Exception:
        logger.exception("Sold-photo match failed")
        return {}
