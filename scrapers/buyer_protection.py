"""One short plain-English buyer-protection line for a listing card.
Show-time only: reads the listing's saved fields, no network, no DB changes."""
import re

_CHECKOUT = re.compile(r"\b(?:checkout|check\s+out\s+with|buy\s+now\s+with\s+shipping)\b", re.I)


def buyer_protection(l) -> str:
    """Return the line for this listing, or '' when there is nothing clear to say."""
    try:
        get = l.get if hasattr(l, "get") else (lambda k, d=None: l[k])
        src = str(get("source_name") or get("source") or "").lower()
        if "reverb" in src:
            return "Reverb buyer protection"
        if "ebay" in src:
            return "eBay money-back guarantee"
        fb = "facebook" in src or src.startswith("fb ") or src.startswith("fb-") or src == "fb"
        if fb or "craigslist" in src:
            shipping = get("shipping")
            text = f"{get('title') or ''} {get('description') or ''}"
            shipped = isinstance(shipping, (int, float)) and not isinstance(shipping, bool)
            src = "facebook" if fb else src
            if fb:
                if shipped or _CHECKOUT.search(text):
                    return "Facebook checkout protection"
            # Not a clear shipped checkout: treat as a local cash deal.
            from scrapers.ship_tag import ship_status
            if ship_status(get("title"), get("description"), src) == "ships":
                return ""  # seller says they ship but it is not a checkout sale: say nothing
            return "Cash local: no buyer protection"
    except Exception:
        return ""
    return ""
