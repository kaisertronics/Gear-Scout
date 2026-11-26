"""Untested tag: an ad whose own words say the gear was never tested gets a small plain tag
telling the owner to ask whether it powers on. Stored text only; never raises."""
import re

LABEL = "untested, ask if it powers on"

_FIELDS = ("title", "description", "body", "desc", "text", "details")

_PAT = re.compile(
    r"\b(?:untested"
    r"|not\s+(?:been\s+)?tested"
    r"|(?:have\s*n[o']?t|hasn[o']?t|haven['’]?t|hasn['’]?t)\s+(?:been\s+)?tested"
    r"|never\s+(?:been\s+)?tested"
    r"|un-tested)\b",
    re.I,
)


def untested(listing) -> bool:
    """True when the title or description says the item is untested / never tested."""
    try:
        if not isinstance(listing, dict):
            return False
        parts = []
        for k in _FIELDS:
            v = listing.get(k)
            if isinstance(v, str) and v.strip():
                parts.append(v)
        if not parts:
            return False
        text = " ".join(parts).replace("’", "'")
        return bool(_PAT.search(text))
    except Exception:
        return False


def tag(listing):
    """The tag text, or None when the ad does not say it is untested."""
    return LABEL if untested(listing) else None
