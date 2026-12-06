"""Safe-buy plan: 5 short plain-English steps for Facebook Marketplace and
Craigslist ads over $800. Show-time text only - nothing is sent, posted or looked up."""

MIN_PRICE = 800
_SITES = ("facebook", "craigslist")
_FEE_RATE = 0.0325
_FEE_MIN = 25


def _num(price):
    if isinstance(price, bool):
        return None
    if isinstance(price, (int, float)):
        return float(price)
    try:
        return float(str(price).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def escrow_fee(price) -> int:
    """Rough escrow fee: about 3.25% of the price, at least $25."""
    p = _num(price) or 0.0
    return int(round(max(_FEE_MIN, p * _FEE_RATE)))


def plan(price, source):
    """List of 5 step strings, or None if the source is not Facebook/Craigslist
    or the price is not over $800 (or is missing)."""
    p = _num(price)
    if p is None or p <= MIN_PRICE:
        return None
    s = str(source or "").lower()
    from scrapers.ship_tag import is_facebook_source  # Facebook ads are stored as "FB Marketplace — ..."
    if not (is_facebook_source(s) or s.startswith("craigslist")):
        return None
    return [
        "Ask for a live video of the unit powering on and passing audio.",
        "Pay safely: never gift cards or Zelle to a stranger. Cash in person or PayPal Goods & Services.",
        f"Escrow would cost about ${escrow_fee(p):,} (roughly 3.25% of the price, at least $25).",
        "Meet in a public place and test it before you pay.",
        "If it ships: insured, tracked, pay only by a protected method, and ask for photos of the packing.",
    ]
