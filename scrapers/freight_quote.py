"""Rough landed cost for a far-away big console ("delivered about $X, freight about $Y").

Show-time only: a small stored rate table, no network, no paid API. Pure function; never raises.
The numbers are a ballpark for palletized LTL freight, not a real quote.
"""
import re
from typing import Optional

MIN_MILES = 300

# (upper distance in miles, dollars per pound)
RATE_BANDS = [(700, 0.45), (1500, 0.60), (2500, 0.75), (10**9, 0.90)]
CRATE_FEE = 75      # pallet / crating for anything over 150 lb
MIN_FREIGHT = 150

_BIG_NAMES = re.compile(
    r"\b(ssl\s*(?:4\d{3}|6\d{3}|9\d{3}|[jk]\s*series)|neve\s*(?:80\d{2}|8\d{2}|vr|v3|5\d{2,3})|api\s*(?:legacy|vision|1608)|"
    r"studer|harrison|trident\s*(?:80|a-?range|series)|euphonia|amek|focusrite\s*red\s*console|"
    r"toft\s*atb|audient\s*asp8024|midas\s*(?:xl|heritage|pro)|digico|avid\s*(?:s6|venue)|euphonix)\b", re.I)
_CH = re.compile(r"\b(\d{2})\s*[- ]?(?:ch|chan|channel|channels|input|inputs)\b", re.I)
_FREE_SHIP = re.compile(r"\b(free\s+(?:shipping|freight|delivery)|ships?\s+free|shipping\s+(?:is\s+)?(?:included|free)|"
                        r"includes?\s+(?:shipping|freight)|delivered\s+free)\b", re.I)


def _weight_lbs(title: str):
    chans = [int(m.group(1)) for m in _CH.finditer(title) if 8 <= int(m.group(1)) <= 96]
    n = max(chans) if chans else 0
    if _BIG_NAMES.search(title) or n > 32:
        return 500
    if n and n <= 16:
        return 100
    return 250


def _rate(miles: float) -> float:
    for top, r in RATE_BANDS:
        if miles < top:
            return r
    return RATE_BANDS[-1][1]


def quote(title, description, price, distance) -> Optional[dict]:
    """Return {'freight': int, 'delivered': int, 'lbs': int, 'text': str} or None."""
    try:
        if isinstance(distance, bool) or not isinstance(distance, (int, float)) or distance < MIN_MILES:
            return None
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
            return None
        title = title or ""
        if _FREE_SHIP.search("%s %s" % (title, description or "")):
            return None
        lbs = _weight_lbs(title)
        freight = lbs * _rate(distance) + (CRATE_FEE if lbs > 150 else 0)
        freight = int(round(max(freight, MIN_FREIGHT) / 10.0) * 10)
        delivered = int(round(price + freight))
        text = "\U0001F69A delivered ≈ ${:,} (rough freight ~${:,})".format(delivered, freight)
        return {"freight": freight, "delivered": delivered, "lbs": lbs, "text": text}
    except Exception:
        return None
