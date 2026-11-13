"""Buy-day packet: gathers existing show-time info on one saved ad into plain
strings and lists. No Flask, nothing sent, nothing saved. Each section is
wrapped on its own so one failure only hides that section."""


def _get(l, k, d=None):
    try:
        return l.get(k, d)
    except Exception:
        return d


def _price(l):
    p = _get(l, "price")
    try:
        if isinstance(p, str):
            from scrapers.enrich import parse_price
            p = parse_price(p)
        p = float(p) if p else None
    except Exception:
        p = None
    return p or None


def build(listing) -> dict:
    l = listing or {}
    title = str(_get(l, "title") or "")
    desc = _get(l, "description") or ""
    source = _get(l, "source_name") or ""
    out = {
        "title": title, "price": None, "price_text": "", "source": str(source),
        "seller": str(_get(l, "seller") or ""), "url": _get(l, "url") or "",
        "image_url": _get(l, "image_url") or "",
        "used_value": None, "used_text": "", "pct_text": "",
        "checklist": [], "checklist_kind": "",
        "return_days": None, "return_note": "",
        "service": "", "protection": "", "drive_or_ship": "",
    }
    price = None
    try:
        price = _price(l)
        out["price"] = price
        out["price_text"] = f"${price:,.0f}" if price else "Price not listed"
    except Exception:
        pass
    try:
        from scrapers import market_value as _mv
        used = _mv.value(title, desc)[0]
        if used:
            out["used_value"] = used
            out["used_text"] = f"${used:,.0f}"
            if price:
                pct = round((1 - price / used) * 100)
                out["pct_text"] = (f"{pct}% under" if pct >= 0 else f"{-pct}% over")
    except Exception:
        pass
    try:
        from scrapers import pickup_checks
        c = pickup_checks.checklist_for(title)
        if c:
            out["checklist"] = [str(x) for x in (c.get("items") or [])]
            out["checklist_kind"] = str(c.get("kind") or "")
    except Exception:
        pass
    try:
        from scrapers import return_window
        days, note = return_window.window_for(source)
        out["return_days"], out["return_note"] = days, str(note or "")
    except Exception:
        pass
    try:
        from scrapers.service_cost import service_hint
        out["service"] = str(service_hint(title, desc) or "")
    except Exception:
        pass
    try:
        from scrapers.buyer_protection import buyer_protection
        out["protection"] = str(buyer_protection(l) or "")
    except Exception:
        pass
    try:
        from scrapers.drive_or_ship import drive_or_ship
        out["drive_or_ship"] = str(drive_or_ship(l) or "")
    except Exception:
        pass
    return out
