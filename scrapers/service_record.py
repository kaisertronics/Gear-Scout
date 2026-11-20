"""Service-record tag: does the ad say the unit was recapped / serviced /
re-tubed / tech-checked / refurbished by a named tech?

Show-time only, from the stored title and description. No network calls.
Never raises; returns a short label or None.
"""
import re
from typing import Optional

# Wording that cancels a "serviced" claim ("needs service", "not serviced"...).
_NEG = re.compile(
    r"\b(?:needs?|needing|in\s+need\s+of|due\s+for|overdue\s+for|never|not|isn'?t|hasn'?t\s+been|has\s+not\s+been|"
    r"haven'?t\s+been|no|without|un|ready\s+for|could\s+use|might\s+need|will\s+need|should\s+be|to\s+be|"
    r"won'?t\s+need|probably\s+needs?)\s+(?:a\s+|an\s+|the\s+|any\s+|been\s+|full\s+|proper\s+|recent\s+|new\s+)?"
    r"(?:re-?cap(?:ped|s)?|service[ds]?|servicing|tech(?:ed|[- ]checked)|refurb(?:ished|ed)?|re-?tub(?:ed|e))\b"
    r"|\bun-?serviced\b|\bun-?recapped\b|\bnot\s+been\s+serviced\b|\bneeds?\s+(?:a\s+)?(?:re-?cap|service|tubes?)\b",
    re.I)

_POS = [
    ("Recapped", re.compile(r"\bre-?cap(?:ped)?\b|\bfully\s+recapped\b|\bnew\s+caps?\b|\bcaps?\s+replaced\b", re.I)),
    ("New tubes", re.compile(r"\bnew\s+(?:\w+\s+)?tubes?\b|\bre-?tubed\b|\btubes?\s+(?:were\s+)?replaced\b", re.I)),
    ("Serviced", re.compile(
        r"\b(?:professionally\s+|fully\s+|recently\s+|just\s+|freshly\s+)?serviced\b"
        r"|\bservice[- ]record\b|\bservice\s+and\s+calibrat\w+\b"
        r"|\btech(?:nician)?[- ](?:checked|serviced|tested|inspected)\b"
        r"|\b(?:checked|serviced|refurbished|refurbed|restored|calibrated|overhauled|bench[- ]tested)\s+by\s+[A-Z][\w.&'-]+",
        re.I)),
    ("Refurbished", re.compile(r"\b(?:refurbished|refurbed|restored)\b", re.I)),
]

# "...by a named tech": needs a capitalised name after "by" (case-sensitive check).
_BY_TECH = re.compile(r"\b(?:[Rr]efurbished|[Rr]efurbed|[Ss]erviced|[Rr]estored|[Cc]hecked|[Cc]alibrated|[Oo]verhauled)\s+by\s+[A-Z][\w.&'-]+")


def service_record(title: Optional[str], description: Optional[str]) -> Optional[str]:
    """Return 'Recapped' / 'New tubes' / 'Serviced' / 'Refurbished' when the ad
    claims work was done, else None. Negative phrasing blocks the tag."""
    try:
        text = (title or "") + "\n" + (description or "")[:1500]
        if not text.strip():
            return None
        if re.search(r"\bas[- ]is\b|\bfor\s+parts\b", text, re.I):
            return None
        # Remove negated claims first, then look for a real one in what is left.
        cleaned = _NEG.sub(" ", text)
        for label, rx in _POS:
            if label == "Refurbished":
                # plain "refurbished" only counts with a named tech ("refurbished by Dave at X")
                if _BY_TECH.search(cleaned):
                    return label
                continue
            m = rx.search(cleaned)
            if m:
                if label == "Serviced" and re.match(r"(?i)(?:checked|serviced|refurbished|refurbed|restored|calibrated|overhauled|bench[- ]tested)\s+by", m.group(0)) \
                        and not _BY_TECH.search(cleaned):
                    continue
                return label
        return None
    except Exception:
        return None
