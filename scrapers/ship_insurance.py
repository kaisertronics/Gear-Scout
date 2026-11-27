"""Insured-shipping note: a SHIPPED ad priced $800 or more gets a one-line reminder to ask the
seller about insured shipping. Stored text only; no network; never raises."""
import re

NOTE = "Ask the seller about insured shipping (damage claims are easier with insurance)."
MIN_PRICE = 800

_PICKUP = re.compile(
    r"\b(?:local\s+pick\s?-?up\s+only|pick\s?-?up\s+only|cash\s+only\s+local|"
    r"no\s+shipping|no\s+ship|not\s+shipping|will\s+not\s+ship|won'?t\s+ship|"
    r"cannot\s+ship|can'?t\s+ship|unable\s+to\s+ship|not\s+able\s+to\s+ship|"
    r"don'?t\s+ship|do\s+not\s+ship|does\s+not\s+ship|doesn'?t\s+ship|"
    r"local\s+only)\b", re.I)


def _price(listing):
    raw = listing.get("price")
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        m = re.search(r"\d[\d,]*(?:\.\d+)?", raw)
        if m:
            return float(m.group(0).replace(",", ""))
    return None


def _str(v):
    return v if isinstance(v, str) else ""


def applies(listing) -> bool:
    try:
        if not isinstance(listing, dict):
            return False
        p = _price(listing)
        if p is None or p < MIN_PRICE:
            return False
        title, desc = _str(listing.get("title")), _str(listing.get("description"))
        src = _str(listing.get("source_name")).lower()
        if "ebay" in src or "reverb" in src:
            return not _PICKUP.search(f"{title} \n {desc}".replace("’", "'"))
        from scrapers.ship_tag import ship_status
        return ship_status(title, desc, listing.get("source_name")) == "ships"
    except Exception:
        return False


def note(listing):
    """The one-line note, or None."""
    return NOTE if applies(listing) else None
