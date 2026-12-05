"""Share-my-pickup draft: a short message to text a friend before meeting a seller
(ad link, seller, place, time left blank). Draft text only - nothing is ever sent.
No prices are included."""

_MAX_TITLE = 80


def _clean(v) -> str:
    return " ".join(str(v or "").split())


def message_for(listing) -> str:
    """Copy-ready pickup-share text for a starred ad. Handles missing/blank fields."""
    l = listing or {}
    t = _clean(l.get("title"))
    if len(t) > _MAX_TITLE:
        t = t[:_MAX_TITLE].rstrip() + "..."
    return (
        "Heads up, I'm picking up gear in person. "
        f"Item: {t or 'this item'}. "
        f"Ad: {_clean(l.get('url')) or '___'}. "
        f"Seller: {_clean(l.get('seller')) or 'unknown'}. "
        f"Place: {_clean(l.get('location')) or '___'}. "
        "Time: ___. "
        "I'll text you when I'm there and when I leave."
    )


def messages_for(listings, live_ids=None) -> dict:
    """{global_id: message} for the given listings. If live_ids is given, only ads
    whose global_id is in it (still for sale) get a message."""
    out = {}
    for l in listings or []:
        gid = (l or {}).get("global_id")
        if not gid:
            continue
        if live_ids is not None and gid not in live_ids:
            continue
        out[gid] = message_for(l)
    return out
