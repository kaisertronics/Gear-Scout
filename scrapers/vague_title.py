"""Vague-title check for the Home "New since you last looked" cards (show-time only).

A title like "DBX EQ's" or "Neve preamp" names a brand and a kind of gear but no
model, so no used-price comparison is possible. The card shows a small gray
"model not named" chip instead of a price verdict. Nothing is stored, hidden or sent.

Conservative on purpose: any digit in the title, a multi-brand title, a long title
or an ad that already has a comp all count as "specific enough", so we say nothing.
"""
import re

_GEAR = re.compile(
    r"\b(?:eqs?|equali[sz]ers?|preamps?|pre-amps?|compressors?|limiters?|channel strips?|mic pres?|"
    r"mics?|microphones?|consoles?|mixers?|outboard|processors?|interfaces?|monitors?|speakers?)\b", re.I)
_MAX_WORDS = 7


def vague_title(title, has_comp=False) -> bool:
    """True when the title has a known brand and a gear word but no model name or number,
    and no comp was found. False on any doubt or error."""
    try:
        if has_comp:
            return False
        t = (title or "").strip()
        if not t or len(t.split()) > _MAX_WORDS:
            return False
        if re.search(r"\d", t):  # a model number, size or count: specific enough
            return False
        if not _GEAR.search(t):
            return False
        from scrapers.enrich import canonical_brand, model_key
        if not canonical_brand(t) or model_key(t):
            return False
        from scrapers.mixed_lot import mixed_lot
        if mixed_lot(t):  # already tagged as a mixed lot / no model named elsewhere
            return False
        return True
    except Exception:
        return False
