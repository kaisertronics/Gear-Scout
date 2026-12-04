"""Show-time check: is a card's price just a zero placeholder ("$0", "0", "0.00", "USD 0")?"""
import re

_ZERO = re.compile(r"^(?:us\s*\$|usd|\$)?\s*0+(?:[.,]0+)?\s*(?:usd)?$", re.I)


def is_placeholder_price(price) -> bool:
    """True for a price that is only a numeric zero. Never raises; real prices and empties are False."""
    try:
        if isinstance(price, (int, float)) and not isinstance(price, bool):
            return price == 0
        s = str(price or "").strip()
        return bool(s) and bool(_ZERO.match(s))
    except Exception:
        return False
