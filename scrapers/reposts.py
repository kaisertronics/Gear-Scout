"""Repost finder: one card per re-listed ad.

A seller who re-lists the same ad (same title + price, same site, same city)
gets a new link every time. Display lists (Home, Mics) pass through
collapse_reposts(): the copies fold into one card carrying
l["repost_count"] = how many times the ad was listed. Nothing stored changes.
"""
import logging


def repost_key(l):
    """source family | normalized title | price [| city | seller], or None when
    the ad has no usable title/price (those are never grouped)."""
    from scrapers.enrich import dup_key, source_family
    key = dup_key(l.get("title"), l.get("price"))
    if not key:
        return None
    fam = source_family(l.get("url"))
    city = str(l.get("location") or "").split(" @")[0].strip().lower()
    seller = str(l.get("seller") or l.get("seller_name") or "").strip().lower()
    return "|".join((fam, key, city, seller))


def _stamp(l):
    return l.get("first_seen") or ""


def collapse_reposts(listings):
    """Return the new list. Same-key ads with different links fold into the
    cheapest (ties: newest) one (a copy), placed where the group first
    appeared, with repost_count set (>= 2). Any error returns the input list unchanged."""
    try:
        groups, order = {}, []
        for i, l in enumerate(listings):
            k = repost_key(l) if isinstance(l, dict) else None
            if k is None:
                order.append(("one", l))
                continue
            if k not in groups:
                groups[k] = []
                order.append(("grp", k))
            groups[k].append(l)
        out = []
        for kind, v in order:
            if kind == "one":
                out.append(v)
                continue
            members = groups[v]
            urls = {m.get("url") for m in members}
            if len(urls) < 2:
                out.extend(members)  # same link repeated: not a repost, leave alone
                continue
            from scrapers.enrich import parse_price
            best = min(members, key=lambda m: (parse_price(m.get("price")) or 0, _neg(_stamp(m))))
            # A copy: callers pass dicts from the shared Feed cache, and the
            # count must not stick to them on pages that don't fold the ad.
            out.append(dict(best, repost_count=len(urls)))
        from scrapers.fb_twins import hide_twins  # Facebook ad-twins: newest only
        return hide_twins(out)
    except Exception:
        logging.exception("repost grouping failed; showing ungrouped list")
        return listings


def one_card_per_ad(listings, seen=None):
    """Home strips and the New list: show each ad once. The same link repeated,
    or the same title + price on any site / seller (one dealer lists the same
    preamp on eBay twice, Reverb and its own shop), keeps the first card (the
    best-placed) with repost_count = how many different links it had.
    `seen` (a set, shared between sections) also drops ads an earlier section
    already showed. Display only; any error returns the input unchanged."""
    try:
        from scrapers.enrich import dup_key
        seen = seen if seen is not None else set()
        out, at, urls = [], {}, {}
        for l in listings:
            if not isinstance(l, dict):
                out.append(l)
                continue
            k = dup_key(l.get("title"), l.get("price")) or ("u|" + str(l.get("url") or id(l)))
            if k in at:
                urls[k].add(l.get("url"))
                continue
            if k in seen:
                continue
            at[k] = len(out)
            urls[k] = {l.get("url")}
            out.append(l)
        for k, i in at.items():
            n = max(len(urls[k]), out[i].get("repost_count") or 0)
            if n >= 2 and n != out[i].get("repost_count"):
                out[i] = dict(out[i], repost_count=n)
        seen.update(at)
        return out
    except Exception:
        logging.exception("one-card-per-ad failed; showing list as is")
        return listings


class _neg(str):
    """Sorts strings in reverse so min() prefers the newest timestamp."""
    def __lt__(self, other):
        return str.__gt__(self, other)

    def __gt__(self, other):
        return str.__lt__(self, other)
