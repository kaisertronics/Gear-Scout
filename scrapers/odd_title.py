"""Odd-title check (item 560): a small show-time hint on a listing card.

Fires only when confident: (1) a model-like word in the title is exactly one
letter off a known model of a brand that is also named in the title (a typo or
a look-alike, e.g. "Shure xm7"), or (2) the price is under 15% of the comp.
Sends nothing, stores nothing. check() never raises.
"""
import re

PRICE_PCT = 0.15

# brand -> model names we know (lowercase, no spaces)
MODELS = {
    "shure": ["sm7", "sm7b", "sm7db", "sm57", "sm58", "sm81", "sm86", "sm27", "sm137", "sm63", "sm69", "beta52", "beta57", "beta58"],
    "neumann": ["u87", "u47", "u67", "u89", "km84", "km184", "tlm103", "tlm102", "tlm49", "tlm67"],
    "akg": ["c414", "c451", "c12", "c214", "c314", "c451b", "d112"],
    "sennheiser": ["md421", "md441", "e609", "e906", "e602"],
    "electrovoice": ["re20", "re27", "re320"],
    "royer": ["r121", "r122", "sf12", "sf24"],
    "telefunken": ["ela251", "u47", "c12", "ak47", "d77"],
    "rode": ["nt1", "nt2", "nt2a", "nt5", "k2"],
}
_ALL_KNOWN = {m for ms in MODELS.values() for m in ms}
_LOT = re.compile(r"\b(pair|pairs|lot|bundle|set of|matched|stereo|2x|x2|two|\(2\)|kit)\b", re.I)


def _num(v):
    try:
        if isinstance(v, (int, float)):
            return float(v)
        s = re.sub(r"[^0-9.]", "", str(v).split("-")[0].replace(",", ""))
        return float(s) if s else None
    except Exception:
        return None


def _one_off(a, b):
    """Same length, exactly one letter swapped (or two neighbours swapped)."""
    if len(a) != len(b) or a == b:
        return False
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    if len(diff) == 1:
        # a wrong first letter only counts when the rest matches (xm7 vs sm7)
        return True
    if len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]:
        return diff[0] > 0
    return False


def _typo(title):
    t = title.lower()
    words = set(re.findall(r"[a-z0-9]+", t))
    for brand, models in MODELS.items():
        if brand not in words:
            continue
        for w in words:
            if len(w) < 3 or w in _ALL_KNOWN or not re.search(r"\d", w) or not re.search(r"[a-z]", w):
                continue
            for m in models:
                if _one_off(w, m):
                    return w, m
    return None


def check(listing):
    """Short plain-English reason, or None. Never raises."""
    try:
        if not isinstance(listing, dict):
            return None
        title = str(listing.get("title") or "")
        if not title or _LOT.search(title):
            return None
        hit = _typo(title)
        if hit:
            w, m = hit
            return f"\"{w.upper()}\" is one letter off {m.upper()}; it may be a typo or a different item"
        comp = listing.get("comp")
        if not isinstance(comp, dict):
            return None
        ref = _num(comp.get("ref"))
        price = _num(listing.get("price"))
        if not ref or not price or ref <= 0 or price <= 0:
            return None
        try:
            from scrapers.auction_note import just_started
            if just_started(listing):
                return None
        except Exception:
            pass
        if price < PRICE_PCT * ref:
            return f"priced at {round(price / ref * 100)}% of the usual ~${ref:,.0f}; check the title and photos match the item"
        return None
    except Exception:
        return None
