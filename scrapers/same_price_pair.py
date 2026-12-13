"""Item 623: "2 sellers, same price" chip on Home.

Show-time only: sets l["same_price_pair"] True/False on card dicts (in place).
Two cards match when they are the same model (enrich.model_key), come from
different sellers, have different links, and their prices are within 5%.
Ads with no price, no known seller or no model are never flagged.
Nothing is stored; any error leaves the cards untouched.
"""
import logging

TOLERANCE = 0.05


def _seller(l):
    return str(l.get("seller") or l.get("seller_name") or "").strip().lower()


def tag_same_price_pairs(items, tolerance=TOLERANCE):
    """Flag every card that has a same-model, different-seller twin priced within
    `tolerance`. Returns the number flagged. Never raises."""
    try:
        from scrapers.enrich import model_key, parse_price
        cards = [x for x in (items or []) if isinstance(x, dict)]
        by_model = {}
        for x in cards:
            x["same_price_pair"] = False
            price = parse_price(x.get("price"))
            seller = _seller(x)
            if not price or price <= 0 or not seller or not x.get("url"):
                continue
            mk = model_key(x.get("title"))
            if not mk:
                continue
            by_model.setdefault(mk, []).append((x, price, seller))
        n = 0
        for group in by_model.values():
            for i, (a, pa, sa) in enumerate(group):
                for b, pb, sb in group[i + 1:]:
                    if sa == sb or a.get("url") == b.get("url"):
                        continue
                    if abs(pa - pb) <= tolerance * max(pa, pb):
                        for c in (a, b):
                            if not c["same_price_pair"]:
                                c["same_price_pair"] = True
                                n += 1
        return n
    except Exception:
        logging.exception("same price pair tag")
        return 0
