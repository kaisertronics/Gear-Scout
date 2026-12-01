"""Bigger-interface step-up watch (item 398). Home gets a small strip of FRESH, single-item
bigger studio audio interfaces (Apollo x8p / x16 / x6 / Twin X, Antelope, RME UFX / Fireface,
Apogee Symphony, Focusrite Red, Audient ID / Orion, MOTU 828 / UltraLite) costing $400-$4,500
(shipping included) that are 20%+ under a used value backed by 3+ confirmed sales, best
discount first. Show-time only, sends nothing, no network calls (one windowed read of saved
ads + the saved market index). Same pattern as scrapers/big_ticket.py.

  is_stepup_title — pure: title -> True for a bigger-interface ad (not a part / accessory / lot)
  pick / find     — the Home list (cached finder, same pattern as big_ticket)
Ads are also run through scrapers/freshness.py here; Home's own freshness pass runs again."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # the ads are read from the last week; freshness.py decides what is fresh
MIN_COST = 400          # total cost, shipping included
MAX_COST = 4500
MIN_SALES = 3           # confirmed sales behind the used value
MIN_UNDER_PCT = 20
MAX_UNDER_PCT = 65      # further under is usually the wrong model, a part or a scam
LIMIT = 6

_BIG = re.compile(
    r"\b(?:apollo\s*(?:x\s?(?:8p?|6|16|4)|16|8p?|twin\s*x?)|twin\s*x|apollo\s+x\s?(?:8|16)\w*|"
    r"antelope\s+(?:audio\s+)?(?:orion|zen|galaxy|discrete|goliath|amari|\w*\s?32)|orion\s*(?:32|studio)|"
    r"rme\s+(?:fireface\s+)?(?:ufx|ucx)\w*|fireface\s+(?:ufx|ucx|802|800|400)\w*|ufx\s?(?:\+|ii|iii|2|3)?|"
    r"babyface\s+pro|apogee\s+(?:symphony|ensemble|quartet)\w*|symphony\s+(?:i/?o|mk\s?ii|desktop)\w*|"
    r"focusrite\s+(?:red\s?\d+\w*|clarett\+?\s*(?:8pre|4pre|2pre)\w*)|"
    r"audient\s+(?:id\s?(?:44|48)\w*|orion\s?\d*)|"
    r"motu\s+(?:828\w*|ultralite\w*|16a|24ai|1248|8m|624)\w*|ultralite\s+mk\s?\d)\b", re.I)
_JUNK = re.compile(
    r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|dust|rack\s?ears?|knobs?|"
    r"power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
    r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
    r"guitar|bass|pedal|stomp\w*|plugins?|software|vst|aax|license|replacement|"
    r"modules?\s+only|cards?\s+only|expansion\s+card|thunderbolt\s+card|"
    r"sold|pending|dj|karaoke|pa\s+system|"
    r"lot|bundle|collection|set\s+of|pair\s+of|pair|2\s?x|two)\b", re.I)


def is_stepup_title(title: Optional[str]) -> bool:
    t = title or ""
    return bool(_BIG.search(t)) and not _JUNK.search(t)


def pick(rows: list, value_of: Callable, sales_of: Callable, scam_of: Optional[Callable] = None) -> list:
    """Pure. Single-item bigger-interface ads, $400-$4,500 total, 20%+ under a used value
    backed by 3+ sales, biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or r.get("sold") or r.get("pending") or r.get("is_auction") \
                or (r.get("description") or "").startswith("Auction"):
            continue
        if (r.get("country") or "US") != "US" or "C$" in (r.get("price") or ""):
            continue
        if not is_stepup_title(r.get("title")):
            continue
        cost = total_cost(r)
        if not cost or cost < MIN_COST or cost > MAX_COST:
            continue
        value = value_of(r.get("title"), r.get("description"))
        if not value or sales_of(r.get("title")) < MIN_SALES:
            continue
        pct = round((1 - cost / value) * 100)
        if pct < MIN_UNDER_PCT or pct > MAX_UNDER_PCT:
            continue
        if scam_of and scam_of(r, value, cost):
            continue
        seen.add(r.get("url"))
        out.append(dict(r, lane={"value": round(value), "cost": round(cost), "pct": pct}, finder_note=(
            f"Used value ~${value:,.0f} (3+ confirmed sales) vs ${cost:,.0f} ask ({pct}% under). "
            "Confirm the exact model, Thunderbolt/USB version, what's included and that it's "
            "not locked or missing its power supply before you pay.")))
    out.sort(key=lambda r: -r["lane"]["pct"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers import finder_rows as FR, market_value as mv, freshness
    from scrapers.enrich import needs_repair
    from scrapers.deal_checks import scam_flags
    from scrapers.mixed_lot import multi_item_lot
    now = now or datetime.now(timezone.utc)
    rows = FR.clean(FR.recent_rows(DAYS, [], now, limit=4000, priced=True), cfg)
    rows = [r for r in rows if is_stepup_title(r.get("title")) and not multi_item_lot(r.get("title"))
            and not needs_repair(r["title"], r.get("description"))]
    rows = freshness.keep(rows)
    return pick(rows, lambda t, d=None: mv.value(t, d)[0], lambda t: mv.value_support(t).get("sold_n", 0),
                scam_flags)
