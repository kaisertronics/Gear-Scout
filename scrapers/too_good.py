"""Too good to be true (item 403): a hit 70%+ under its used value needs a
second sign it is real, or its card shows a small "check first" label.

Second signs: a confirmed sold price for the model (market_value record_sale
data), a seller tag, or a photo check that matched the title.

Show-time only: never hides, removes or reorders anything, never touches price
rules, thresholds, config or the freshness rules."""
from __future__ import annotations

from typing import Optional

TOO_GOOD_PCT = 70
LABEL = "⚠ check first — too good to be true"
TIP = ("This is 70%+ under its used value, and nothing else backs it up yet "
       "(no confirmed sold price, seller tag or matching photo check). Make sure it is real before you pay.")


def _pct(listing) -> Optional[float]:
    comp = listing.get("comp") or {}
    ctx = listing.get("price_ctx") or {}
    for v in (comp.get("pct"), ctx.get("pct_under") if ctx.get("deal") else None):
        try:
            if v is not None:
                return float(v)
        except (TypeError, ValueError):
            pass
    return None


def _sold_n(listing) -> int:
    try:
        from scrapers import market_value
        return int(market_value.value_support(listing.get("title"))["sold_n"] or 0)
    except Exception:
        return 0


def needs_check(listing, sold_n: Optional[int] = None) -> bool:
    """True when the listing is 70%+ under used value with no second sign."""
    try:
        if not hasattr(listing, "get"):
            return False
        pct = _pct(listing)
        if pct is None or pct < TOO_GOOD_PCT:
            return False
        if listing.get("seller_tag") or listing.get("tags"):
            return False
        photo = listing.get("photo") or {}
        if photo.get("matches") == "yes" and not photo.get("stock"):
            return False
        if (sold_n if sold_n is not None else _sold_n(listing)) >= 1:
            return False
        return True
    except Exception:
        return False


def label(listing, sold_n: Optional[int] = None) -> Optional[str]:
    return LABEL if needs_check(listing, sold_n) else None
