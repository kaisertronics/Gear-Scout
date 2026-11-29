"""Telex List note: "lowest seen $X" from the stored price history.

For one Telex term, looks at the ads currently listed for it and the prices
the database has recorded for them over time (price_history, read through
store.price_history_for). Reads the local DB only; no network, sends nothing.

A note only appears when there are 2+ stored prices and the lowest one ever
recorded is different from the cheapest ask among the ads on the page now.
"""
from typing import Optional

from scrapers.enrich import parse_price


def note_for(items: list, history: dict) -> Optional[dict]:
    """items = listing dicts (global_id, price); history = {global_id: [(at, value)]}.
    Returns {"lowest": float, "now": float or None} or None when nothing useful."""
    prices = []
    for l in items or []:
        prices.extend(v for _, v in history.get(l.get("global_id")) or [] if v and v > 0)
    if len(prices) < 2:
        return None
    lowest = min(prices)
    asks = [p for p in (parse_price(l.get("price")) for l in items) if p]
    now = min(asks) if asks else None
    if now is not None and abs(now - lowest) < 0.5:
        return None
    return {"lowest": lowest, "now": now}


def build(view: list) -> dict:
    """{term: note} for a Telex view (list of dicts with "term" and "all_items"),
    using one history query for the whole page. Never raises."""
    try:
        from scrapers.store import price_history_for
        gids = [l.get("global_id") for v in view for l in v.get("all_items") or []]
        history = price_history_for(gids)
    except Exception:
        return {}
    out = {}
    for v in view:
        n = note_for(v.get("all_items") or [], history)
        if n:
            out[v["term"]] = n
    return out
