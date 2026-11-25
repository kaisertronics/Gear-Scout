"""Preamp and console lane. The owner's studio buys preamps, interfaces, channel strips
and consoles, so Home gets a small strip of FRESH for-sale ads on those that have a used
value and are priced under it, best discount first.

  is_lane_title — pure: title -> True for a preamp / interface / strip / console / mixer ad
  pick / find   — the Home list (one windowed read; cached finder)
Values come from market_value (same as the cards). Rough values (a few asking prices, no
sold price) are skipped. Read-only."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # fresh ads only (Home also checks FEED_RECENT_DAYS)
MIN_VALUE = 150         # a used value below this is probably a part or a mismatch
MIN_UNDER_PCT = 10      # ask at least this far under the used value
MAX_UNDER_PCT = 70      # further under is usually the wrong model: not shown here
LIMIT = 8

_LANE = re.compile(r"\b(?:pre[\s-]?amps?|mic[\s-]?pres?|channel\s+strips?|interfaces?|consoles?|mixers?|mixing\s+(?:desk|board)|"
                   r"summing|1073|610|312|312a|lunchbox|dual\s+mono|8\s?channel\s+pre)\b", re.I)
# Cables, cases, parts, stands, accessories, broken gear and wanted ads are not what this lane is for.
_JUNK = re.compile(r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|dust|rack\s?ears?|knobs?|faders?|"
                   r"power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
                   r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
                   r"guitar|bass|amp(?:lifier)?\s+head|usb\s+mixer\s+bag|dj|karaoke|pa\s+system|powered\s+mixer|"
                   r"midi\s+interface|pedal|plugin|software|vst|microphones?(?!\s+pre)|dynamic|condenser|sm7\w*|"
                   r"(?:built|integrated)[\s-]?in)\b|\bmic\b(?!\s*pres?\b)", re.I)


def is_lane_title(title: Optional[str]) -> bool:
    """A preamp / interface / channel strip / console ad, not an accessory, a part or a wanted ad."""
    t = title or ""
    return bool(_LANE.search(t)) and not _JUNK.search(t)


def pick(rows: list, value_of: Callable, supported: Callable) -> list:
    """Pure. Lane ads priced under a trustworthy used value, biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or (r.get("description") or "").startswith("Auction") or "C$" in (r.get("price") or ""):
            continue
        if not is_lane_title(r.get("title")):
            continue
        cost = total_cost(r)
        value = value_of(r.get("title")) if cost else None
        if not cost or not value or value < MIN_VALUE or not supported(r.get("title")):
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
    terms = ["%pre%amp%", "%preamp%", "%mic pre%", "%channel strip%", "%interface%", "%console%", "%mixer%",
             "%mixing desk%", "%summing%", "%1073%", "%610%", "%312%"]
    rows = FR.clean(FR.recent_rows(DAYS, terms, now, limit=3000, priced=True), cfg)
    rows = [r for r in rows if not needs_repair(r["title"], r.get("description"))]
    return pick(rows, lambda t: mv.value(t)[0], lambda t: not mv.value_support(t)["thin"])
