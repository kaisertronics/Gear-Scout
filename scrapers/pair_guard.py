"""Show-time guard for pair / set ads on the Best deals list.

A "for all 2" ad is compared per piece (price / 2) against a used value. When
that used value is really a PAIR-level price (comps for pairs of monitors, say),
a market-priced pair looks 50% off. If the whole price (plus shipping) is
within MIN_UNDER_PCT of the used value, the ad is near market: it is not a deal.
Nothing is deleted or saved; single-item ads are never touched."""
from typing import Optional

MIN_UNDER_PCT = 15


def total_under_pct(title, price, shipping, used, description=None) -> Optional[int]:
    """For a multi-piece ad priced for all pieces: how far under the used value
    the TOTAL (price + listed shipping) is. None when it is not such an ad or
    there is no used value. Never raises."""
    try:
        from scrapers.enrich import parse_price, price_basis
        value = price if isinstance(price, (int, float)) and not isinstance(price, bool) else parse_price(price)
        if not value or not used or used <= 0:
            return None
        basis, qty, _ = price_basis(title, description, value)
        if qty < 2 or basis != "set":
            return None
        ship = shipping if isinstance(shipping, (int, float)) and not isinstance(shipping, bool) else 0
        try:
            from scrapers import market_value
            pv, _n = market_value.pair_value(title)
            if pv and pv > 0:
                used = pv
        except Exception:
            pass
        return round((used - (value + (ship or 0))) / used * 100)
    except Exception:
        return None


def per_piece_cost(title, description, cost) -> tuple:
    """(cost per piece, pieces) for Home lanes that compare an ask to ONE unit's
    used value. A pair / set-of-2 ad priced for all pieces is divided by its
    piece count; anything else (single, 'each', unsure) comes back as (cost, 1).
    Never raises."""
    try:
        from scrapers.enrich import price_basis
        if not cost or cost <= 0:
            return cost, 1
        basis, qty, _unit = price_basis(title, description, cost)
        if basis == "set" and qty >= 2:
            return cost / qty, qty
    except Exception:
        pass
    return cost, 1


def near_market(title, price, shipping, used, description=None) -> bool:
    """True when this is a pair/set ad whose total is under MIN_UNDER_PCT below used value."""
    pct = total_under_pct(title, price, shipping, used, description)
    return pct is not None and pct < MIN_UNDER_PCT


_PAIR_TITLE = None


def pair_compare(title, description, price, ref) -> Optional[dict]:
    """Card text for a pair ad ("matched pair", "stereo pair", "pair of ...").
    `ref` is the SINGLE-unit used value the card compared against. The whole
    price is compared with 2 x that value (or the typical pair price when 3+
    pair ads back it). Returns {'pct', 'note'} or None for anything that is
    not a pair priced for all pieces (singles, "each" ads, no value).
    Show-time only; never raises."""
    global _PAIR_TITLE
    try:
        import re
        from scrapers.enrich import parse_price, price_basis
        if _PAIR_TITLE is None:
            _PAIR_TITLE = re.compile(r"\b(?:matched pairs?|stereo pairs?|pairs? of|pair)\b", re.I)
        if not _PAIR_TITLE.search(title or ""):
            return None
        value = price if isinstance(price, (int, float)) and not isinstance(price, bool) else parse_price(price)
        single = ref if isinstance(ref, (int, float)) and not isinstance(ref, bool) else parse_price(ref)
        if not value or value <= 0 or not single or single <= 0:
            return None
        basis, qty, _ = price_basis(title, description, value, single)
        if basis != "set" or qty < 2:
            return None
        total, note = single * qty, "pair: compared to {} x ${:,.0f}".format(qty, single)
        try:
            from scrapers import market_value
            pv, _n = market_value.pair_value(title)
            if pv and pv > 0:
                total, note = pv, "pair: compared to typical pair price ${:,.0f}".format(pv)
        except Exception:
            pass
        return {"pct": round((1 - value / total) * 100), "note": note}
    except Exception:
        return None


_SINGLE_TITLE = None
_PAIR_TYPE = None


def single_compare(title, description, price, ref) -> Optional[dict]:
    """Card text for an ad that sells ONE speaker/monitor ("(single)", "one", "1x").
    Studio monitors are normally sold and valued as pairs, so a single compared
    with the full figure looks far too cheap. Compare it with HALF the typical
    pair price (when 3+ pair ads back one) or half the card's value for pair-type
    gear. Returns {'pct', 'half', 'note'} or None for anything else (pairs,
    non-monitors, no value). Show-time only; never raises."""
    global _SINGLE_TITLE, _PAIR_TYPE
    try:
        import re
        from scrapers.enrich import parse_price
        if _SINGLE_TITLE is None:
            _SINGLE_TITLE = re.compile(r"\(\s*single\s*\)|\bsingle\b|\bone\b(?!\s*(?:owner|pair|set|of|year|available|only))|\(\s*1\s*\)|\b1\s?x\b|\bx\s?1\b", re.I)  # "one owner" is not one speaker; "solo" (a mode button) dropped
            _PAIR_TYPE = re.compile(r"\bns-?10m?\b|\bmonitors?\b|\bspeakers?\b|\bhs\s?[5-8]0?m?\b|\bgenelec\b|\bnear-?fields?\b", re.I)
        t = title or ""
        if not _SINGLE_TITLE.search(t) or _PAIR_TITLE_RE().search(t) or not _PAIR_TYPE.search(t):
            return None
        value = price if isinstance(price, (int, float)) and not isinstance(price, bool) else parse_price(price)
        single = ref if isinstance(ref, (int, float)) and not isinstance(ref, bool) else parse_price(ref)
        if not value or value <= 0 or not single or single <= 0:
            return None
        pair, basis = single, "the value"
        try:
            from scrapers import market_value
            pv, _n = market_value.pair_value(t)
            if pv and pv > 0:
                pair, basis = pv, "typical pair price"
        except Exception:
            pass
        half = pair / 2
        return {"pct": round((1 - value / half) * 100), "half": round(half),
                "note": "priced for one; comp is for a pair, half = ${:,.0f}".format(half)}
    except Exception:
        return None


def _PAIR_TITLE_RE():
    import re
    return re.compile(r"\b(?:matched pairs?|stereo pairs?|pairs? of|pair|for all 2|set of 2)\b", re.I)


def drop_near_market(rows: list) -> list:
    """Best-deals filter: removes pair/set ads that are near market in total.
    Rows are listings carrying r['deal']['used']."""
    out = []
    for r in rows:
        used = (r.get("deal") or {}).get("used")
        if near_market(r.get("title"), r.get("price"), r.get("shipping"), used, r.get("description")):
            continue
        out.append(r)
    return out
