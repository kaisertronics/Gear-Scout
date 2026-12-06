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


def ask_draft(listing):
    """A friendly draft message asking the seller for photos, or None when the ad has a photo.
    Draft only: nothing is ever sent."""
    try:
        if not missing(listing):
            return None
        title = " ".join(str(listing.get("title") or "").split()).strip()
        what = title[:90] if title else "this listing"
        return ("Hi! I'm interested in your " + what + ". "
                "Could you send a few clear photos (front, back and any wear) before I come take a look? Thanks!")
    except Exception:
        return None


def photos_first(listings):
    """Stable reorder: ads with a photo first, no-photo ads after. Never drops anything."""
    try:
        items = list(listings or [])
        return [l for l in items if not missing(l)] + [l for l in items if missing(l)]
    except Exception:
        return listings


def tag(listing):
    """The tag text, or None when the listing has a photo."""
    return LABEL if missing(listing) else None
