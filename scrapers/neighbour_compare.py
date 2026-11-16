"""Show-time "1 other at $X" line for same-model ads in one strip.

Given the cards of one strip, every card that has a cheaper ad of the same model
(scrapers.enrich.model_key) in that same strip gets a small line naming the
cheapest other one. Nothing is hidden or reordered. Ads without a usable price are
ignored, and a cheaper ad under 60% of the dearer one is ignored (likely parts or a
different item). No database, no network. Any problem leaves the cards untouched.
"""

MIN_RATIO = 0.60


def _price(l):
    from scrapers.enrich import parse_price
    p = parse_price(l.get("price"))
    if isinstance(p, bool) or not isinstance(p, (int, float)) or p <= 0:
        return None
    return float(p)


def compare_lines(listings) -> list:
    """A list of strings (or '') matching `listings` one for one."""
    out = [""] * len(listings)
    try:
        from scrapers.enrich import model_key
        groups = {}
        for i, l in enumerate(listings):
            if not hasattr(l, "get"):
                continue
            key = (model_key(l.get("title")) or "").strip()  # full key: a pedal/plugin version stays separate
            price = _price(l)
            if key and price is not None:
                groups.setdefault(key, []).append((i, price))
        for rows in groups.values():
            if len(rows) < 2:
                continue
            for i, price in rows:
                cheaper = [p for j, p in rows if j != i and p < price and p >= MIN_RATIO * price]
                if cheaper:
                    out[i] = format_line(min(cheaper), len(cheaper))
    except Exception:
        return [""] * len(listings)
    return out


def format_line(price, count=1) -> str:
    n = "1 other" if count == 1 else f"{count} others"
    return f"{n} at ${price:,.0f}" if count == 1 else f"{n} cheaper, from ${price:,.0f}"


def annotate(listings):
    """Returns the cards with l['neighbour_line'] set (empty when none). Dicts are copied first:
    Home and Mics pass cards from the shared Feed cache, and the line only holds for one strip."""
    try:
        items = [dict(l) if isinstance(l, dict) else l for l in listings]
        for l, line in zip(items, compare_lines(items)):
            try:
                l["neighbour_line"] = line
            except Exception:
                pass
        return items
    except Exception:
        return listings
