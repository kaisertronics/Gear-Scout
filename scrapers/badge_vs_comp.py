"""Show-time check that a card's "% under" badge matches the sold comp it shows (item 431).

Example: a $307 card said "24% under used value" while its own line said "went for ~$328"
(about 6% under). When the percent on the badge and the percent worked out from the
visible sold comp are 10 or more points apart, the badge is changed to the visible comp's
percent, and the deal badge is dropped when that is under 10%.
Copies the cards it changes; never touches saved data. Sends nothing."""
from typing import Optional

MIN_GAP = 10     # points of disagreement before the badge is corrected
MIN_DEAL = 10    # under this percent the deal badge is dropped


def _num(v) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("$", "").split()[0])
    except Exception:
        return None


def visible_pct(l) -> Optional[int]:
    """Percent under the sold comp shown on the card, or None when no sold comp shows."""
    sale = l.get("sale") or {}
    comp = _num(sale.get("price"))
    if not comp or comp <= 0:
        return None
    from scrapers.strip_recheck import ask_per_piece
    ask = ask_per_piece(l)
    if not ask:
        return None
    return round((1 - ask / comp) * 100)


def fix_card(l):
    """The card itself when nothing needs fixing, else a corrected copy."""
    try:
        sale = l.get("sale")
        if not sale:
            return l
        vp = visible_pct(l)
        if vp is None:
            return l
        ctx = l.get("price_ctx") or {}
        comp = l.get("comp") or {}
        badge_ctx = ctx.get("pct_under") if ctx.get("deal") else None
        badge_comp = comp.get("pct") if isinstance(comp.get("pct"), (int, float)) and not comp.get("est") else None
        bad_ctx = isinstance(badge_ctx, (int, float)) and badge_ctx - vp >= MIN_GAP
        bad_comp = isinstance(badge_comp, (int, float)) and badge_comp - vp >= MIN_GAP
        if not (bad_ctx or bad_comp):
            return l
        out = dict(l)
        if bad_ctx:
            nctx = dict(ctx, pct_under=vp, ask_pct_under=ctx.get("pct_under"))
            if vp < MIN_DEAL:
                nctx["deal"] = False
            out["price_ctx"] = nctx
        if bad_comp:
            out["comp"] = dict(comp, pct=vp, ask_pct=comp.get("pct"))
        return out
    except Exception:
        return l


def fix_strip(items: list) -> list:
    return [fix_card(l) for l in items]
