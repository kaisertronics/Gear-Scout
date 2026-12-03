"""Is an ad clearly asking too much for that gear? Used to trim the Fresh page.

Only says yes when sure. Ads for several things, parts, unclear per-piece prices,
and gear whose used value is only an estimate (or so far from the ask that it's
probably a different item) are never called overpriced. Show-time only: nothing
is deleted or hidden anywhere else.
"""
import re
from typing import Optional

from scrapers.enrich import is_bundle, is_partial, parse_price

OVER = 1.3        # asking 30% or more above the used value ...
MIN_DOLLARS = 75  # ... and at least this many dollars above it
MISMATCH = 6      # a value this many times off the ask is another item (same limit as price_context)

# More than one thing for the money: the ask can't be compared with one item's value.
_EXTRAS = re.compile(r"\b(?:bundle|lot|collection|set|kit|pack|extras?|with|includes?|including|plus|and)\b"
                     r"|\bw/|\+|&", re.I)
# Possibly several pieces: unclear unless the piece count was read from the ad.
_MAYBE_SEVERAL = re.compile(r"\b(?:pair|two|both|speakers|monitors|speaker system)\b", re.I)
_LEADING_COUNT = re.compile(r"^(?:just listed,\s*)?(?:[2-9]|1\d|three|four|five|six)\s*(?:x\s+)?[a-z]", re.I)


def check(listing: dict, comp: Optional[tuple]) -> Optional[dict]:
    """{'ask', 'used'} (per piece) when the ad is clearly overpriced, else None.
    comp is scrapers.comps.best_comp's (value, where it came from, is it an estimate)."""
    if listing.get("favorite"):
        return None
    title = listing.get("title") or ""
    ctx = listing.get("price_ctx") or {}
    basis, qty = ctx.get("basis") or "", ctx.get("qty") or 1
    ask = ctx.get("unit_value") or parse_price(listing.get("price"))
    if not ask or "?" in basis or is_bundle(title) or is_partial(title) or _EXTRAS.search(title):
        return None
    if qty < 2 and (_LEADING_COUNT.search(title) or _MAYBE_SEVERAL.search(
            f"{title} {listing.get('description') or ''}")):
        return None
    values = []  # (value, solid)
    if comp:
        values.append((comp[0], not comp[2]))
    values.append((parse_price(ctx.get("typical")), not ctx.get("rough")))
    values.append((parse_price(ctx.get("bstock")), True))
    values = [(v, solid) for v, solid in values if v and ask / MISMATCH <= v <= ask * MISMATCH]
    if not any(solid for _, solid in values):
        return None
    used = max(v for v, _ in values)  # the highest figure we have: benefit of the doubt
    if ask >= used * OVER and ask - used >= MIN_DOLLARS:
        return {"ask": ask, "used": used}
    return None
