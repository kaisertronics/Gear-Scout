"""Show-time recheck for Home's "Smokin' hot deals" and Preamps & consoles strips.

A card on a "priced under used value" strip must (a) show a comparison value and
(b) really be under it. keep() is pure: it only ever removes cards, never adds."""
from typing import Optional


def _num(v) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        from scrapers.enrich import parse_price
        return parse_price(str(v))
    except Exception:
        return None


def shown_value(l) -> Optional[float]:
    """The lowest comparison value the card shows (per piece), or None when it shows none."""
    ctx = l.get("price_ctx") or {}
    comp = l.get("comp") or {}
    lane = l.get("lane") or {}
    vals = [_num(ctx.get("typical")), _num(comp.get("ref")), _num(l.get("used_value")), _num(lane.get("value"))]
    vals = [v for v in vals if v and v > 0]
    return min(vals) if vals else None


def ask_per_piece(l) -> Optional[float]:
    """Ask plus listed shipping, per piece (shipping counted like the '% under' badge)."""
    ctx = l.get("price_ctx") or {}
    qty = max(1, ctx.get("qty") or 1)
    ask = _num(ctx.get("unit_value")) or ((_num(l.get("price")) or 0) / qty) or None
    if not ask:
        return None
    ship = l.get("shipping")
    if isinstance(ship, (int, float)) and not isinstance(ship, bool) and ship > 0:
        ask += ship / qty
    return ask


def keep(l) -> bool:
    """False when the card has no comparison value, or its ask (plus shipping) is at or
    above the value it shows. Unreadable cards are dropped too (strip headline can't be backed)."""
    try:
        if not hasattr(l, "get"):
            return False
        value, ask = shown_value(l), ask_per_piece(l)
        if not value or not ask:
            return False
        return ask < value
    except Exception:
        return False


def filter_strip(items: list) -> list:
    return [l for l in items if keep(l)]
