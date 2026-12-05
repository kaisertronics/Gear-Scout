"""500-series price per slot / per module. Pure function on a stored title and
price: no network, no database, sends nothing. Returns '' when unsure.
"""
import re

_NUMWORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
             "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
_N = r"(\d{1,2}|" + "|".join(_NUMWORDS) + r")"

_SERIES = re.compile(r"\b500\s*-?\s*series\b|\bapi\s*500\b|\blunch\s*-?\s*box(?:es)?\b"
                     r"|\b500\s*-?\s*(?:rack|chassis|modules?|format)\b", re.I)
_LUNCHBOX = re.compile(r"\blunch\s*-?\s*box\b|\bchassis\b|\brack\b|\bcase\b|\bframe\b|\benclosure\b", re.I)
_SLOT = re.compile(r"\b" + _N + r"\s*-?\s*(?:slots?|spaces?|space|bays?)\b", re.I)
_SLOT_PAREN = re.compile(r"\(\s*" + _N + r"\s*\)\s*(?:slots?|spaces?)", re.I)
_LOT_MOD = re.compile(r"\b(?:lot\s+of|set\s+of|bundle\s+of|collection\s+of)\s+(?:\(?" + _N +
                      r"\)?)\s+(?:\w+\s+){0,3}?(?:modules?|preamps?|eqs?|compressors?)\b", re.I)
_PAREN_MOD = re.compile(r"\(\s*" + _N + r"\s*\)\s*(?:\w+\s+){0,3}?modules?\b", re.I)
_N_MOD = re.compile(r"\b" + _N + r"\s*x?\s*(?:\w+[- ]){0,3}?modules?\b", re.I)
_X_MOD = re.compile(r"\b" + _N + r"\s*x\s*(?:\w+\s+){0,3}?modules?\b", re.I)


def _num(s):
    s = str(s).lower()
    return int(s) if s.isdigit() else _NUMWORDS.get(s)


def _money(price):
    try:
        p = float(str(price).replace("$", "").replace(",", "").strip())
    except Exception:
        return None
    return p if p > 0 else None


def _fmt(x):
    return "${:,.0f}".format(x)


def slot_line(title, price) -> str:
    """'$X per slot' for a 500-series chassis, '$X per module' for a module lot,
    or '' when unsure (no price, not 500-series, single module, 19-inch rack...)."""
    p = _money(price)
    t = str(title or "")
    if not p or not t or not _SERIES.search(t):
        return ""
    # Module lot first: "lot of 8 500 series modules", "(8) modules"
    m = _LOT_MOD.search(t) or _PAREN_MOD.search(t) or _X_MOD.search(t)
    if m:
        n = _num(m.group(1))
        if n and 2 <= n <= 24:
            return _fmt(p / n) + " per module"
        return ""
    # Chassis with a stated slot count
    if _LUNCHBOX.search(t):
        m = _SLOT.search(t) or _SLOT_PAREN.search(t)
        if m:
            n = _num(m.group(1))
            if n and 2 <= n <= 24:
                return _fmt(p / n) + " per slot"
    return ""
