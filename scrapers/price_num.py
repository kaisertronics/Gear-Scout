"""Turn saved-ad price text ("$1,200", "1200.00 USD") into numbers.

Read-only helpers; they never raise.
"""
import re

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")


def parse_price(text):
    """Return the price as a float, or None if there isn't one.

    A range like "$1,200 - $1,400" returns the LOW end (1200.0).
    Empty, None, "Free", zero or garbage returns None.
    """
    try:
        if text is None:
            return None
        if isinstance(text, bool):
            return None
        if isinstance(text, (int, float)):
            v = float(text)
            return v if v > 0 else None
        m = _NUM.search(str(text))
        if not m:
            return None
        v = float(m.group(0).replace(",", ""))
        return v if v > 0 else None
    except Exception:
        return None


def price_range(prices):
    """Given price texts or numbers, return (low, high, count) of the ones
    that have a usable price, or None if there are none."""
    try:
        vals = [v for v in (parse_price(p) for p in (prices or [])) if v]
        if not vals:
            return None
        return (min(vals), max(vals), len(vals))
    except Exception:
        return None
