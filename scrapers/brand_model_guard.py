"""Same-model-different-brand guard (show time only).

A Telex term like "Yamaha PM1000" also matches "Mitsubishi PM-1000 motor
controller" through the model number alone. When the term names a brand, the
ad title clearly names a different known brand, and the ad never mentions the
term's brand, the ad is not what was asked for. Starred ads always stay.
Nothing is deleted; this only decides what to show.
"""
import re
from typing import Iterable, Optional


def _brand_aliases(brand: str) -> list:
    from scrapers.enrich import _ALIAS_TO_BRAND
    return [a for a, c in _ALIAS_TO_BRAND.items() if c == brand]


def term_brand_mismatch(term: Optional[str], title: Optional[str]) -> bool:
    """True when `title` carries a different known brand than `term` and
    never names the term's brand. Fails open (False) on anything unclear."""
    try:
        from scrapers.enrich import canonical_brand
        t = (title or "").lower()
        tb = canonical_brand(term)
        if not tb or not re.search(r"\d", term or ""):
            return False  # brand-only or model-less terms: nothing model-specific to collide
        ab = canonical_brand(t)
        if not ab or ab == tb:
            return False
        for alias in _brand_aliases(tb):
            if re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", t):
                return False  # the ad names the wanted brand too ("Neve 1073 clone by Warm Audio")
        return True
    except Exception:
        return False


def wrong_brand_only(terms: Iterable[str], title: Optional[str], favorite=False) -> bool:
    """True when every matched term is a different-brand collision and the ad
    is not starred."""
    if favorite:
        return False
    terms = [t for t in (terms or []) if str(t).strip()]
    return bool(terms) and all(term_brand_mismatch(t, title) for t in terms)
