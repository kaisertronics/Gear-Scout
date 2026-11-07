"""Keeps cables and other accessory-only ads out of Home's "New" and "Local" lists.
They stay on the Shopping page."""


def cap_cables(items, is_cable, cap=3):
    """Show-time only. Returns (kept, extra): the first `cap` cable/connector ads stay in
    place, the rest move to `extra` (same order) so the page can fold them into one card."""
    kept, extra, n = [], [], 0
    for l in items:
        if is_cable(l):
            n += 1
            if n > cap:
                extra.append(l)
                continue
        kept.append(l)
    return kept, extra


def drop_accessories(items, is_accessory, cable_wanted, enabled=True):
    """Returns items without accessory-only ads, unless a cable is on the Telex List
    (cable_wanted(item) true) or the item is a mic-focus / outboard hit (has a "mic" key)."""
    if not enabled:
        return list(items)
    out = []
    for l in items:
        if l.get("mic") or cable_wanted(l) or not is_accessory(l.get("title")):
            out.append(l)
    return out
