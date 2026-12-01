"""Big-ticket under-value lane (item 397). Home gets a small strip of FRESH, single-item
pro studio gear costing $2,000-$8,000 (shipping included) that is 25%+ under a used value
backed by 3+ confirmed sales, best discount first. Show-time only, sends nothing, no
network calls (one windowed read of saved ads + the saved market index).

  is_big_title — pure: title -> True for a big-ticket studio-gear ad (not a part / accessory / lot)
  pick / find  — the Home list (cached finder, same pattern as mastering_chain)
Ads are also run through scrapers/freshness.py here; Home's own freshness pass runs again."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # the ads are read from the last week; freshness.py decides what is fresh
MIN_COST = 2000         # total cost, shipping included
MAX_COST = 8000
MIN_SALES = 3           # confirmed sales behind the used value
MIN_UNDER_PCT = 25
MAX_UNDER_PCT = 70      # further under is usually the wrong model, a part or a scam
LIMIT = 6

_BIG = re.compile(
    r"\b(?:studer|ssl|solid\s+state\s+logic|atc|neve|api|apollo|avalon|manley|fairchild|pultec|"
    r"urei|teletronix|1176|la[\s-]?2a|distressor|prism|lynx|dangerous|chandler|emi|trident|"
    r"helios|focusrite\s+red|rupert|tube[\s-]?tech|summit|bricasti|lexicon\s+480|eventide|"
    r"otari|ampex|genelec|adam\s+s\d|barefoot|augspurger|dynaudio|neumann|telefunken|"
    r"u\s?47|u\s?67|u\s?87|c[\s-]?12|vintage\s+king|millennia|great\s+river|grace\s+design|"
    r"rme\s+adi|burl|antelope|dad\s+ax|crane\s+song|elysia|stam|shadow\s+hills)\b", re.I)
_JUNK = re.compile(
    r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|dust|rack\s?ears?|knobs?|faders?|"
    r"power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
    r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
    r"guitar|bass\s+amp|pedal|stomp\w*|plugins?|software|vst|aax|replacement|modules?\s+only|"
    r"capsule|transformers?|tubes?\s+only|heads?\s+only|meter\s+bridge|"
    r"sold|pending|dj|karaoke|pa\s+system|powered\s+mixer|"
    r"lot|bundle|collection|set\s+of|pair\s+of|pair|x\s?[2-9])\b", re.I)


def is_big_title(title: Optional[str]) -> bool:
    t = title or ""
    return bool(_BIG.search(t)) and not _JUNK.search(t)


def pick(rows: list, value_of: Callable, sales_of: Callable, scam_of: Optional[Callable] = None) -> list:
    """Pure. Single-item big-ticket ads, $2,000-$8,000 total, 25%+ under a used value
    backed by 3+ sales, biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or r.get("sold") or r.get("pending") or r.get("is_auction") \
                or (r.get("description") or "").startswith("Auction"):
            continue
        if (r.get("country") or "US") != "US" or "C$" in (r.get("price") or ""):
            continue
        if not is_big_title(r.get("title")):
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
            "Confirm the exact model, condition and what's included before you pay.")))
    out.sort(key=lambda r: -r["lane"]["pct"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers import finder_rows as FR, market_value as mv, freshness
    from scrapers.enrich import needs_repair
    from scrapers.deal_checks import scam_flags
    from scrapers.mixed_lot import multi_item_lot
    now = now or datetime.now(timezone.utc)
    rows = FR.clean(FR.recent_rows(DAYS, [], now, limit=4000, priced=True), cfg)
    rows = [r for r in rows if is_big_title(r.get("title")) and not multi_item_lot(r.get("title"))
            and not needs_repair(r["title"], r.get("description"))]
    rows = freshness.keep(rows)
    return pick(rows, lambda t, d=None: mv.value(t, d)[0], lambda t: mv.value_support(t).get("sold_n", 0),
                scam_flags)
