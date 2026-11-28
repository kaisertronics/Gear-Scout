"""Clone-vs-original ladder for outboard (build_next 349, slice 1).

For the 1176, the LA-2A and Fairchild-style compressors, sort live ads into
three tiers (original / reissue / clone) and lay them out cheapest-first, one
ladder per model, so the owner can see what each step down the ladder costs.

Pure logic on rows that are already loaded (title, price, url). The only other
input is an optional `value_fn(title)` returning (used value, sample size),
normally scrapers.market_value.value. Reads nothing, sends nothing, no network.
"""
import re
import statistics

MODELS = ("1176", "LA-2A", "Fairchild")
TIERS = ("original", "reissue", "clone", "unclear")
TIER_LABEL = {
    "original": "Original (vintage)",
    "reissue": "Reissue (current maker)",
    "clone": "Clone / inspired-by",
    "unclear": "Tier not stated in the ad",
}
PER_TIER = 6   # ads shown per tier

# Clone makers / model names that are the clone's own (checked first).
_CLONE_1176 = re.compile(r"\bwa-?76\b|\bha-?76\b|\bkt-?76\b|\bmc-?77\b|\bhairball\b|\bgolden age\b|\bpendulum\b|"
                         r"\b(?:warm audio|heritage audio|klark[\s-]?teknik|purple audio|purple|cranborne|retro(?: instruments)?|"
                         r"rascal|black lion|bad ?cat|chandler|lindell|tegeler|lewitt)\b.*\b1176|"
                         r"\b1176\b.*\b(?:clone|style|inspired|type|copy|kit)\b|\b1176[\s-]?(?:style|type|clone)\b", re.I)
_CLONE_LA2A = re.compile(r"\bwa-?2a\b|\bha-?2a\b|\bola-?2\b|\bt-?4\b|\b(?:warm audio|heritage audio|pendulum|golden age|"
                         r"cranborne|retro(?: instruments)?|lindell|tube-?tech|klark[\s-]?teknik|purple audio|purple)\b.*\bla-?2a\b|"
                         r"\bla-?2a\b.*\b(?:clone|style|inspired|type|copy|kit)\b|\bla-?2a[\s-]?(?:style|type|clone)\b", re.I)
_CLONE_FAIRCHILD = re.compile(r"\bfairchild\b.*\b(?:clone|style|inspired|type|copy|kit)\b|\b(?:clone|style|inspired|type)\b.*\bfairchild\b|"
                              r"\b(?:fairchild|660|670)[\s-]?(?:style|type|clone)\b|\b(?:pendulum|heritage audio|warm audio|golden age|"
                              r"manley|chandler|retro|purple audio|cranborne|elysia)\b.*\b(?:fairchild|660|670)\b", re.I)

_M_1176 = re.compile(r"\b1176\b|\b1176(?:ln|ae|se|ln-?s)\b|\bhairball\b", re.I)
_M_LA2A = re.compile(r"\bla-?2a\b", re.I)
_M_FAIR = re.compile(r"\bfairchild\b|\b(?:660|670)\b(?=.*(?:compressor|limiter))", re.I)

_REISSUE = re.compile(r"\bre-?issue\b|\bre-?release\b|\bannivers|\b1176(?:ln|ae|se|ln-?s)\b|\buad\b|\bua\b|"
                      r"\buniversal audio\b|\bmanley\b|\banalog obsession\b|\bcollector'?s edition\b", re.I)
_ORIGINAL = re.compile(r"\bblack-?face\b|\bblue-?stripe\b|\bsilver-?face\b|\brev(?:ision)?\.?\s?[a-d]\b|\burei\b|\bteletronix\b|"
                       r"\bvintage\b|\boriginal\b|\b19[5-7]\d'?s?\b|\bt4b?\b|\bwestlake\b|\bnos\b", re.I)


def classify(title: str):
    """(model, tier) for a title, or None when it isn't one of the ladder models.
    tier is one of TIERS; 'unclear' when the ad names the model but not what kind."""
    t = title or ""
    if not t:
        return None
    clone_sig = None
    if _M_1176.search(t) or re.search(r"\b(?:wa|ha|kt|mc)-?7[67]\b", t, re.I):
        model = "1176"
        clone_sig = _CLONE_1176
    elif _M_LA2A.search(t) or re.search(r"\b(?:wa|ha)-?2a\b|\bola-?2\b", t, re.I):
        model = "LA-2A"
        clone_sig = _CLONE_LA2A
    elif _M_FAIR.search(t):
        model = "Fairchild"
        clone_sig = _CLONE_FAIRCHILD
    else:
        return None
    if clone_sig.search(t):
        return model, "clone"
    # A reissue word beats an original word ("UA 1176 reissue, vintage look") but a hard
    # vintage marker (Urei, Teletronix, blackface, Rev A-D) beats a bare "Universal Audio".
    hard_original = re.search(r"\burei\b|\bteletronix\b|\bblack-?face\b|\bblue-?stripe\b|\bsilver-?face\b|\brev(?:ision)?\.?\s?[a-d]\b", t, re.I)
    explicit_reissue = re.search(r"\bre-?issue\b|\bre-?release\b|\bannivers|\b1176(?:ln|ae|se)\b|\buad\b|\bcollector'?s edition\b", t, re.I)
    if explicit_reissue:
        return model, "reissue"
    if hard_original:
        return model, "original"
    if _REISSUE.search(t):
        return model, "reissue"
    if _ORIGINAL.search(t):
        return model, "original"
    return model, "unclear"


def _num(price):
    if isinstance(price, (int, float)):
        return float(price)
    m = re.search(r"[\d,]+(?:\.\d+)?", str(price or ""))
    try:
        return float(m.group(0).replace(",", "")) if m else None
    except ValueError:
        return None


def build(rows, value_fn=None, limit: int = 400) -> list:
    """One ladder per model that has at least one ad:
    [{model, tiers: [{tier, label, count, low, median, used, used_n, ads: [{title, price, url, source, used, vs_used}]}]}].
    `rows` are listing dicts (title, price, url, source_name). At most `limit` rows are looked at."""
    buckets = {m: {t: [] for t in TIERS} for m in MODELS}
    seen = set()
    for r in list(rows or [])[:limit]:
        title, url = r.get("title") or "", r.get("url") or ""
        if not url or url in seen:
            continue
        c = classify(title)
        price = _num(r.get("price"))
        if not c or not price:
            continue
        seen.add(url)
        used = None
        if value_fn:
            try:
                v, n = value_fn(title)
                used = (float(v), int(n or 0)) if v else None
            except Exception:
                used = None
        buckets[c[0]][c[1]].append({
            "title": title, "price": price, "url": url, "source": r.get("source_name") or "",
            "used": used[0] if used else None, "used_n": used[1] if used else 0,
            "vs_used": round((1 - price / used[0]) * 100) if used and used[0] > 0 else None,
        })
    out = []
    for m in MODELS:
        tiers = []
        for t in TIERS:
            ads = sorted(buckets[m][t], key=lambda a: a["price"])
            if not ads:
                continue
            useds = [a["used"] for a in ads if a["used"]]
            tiers.append({
                "tier": t, "label": TIER_LABEL[t], "count": len(ads), "low": ads[0]["price"],
                "median": round(statistics.median(a["price"] for a in ads)),
                "used": round(statistics.median(useds)) if useds else None,
                "used_n": max((a["used_n"] for a in ads), default=0),
                "ads": ads[:PER_TIER],
            })
        if tiers:
            out.append({"model": m, "tiers": tiers, "total": sum(x["count"] for x in tiers)})
    return out
