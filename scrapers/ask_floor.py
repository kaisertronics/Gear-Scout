"""Show-time note: "lowest ask we've seen for this model".

A card gets l["ask_floor"] = {"n": ads compared, "next": next-lowest ask} when
its current ask is at or below every other stored ask for the same model.
Uses the model grouping and the stored asks that scrapers/market_value.py
already keeps (pairs, lots, accessories, parts and repair ads are already left
out of those); no database query and no network call per card. Sends nothing.
"""
from typing import Optional

MIN_OTHERS = 4
MIN_PRICE = 100


def _asks_by_model() -> dict:
    from scrapers import market_value as mv
    mv.index()  # makes sure the stored copy is loaded (never waits for a rebuild when one exists)
    return ((mv._cache.get("samples") or {}).get("asks")) or {}


def floor_for(l: dict, asks: dict) -> Optional[dict]:
    from scrapers.enrich import is_accessory_only, is_bundle, is_lot, parse_price, quantity
    from scrapers import market_value as mv
    if l.get("sold") or l.get("pending") or l.get("is_auction") or l.get("lowest_for") or l.get("model_lowest"):
        return None
    title = l.get("title") or ""
    if not title or mv.skip_listing(title) or mv._PAIR.search(title) or is_accessory_only(title) \
            or is_bundle(title) or is_lot(title) or quantity(title, l.get("description")) > 1:
        return None
    v = parse_price(l.get("price"))
    if not v or v < MIN_PRICE:
        return None
    k = mv._key(title)
    vs = asks.get(k) if k else None
    if not vs:
        return None
    others = list(vs)
    for i, x in enumerate(others):  # take this ad's own stored ask out of the comparison
        if abs(x - v) < 0.5:
            del others[i]
            break
    others = [x for x in others if x >= MIN_PRICE]
    if len(others) < MIN_OTHERS or v > min(others):
        return None
    return {"n": len(others), "next": min(others)}


def attach(listings: list) -> None:
    try:
        asks = _asks_by_model()
        if not asks:
            return
        for l in listings:
            try:
                l["ask_floor"] = floor_for(l, asks)
            except Exception:
                l["ask_floor"] = None
    except Exception:
        pass
