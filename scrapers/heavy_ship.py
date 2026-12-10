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
    (r"\b(studer|ampex|otari)\b.*\b(a[- ]?(80|800|810|820)|b[- ]?67|j[- ]?37|atr[- ]?102|mm[- ]?1200|mx[- ]?5050|mtr[- ]?(10|90)|350|351|440)\b|\b(reel[- ]to[- ]reel|tape machine)\b.*\b(studer|ampex|otari)\b", "tape machine", 150, 300),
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


def freight_usd(listing) -> int:
    """Rough freight dollars for the ad (same match as note()), or 0 when note() says nothing."""
    try:
        if not note(listing):
            return 0
        text = _text(listing)
        best = 0
        for rx, _name, _lbs, usd in _COMPILED:
            if rx.search(text) and usd > best:
                best = usd
        return int(best)
    except Exception:
        return 0


def adjust_offer(offer, listing):
    """Show-time: a copy of the suggested-offer dict with rough freight taken off the amount
    (never below 50% of the original suggestion) plus a 'freight_line'. Unchanged when no freight."""
    try:
        if not offer or not offer.get("amount"):
            return offer
        usd = freight_usd(listing)
        if usd <= 0:
            return offer
        orig = int(offer["amount"])
        new = max(orig - usd, int(-(-orig * 0.5 // 1)))
        new = int(round(new / 5.0)) * 5
        new = max(new, int(-(-orig * 0.5 // 1)))
        if new >= orig:
            return offer
        out = dict(offer)
        out["amount"] = new
        out["orig_amount"] = orig
        out["freight_line"] = ("Includes about $%d rough freight: your out-the-door price lands near $%s"
                               % (usd, format(new + usd, ",")))
        msg = out.get("msg")
        if msg:
            out["msg"] = msg.replace("$%s" % format(orig, ","), "$%s" % format(new, ","), 1)
        return out
    except Exception:
        return offer
