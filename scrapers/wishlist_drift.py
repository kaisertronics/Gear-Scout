"""Are the owner's starred ads still a good price? Read-only, no network."""
from scrapers import market_value
from scrapers.enrich import parse_price, is_bundle


def drift(listings) -> list:
    """One row per starred ad (not sold/pending) compared with its used value.
    Bargains first, then fair prices, then overpriced."""
    rows = []
    for l in listings or []:
        try:
            if l.get("sold") or l.get("pending"):
                continue
            title = l.get("title") or ""
            price = parse_price(l.get("price"))
            if not price or price <= 0:
                continue
            if market_value.skip_listing(title):
                continue
            if is_bundle(title):
                rows.append({"title": title or "Untitled ad", "url": l.get("url"), "price": l.get("price"),
                             "used": None, "pct": None, "label": "Bundle: check parts", "drop": False})
                continue
            used = market_value.value(title, l.get("description"))[0]
            if not used:
                continue
            if market_value.value_support(title).get("thin") is True:
                continue
            pct = round((1 - price / used) * 100)
            if pct >= 50:
                label = "Now a bargain"
            elif pct >= -10:
                label = "Fair price"
            else:
                label = f"Overpriced now ({-pct}% over used value)"
            rows.append({"title": title or "Untitled ad", "url": l.get("url"), "price": l.get("price"),
                         "used": int(round(used)), "pct": pct, "label": label, "drop": pct < -10})
        except Exception:
            continue
    def _key(r):
        if r["pct"] is None:
            return (2, 0)  # bundles: after Fair, before Overpriced
        return (0 if r["pct"] >= 50 else (3 if r["drop"] else 1), -r["pct"] if not r["drop"] else r["pct"])
    rows.sort(key=_key)
    return rows
