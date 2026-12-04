"""Show-time note for heavy gear that ships: 'Heavy, freight may add about $X'.

Works from title/description only. No network, never raises. Only speaks when
the ad says the seller ships (scrapers/ship_tag.ship_status == 'ships').
"""
import re
from typing import Optional

# (regex on title+description, label, rough lbs, rough freight $)
HEAVY_TABLE = [
    (r"\bla[- ]?2a\b|\bla[- ]?3a\b|\bfairchild\b|\bpultec\b|\bmanley\b.*\b(vari|massive)", "tube gear", 30, 80),
    (r"\bssl\b.*\b(console|desk|sl ?4\d{3}|9000|duality|awS)\b|\bneve\b.*\b(console|desk|\d{4}\b)|\bapi\b.*\b(console|desk|legacy|1608|2488)\b|\btrident\b|\bconsole\b|\bmixing (desk|console)\b", "console", 150, 400),
    (r"\bmackie\b.*\b(32|40|48|8[- ]?bus|d8b|\bdesk\b)|\b(32|40|48)[- ]?ch(annel)?\b.*\b(desk|mixer|console)\b", "big desk", 120, 300),
    (r"\bns[- ]?10\b|\bgenelec\b.*\b8[0-9]{3}\b|\bgenelec\b.*\b(8|10|12)\"|\byamaha\b.*\bhs ?8\b|\bhs ?8\b|\badam\b.*\ba7x?\b|\ba7x?\b.*\badam\b|\bmonitors?\b.*\b(pair|set)\b|\b(pair|set)\b.*\bmonitors?\b", "monitors", 50, 120),
    (r"\bpower amp(lifier)?\b|\bcrown\b.*\b(xls|macro|dc)\b|\bqsc\b.*\bpl?x?\b|\bamcron\b", "power amp", 45, 100),
    (r"\b(rack|road case|flight case)\b.*\b(space|unit|ru|\d+u)\b|\b\d{1,2}u\b.*\brack\b|\bstudio rack\b|\brack\b.*\b(full|loaded)\b", "rack", 60, 120),
]
_COMPILED = [(re.compile(p, re.I | re.S), n, lb, usd) for p, n, lb, usd in HEAVY_TABLE]


def _text(listing) -> str:
    try:
        return " ".join(str(listing.get(k) or "") for k in ("title", "description"))[:3000]
    except Exception:
        return ""


def note(listing) -> Optional[str]:
    """Return 'Heavy, freight may add about $X' for heavy shipping gear, else None."""
    try:
        from scrapers.ship_tag import ship_status
        if ship_status(listing.get("title"), listing.get("description"), listing.get("source_name")) != "ships":
            return None
        text = _text(listing)
        if not text.strip():
            return None
        best = None
        for rx, _name, lbs, usd in _COMPILED:
            if rx.search(text) and (best is None or usd > best[1]):
                best = (lbs, usd)
        if best is None:
            return None
        return "Heavy (about %d lbs), freight may add about $%d" % best
    except Exception:
        return None
