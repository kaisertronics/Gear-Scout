"""Does a Facebook / Craigslist ad say the seller will ship? Reads only the saved
title and description (no network). Returns "ships", "pickup" or None (unsure)."""
import re
from typing import Optional

# Any of these wins over a "ship" phrase, so "no shipping" never reads as "ships".
_PICKUP = re.compile(
    r"\b(?:local\s+pick\s?-?up\s+only|pick\s?-?up\s+only|cash\s+only\s+local|"
    r"no\s+shipping|no\s+ship|not\s+shipping|will\s+not\s+ship|won'?t\s+ship|"
    r"cannot\s+ship|can'?t\s+ship|unable\s+to\s+ship|not\s+able\s+to\s+ship|"
    r"don'?t\s+ship|do\s+not\s+ship|does\s+not\s+ship|doesn'?t\s+ship|"
    r"local\s+only)\b", re.I)

_SHIPS = re.compile(
    r"\b(?:will\s+ship|can\s+ship|could\s+ship|able\s+to\s+ship|happy\s+to\s+ship|"
    r"ships|shipping\s+available|free\s+shipping|plus\s+shipping|\+\s*shipping|"
    r"shipped|ship\s+anywhere|ship\s+it|shipping\s+is\s+available|shipping\s+possible)\b", re.I)


def is_facebook_source(source_name: Optional[str]) -> bool:
    """Facebook ads are stored as "FB Marketplace — <region>" / "FB — <group>" (not "Facebook ...")."""
    src = (source_name or "").lower().strip()
    return "facebook" in src or src == "fb" or src.startswith(("fb ", "fb-", "fb—"))


def ship_status(title: Optional[str], description: Optional[str], source_name: Optional[str]) -> Optional[str]:
    src = (source_name or "").lower()
    if not is_facebook_source(src) and "craigslist" not in src:
        return None
    text = f"{title or ''} \n {description or ''}".replace("’", "'")
    if _PICKUP.search(text):
        return "pickup"
    if _SHIPS.search(text):
        return "ships"
    return None
