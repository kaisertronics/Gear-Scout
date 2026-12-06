"""Show-time tag: Facebook ads over FAR_MILES away that don't say the seller ships."""
from typing import Optional

FAR_MILES = 1500


def far_tag(distance, source_name, title, description) -> Optional[int]:
    """Return miles (int) when the ad is far-away pickup-only, else None."""
    try:
        from scrapers.ship_tag import is_facebook_source, ship_status
        if not is_facebook_source(source_name):  # stored as "FB Marketplace — ...", not "Facebook ..."
            return None
        if isinstance(distance, bool) or not isinstance(distance, (int, float)):
            return None
        if distance <= FAR_MILES:
            return None
        if ship_status(title, description, source_name) == "ships":
            return None
        return int(round(distance))
    except Exception:
        return None
