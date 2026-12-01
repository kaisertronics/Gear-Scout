"""Shipping-cost reality check: warns when listed shipping is big enough to
make the deal worse than it looks. Card tag only; the card already shows the
delivered price and free / local pickup lines."""
from typing import Optional

MIN_PCT = 0.08      # shipping >= 8% of the price ...
MIN_DOLLARS = 30    # ... or >= $30


def check(price, shipping, used_value=None) -> Optional[dict]:
    """{"ship","real","pct_under"} (pct_under None without a used value), or
    None when shipping is unknown, free or small. Never raises."""
    try:
        if isinstance(price, bool) or isinstance(shipping, bool):
            return None
        if not isinstance(price, (int, float)) or not isinstance(shipping, (int, float)):
            return None
        if price <= 0 or shipping <= 0:
            return None
        if shipping < MIN_DOLLARS and shipping < price * MIN_PCT:
            return None
        real = price + shipping
        pct = None
        if isinstance(used_value, (int, float)) and not isinstance(used_value, bool) and used_value > 0:
            pct = round((used_value - real) / used_value * 100)
        return {"ship": round(shipping), "real": round(real), "pct_under": pct}
    except Exception:
        return None


def label(info: Optional[dict]) -> Optional[str]:
    """Short tag text for check()'s result."""
    if not info:
        return None
    s = f"Ships ${info['ship']:,}: real price ${info['real']:,}"
    p = info.get("pct_under")
    if p is None:
        return s
    if p >= 0:
        return f"{s}, {p}% under used value"
    return f"{s}, {-p}% over used value"


def used_for_total(title, description, price, used_value):
    """Show-time: the used value that matches a TOTAL price. A pair / set ad's
    price is for all pieces, but the used value is per piece, so compare with
    the pair value (typical pair ads of this model) or per-piece value x count.
    Single items come back unchanged. Never raises."""
    try:
        if not used_value or not price:
            return used_value
        from scrapers.enrich import price_basis
        basis, qty, _ = price_basis(title, description, price)
        if basis != "set" or qty < 2:
            return used_value
        try:
            from scrapers import market_value
            pv, _n = market_value.pair_value(title)
            if pv and pv > 0:
                return pv
        except Exception:
            pass
        return used_value * qty
    except Exception:
        return used_value


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("$", "").replace(",", "").replace("~", "").strip())
    except (TypeError, ValueError):
        return None


def delivered_pct(ask_pct, ship_per_piece, ref):
    """Show-time: the '% under' once listed shipping is added. ask_pct is the
    percent under on the ad price, ref the used value it was measured against
    (same unit as ship_per_piece). Unusable input comes back unchanged."""
    try:
        r, s = _num(ref), _num(ship_per_piece)
        if ask_pct is None or not r or r <= 0 or not s or s <= 0:
            return ask_pct
        return round(ask_pct - s / r * 100)
    except Exception:
        return ask_pct


def apply_delivered(l) -> bool:
    """Show-time, in place: when the ad ships with a known cost, the card's
    '% under' badges (comp and Deal) use ask + shipping, so they agree with the
    'real price' line. Never raises; nothing stored. True when something changed."""
    try:
        if not isinstance(l, dict) or l.get("sold") or l.get("is_auction") \
                or str(l.get("description") or "").startswith("Auction"):
            return False
        ship = l.get("shipping")
        if isinstance(ship, bool) or not isinstance(ship, (int, float)) or ship <= 0:
            return False
        ctx = l.get("price_ctx") or {}
        qty = max(1, ctx.get("qty") or 1)
        per = ship / qty
        changed = False
        comp = l.get("comp")
        if isinstance(comp, dict) and comp.get("pct") is not None:
            base = comp.get("ask_pct", comp["pct"])
            new = delivered_pct(base, per, comp.get("ref"))
            if new != comp["pct"] or "ask_pct" not in comp:
                l["comp"] = dict(comp, pct=new, ask_pct=base)
                changed = True
        if ctx.get("deal") or ctx.get("ask_pct_under") is not None:
            base = ctx.get("ask_pct_under", ctx.get("pct_under"))
            uv = _num(ctx.get("unit_value"))
            if base is not None and uv and 0 <= base < 100:
                typical = uv / (1 - base / 100)
                new = delivered_pct(base, per, typical)
                nctx = dict(ctx, pct_under=new, ask_pct_under=base)
                if new <= 0:
                    nctx["deal"] = False  # no longer under used value once shipped
                l["price_ctx"] = nctx
                changed = True
        return changed
    except Exception:
        return False
