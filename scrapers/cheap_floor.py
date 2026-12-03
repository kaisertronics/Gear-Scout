"""Item 460: hide very cheap ads that are not recognizable studio gear.

Show-time only, stored data only. An ad priced under FLOOR dollars stays
visible only when its title names a studio brand from enrich's existing brand
list (consumer-grade brands such as Sony/Zoom/Behringer do not count).
Ads with no price are left alone.
"""
from typing import Optional

from scrapers import enrich

FLOOR = 30.0


def _studio_brand(title: Optional[str]) -> bool:
    brand = enrich.canonical_brand(title)
    return bool(brand) and brand not in enrich._CONSUMER_BRANDS


def keep_row(row: dict) -> bool:
    """True when the ad should stay on the page."""
    value = enrich.parse_price(row.get("price"))
    if value is None or value >= FLOOR:
        return True
    return _studio_brand(row.get("title"))


def apply(rows: list) -> list:
    """Drop cheap non-studio ads. Never raises; on any error returns rows unchanged."""
    try:
        return [r for r in rows if keep_row(r)]
    except Exception:
        return rows
