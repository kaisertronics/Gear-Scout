"""Rack height from a listing title: '2U' for '2U', '1RU', '2-U', '3 RU', '2 rack units'. Pure text, no I/O.

Plain 'rack mount' with no size gives None. Model names like U87, U47, 'U 67' never match because
the digit must be 1-8, standing alone (not glued to a letter or digit before it), followed by U/RU.
"""
import re

_RE = re.compile(
    r"(?<![A-Za-z0-9.\-/])([1-8])[\s\-]?(?:RU|U|rack\s*units?)(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def units(title):
    """'2U' (1U-8U) when the title states a rack height, else None."""
    if not title or not isinstance(title, str):
        return None
    m = _RE.search(title)
    if not m:
        return None
    return m.group(1) + "U"
