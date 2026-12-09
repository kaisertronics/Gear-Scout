"""One 0-100 seller trust number for eBay / Reverb cards.

Combines two things Gear Scout already has saved (no network calls):
  * the seller rating badge ("<percent>|<count>" from scrapers/seller_rep.py)
  * repeat-scam signs: scam wording (deal_checks.scam_flags), a serial number
    seen in another seller's ad, a photo seen on an older ad from someone else.
Pure function: score() returns None when there is nothing to go on.
"""
from typing import Optional

from scrapers import seller_rep


def _is_ebay_reverb(source_name) -> bool:
    s = str(source_name or "").lower()
    return "ebay" in s or "reverb" in s


def _feedback_part(stored) -> tuple[Optional[int], str]:
    """(0-100 or None, note). Note explains what is missing / thin."""
    if not stored or not isinstance(stored, str) or "|" not in stored:
        return None, "no feedback data"
    ps, _, cs = stored.partition("|")
    p, c = seller_rep._num(ps), seller_rep._num(cs)
    if p is None and c is None:
        return None, "no feedback data"
    note = ""
    if p is None:
        n = int(c)
        s = 85 if n >= 1000 else 75 if n >= 100 else 60 if n >= 10 else 45
        return s, "no rating percent"
    if p >= 99.5:
        s = 100
    elif p >= 98:
        s = 90
    elif p >= 95:
        s = 70
    elif p >= 90:
        s = 45
    else:
        s = max(0, int(45 - (90 - p) * 4))
    if c is None:
        s, note = min(s, 85), "no sales count"
    elif c < 10:
        s, note = min(s, 60), "under 10 sales"
    elif c < 50:
        s = min(s, 85)
    return s, note


def score(seller_rep_stored=None, source_name=None, scam_flags=(), serial_repeat=None,
          stolen_photo=None) -> Optional[dict]:
    """{'score': 0-100, 'tip': text, 'level': 'good'|'ok'|'low'} or None (no chip)."""
    if not _is_ebay_reverb(source_name):
        return None
    fb, fb_note = _feedback_part(seller_rep_stored)
    signs = [str(x) for x in (scam_flags or ()) if x]
    if serial_repeat:
        signs.append("serial number also in another seller's ad")
    if stolen_photo:
        signs.append("photo also on an older ad from a different seller")
    if fb is None and not signs:
        return None
    scam = max(0, 100 - 30 * len(signs))
    if fb is None:
        total = min(scam, 70)
    else:
        total = round(0.7 * fb + 0.3 * scam)
    total = max(0, min(100, int(total)))
    missing = []
    if fb is None:
        missing.append("no feedback data")
    elif fb_note:
        missing.append(fb_note)
    tip = f"Seller trust {total}/100. "
    tip += ("Repeat-scam check: " + "; ".join(signs) + ". ") if signs else "No repeat-scam signs seen. "
    if missing:
        tip += "Missing: " + ", ".join(missing) + ". "
    tip += "Built from saved data only; a guide, not a guarantee."
    level = "good" if total >= 80 else "ok" if total >= 55 else "low"
    return {"score": total, "tip": tip, "level": level}
