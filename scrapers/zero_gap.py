"""Show-time zero-gap drop for Home's under-value strips (item 426).

A card whose model has a comparison built from 3 or more sales must be at least 10%
under it, otherwise "under value" is just noise (for example $699 against a $700 comp).
Cards with no 3+ sale comparison stay, and starred cards always stay.
Only ever removes cards. Sends nothing."""
from typing import Optional

MIN_SALES = 3
MIN_UNDER = 0.10


def _num(v) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("$", "").split()[0])
    except Exception:
        return None


def sale_comps(l) -> list:
    """Every sale-based comparison value on the card that rests on MIN_SALES or more sales."""
    out = []
    sale = l.get("sale") or {}
    ctx_sold = (l.get("price_ctx") or {}).get("sold") or {}
    for val, n in ((sale.get("price"), sale.get("n")), (ctx_sold.get("median"), ctx_sold.get("n"))):
        v = _num(val)
        if v and v > 0 and isinstance(n, (int, float)) and n >= MIN_SALES:
            out.append(v)
    return out


def keep(l) -> bool:
    try:
        if l.get("favorite"):
            return True
        comps = sale_comps(l)
        if not comps:
            return True
        from scrapers.strip_recheck import ask_per_piece
        ask = ask_per_piece(l)
        if not ask:
            return True
        return any(ask <= (1 - MIN_UNDER) * c for c in comps)
    except Exception:
        return True


def filter_strip(items: list) -> list:
    return [l for l in items if keep(l)]
