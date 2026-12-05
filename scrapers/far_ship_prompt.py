"""Show-time prompt: ads more than FAR_MILES away whose text never says ship/shipping get a
copy-ready question for the seller. Pure function; no network, no database, sends nothing.
Returns the line, or '' when the ad is near, has no distance, or already mentions shipping.
"""
import re

FAR_MILES = 500
PROMPT = "Would you ship this? Price to ZIP ___"

_SHIP = re.compile(r"\bship(?:s|ped|ping|per)?\b|\bshipping\b", re.I)
_SKIP_SOURCES = ("ebay", "reverb")  # these already ship


def far_ship_prompt(distance, source_name, title, description=None) -> str:
    try:
        if isinstance(distance, bool) or not isinstance(distance, (int, float)):
            return ""
        if distance <= FAR_MILES:
            return ""
        src = str(source_name or "").lower()
        if any(s in src for s in _SKIP_SOURCES):
            return ""
        if not str(title or "").strip():
            return ""
        if _SHIP.search(str(title or "") + " " + str(description or "")):
            return ""
        return PROMPT
    except Exception:
        return ""
