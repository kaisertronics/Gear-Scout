"""Tag only: a title that says "sale", "Black Friday" or "Cyber Monday" and has no
private-seller wording probably comes from a shop. Nothing is hidden or re-priced."""
import re

_SALE = re.compile(r"\b(?:sale|black\s*friday|cyber\s*monday)\b", re.I)
_FOR_SALE = re.compile(r"\bfor\s+sale\b(?:\s+by\s+owner)?", re.I)
_PRIVATE = re.compile(
    r"\b(?:selling|sell|my|mine|i'?m|i\s+am|i\s+have|obo|o\.b\.o|or\s+best\s+offer"
    r"|local\s+pick\s*-?up|must\s+sell|fsbo|trade|firm)\b",
    re.I,
)


def looks_like_shop_ad(title, description=""):
    """True when the title has sale wording (not 'for sale') and no private-seller cues."""
    t = title or ""
    if _PRIVATE.search(t) or _PRIVATE.search(description or ""):
        return False
    return bool(_SALE.search(_FOR_SALE.sub(" ", t)))
