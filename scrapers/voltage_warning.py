"""Spot ads that say the gear is built for non-US voltage (tag only, no network).

Conservative: 220/230/240V, 100V (Japan) or "export model/version/voltage".
Ads that are switchable, universal or list a range (120/240V, 110/220,
100-240V, auto-switching) are fine and never flagged.
"""
import re

_SAFE = re.compile(
    r"universal|auto[- ]?(switch|volt|sens)|switchable|selectable|"
    r"\b1[012]\d ?v?\s*(/|-|to|or|and)\s*2[234]0 ?v?\b|"
    r"\b100 ?v?\s*(-|to)\s*2[34]0 ?v?\b|"
    r"\b2[234]0 ?v?\s*(/|-|to|or)\s*1[012]\d ?v?\b",
    re.I,
)
_HIT = re.compile(
    r"\b2[234]0 ?v(olts?)?\b|"
    r"\b2[234]0 ?vac\b|"
    r"\b100 ?v(olts?)?\b|"
    r"\bexport (model|version|voltage)\b|"
    r"\bjapan(ese)? (model|version|voltage|domestic)\b",
    re.I,
)


def needs_converter(title, description=None) -> bool:
    text = f"{title or ''} {description or ''}"
    if not text.strip():
        return False
    if _SAFE.search(text):
        return False
    return bool(_HIT.search(text))
