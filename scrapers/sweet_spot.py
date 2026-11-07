"""Sweet-spot ordering for Home's "New since you last looked" list.
Within each day, mics and preamps priced $300 to $950 come first (newest first), then
everything else from that day (newest first). Newest day stays first. Pure: no I/O."""
from typing import Callable, Optional

LOW, HIGH = 300, 950


def is_mic_or_preamp(item: dict) -> bool:
    """A real mic (mic_focus.classify, outboard targets excluded) or a preamp / strip ad (preamp_lane)."""
    title = item.get("title") or ""
    try:
        from scrapers import mic_focus, preamp_lane
        t = mic_focus.classify(title)
        if t and not t.get("outboard"):
            return True
        return preamp_lane.is_lane_title(title)
    except Exception:
        return False


def in_sweet_spot(item: dict) -> bool:
    from scrapers.enrich import parse_price
    try:
        p = parse_price(item.get("price"))
    except Exception:
        return False
    if p is None or not (LOW <= p <= HIGH):
        return False
    return is_mic_or_preamp(item)


def sweet_first(items: list, listed_fn: Callable, is_sweet: Optional[Callable] = None) -> list:
    """Reorder items (already newest first). Days keep their order; inside a day the sweet-spot
    items go first. Returns a new list; on any problem returns the items unchanged."""
    try:
        is_sweet = is_sweet or in_sweet_spot
        days, order = {}, []
        for it in items:
            day = str(listed_fn(it) or "")[:10]
            if day not in days:
                days[day] = ([], [])
                order.append(day)
            days[day][0 if is_sweet(it) else 1].append(it)
        out = []
        for day in order:
            out.extend(days[day][0])
            out.extend(days[day][1])
        return out if len(out) == len(items) else list(items)
    except Exception:
        return list(items)
