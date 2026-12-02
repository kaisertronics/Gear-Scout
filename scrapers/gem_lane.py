"""Under-$500 gems lane. Home gets a small strip of FRESH for-sale mics and preamps that cost
under $500 AND are at least 30% under their used value, best discount first.

  is_gem_title — pure: title -> True for a mic or preamp ad (not a cable, case, part or wanted ad)
  pick / find  — the Home list (one windowed read; cached finder), same pattern as preamp_lane
Values come from market_value (same as the cards). Rough values are skipped. Read-only.
Freshness is applied by Home exactly as for the other strips (scrapers/freshness.py)."""
import re
from datetime import datetime, timezone
from typing import Callable, Optional

DAYS = 7                # fresh ads only (Home also checks FEED_RECENT_DAYS)
MAX_PRICE = 500         # total cost must be under this
MIN_VALUE = 150         # a used value below this is probably a part or a mismatch
MIN_UNDER_PCT = 30      # ask at least this far under the used value
MAX_UNDER_PCT = 75      # further under is usually the wrong model
LIMIT = 8

_MIC = re.compile(r"\b(?:mics?|microphones?|condenser|ribbon|ldc|sm7\w*|u87\w*|u47\w*|c414|km84|e47)\b", re.I)
_PRE = re.compile(r"\b(?:pre[\s-]?amps?|mic[\s-]?pres?|channel\s+strips?|1073|610|312a?|lunchbox|dual\s+mono)\b", re.I)
_JUNK = re.compile(r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|shock\s?mounts?|pop\s+filters?|windscreens?|"
                   r"clips?|knobs?|power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
                   r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
                   r"guitar|bass|amp(?:lifier)?\s+head|dj|karaoke|pa\s+system|headset|lavalier?|lav|wireless|"
                   r"plugin|software|vst|pedal|capsule\s+only|grille\s+only|body\s+only)\b", re.I)
# Generic marketplace knockoffs ("Silver TLM103 Neumann Wired Condenser Microphone Matte US STOCK"):
# a 55% "discount" on a fake is not a gem.
_KNOCKOFF = re.compile(r"\b(?:matte|us\s+stock|fast\s+shipping|wired\s+(?:condenser\s+|studio\s+)?microphone|usb\s+condenser|metal\s+shell)\b", re.I)


def is_gem_title(title: Optional[str]) -> bool:
    """A mic or preamp ad, not an accessory, a part, a knockoff or a wanted ad."""
    t = title or ""
    return bool(_MIC.search(t) or _PRE.search(t)) and not _JUNK.search(t) and not _KNOCKOFF.search(t)


def pick(rows: list, value_of: Callable, supported: Callable) -> list:
    """Pure. Mic / preamp ads under $500 and 30%+ under a trustworthy used value, biggest discount first."""
    from scrapers.finder_rows import total_cost
    out, seen = [], set()
    for r in rows:
        if r.get("url") in seen or (r.get("description") or "").startswith("Auction") or "C$" in (r.get("price") or ""):
            continue
        if not is_gem_title(r.get("title")):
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
        ask = f"${cost:,.0f} ask" if qty < 2 else f"${unit:,.0f} each (${cost:,.0f} for {qty})"
        far = pct >= 60  # ask is 40% or less of the used value: unusually far under
        check = ("Unusually far under the usual price: check it is the real model (not a clone, part or mislabel) before paying."
                 if far else "Check the exact model and what's included.")
        lane = {"value": round(value), "cost": round(cost), "pct": pct}
        if far:
            lane["far_under"] = True
        out.append(dict(r, lane=lane, finder_note=f"Used value ~${value:,.0f} vs {ask} ({pct}% under). {check}"))
    out.sort(key=lambda r: -r["lane"]["pct"])
    return out[:LIMIT]


def find(cfg: dict, now: Optional[datetime] = None) -> list:
    from scrapers import finder_rows as FR, market_value as mv
    from scrapers.enrich import needs_repair
    now = now or datetime.now(timezone.utc)
    terms = ["%mic%", "%microphone%", "%condenser%", "%ribbon%", "%pre%amp%", "%preamp%", "%channel strip%",
             "%1073%", "%610%", "%312%"]
    rows = FR.clean(FR.recent_rows(DAYS, terms, now, limit=3000, priced=True), cfg)
    from scrapers.odd_gear import is_contradictory_dynamic
    rows = [r for r in rows if not needs_repair(r["title"], r.get("description"))
            and not is_contradictory_dynamic(r)]
    try:  # show-time only: cheap non-studio mixers are not gems
        from scrapers.cheap_mixer import keep_rows
        rows = keep_rows(rows, FR.total_cost)
    except Exception:
        pass
    return pick(rows, lambda t: mv.value(t)[0], lambda t: not mv.value_support(t)["thin"])
