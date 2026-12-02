"""Show-time sanity cap for Home's "Smokin' hot deals" (item 421).

A hot deal is dropped when its model's fair-price range is absurdly wide (top more
than 3x the bottom, so the "used value" is not trustworthy), or when the ask is over
$2,500 and the card carries a "May be sold" tag. Only ever removes cards. Sends nothing."""
from typing import Callable, Optional

WIDE_RATIO = 3.0
BIG_ASK = 2500


def _ask(l) -> Optional[float]:
    try:
        v = l.get("price")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
        return float(str(v).replace(",", "").replace("$", "").split()[0])
    except Exception:
        return None


def keep(l, bounds: Callable, sold: Callable) -> bool:
    """bounds(title) -> (lo, hi, n) or None; sold(listing) -> bool. Errors keep the card."""
    try:
        b = bounds(l.get("title"))
        if b and b[0] and b[0] > 0 and b[1] > WIDE_RATIO * b[0]:
            return False
        ask = _ask(l)
        if ask and ask > BIG_ASK and sold(l):
            return False
    except Exception:
        pass
    return True


def filter_strip(items: list) -> list:
    from scrapers import market_value
    from scrapers.maybe_sold import maybe_sold
    return [l for l in items if keep(l, market_value._fair_bounds, maybe_sold)]
