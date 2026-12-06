"""Same-model price spread note (item 534): when two live, fresh ads of the same model are both
on a page (e.g. Sony C-37P $1,800 and $2,300), the pricier card gets a small
"Cheaper one: $1,800" link to the cheaper ad.

Show-time only. Works on the cards already on the page (no database, no network), skips lots,
pairs, parts and junk, needs the cheaper ad to be at least 15% cheaper, and sends nothing.
"""
from typing import Optional

MIN_GAP = 0.15      # the cheaper ad must be at least 15% under the pricier one
MIN_PRICE = 50.0    # ignore placeholder / tiny prices


def _single_unit(title) -> bool:
    from scrapers.enrich import is_bundle, is_lot, is_partial, is_accessory_only
    from scrapers.home_pair_lot_check import is_pair_lot
    t = title or ""
    return not (is_lot(t) or is_bundle(t) or is_partial(t) or is_accessory_only(t) or is_pair_lot(t))


def _entry(l) -> Optional[tuple]:
    """(model key, price, url) when the card can take part, else None."""
    try:
        if not isinstance(l, dict) or l.get("hidden") or l.get("sold") or l.get("pending") or not l.get("url"):
            return None
        from scrapers.enrich import model_key, parse_price
        title = l.get("title")
        k = model_key(title)
        p = parse_price(l.get("price"))
        if not k or ":" not in k or not p or p < MIN_PRICE:
            return None
        if not _single_unit(title):
            return None
        from scrapers import freshness
        if freshness.why_stale(l, relist_first={}, telex=False):
            return None
        return k, float(p), str(l["url"])
    except Exception:
        return None


def annotate_many(*lists):
    """Takes any number of card lists (all shown on one page) and returns the same number of new
    lists. Pricier cards of a model get spread_note = {"price", "url", "text"}. Inputs unchanged."""
    try:
        info = {}
        best = {}
        for ls in lists:
            for l in ls or []:
                e = _entry(l)
                if not e:
                    continue
                info[id(l)] = e
                k, p, u = e
                if k not in best or p < best[k][0]:
                    best[k] = (p, u)
        out = []
        for ls in lists:
            new = []
            for l in ls or []:
                e = info.get(id(l))
                if e:
                    k, p, u = e
                    low, low_url = best[k]
                    if low_url != u and low <= p * (1 - MIN_GAP):
                        l = dict(l)
                        l["spread_note"] = {"price": low, "url": low_url, "text": "Cheaper one: ${:,.0f}".format(low)}
                new.append(l)
            out.append(new)
        return tuple(out)
    except Exception:
        return tuple(list(ls or []) for ls in lists)


def annotate(cards):
    return annotate_many(cards)[0]
