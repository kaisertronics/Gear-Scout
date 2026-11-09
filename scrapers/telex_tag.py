"""Show-time helper: should a cheap Deals card get an "On your Telex List" flag?"""

CHEAP_LIMIT = 150


def needs_tag(listing) -> bool:
    """True when the ad matches the owner's Telex List terms and its used value is under $150."""
    try:
        if not listing.get("wanted"):
            return False
        ref = str((listing.get("comp") or {}).get("ref") or "").replace("$", "").replace(",", "").strip()
        return float(ref) < CHEAP_LIMIT
    except (ValueError, AttributeError, TypeError):
        return False
