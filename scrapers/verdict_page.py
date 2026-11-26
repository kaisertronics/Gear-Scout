"""Deal verdict page data: one stored ad, from stored data only. No Flask, no
network, no AI calls, nothing sent or saved. Each section is wrapped on its own
so one failure only hides that section."""
import sqlite3


def load_listing(gid):
    """The stored row for any global_id (not just favorites), or None."""
    gid = (gid or "").strip()
    if not gid:
        return None
    from scrapers.store import _conn
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM seen WHERE global_id = ?", (gid,)).fetchone()
    return dict(row) if row else None


def build(listing) -> dict:
    """Plain strings and lists for templates/verdict.html. Empty dict if no ad."""
    if not listing:
        return {}
    from scrapers import buy_packet
    l = dict(listing)
    pk = buy_packet.build(l)
    title, price, used = pk["title"], pk["price"], pk["used_value"]
    out = {
        "title": title, "price_text": pk["price_text"], "source": pk["source"],
        "seller": pk["seller"], "url": pk["url"], "image_url": pk["image_url"],
        "used_text": pk["used_text"], "pct_text": pk["pct_text"],
        "scam_flags": [], "photo": None, "offer": None,
    }
    try:
        from scrapers import deal_checks
        out["scam_flags"] = [str(x) for x in deal_checks.scam_flags(l, used, price or 0.0)]
        if price:
            o = deal_checks.offer(l, price, used)
            if o:
                out["offer"] = {"amount": o["amount"], "why": str(o.get("why") or ""),
                                "msg": str(o.get("msg") or ""), "walk": o.get("walk")}
    except Exception:
        pass
    try:
        from scrapers import deal_checks
        url = l.get("url")
        res = deal_checks.photo_results([url]) if url else {}
        r = res.get(url)
        if r:
            m = r.get("matches")
            out["photo"] = {
                "matches": m,
                "text": {"yes": "Photo matches the title", "no": "Photo does NOT match the title"}.get(
                    m, "Photo check unsure"),
                "stock": bool(r.get("stock")), "note": str(r.get("note") or ""),
                "cond": str(r.get("cond") or ""), "extra": str(r.get("extra") or ""),
            }
    except Exception:
        pass
    return out
