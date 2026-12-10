"""Show-time guess at shipping cost for LIGHT gear when the ad says it ships but lists no number.

Title/description only. No network, never raises. Returns e.g.
'Shipping about $15 (typical for this size)' or None (not a shipping ad, heavy gear, or unsure).
"""
import re
from typing import Optional

# (regex, rough shipping $) -- first match wins, so the more specific shapes come first.
_CLASSES = [
    (r"\b[234] ?u\b|\bmixer\b|\baudio interface\b|\binterface\b|\bmixing board\b", 45),
    (r"\bpedal\b|\bpre-?amp\b|\bchannel strip\b|\bcompressor\b|\blimiter\b|\bequali[sz]er\b|\beq\b|\b500[- ]?series\b|\blunchbox\b", 30),
    (r"\bspeakers?\b|\bmonitors?\b", 60),
    (r"\bmic\b|\bmicrophone\b", 15),
]
_COMPILED = [(re.compile(p, re.I), usd) for p, usd in _CLASSES]


def note(listing) -> Optional[str]:
    try:
        from scrapers.ship_tag import ship_status
        from scrapers import heavy_ship
        title = listing.get("title")
        desc = listing.get("description")
        if ship_status(title, desc, listing.get("source_name")) != "ships":
            return None
        if heavy_ship.note(listing):
            return None
        text = ("%s %s" % (title or "", desc or ""))[:3000]
        if not text.strip():
            return None
        # judge the kind of gear mostly by the title; fall back to the description
        for src in (str(title or ""), text):
            for rx, usd in _COMPILED:
                if rx.search(src):
                    return "Shipping about $%d (typical for this size)" % usd
        return None
    except Exception:
        return None
