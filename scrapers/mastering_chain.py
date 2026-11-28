"""Mastering-chain lane. Home gets a small strip of FRESH for-sale ads on analog summing
mixers, stereo bus compressors / EQs and tube preamps, priced $1,000-$2,000 and under their
used value, best discount first.

  is_chain_title — pure: title -> True for a summing mixer / bus comp / mastering EQ / tube pre ad
  pick / find    — the Home list (one windowed read; cached finder)
Values come from market_value (same as the cards). Rough values are skipped. Read-only."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # fresh ads only (Home also checks FEED_RECENT_DAYS)
MIN_COST = 1000         # total cost, shipping included
MAX_COST = 2000
MIN_VALUE = 500         # a used value below this is probably a part or a mismatch
MIN_UNDER_PCT = 10
MAX_UNDER_PCT = 70      # further under is usually the wrong model: not shown here
LIMIT = 8

_CHAIN = re.compile(
    r"\b(?:summing|2[\s-]?bus|bus\s+comp\w*|stereo\s+comp\w*|mastering\s+(?:eq|equali[sz]er|comp\w*)|"
    r"smart\s*(?:c2|c1|research)|dangerous\s+(?:2[\s-]?bus|compressor|bax|d[\s-]?box)|massive\s+passive|"
    r"mastering\s+eq|33609\w*|2254\w*|folcrom|dbx\s*160\w*|g[\s-]?series\s+comp\w*|"
    r"tube\s+(?:mic\s+)?pre(?:amp)?s?|vari[\s-]?mu|fairchild|pultec|eqp[\s-]?1\w*|ssl\s+(?:g|x)\w*\s*comp\w*|"
    r"ssl\s+bus|api\s+2500|tube\s+pre)\b", re.I)
_JUNK = re.compile(
    r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|dust|rack\s?ears?|knobs?|faders?|"
    r"power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
    r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
    r"guitar|bass|amp(?:lifier)?\s+head|pedal|stomp\w*|plugins?|software|vst|aax|"
    r"microphones?(?!\s+pre)|condenser|ribbon|sm7\w*|tubes?\s+only|replacement|"
    r"(?:built|integrated)[\s-]?in|dj|karaoke|pa\s+system|powered\s+mixer)\b|\bmic\b(?!\s*pres?\b)", re.I)


def is_chain_title(title: Optional[str]) -> bool:
    """A summing mixer / bus comp / mastering EQ / tube preamp ad, not an accessory, a part or a wanted ad."""
    t = title or ""
    return bool(_CHAIN.search(t)) and not _JUNK.search(t)


def pick(rows: list, value_of: Callable, supported: Callable) -> list:
    """Pure. Chain ads costing $1,000-$2,000 under a trustworthy used value, biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or (r.get("description") or "").startswith("Auction") or "C$" in (r.get("price") or ""):
            continue
        if not is_chain_title(r.get("title")):
            continue
        cost = total_cost(r)
        if not cost or cost < MIN_COST or cost > MAX_COST:
            continue
        value = value_of(r.get("title"))
        if not value or value < MIN_VALUE or not supported(r.get("title")):
            continue
        try:  # a pair / set ad is compared per piece (used value is for ONE unit)
            from scrapers.pair_guard import per_piece_cost
            unit, qty = per_piece_cost(r.get("title"), r.get("description"), cost)
        except Exception:
            unit, qty = cost, 1
        pct = round((1 - unit / value) * 100)
        if pct < MIN_UNDER_PCT or pct > MAX_UNDER_PCT:
            continue
        seen.add(r.get("url"))
        ask = f"${cost:,.0f} ask" if qty < 2 else f"${unit:,.0f} each (${cost:,.0f} for {qty})"
        out.append(dict(r, lane={"value": round(value), "cost": round(cost), "pct": pct}, finder_note=(
            f"Used value ~${value:,.0f} vs {ask} ({pct}% under). Check the exact model and what's included.")))
    out.sort(key=lambda r: -r["lane"]["pct"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers import finder_rows as FR, market_value as mv
    from scrapers.enrich import needs_repair
    now = now or datetime.now(timezone.utc)
    terms = ["%summing%", "%bus comp%", "%2-bus%", "%2 bus%", "%stereo comp%", "%mastering%", "%smart c2%",
             "%smart research%", "%dangerous%", "%massive passive%", "%33609%", "%2254%", "%api 2500%",
             "%folcrom%", "%dbx 160%", "%tube pre%", "%vari-mu%", "%fairchild%", "%pultec%", "%ssl%comp%"]
    rows = FR.clean(FR.recent_rows(DAYS, terms, now, limit=3000, priced=True), cfg)
    rows = [r for r in rows if not needs_repair(r["title"], r.get("description"))]
    return pick(rows, lambda t: mv.value(t)[0], lambda t: not mv.value_support(t)["thin"])
