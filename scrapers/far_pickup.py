"""Show-time tag: Facebook ads over FAR_MILES away that don't say the seller ships."""
from typing import Optional

FAR_MILES = 1500


def far_tag(distance, source_name, title, description) -> Optional[int]:
    """Return miles (int) when the ad is far-away pickup-only, else None."""
    try:
        if "facebook" not in (source_name or "").lower():
            return None
        if isinstance(distance, bool) or not isinstance(distance, (int, float)):
            return None
        if distance <= FAR_MILES:
            return None
        from scrapers.ship_tag import ship_status
        if ship_status(title, description, source_name) == "ships":
            return None
        return int(round(distance))
    except Exception:
        return None
