"""Classic-clone price floor by maker (tag only, show-time).

For Peluso, United and Warm Audio: the 20th-percentile of what that maker's gear
really sold for (confirmed_sales, already stored). Needs at least 5 sales, and only
sale titles that START with the maker name count (so "Apollo bundle w/ Warm Audio..."
doesn't pull the floor around). A card priced under the floor gets a small tag.
Stored data only: no network calls, nothing sent, filtered out or deleted.
Cached 30 minutes like the market value index.
"""
import re
import time

MIN_SALES = 5
PERCENTILE = 0.20
# maker label -> pattern the title must match at its start
_MAKERS = {
    "Peluso": re.compile(r"^\W*peluso\b", re.I),
    "United": re.compile(r"^\W*united(?:\s+studio\s+technologies|\s+usa|\s+ut)?\b", re.I),
    "Warm Audio": re.compile(r"^\W*warm\s+audio\b", re.I),
}
_ANYWHERE = {
    "Peluso": re.compile(r"\bpeluso\b", re.I),
    "United": re.compile(r"\bunited\s+(?:studio|ut\b|usa|\d|[a-z]*\s?\d)|\bunited\s+studio\s+technologies\b", re.I),
    "Warm Audio": re.compile(r"\bwarm\s+audio\b", re.I),
}
_BUNDLE = re.compile(r"\bbundle\b|\bapollo\b|\s(?:w/|with)\s|\bneumann\b|\blot\b|\bkit\b|\bpair\b|\bset\b|\+", re.I)
_cache: dict = {"at": 0.0, "floors": {}}


def percentile(values, q=PERCENTILE):
    """Linear-interpolated percentile of a list of numbers."""
    vs = sorted(values)
    if not vs:
        return None
    pos = (len(vs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(vs) - 1)
    return vs[lo] + (vs[hi] - vs[lo]) * (pos - lo)


def floors_from_sales(sales):
    """{maker: floor} from [(title, price)] rows; makers with fewer than MIN_SALES are left out."""
    by: dict = {}
    for title, price in sales or []:
        try:
            if not title or not price or float(price) <= 0 or _BUNDLE.search(title):
                continue
            for maker, pat in _MAKERS.items():
                if pat.search(title):
                    by.setdefault(maker, []).append(float(price))
                    break
        except Exception:
            continue
    return {m: round(percentile(v)) for m, v in by.items() if len(v) >= MIN_SALES}


def _load_floors():
    if _cache["at"] and time.time() - _cache["at"] < 1800:
        return _cache["floors"]
    from scrapers.store import _conn
    try:
        with _conn() as conn:
            rows = conn.execute("SELECT title, price FROM confirmed_sales").fetchall()
    except Exception:
        rows = []
    floors = floors_from_sales(rows)
    _cache.update(at=time.time(), floors=floors)
    return floors


def floor_hint(title, price, floors):
    """(maker, floor) when the card's maker has a floor and price is under it, else None."""
    try:
        if not title or not price or price <= 0 or _BUNDLE.search(title):
            return None
        for maker, pat in _ANYWHERE.items():
            if pat.search(title):
                f = (floors or {}).get(maker)
                if f and price < f:
                    return maker, f
                return None
        return None
    except Exception:
        return None


def clone_floor(l):
    """Hover text for a listing dict ('Sold ads for X usually start around $Y'), or None."""
    try:
        from scrapers.enrich import parse_price
        if not l.get("price"):
            return None
        hit = floor_hint(l.get("title") or "", parse_price(l.get("price")), _load_floors())
        if not hit:
            return None
        return "Sold ads for {} usually start around ${:,.0f}".format(hit[0], hit[1])
    except Exception:
        return None
