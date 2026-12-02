"""Show-time filter for Home's "Check these" strip (mic ads with no solid used value, a price
too good to be true, or a warning sign): drop cards that are far outside the usual budget or
that ask well over their own used value, since "check this deal" makes no sense for them.
Starred ads and auctions stay. Fails open. Never touches stored data or freshness."""
import logging

MAX_ASK = 5000      # asks over this many dollars leave the strip
OVER_RATIO = 1.2    # asking 20%+ over the used value shown on the card


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("$", "").replace(",", "").replace("~", "").strip())
    except (TypeError, ValueError):
        return None


def too_pricey(l) -> bool:
    """True when this one card should leave the Check strip."""
    try:
        if not isinstance(l, dict) or l.get("favorite") or l.get("is_auction") \
                or str(l.get("description") or "").startswith("Auction"):
            return False
        m = l.get("mic") if isinstance(l.get("mic"), dict) else {}
        ask = _num(l.get("price"))
        if not ask or ask <= 0:
            ask = _num(m.get("delivered"))
        if not ask or ask <= 0:
            return False
        if ask > MAX_ASK:
            return True
        ref = _num(m.get("used")) or _num(m.get("ref"))
        delivered = _num(m.get("delivered")) or ask
        if ref and ref > 0 and max(ask, delivered) >= ref * OVER_RATIO:
            return True
        return False
    except Exception:
        return False


def drop_pricey(items):
    """items minus cards asking over $5,000 or 20%+ over their used value."""
    try:
        out = [l for l in items if not too_pricey(l)]
        if len(out) != len(items):
            logging.info("Home: Check strip dropped %d over-budget ads", len(items) - len(out))
        return out
    except Exception:
        logging.exception("check_strip_cap failed")
        return items
