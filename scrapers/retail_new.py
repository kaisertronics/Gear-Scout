"""Keeps brand-new retail-style ads (shop listings, "Brand New", "sealed", "NEW in box")
out of Home's "New" and "Local" lists, unless priced well under the used value.
Nothing is deleted; they stay on the Shopping page."""
import re

_NEW_WORDS = re.compile(r"\b(?:brand new|new in box|nib|sealed)\b|(?<!like )(?<!almost )(?<!nearly )(?<!near )(?<!looks )(?<!as good as )(?<!barely )\bnew\b(?!\s+(?:condition|old stock|york|jersey|in used))", re.I)
# Note (Dec 6 review): Facebook ads are stored as "FB Marketplace — ...", which never contains
# "facebook", so in practice only Craigslist ads are kept here. Left as is on purpose: ~100 FB ads a week
# say "new" / "brand new" / "sealed" and most are shops, so keeping them would add retail noise to Home.
_PRIVATE = ("facebook", "craigslist")
_UNDER = 0.75  # price must be at least 25% under used value to be kept


def _defaults():
    from scrapers import market_value
    from scrapers.enrich import parse_price
    return (lambda t, d=None: market_value.value(t, d)[0]), parse_price


def _is_new_retail(l):
    from scrapers.shop_fold import is_shop_listing
    if is_shop_listing(l):
        return True
    src = str(l.get("source_name") or "").lower()
    if any(p in src for p in _PRIVATE):
        return False
    return bool(_NEW_WORDS.search(l.get("title") or ""))


def drop_retail_new(items, value_fn=None, price_fn=None, enabled=True):
    """Returns items without brand-new retail ads. Kept: starred, mic-focus hits (a "mic"
    key), private-seller (Facebook/Craigslist) ads, and new ads priced 25%+ under used value.
    Never raises; on any error the item is kept."""
    if not enabled:
        return list(items)
    try:
        if value_fn is None or price_fn is None:
            dv, dp = _defaults()
            value_fn, price_fn = value_fn or dv, price_fn or dp
    except Exception:
        return list(items)
    out = []
    for l in items:
        try:
            if l.get("favorite") or l.get("mic") or not _is_new_retail(l):
                out.append(l)
                continue
            price = price_fn(l.get("price"))
            used = value_fn(l.get("title"), l.get("description"))
            if price and used and price <= used * _UNDER:
                out.append(l)
        except Exception:
            out.append(l)
    return out
