"""Keeps cables and other accessory-only ads out of Home's "New" and "Local" lists.
They stay on the Shopping page."""
import re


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


def show_title(title):
    """Title without Facebook's leading "Just listed," for display only (stored titles and
    matching are never changed)."""
    import re
    return re.sub(r"^\s*just\s+listed\s*[,:\-]*\s*", "", title or "", flags=re.I) or (title or "")


def fold_title(title):
    """Title with the "Just listed," prefix and "Active"/"Pair" wording removed, used only to
    decide whether two ads are the same model (the shown title is never changed)."""
    import re
    t = show_title(title)
    t = re.sub(r"\b(?:active|pair)\b", " ", t, flags=re.I)
    # two halves of one sale ("(Listing 1 of 2)", "Single Unit, One of a Matched Pair")
    t = re.sub(r"\(?\blisting\s+\d+\s+of\s+\d+\b\)?", " ", t, flags=re.I)
    t = re.sub(r"\bsingle\s+unit\b[,\s\-]*|\bone\s+of\s+a\s+(?:matched\s+)?(?:pair|set)\b", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def default_pair_pred(title):
    """True when the ad title says it is a pair / matched pair / stereo pair."""
    import re
    return bool(re.search(r"\bpairs?\b|\bmatched\b|\bstereo pair\b|\bset of 2\b", title or "", flags=re.I))


def fold_model_stacks(items, model_key, price_of, day_of=None, keep=2, min_group=3,
                      pair_pred=None, two_fold=True):
    """Also folds a group of exactly 2 (cheaper stays, pricier goes in the stack) unless a
    price is unknown, the prices are 30%+ apart, or only one of them is a pair.
    Show-time only. When `min_group`+ different ads share one model on one day (first_seen
    date), the `keep` cheapest stay in place and the rest fold into one group. Returns
    (kept, stacks): stacks is a list of {"model": key, "items": [...]} in order of first
    appearance. Nothing is deleted. Ads with an empty/unsure model key are never folded."""
    items = list(items or [])
    pair_pred = pair_pred or default_pair_pred
    day_of = day_of or (lambda l: (l.get("first_seen") or "")[:10])
    groups = {}
    for idx, l in enumerate(items):
        if l.get("mic") or l.get("favorite"):
            continue
        k, d = model_key(fold_title(l.get("title"))), day_of(l)
        if k and d:
            groups.setdefault((k, d), []).append(idx)
    fold, stacks = set(), []
    for (k, d), idxs in groups.items():
        ranked = sorted(idxs, key=lambda i: (price_of(items[i]) is None, price_of(items[i]) or 0, i))
        if len(idxs) == 2 and two_fold and min_group > 2:
            # Two same-model ads on one day: fold the pricier under the cheaper, unless the
            # prices are unknown or 30%+ apart, or one is a pair and the other a single.
            lo, hi = ranked
            plo, phi = price_of(items[lo]), price_of(items[hi])
            if not plo or not phi or plo < 0.7 * phi:
                continue
            if bool(pair_pred(items[lo].get("title"))) != bool(pair_pred(items[hi].get("title"))):
                continue
            folded = [hi]
        elif len(idxs) < min_group:
            continue
        else:
            folded = sorted(ranked[keep:])
        fold.update(folded)
        stacks.append({"model": k, "items": [items[i] for i in folded], "first": folded[0]})
    stacks.sort(key=lambda s: s["first"])
    for s in stacks:
        del s["first"]
    return [l for i, l in enumerate(items) if i not in fold], stacks


def fold_across_strips(strips, model_key, price_of=None, rows_key="items"):
    """Show-time only. `strips` is an ordered list of (kept_items, stacks), highest priority
    first (New, Smokin' hot, Local). A model that already has a kept card in an earlier strip
    has its repeats in later strips moved into that model's stack on the earlier strip (an
    existing stack for the model, else a new {"model": key, rows_key: [...]}). Mic and
    favorite ads and ads with no model key are never moved. Nothing is deleted.
    Returns a new list of (kept_items, stacks) in the same order."""
    out = [(list(k or []), list(s or [])) for k, s in strips]
    owner = {}  # model key -> index of the first strip holding a kept card of it
    for si in range(len(out)):
        kept, stacks = out[si]
        keep_now = []
        for l in kept:
            k = None
            if not (l.get("mic") or l.get("favorite")):
                k = model_key(fold_title(l.get("title"))) or listing_twin_key(l.get("title"))
            if k and k in owner and owner[k] < si:
                esi = owner[k]
                ekept, estacks = out[esi]
                st = next((s for s in estacks if s.get("model") == k), None)
                if st is None:
                    st = {"model": k, rows_key: []}
                    estacks.append(st)
                st.setdefault(rows_key, []).append(l)
                continue
            keep_now.append(l)
            if k and k not in owner:
                owner[k] = si
        out[si] = (keep_now, stacks)
    return out


def join_letter_digit(title):
    """Title with a space/hyphen between a letter and a digit removed ("Twin 87" -> "Twin87",
    "U-87" -> "U87"); used only to decide whether two ads are the same model."""
    import re
    return re.sub(r"(?<=[A-Za-z])[ \-]+(?=\d)", "", title or "")


_BRAND_ALIASES = {"united": "ut", "united-studio-technologies": "ut"}


def spacing_proof_key(model_key, title):
    """Model key that ignores a space/hyphen between letters and digits. Falls back to the
    plain key when the joined title gives none."""
    k = model_key(join_letter_digit(title)) or model_key(title)
    brand, sep, model = (k or "").partition(":")
    if sep and brand in _BRAND_ALIASES:  # "United Studio Technologies" and "UT" are one maker
        k = _BRAND_ALIASES[brand] + ":" + model
    return k


def listing_twin_key(title):
    """For the halves of one sale ("(Listing 1 of 2)", "One of a Matched Pair") whose model has
    no number for the model key: the cleaned title itself, so both halves share a key.
    None for any other ad."""
    import re
    if not re.search(r"\blisting\s+\d+\s+of\s+\d+\b|\bone\s+of\s+a\s+(?:matched\s+)?(?:pair|set)\b",
                     title or "", flags=re.I):
        return None
    return "twin:" + re.sub(r"[^a-z0-9]+", "", fold_title(title).lower())


def one_card_per_model(strips, model_key, price_of):
    """Show-time only. `strips` is an ordered list of (name, items, stacks); stacks is a list
    (the strip can show "+N more") or None (it cannot). Across ALL strips one model keeps one
    card: the cheapest (price unknown last, earlier strip wins ties). Every other ad of that
    model goes into the winner strip's "+N more" stack ({"model", "label", "rows"}); if the
    winner strip has no stack the extras are simply not shown there. Favorites and ads with
    no model key are never touched. Nothing is deleted. Returns {name: (kept, stacks)}."""
    best = {}  # model key -> (sort key, strip index, id of the item)
    keys = {}
    for si, (name, items, stacks) in enumerate(strips):
        for l in items or []:
            if l.get("favorite"):
                continue
            k = spacing_proof_key(model_key, fold_title(l.get("title"))) or listing_twin_key(l.get("title"))
            if not k:
                continue
            keys[id(l)] = k
            p = price_of(l)
            sk = (p is None, p or 0, si)
            if k not in best or sk < best[k][0]:
                best[k] = (sk, si, id(l))
    out = {}
    for name, items, stacks in strips:
        out[name] = ([], list(stacks) if stacks is not None else None)
    for si, (name, items, stacks) in enumerate(strips):
        kept = out[name][0]
        for l in items or []:
            k = keys.get(id(l))
            if not k or best[k][2] == id(l):
                kept.append(l)
                continue
            osi = best[k][1]
            ostacks = out[strips[osi][0]][1]
            if ostacks is None:
                continue
            st = next((s for s in ostacks if s.get("model") == k), None)
            if st is None:
                st = {"model": k, "label": k.split("|")[0].replace(":", " "), "rows": []}
                ostacks.append(st)
            st.setdefault("rows", []).append(l)
    return out


def over_budget(l, cap=5000):
    """True when the ad's price (plus listed shipping) is over `cap`. Starred ads and ads with
    no usable price are never over budget. Show-time only."""
    if l.get("favorite"):
        return False
    try:
        from scrapers.finder_rows import total_cost
        c = total_cost(l)
    except Exception:
        return False
    return c is not None and c > cap


def deep_discount(l, min_pct=50):
    """True when the ad carries a 50%+-under-used-value tag (same fields the dashboard uses
    for its Best-deals check: comp.pct, mic.pct, deal_pct)."""
    for v in ((l.get("comp") or {}).get("pct"), (l.get("mic") or {}).get("pct"), l.get("deal_pct")):
        if isinstance(v, (int, float)) and v >= min_pct:
            return True
    return False


def over_new_cap(l, cap=2500):
    """True when the ad's total cost is over `cap` and it is neither starred nor 50%+ under
    used value. No usable price means never over. Show-time only (item 432)."""
    if l.get("favorite") or deep_discount(l):
        return False
    return over_budget(l, cap)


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


# Every Home strip (the lists on the front page) and the junk filters it gets. "accessories"
# False means that strip is about parts / add-ons on purpose, so cables and parts stay.
HOME_STRIPS = {
    "new": {"accessories": True}, "hot": {"accessories": True}, "outboard": {"accessories": True},
    "mislabeled": {"accessories": True}, "quiet": {"accessories": True}, "motivated": {"accessories": True},
    "clones": {"accessories": True}, "maker_auctions": {"accessories": True}, "your_makers": {"accessories": True}, "local": {"accessories": True},
    "lots": {"accessories": True}, "wanted_ads": {"accessories": True}, "fixers": {"accessories": True},
    "mods": {"accessories": False}, "preamp_lane": {"accessories": True},
    "mastering_chain": {"accessories": True}, "big_ticket": {"accessories": True},
    "interface_stepup": {"accessories": True},
    "monitor_strip": {"accessories": False},  # speakers ARE this strip: the monitors-fold-out step must not run
    "gem_lane": {"accessories": True}, "buy_sheet": {"accessories": True},
    "parts_radar": {"accessories": False}, "windows": {"accessories": True},
    # Not Home strips, but the Deals / Steals pages and the Feed use the very same filter.
    "deals": {"accessories": True}, "feed": {"accessories": True},
    # The morning digest email uses it too (see filter_listings below).
    "digest": {"accessories": True},
}


_DEAD_TITLE_RE = None


def is_dead_title(title):
    """True when the TITLE plainly says the unit is dead / for parts ("parts only", "for parts",
    "parts or repair", "not working", "doesn't work", "broken", "dead"). "Untested", "as-is" or
    "needs tubes" alone are NOT enough."""
    global _DEAD_TITLE_RE
    import re
    if _DEAD_TITLE_RE is None:
        _DEAD_TITLE_RE = re.compile(
            r"\bparts[\s,/-]*only\b|\bfor[\s-]+(?:parts|repair\s+or\s+parts)\b|\bparts[\s,/-]*(?:or|/|and|&)[\s,/-]*repair\b"
            r"|\brepair[\s,/-]*or[\s,/-]*parts\b|\bnot[\s-]+working\b|\bnon[\s-]*(?:working|functional)\b"
            r"|\b(?:doesn'?t|does\s+not|won'?t|will\s+not)\s+(?:work|power|turn\s+on)\b"
            r"|\bbroken\b(?![\s-]*in\b)|\bdead\b(?![\s-]*(?:mint|quiet|silent|nuts|on|center|centre|flat)\b)",
            re.I)
    t = (title or "").replace("’", "'")
    return bool(_DEAD_TITLE_RE.search(t))


def _telex_named(l):
    """True when a Telex term matched this ad's main gear (same rule as the dashboard's)."""
    if not l.get("wanted"):
        return False
    try:
        from scrapers.odd_gear import wanted_by_main_gear
        title = (l.get("title") or "").lower()
        literal = any(str(t).strip().lower() in title for t in l.get("wanted") or [] if str(t).strip())
        return wanted_by_main_gear(l) if literal else True
    except Exception:
        return True


def filter_listings(listings, strip, wanted_terms=None):
    """Same junk filter for emails and alerts, which hold Listing objects instead of dicts.
    `wanted_terms` maps listing url -> matched Telex terms. Keeps the original objects and
    their order; if the filter fails, everything is kept."""
    import logging
    listings = list(listings or [])
    try:
        from scrapers.wanted import is_cable_term
        wt = wanted_terms or {}
        rows = [{"title": l.title, "price": l.price, "description": l.description,
                 "source_name": l.source_name, "wanted": list(wt.get(l.url) or []), "_obj": l}
                for l in listings]
        kept = strip_filter(rows, strip, cable_wanted=lambda r: any(is_cable_term(t) for t in r["wanted"]),
                            telex_names=_telex_named)
        return [r["_obj"] for r in kept]
    except Exception:
        logging.exception("Listing filter (%s) failed; keeping all", strip)
        return listings


_GUITAR_AMP = re.compile(
    r"\b(?:guitar|bass|combo|practice|acoustic)\s+(?:amp|amplifier)\b"
    r"|\bamp\s+bundle\b|\bacoustasonic\b"
    r"|\bfender\s+(?:frontman|champion|rumble)\b", re.I)
_STUDIO_WORD = re.compile(
    r"\b(?:mics?|microphones?|pre-?amps?|compressors?|limiters?|interfaces?|consoles?|mixers?|"
    r"monitors?|speakers?|di|d\.i\.|channel\s+strips?|eq|equalizers?|reverb|outboard|"
    r"1073|la-?2a|1176|ribbon|condenser)\b", re.I)


_STUDIO_NO_MIC = re.compile(
    r"\b(?:pre-?amps?|compressors?|limiters?|interfaces?|consoles?|mixers?|monitors?|speakers?|di|d\.i\.|"
    r"channel\s+strips?|eq|equalizers?|reverb|outboard|1073|la-?2a|1176|ribbon|condenser)\b", re.I)


def is_guitar_amp_bundle(title):
    """True when the TITLE is a guitar/bass amp or amp bundle with no studio-gear word (item 497).
    Conservative: studio preamps, tube amps and power amps ('Mackie power amp') never match."""
    t = str(title or "")
    return bool(_GUITAR_AMP.search(t)) and not _STUDIO_WORD.search(t)


_AMP_LEAD_MIC = re.compile(r"\b(?:mics?|microphones?)\b", re.I)
_ENTRY_INTERFACE = re.compile(
    r"\bmotu\s+m[2-6]\b|\bfocusrite\s+(?:scarlett|solo|2i2|2i4|vocaster|clarett\s+solo)\b|\bscarlett\s+(?:solo|2i2|2i4|4i4|\d+i\d+)\b|\bfocusrite\s+(?:scarlett\s+)?\d+i\d+\b"
    r"|\btascam\s+(?:\w+\s+)?(?:208i|ixr)\b|\baudient\s+id\s?[2-4]\b"
    r"|\bbehringer\s+(?:um2|umc|uca)\w*|\bu-?phoria\b"
    r"|\bpresonus\s+(?:audiobox|studio\s*(?:24|26|68)c?\b|revelator)\b|\baudiobox\b"
    r"|\bsteinberg\s+ur\s?(?:12|22|24)\b|\btascam\s+us[\s-]?(?:1x2|2x2|4x4|16x08)\b"
    r"|\bm-?audio\s+(?:m-?track|fast\s+track|air\s+192)\b|\baudient\s+evo\b|\bzoom\s+u-?(?:22|24|44)\b"
    r"|\bik\s+multimedia\s+irig\b|\bmackie\s+onyx\s+(?:artist|producer)\b|\brode\s+ai-?1\b", re.I)
_PRO_INTERFACE = re.compile(
    r"\b(?:apollo|universal\s+audio|apogee|rme|antelope|burl|prism|lynx|avid|hdx|ssl|neve|api|millennia)\b", re.I)


def is_amp_led_bundle(title):
    """True when the title LEADS with a guitar amp and only then names a mic ("Fender Acoustasonic
    15 amp / Shure microphone w/ stand"). Such a bundle is a guitar amp even if a mic is tagged (item 504)."""
    t = str(title or "")
    m = _GUITAR_AMP.search(t)
    if not m or _PRO_INTERFACE.search(t):
        return False
    mic = _AMP_LEAD_MIC.search(t)
    return bool(mic) and m.start() < mic.start() and not _STUDIO_NO_MIC.search(t)


def is_entry_interface(title):
    """True when the TITLE names a cheap consumer / entry-level USB interface (Motu M2, Focusrite
    Scarlett/Solo, Behringer UM2, PreSonus AudioBox, Steinberg UR22, Tascam US-2x2 ...) that is not
    studio gear for a $500-$2,000 buyer (item 504). Pro brands (Apollo, Apogee, RME ...) never match."""
    t = str(title or "")
    return bool(_ENTRY_INTERFACE.search(t)) and not _PRO_INTERFACE.search(t)


_CONSUMER_HIFI = re.compile(
    r"\bbose\s+(?:(?:model|no\.?|#)\s*)?9\d{2}\b|\bbose\b.*\b(?:equali[sz]er|eq)\b"
    r"|\b(?:equali[sz]er|eq)\b.*\bbose\b", re.I)


def is_consumer_hifi_or_headphones(title):
    """True for consumer hi-fi (Bose 901 / model 9xx, Bose equalizers) or an ad whose only device
    is headphones ("Sennheiser HD 620S Headphones"); headphone amps and mic kits are not (item 612)."""
    t = str(title or "")
    if _CONSUMER_HIFI.search(t):
        return True
    from scrapers.enrich import headphones_chip
    return headphones_chip(t) == "headphones"


def strip_filter(items, strip, is_accessory=None, cable_wanted=None, telex_names=None, hide_accessories=True):
    """THE shared show-time junk filter every Home strip calls (nothing is deleted, ads just
    don't show there). Chains: off-topic / non-gear, accessory-only ads (not for strips that
    are about parts, nor when a cable is on the Telex List), brand-new store ads (unless well
    under used value), and synth / modular / CV-only boxes (unless a Telex term names them).
    Starred and mic-focus ads are kept by each step. Never raises; a failing step is skipped."""
    import logging
    if strip not in HOME_STRIPS:
        raise KeyError("unknown Home strip: " + str(strip))
    items = list(items or [])
    try:
        from scrapers.enrich import is_not_audio
        items = [l for l in items if l.get("mic") or l.get("favorite") or not is_not_audio(l.get("title"))]
    except Exception:
        logging.exception("Home strip %s: off-topic filter failed", strip)
    try:  # home-stereo (hi-fi) gear stays off every strip; starred, mic and Telex-named ads stay
        from scrapers.enrich import is_hifi
        items = [l for l in items if l.get("mic") or l.get("favorite") or _telex_named(l)
                 or not is_hifi(l.get("title"))]
    except Exception:
        logging.exception("Home strip %s: hi-fi filter failed", strip)
    try:  # guitar / bass amps and amp bundles are not studio gear (item 497); starred, mic and Telex-named ads stay
        items = [l for l in items if l.get("mic") or l.get("favorite") or _telex_named(l)
                 or not is_guitar_amp_bundle(l.get("title"))]
    except Exception:
        logging.exception("Home strip %s: guitar-amp filter failed", strip)
    try:  # amp-led bundles with a mic tag, and cheap consumer interfaces (item 504); starred / Telex-named ads stay
        items = [l for l in items if l.get("favorite") or _telex_named(l)
                 or not (is_amp_led_bundle(l.get("title")) or is_entry_interface(l.get("title")))]
    except Exception:
        logging.exception("Home strip %s: cheap-junk filter failed", strip)
    try:  # consumer hi-fi (Bose 901 EQ) and headphone-only ads (item 612); only starred / Telex-named ads stay (a mic tag does not rescue)
        items = [l for l in items if l.get("favorite") or _telex_named(l)
                 or not is_consumer_hifi_or_headphones(l.get("title"))]
    except Exception:
        logging.exception("Home strip %s: hi-fi / headphones filter failed", strip)
    try:  # cheap non-studio mixers (a $100 digital mixer) stay off every strip; starred and mic ads stay (item 407)
        from scrapers.cheap_mixer import keep_rows
        from scrapers.finder_rows import total_cost
        _kept = {id(l) for l in keep_rows([l for l in items if not (l.get("mic") or l.get("favorite"))], total_cost)}
        items = [l for l in items if l.get("mic") or l.get("favorite") or id(l) in _kept]
    except Exception:
        logging.exception("Home strip %s: cheap-mixer filter failed", strip)
    try:  # Facebook chatter worded like posts the owner hid (item 399); show-time only
        from scrapers.fb_chatter import drop_chatter
        items = drop_chatter(items, telex_named=_telex_named)
    except Exception:
        logging.exception("Home strip %s: Facebook chatter filter failed", strip)
    try:
        if HOME_STRIPS[strip]["accessories"]:
            if is_accessory is None:
                from scrapers.enrich import is_accessory_only as is_accessory
            if hide_accessories:
                # Spare capsules / option cards / lone connectors fold out even if mic-focus
                # tagged them (a starred ad stays). Show-time only.
                from scrapers.addon_part import addon_part, home_accessory_junk
                cw = cable_wanted or (lambda l: False)
                items = [l for l in items if l.get("favorite") or cw(l) or not addon_part(l.get("title"))]
                # Item 230: pan heads, boom arms / stands / shock mounts, "capsule for" parts
                items = [l for l in items if l.get("favorite") or not home_accessory_junk(l.get("title"))]
            items = drop_accessories(items, is_accessory, cable_wanted or (lambda l: False), hide_accessories)
            if hide_accessories:  # studio monitors / speakers fold with accessories (mic-first owner)
                from scrapers.enrich import is_monitor_only
                items = [l for l in items if l.get("mic") or l.get("favorite") or not is_monitor_only(l.get("title"))]
    except Exception:
        logging.exception("Home strip %s: accessory filter failed", strip)
    if strip not in ("lots", "parts_radar", "deals", "feed", "digest"):
        try:  # two-item ";" lots sold as one ad ("EL8 Distressor; Soyuz Lakeside") fold out (item 364)
            from scrapers.mixed_lot import semicolon_lot
            items = [l for l in items if l.get("favorite") or not semicolon_lot(l.get("title"))]
        except Exception:
            logging.exception("Home strip %s: semicolon-lot filter failed", strip)
    try:
        from scrapers.retail_new import drop_retail_new
        items = drop_retail_new(items)
    except Exception:
        logging.exception("Home strip %s: retail-new filter failed", strip)
    try:
        from scrapers.odd_gear import drop_odd_gear
        # "mods" lists modded units, but a modded PM-1000 channel strip is still a console part.
        items = drop_odd_gear(items, telex_names,
                              console_modules=HOME_STRIPS[strip]["accessories"] or strip == "mods")
    except Exception:
        logging.exception("Home strip %s: odd-gear filter failed", strip)
    if strip == "parts_radar":
        try:  # transformers / tubes are its job; a console's channel-strip pairs are not
            from scrapers.odd_gear import is_console_module
            items = [l for l in items if l.get("favorite") or l.get("mic") or not is_console_module(l)]
        except Exception:
            logging.exception("Home strip parts_radar: console-module filter failed")
    if strip not in ("parts_radar", "deals", "feed", "digest"):
        try:  # live-sound mixers stay off every Home strip (item 181)
            from scrapers.odd_gear import drop_live_mixers
            items = drop_live_mixers(items)
        except Exception:
            logging.exception("Home strip %s: live-mixer filter failed", strip)
    if strip not in ("fixers", "parts_radar", "mods"):
        try:  # ads whose title says dead / for parts stay off (starred ones stay). Show-time only.
            items = [l for l in items if l.get("favorite") or not is_dead_title(l.get("title"))]
        except Exception:
            logging.exception("Home strip %s: dead-for-parts filter failed", strip)
    if strip not in ("fixers", "parts_radar", "mods"):
        try:  # monitor parts sold alone (crossovers only, bare cabinets) never carry a deal tag
            from scrapers.monitor_strip import is_monitor_parts_only
            items = [l for l in items if l.get("favorite") or not is_monitor_parts_only(l.get("title"))]
        except Exception:
            logging.exception("Home strip %s: monitor-parts filter failed", strip)
    if strip in ("preamp_lane", "mastering_chain"):
        try:  # "needs to be serviced" etc. belongs in Fixer-uppers (starred ones stay). Show-time only.
            from scrapers.enrich import needs_repair
            items = [l for l in items if l.get("favorite") or not needs_repair(l.get("title"), l.get("description"))]
        except Exception:
            logging.exception("Home strip preamp_lane: needs-repair filter failed")
    if strip == "new":
        try:  # ads over $5,000 live on the Big ticket strip, not "New since you last looked" (item 424)
            items = [l for l in items if not over_budget(l)]
        except Exception:
            logging.exception("Home strip new: over-budget filter failed")
        try:  # over $2,500 total also leaves "New" (Big ticket shows it) unless starred or 50%+ under used (item 432)
            items = [l for l in items if not over_new_cap(l)]
        except Exception:
            logging.exception("Home strip new: $2,500 cap failed")
    if strip != "preamp_lane":
        try:  # full-size consoles live ONLY in the "Preamps & consoles" strip (Home routes them there)
            from scrapers.odd_gear import split_big_consoles
            items = split_big_consoles(items, telex_names)[0]
        except Exception:
            logging.exception("Home strip %s: big-console filter failed", strip)
    return items


def sink_broad_matches(items, broad_terms, day_of=None):
    """Show-time only. Within each day (first_seen date) ads whose only Telex matches are
    brand-only terms (e.g. just "ssl") go after ads matching a specific model term. Stable;
    never drops or adds anything; ads with no Telex match info keep their place."""
    broad = {str(t).strip().lower() for t in (broad_terms or []) if str(t).strip()}
    items = list(items)
    if not broad:
        return items
    day_of = day_of or (lambda l: (l.get("first_seen") or "")[:10])

    def only_broad(l):
        w = [str(t).strip().lower() for t in (l.get("wanted") or []) if str(t).strip()]
        return bool(w) and all(t in broad for t in w)

    out, i = [], 0
    while i < len(items):
        j, d = i, day_of(items[i])
        while j < len(items) and day_of(items[j]) == d:
            j += 1
        run = items[i:j]
        out += [l for l in run if not only_broad(l)] + [l for l in run if only_broad(l)]
        i = j
    return out
