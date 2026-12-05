"""Studio-monitor bargain strip (item 409, slice 1). Home gets a small strip of FRESH for-sale
studio monitors (Yamaha NS-10M, ATC, Auratone, Hedd, Genelec) at least 25% under their used value.
A pair ad is compared to two used units. Best discount first, max 8.

  is_monitor_title — pure: title -> True for a studio-monitor ad (not a stand, cable, part or wanted ad)
  pick / find      — the Home list (one windowed read; cached finder), same pattern as gem_lane
Values come from market_value. Rough values are skipped. Read-only: sends nothing (no push/email/post).
Freshness is applied by Home exactly as for the other strips (scrapers/freshness.py)."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # fresh ads only (Home also checks FEED_RECENT_DAYS)
MAX_PRICE = 2000        # total cost must be under this (owner's usual budget ceiling)
MIN_VALUE = 150         # a used value below this is probably a part or a mismatch
MIN_UNDER_PCT = 25      # ask at least this far under the used value
MAX_UNDER_PCT = 75      # further under is usually the wrong model
LIMIT = 8

_MONITOR = re.compile(
    r"\b(?:ns[\s-]?10m\b|yamaha\s+ns[\s-]?10|atc\s*(?:scm|\d)\w*|atc\s+(?:studio|monitors?|speakers?)|auratones?|hedd|genelec)\b", re.I)
# Monitor PARTS sold alone (crossovers, bare cabinets, a lone woofer/tweeter): not a working speaker.
_PARTS_ONLY = (r"woofers?\s+only|tweeters?\s+only|drivers?\s+only|cabinets?\s+only|empty\s+cabinets?|"
               r"(?:crossovers?|cabinets?)\s*(?:only|[/&+]\s*(?:crossovers?|cabinets?)|and\s+(?:crossovers?|cabinets?))|"
               r"(?:oem\s+)?crossovers?\s+only|oem\s+crossovers?|parts\s+only")
_JUNK = re.compile(
    r"\b(?:" + _PARTS_ONLY + r"|cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|grilles?|foam|pads?|isolation|isolators?|"
    r"knobs?|power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|woofers?\s+only|"
    r"tweeters?\s+only|drivers?\s+only|for\s+parts|not\s+working|broken|blown|repair|as[\s-]is|wanted|wtb|"
    r"looking\s+for|iso|trade\s+only|guitar|bass\s+amp|dj|karaoke|pa\s+system|headphones?|"
    r"plugin|software|vst|pedal|replacement|cabinet\s+only|amp\s+module|plate\s+amp|controllers?|remote|"
    r"displays?|omron|central\s+station|power\s+amp(?:lifier)?s?|subwoofers?|subs?|mismatched|empty\s+cabinets?|crossovers?\s+only)\b", re.I)
_KNOCKOFF = re.compile(r"\b(?:replica|clone|style|inspired|fast\s+shipping|us\s+stock)\b", re.I)


_PARTS_RE = re.compile(r"\b(?:" + _PARTS_ONLY + r")\b", re.I)


def is_monitor_parts_only(title: Optional[str]) -> bool:
    """A studio-monitor ad that is only parts (crossover, cabinets, one driver)."""
    t = title or ""
    return bool(_MONITOR.search(t)) and bool(_PARTS_RE.search(t))


def is_monitor_title(title: Optional[str]) -> bool:
    """A studio-monitor ad, not an accessory, a part, a knockoff or a wanted ad."""
    t = title or ""
    return bool(_MONITOR.search(t)) and not _JUNK.search(t) and not _KNOCKOFF.search(t)


def pick(rows: list, value_of: Callable, supported: Callable) -> list:
    """Pure. Monitor ads under budget and 25%+ under a trustworthy used value (a pair is compared
    to two units), biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or (r.get("description") or "").startswith("Auction") or "C$" in (r.get("price") or ""):
            continue
        if not is_monitor_title(r.get("title")):
            continue
        cost = total_cost(r)
        if not cost or cost >= MAX_PRICE:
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
        ask = f"${cost:,.0f} ask" if qty < 2 else f"${cost:,.0f} for the pair (2 x ${value:,.0f} = ${value * 2:,.0f})"
        out.append(dict(r, lane={"value": round(value), "cost": round(cost), "pct": pct}, finder_note=(
            f"Used value ~${value:,.0f} each vs {ask} ({pct}% under). Check the exact model, condition and that both work.")))
    out.sort(key=lambda r: -r["lane"]["pct"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers import finder_rows as FR, market_value as mv
    from scrapers.enrich import needs_repair
    now = now or datetime.now(timezone.utc)
    terms = ["%ns-10%", "%ns10%", "%atc%", "%auratone%", "%hedd%", "%genelec%", "%studio monitor%"]
    rows = FR.clean(FR.recent_rows(DAYS, terms, now, limit=3000, priced=True), cfg)
    rows = [r for r in rows if not needs_repair(r["title"], r.get("description"))]
    try:  # show-time only: cheap non-studio gear is not a bargain
        from scrapers.cheap_mixer import keep_rows
        rows = keep_rows(rows, FR.total_cost)
    except Exception:
        pass
    return pick(rows, lambda t: mv.value(t)[0], lambda t: not mv.value_support(t)["thin"])
