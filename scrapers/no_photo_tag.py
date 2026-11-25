"""No-photo tag: a listing whose stored photo field is empty gets a small plain tag
asking the owner to request a photo. Stored data only; never raises."""

LABEL = "no photo, ask for one"


def missing(listing) -> bool:
    """True when the listing has no stored photo link (empty / blank / placeholder text)."""
    try:
        if not isinstance(listing, dict):
            return False
        v = listing.get("image_url")
        if v is None:
            v = listing.get("image")
        if v is None:
            v = listing.get("photo_url")
        if v is None:
            return True
        if isinstance(v, (list, tuple)):
            return not any(isinstance(x, str) and x.strip() for x in v)
        if not isinstance(v, str):
            return False
        return v.strip().lower() in ("", "none", "null", "nan")
    except Exception:
        return False


def tag(listing):
    """The tag text, or None when the listing has a photo."""
    return LABEL if missing(listing) else None
