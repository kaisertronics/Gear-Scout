"""Show-time filter for Home's "New since you last looked" strip: drop ads whose
delivered price is far above what the model goes for used. Fails open: any
missing number keeps the ad. Never touches stored data or freshness."""
import logging

MIN_DELIVERED = 2000   # only ads delivered over this many dollars
MIN_COMPS = 3          # used value must rest on this many sales / listings
OVER_RATIO = 1.6       # delivered price at least 60% over the used value


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("$", "").replace(",", "").replace("~", "").strip())
    except (TypeError, ValueError):
        return None


def _used_total(l):
    """(used value matching the ad's total price, comps behind it) or (None, 0)."""
    from scrapers import market_value
    from scrapers.shipping_check import used_for_total
    used, n = market_value.value(l.get("title"), l.get("description"))
    if not used or not n:
        return None, 0
    price = _num(l.get("price"))
    return used_for_total(l.get("title"), l.get("description"), price, used), n


def too_far_over(l, used_fn=None) -> bool:
    """True when this one ad should leave the New strip. used_fn(l) -> (used_total, n)
    is injectable for tests."""
    try:
        if not isinstance(l, dict) or l.get("favorite") or l.get("is_auction") \
                or str(l.get("description") or "").startswith("Auction"):
            return False
        price = _num(l.get("price"))
        if not price or price <= 0:
            return False
        ship = _num(l.get("shipping"))
        delivered = price + (ship if ship and ship > 0 else 0)
        if delivered <= MIN_DELIVERED:
            return False
        used, n = (used_fn or _used_total)(l)
        used = _num(used)
        if not used or used <= 0 or not n or n < MIN_COMPS:
            return False
        return delivered >= used * OVER_RATIO
    except Exception:
        return False


def drop_far_over_comp(items, used_fn=None):
    """items minus ads delivered $2,000+ and 60%+ over a used value backed by 3+ comps."""
    try:
        out = [l for l in items if not too_far_over(l, used_fn)]
        if len(out) != len(items):
            logging.info("Home: New strip dropped %d far-over-comp ads", len(items) - len(out))
        return out
    except Exception:
        logging.exception("new_overpriced failed")
        return items
