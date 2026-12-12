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


def collapse_same_title_seller(listings):
    """Local page: one seller posting the same title on one site family under 3 or
    more different links (price ignored) shows only the newest ad, with
    repost_count = number of links. Never groups when the seller is empty.
    Show-time only; any error returns the input list unchanged."""
    try:
        from scrapers.enrich import normalize_title, source_family
        groups, keys = {}, []
        for l in listings:
            k = None
            if isinstance(l, dict) and l.get("url"):
                seller, norm = _seller(l), normalize_title(l.get("title"))
                if seller and norm:
                    k = (source_family(l.get("url")), seller, norm)
            keys.append(k)
            if k is not None:
                groups.setdefault(k, []).append(l)
        keep = {}
        for k, members in groups.items():
            urls = {m.get("url") for m in members}
            if len(urls) >= 3:
                keep[k] = (max(members, key=_stamp), len(urls))
        if not keep:
            return listings
        out, done = [], set()
        for l, k in zip(listings, keys):
            if k not in keep:
                out.append(l)
            elif k not in done:
                done.add(k)
                best, n = keep[k]
                out.append(dict(best, repost_count=n))
        return out
    except Exception:
        logging.exception("same-title seller grouping failed; showing list as is")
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


def drop_already_shown(strip, new_cards):
    """Final show-time check for Home strips: drop any ad whose link or
    title + price is already a card in New (New itself is never touched).
    Any error returns the strip unchanged."""
    try:
        from scrapers.enrich import dup_key
        key = lambda l: dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url"))
        shown = {key(l) for l in new_cards if isinstance(l, dict)}
        shown_urls = {l.get("url") for l in new_cards if isinstance(l, dict) and l.get("url")}
        return [l for l in strip
                if not isinstance(l, dict) or (key(l) not in shown and l.get("url") not in shown_urls)]
    except Exception:
        logging.exception("drop-already-shown failed; showing strip as is")
        return strip


HOME_STRIP_ORDER = ["new", "hot", "motivated", "clones", "preamp_lane", "big_ticket", "interface_stepup", "mastering_chain", "gem_lane", "windows",
                    "local", "lots", "wanted_ads", "maker_auctions", "quiet_makers", "posting"]


def drop_across_strips(ctx, order=HOME_STRIP_ORDER):
    """Show-time only: an ad (same link, or same title + price) appears once on Home,
    in the first strip of `order` that has it. The first strip is never touched.
    Entries that are not plain listing dicts (e.g. with "rows") are kept as is.
    Returns a new dict of the cleaned strips; any error returns ctx unchanged."""
    try:
        from scrapers.enrich import dup_key
        key = lambda l: dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url"))
        plain = lambda l: isinstance(l, dict) and "rows" not in l and (l.get("url") or l.get("title"))
        seen, seen_urls, out = set(), set(), {}
        for i, name in enumerate(order):
            strip = ctx.get(name)
            if not isinstance(strip, list):
                continue
            kept = []
            for l in strip:
                if not plain(l):
                    kept.append(l)
                    continue
                k, u = key(l), l.get("url")
                if i > 0 and (k in seen or (u and u in seen_urls)):
                    continue
                kept.append(l)
                seen.add(k)
                if u:
                    seen_urls.add(u)
            out[name] = kept
        return {**ctx, **out}
    except Exception:
        logging.exception("drop-across-strips failed; showing strips as is")
        return ctx


HOME_FINAL_ORDER = ["new", "new_stacks", "new_cables", "new_cheap", "hot", "hot_stacks", "motivated", "clones",
                    "preamp_lane", "big_ticket", "interface_stepup", "mastering_chain", "gem_lane", "windows",
                    "local", "local_stacks", "your_makers", "monitor_strip", "lots", "wanted_ads", "maker_auctions",
                    "quiet_makers", "posting", "check"]


def drop_dupes_final(ctx, order=HOME_FINAL_ORDER):
    """Show-time only, last pass on Home: an ad (same link, or same title + price) shows once,
    in the first place of `order` that has it. Unlike drop_across_strips this also looks inside
    the "+N more" stacks (their "rows"/"items") and covers the Your makers, Monitors and Check
    these strips. Stacks left empty are dropped. Never touches non-Home pages; errors return ctx."""
    try:
        from scrapers.enrich import dup_key
        key = lambda l: dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url"))
        plain = lambda l: isinstance(l, dict) and "rows" not in l and "items" not in l and (l.get("url") or l.get("title"))
        from scrapers.enrich import normalize_title, parse_price, source_family
        seen, seen_urls, out = set(), set(), {}
        by_title = {}  # (site family, seller, normalized title) -> prices already shown

        def near_repost(l):
            """Same site, same named seller, same title, price within 3%: a re-list
            at a slightly different price. Different sellers/prices never match."""
            s, t, p = _seller(l), normalize_title(l.get("title")), parse_price(l.get("price"))
            if not s or not t or not p or p <= 0 or not l.get("url"):
                return None
            return (source_family(l.get("url")), s, t), float(p)

        def fresh(l):
            k, u = key(l), l.get("url")
            if k in seen or (u and u in seen_urls):
                return False
            nr = near_repost(l)
            if nr:
                if any(abs(nr[1] - q) <= 0.03 * max(nr[1], q) for q in by_title.get(nr[0], ())):
                    return False
                by_title.setdefault(nr[0], []).append(nr[1])
            seen.add(k)
            if u:
                seen_urls.add(u)
            return True

        for name in order:
            strip = ctx.get(name)
            if not isinstance(strip, list):
                continue
            kept = []
            for x in strip:
                if plain(x):
                    if fresh(x):
                        kept.append(x)
                elif isinstance(x, dict) and any(isinstance(x.get(f), list) for f in ("rows", "items")):
                    f = "rows" if isinstance(x.get("rows"), list) else "items"
                    rows = [r for r in x[f] if not plain(r) or fresh(r)]
                    if rows:
                        kept.append({**x, f: rows})
                else:
                    kept.append(x)
            out[name] = kept
        return {**ctx, **out}
    except Exception:
        logging.exception("final home dedupe failed; showing strips as is")
        return ctx


def _xs_info(l):
    """(family, title tokens, price) or None when not usable for cross-site matching."""
    from scrapers.enrich import normalize_title, parse_price, source_family
    if not isinstance(l, dict) or not l.get("url"):
        return None
    norm = normalize_title(l.get("title"))
    price = parse_price(l.get("price"))
    toks = set(norm.split())
    if not price or price <= 0 or len(norm) < 12 or len(toks) < 3:
        return None
    return source_family(l.get("url")), toks, float(price)


def _xs_same(a, b):
    """Same model: identical words, or very close with identical model numbers."""
    if a == b:
        return True
    if len(a & b) / float(len(a | b)) < 0.75:
        return False
    return {t for t in a if any(c.isdigit() for c in t)} == {t for t in b if any(c.isdigit() for c in t)}


def _seller(l):
    return str(l.get("seller") or l.get("seller_name") or "").strip().lower()


_MK_TOKENS = {"mkii", "mk2", "mk", "ii", "mkiii", "mk3"}


def _drop_mk(toks):
    """Title words without MKII-style suffixes and year words (1998, 2010s)."""
    import re
    return {t for t in toks if t not in _MK_TOKENS and not re.fullmatch(r"(?:19|20)\d\d s?|(?:19|20)\d\ds?", t)}


def _same_site_same(a, b):
    """Same model worded differently by one seller ('Golden Age Project R1 Active
    MkII Ribbon Microphone' vs 'Golden Age R1 Ribbon Mic'): identical model
    numbers and most of the shorter title's words appear in the longer one."""
    if a == b:
        return True
    if _MK_TOKENS & (a | b):
        # One ad says "R1 MKII", the other just "R1": same seller + same price
        # (the caller checks) means the same mic, so ignore the MKII suffix and
        # year words like "2010s" when comparing.
        a, b = _drop_mk(a), _drop_mk(b)
    nums = lambda s: {t for t in s if any(c.isdigit() for c in t)}
    if not nums(a) or nums(a) != nums(b):
        return False
    return len(a & b) / float(min(len(a), len(b))) >= 0.6


def _pair_ok(la, ia, lb, ib):
    """May these two ads share one card? Different sites: same model within 10%.
    Same site: also the same named seller, a price within 3% and a different link."""
    if ia[0] != ib[0]:
        return _xs_same(ia[1], ib[1]) and abs(ia[2] - ib[2]) <= 0.10 * max(ia[2], ib[2])
    sa = _seller(la)
    if not sa or sa != _seller(lb) or la.get("url") == lb.get("url"):
        return False
    return _same_site_same(ia[1], ib[1]) and abs(ia[2] - ib[2]) <= 0.03 * max(ia[2], ib[2])


def _near_title(a, b):
    """Same short title, or one is the other plus 1-2 short plain trailing words
    ('ssl big six' vs 'ssl big six a'). Model markers (II, MK2) and numbers never
    count as filler, so 'R1' and 'R1 MKII' stay apart."""
    if len(a) > len(b):
        a, b = b, a
    if len(a) < 2 or b[:len(a)] != a or len(b) - len(a) > 2:
        return False
    return all(len(t) <= 2 and t.isalpha() and t not in _MK_TOKENS for t in b[len(a):])


def _collapse_local_near_dupes(listings):
    """Facebook / Craigslist: same place text, exactly the same price and nearly the
    same title (a seller reposting with a tweaked title and no seller name) fold into
    one card (the earliest-seen copy) with other_links. Show-time only."""
    try:
        from scrapers.enrich import normalize_title, parse_price, source_family
        keys = []
        for l in listings:
            k = None
            if isinstance(l, dict) and l.get("url"):
                fam, loc = source_family(l.get("url")), str(l.get("location") or "").strip().lower()
                price = parse_price(l.get("price"))
                if fam in ("facebook", "craigslist") and loc and price and price > 0:
                    k = (fam, loc, float(price), normalize_title(l.get("title")).split())
            keys.append(k)
        groups = []
        for i, k in enumerate(keys):
            if k is None:
                continue
            for g in groups:
                if all(keys[j][:3] == k[:3] and _near_title(keys[j][3], k[3])
                       and listings[j].get("url") != listings[i].get("url") for j in g):
                    g.append(i)
                    break
            else:
                groups.append([i])
        merged, drop = {}, set()
        for g in groups:
            if len(g) < 2:
                continue
            best = min(g, key=lambda j: str(listings[j].get("first_seen") or "~"))
            others = [{"site": keys[j][0], "url": listings[j].get("url"), "price": listings[j].get("price")}
                      for j in g if j != best]
            merged[g[0]] = dict(listings[best], other_links=(listings[best].get("other_links") or []) + others)
            drop.update(g[1:])
        return [merged.get(i, l) for i, l in enumerate(listings) if i not in drop]
    except Exception:
        logging.exception("local near-duplicate grouping failed; showing list as is")
        return listings


def collapse_cross_site(listings):
    """Same model at a similar price (within 10%) on DIFFERENT sites folds into
    one card, and so does the same model on ONE site from the same seller within
    3% (one ad listed twice with different titles): the cheapest copy, with
    other_links = [{site, url, price}, ...] for the others.
    Placed where the group first appeared. Show-time only;
    any error returns the input list unchanged."""
    try:
        infos = [_xs_info(l) for l in listings]
        groups = []  # each: {"idx": [..], "fams": set}
        gof = {}
        for i, inf in enumerate(infos):
            if inf is None:
                continue
            fam, toks, price = inf
            for g in groups:
                if all(_pair_ok(listings[i], infos[i], listings[j], infos[j]) for j in g["idx"]):
                    g["idx"].append(i)
                    g["fams"].add(fam)
                    gof[i] = g
                    break
            else:
                g = {"idx": [i], "fams": {fam}}
                groups.append(g)
                gof[i] = g
        out = []
        for i, l in enumerate(listings):
            g = gof.get(i)
            if g is None or len(g["idx"]) < 2:
                out.append(l)
                continue
            if g["idx"][0] != i:
                continue
            best = min(g["idx"], key=lambda j: infos[j][2])
            others = [{"site": infos[j][0], "url": listings[j].get("url"), "price": listings[j].get("price")}
                      for j in sorted(g["idx"], key=lambda j: infos[j][2]) if j != best]
            out.append(dict(listings[best], other_links=others))
        return _collapse_local_near_dupes(out)
    except Exception:
        logging.exception("cross-site grouping failed; showing ungrouped list")
        return listings


class _neg(str):
    """Sorts strings in reverse so min() prefers the newest timestamp."""
    def __lt__(self, other):
        return str.__gt__(self, other)

    def __gt__(self, other):
        return str.__lt__(self, other)
