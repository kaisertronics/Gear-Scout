"""Show-time only: move far pickup-only ads after the rest (nothing is dropped)."""


def _is_far(l):
    from scrapers.far_pickup import far_tag
    from scrapers.ship_tag import is_facebook_source, ship_status
    src = l.get("source_name")
    if far_tag(l.get("distance"), src, l.get("title"), l.get("description")) is not None:
        return True
    d = l.get("distance")
    if (is_facebook_source(src) and isinstance(d, (int, float)) and not isinstance(d, bool)
            and d > 1000 and ship_status(l.get("title"), l.get("description"), src) != "ships"):
        return True
    return False


def far_last(listings):
    """Return a new list: near/shipping ads first, far pickup-only ads after, order kept."""
    try:
        if listings is None:
            return listings
        items = list(listings)
        near, far = [], []
        for l in items:
            (far if _is_far(l) else near).append(l)
        return near + far
    except Exception:
        return listings
