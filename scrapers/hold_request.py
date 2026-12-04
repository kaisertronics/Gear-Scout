"""Hold-request draft: a short, friendly message asking a seller to hold an ad
for 48 hours. Draft text only - nothing is ever sent or posted from here.
No prices or promises are made in the text."""

_MAX_TITLE = 80


def hold_message(title) -> str:
    """Copy-ready hold request for a starred ad. Handles a missing/blank title."""
    t = " ".join(str(title or "").split())
    if len(t) > _MAX_TITLE:
        t = t[:_MAX_TITLE].rstrip() + "..."
    what = f"your {t}" if t else "this item"
    return (
        f"Hi! I'm very interested in {what}. Would you be able to hold it for me "
        "for 48 hours while I line up pickup or shipping? "
        "Totally understand if you can't. Thanks so much!"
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
        out[gid] = hold_message(l.get("title"))
    return out
