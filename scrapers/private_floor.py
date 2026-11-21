"""Private-seller price floor for the model page: the lowest asking price among the model's
fresh, still-listed ads that look like they come from a private person (not a shop/dealer),
skipping pairs and lots. Pure: works on ad dicts already read from the stored `seen` table
(the model page's own fresh-ad query). No network, no DB, no changes to freshness rules."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _is_shop(ad: dict) -> bool:
    try:
        from scrapers.midband_sellers import is_shop
        return bool(is_shop(ad))
    except Exception:
        return True  # when unsure, don't call it private


def _is_multi(title) -> bool:
    try:
        from scrapers.pair_up import _is_multi as m
        return bool(m(title))
    except Exception:
        return True  # when unsure, skip (pairs/lots would look cheap)


def _where(ad: dict) -> str:
    return str(ad.get("source_name") or "").strip()


def floor(ads: list):
    """ads: dicts with title, price/amount, url, source_name, posted_at/first_seen (already fresh,
    unsold, not hidden). Returns {amount, seller_type, source, date, url, title, n} or None."""
    try:
        best = None
        n = 0
        for a in ads or []:
            if not isinstance(a, dict) or not a.get("url"):
                continue
            amt = a.get("amount")
            if amt is None:
                from scrapers.enrich import parse_price
                amt = parse_price(a.get("price"))
            if not amt or amt <= 0:
                continue
            if _is_shop(a) or _is_multi(a.get("title")):
                continue
            n += 1
            if best is None or amt < best["amount"]:
                best = {"amount": float(amt), "seller_type": "private seller", "source": _where(a),
                        "date": str(a.get("posted_at") or a.get("first_seen") or "")[:10],
                        "url": a["url"], "title": a.get("title") or ""}
        if best:
            best["n"] = n
        return best
    except Exception:
        logger.exception("private floor failed")
        return None
