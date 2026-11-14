"""Mic alone estimate: when a mic ad names a shock mount, case or power supply,
subtract typical used values of those parts from the ask. Show-time only, pure,
never raises, no database access."""
import re
from typing import Optional

from scrapers.prebuy_questions import _MIC

# (label, regex, typical used low, high) - conservative, midpoint is used
PARTS = [
    ("shock mount", re.compile(r"\b(?:shock\s?mount|spider(?:\s?mount)?)\b", re.I), 40, 100),
    ("case", re.compile(r"\b(?:(?:original|orig|flight|hard|road|travel|wooden|wood|hardshell|hard-shell)\s+case|"
                        r"hard\s?case|flight\s?case|(?:with|w/|and|\+|plus)\s+(?:a\s+|the\s+)?case|"
                        r"case\s+(?:included|and|\+))\b", re.I), 40, 80),
    ("power supply", re.compile(r"\b(?:power\s?supply|psu)\b", re.I), 80, 250),
]
_NEG = r"(?:no|not|without|w/o|missing|lacks?|lacking)\b[^.;\n]{0,25}?"
_NEGATED = re.compile(
    r"\b" + _NEG + r"\b(?:case|shock\s?mount|mount|spider|power\s?supply|psu)\b|"
    r"\b(?:case|shock\s?mount|mount|spider|power\s?supply|psu)\b\s+(?:is\s+|are\s+)?"
    r"(?:not\s+included|missing|not\s+incl\w*)", re.I)
MIN_FRACTION = 0.40
MIN_ASK = 100


def mic_alone(title: Optional[str], description: Optional[str], price, category: Optional[str] = None) -> Optional[dict]:
    """{"alone": int, "parts": [names], "deduct": int, "label": str} or None."""
    try:
        ask = float(price)
        if ask < MIN_ASK:
            return None
        text = f"{title or ''} {description or ''}"
        if not (_MIC.search(text) or "mic" in (category or "").lower()):
            return None
        if _NEGATED.search(text):
            return None
        found = [(n, (lo + hi) / 2) for n, rx, lo, hi in PARTS if rx.search(text)]
        if not found:
            return None
        deduct = sum(v for _, v in found)
        alone = ask - deduct
        if alone <= 0 or alone < MIN_FRACTION * ask:
            return None
        names = [n for n, _ in found]
        return {"alone": int(round(alone / 5.0) * 5), "parts": names, "deduct": int(round(deduct)),
                "label": f"Mic alone ≈ ${int(round(alone / 5.0) * 5):,} (kit includes {' + '.join(names)})"}
    except Exception:
        return None
