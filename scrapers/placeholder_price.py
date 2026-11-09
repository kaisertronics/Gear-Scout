"""Show-time only: a $1-$5 ask on a model that usually sells for $200+ is a
placeholder ("message me"), not a real price. Home shows "price not listed, ask"
instead of the number, and keeps these ads out of "% under" and Smokin' hot deals.
Nothing is changed in scraping, freshness or stored data."""
from typing import Callable, Optional

PLACEHOLDER_MIN = 1.0
PLACEHOLDER_MAX = 5.0
MIN_USED_VALUE = 200.0
LABEL = "price not listed, ask"

# Card fields that show a price or a "% under" figure.
_PRICE_FIELDS = ("comp", "price_ctx", "offer", "steal_check", "previous_price", "spark", "bundle", "resale", "ship_warn")


def is_placeholder(title: Optional[str], price, value_fn: Optional[Callable] = None) -> bool:
    from scrapers.enrich import parse_price
    p = parse_price(str(price)) if price else None
    if p is None or not (PLACEHOLDER_MIN <= p <= PLACEHOLDER_MAX):
        return False
    try:
        if value_fn is None:
            from scrapers import market_value
            value_fn = market_value.value
        used = value_fn(title or "")[0]
    except Exception:
        return False
    return bool(used and used >= MIN_USED_VALUE)


def mask(l: dict, value_fn: Optional[Callable] = None) -> dict:
    """The same ad, or (for a placeholder price) a copy shown as 'ask' with no % under."""
    if not isinstance(l, dict) or not l.get("title") or not is_placeholder(l.get("title"), l.get("price"), value_fn):
        return l
    c = dict(l)
    c["price"] = None
    c["price_ask"] = LABEL
    c["is_deal"] = False
    for f in _PRICE_FIELDS:
        if f in c:
            c[f] = None
    return c
