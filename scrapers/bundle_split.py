"""Bundle-lot split price (item 386): on an ad like "Neumann U87 + Avalon 737sp bundle",
show "Bundle: parts are worth about $X together (ask $Y)".

Show-time only. Splits the title on " + ", " & " or " and ", and only speaks when
2+ parts are each a different known model AND every part has a used value already
stored by scrapers/market_value.py. No guessing, no network, nothing sent.
"""
import re

_SPLIT = re.compile(r"\s+\+\s+|\s+&\s+|\s+and\s+", re.I)
MAX_PARTS = 4


def split_parts(title) -> list:
    parts = [p.strip(" ,;-/") for p in _SPLIT.split(str(title or ""))]
    return [p for p in parts if p]


def bundle_note(listing, value_fn=None, key_fn=None):
    """The note text, or None. value_fn(part)->(value, n) and key_fn(part)->key are for tests."""
    try:
        if not listing or listing.get("sold"):
            return None
        parts = split_parts(listing.get("title"))
        if not 2 <= len(parts) <= MAX_PARTS:
            return None
        if key_fn is None:
            from scrapers.enrich import model_key as key_fn
        if value_fn is None:
            from scrapers.market_value import value as value_fn
        keys = [key_fn(p) for p in parts]
        if not all(keys) or len(set(keys)) != len(keys):
            return None
        total = 0.0
        for p in parts:
            v, _n = value_fn(p)
            if not v or v <= 0:
                return None
            total += v
        from scrapers.enrich import parse_price
        ask = parse_price(listing.get("price"))
        if not ask or ask <= 0:
            return None
        return "Bundle: parts are worth about ${:,.0f} together (ask ${:,.0f})".format(total, ask)
    except Exception:
        return None
