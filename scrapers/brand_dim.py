"""Brand dim: SSL, Shure and ATC cards look a little faded on Home unless the
ad is well under what that model usually sells for used (30%+ below).

Show-time only: it never hides, removes or reorders anything, never touches
mic price rules, thresholds or the freshness rules."""
from __future__ import annotations

import re
from typing import Optional

DIM_BRANDS = ("SSL", "Shure", "ATC")
EXTRA_NAMES = ("Solid State Logic",)
WELL_UNDER_PCT = 30  # 30%+ below used value keeps the card bright

_RE = re.compile(r"\b(?:" + "|".join(re.escape(b) for b in DIM_BRANDS + EXTRA_NAMES) + r")\b", re.I)


def is_dim_brand(listing) -> bool:
    text = " ".join(str(listing.get(k) or "") for k in ("brand", "title"))
    return bool(_RE.search(text))


def _price(listing) -> Optional[float]:
    p = listing.get("price")
    if isinstance(p, (int, float)):
        return float(p)
    try:
        from scrapers.enrich import parse_price
        return parse_price(p)
    except Exception:
        return None


def is_dimmed(listing, used: Optional[float] = None) -> bool:
    """True when a dim-brand card should look faded. `used` can be passed in
    (tests); otherwise it comes from scrapers.market_value."""
    try:
        if not hasattr(listing, "get") or not is_dim_brand(listing):
            return False
        price = _price(listing)
        if used is None:
            from scrapers import market_value
            used, _n = market_value.value(listing.get("title") or "", listing.get("description"))
        if price and used and price <= used * (1 - WELL_UNDER_PCT / 100.0):
            return False
        return True
    except Exception:
        return False
