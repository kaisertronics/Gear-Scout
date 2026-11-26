"""
"New is cheaper right now" tag for listing cards.

When a used ad asks MORE than the brand-new price Gear Scout already has
stored for that model, a small tag says so. Stored data only: it reads the
new-price notebook (/data/new_prices.json, kept by scrapers/savings.py) and
never goes online.

Conservative on purpose: the model must clearly match a stored new price
(a whole-word match of the stored model name in the ad title, not a one-ad
"rough" price), the ad must be a single unit with a readable price, and the
ad price must be above the new price (but not absurdly so, which usually
means a bundle or a different model).
"""
import re
import time

_MAX_WORDS = 6        # longest model name we try to match in a title
_MAX_RATIO = 3.0      # ad asking 3x new is almost surely a bundle/other item
_MIN_NEW = 150.0      # a saved "new" price under this is almost surely an accessory or a bad read
_TTL = 300           # re-read the saved file at most every 5 minutes
_MULTI = re.compile(r"(?:\b(?:pair|lot|bundle|kit|set|pack|packs|vintage|qty|stands?|cables?|with|and|plus|two|three|four)\b"
                    r"|\b\d+\s*[x-]\s*pack\b|\b\d+\s*x\b|\bx\s*\d+\b|\(\d+\)|[&+]|\bw/)", re.I)
_state = {"at": 0.0, "table": {}}


def _tokens(text: str) -> list:
    return re.findall(r"[a-z0-9][a-z0-9.\-]*", (text or "").lower().replace("'", ""))


def build_table(cache: dict) -> dict:
    """{model words (tuple): new price} from the saved new-price notebook."""
    table = {}
    for key, hit in (cache or {}).items():
        try:
            p = hit["p"]
            new = p.get("new")
            if not new or new < _MIN_NEW or "(rough)" in (p.get("new_basis") or ""):
                continue
            words = tuple(_tokens(key.split(":", 1)[1] if ":" in key else key))
            # Need a clear model: 2+ words, or a single word with a digit.
            if not words or len(words) > _MAX_WORDS:
                continue
            if len(words) == 1 and not (re.search(r"\d", words[0]) and len(words[0]) >= 4):
                continue
            table[words] = float(new)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            continue
    return table


def load_table() -> dict:
    """The table, re-read from disk at most every few minutes (one cheap read)."""
    now = time.time()
    if now - _state["at"] > _TTL:
        try:
            from scrapers.savings import _load_cache
            _state["table"] = build_table(_load_cache())
        except Exception:
            _state["table"] = {}
        _state["at"] = now
    return _state["table"]


def new_cheaper(title, price, table: dict):
    """None, or {"new": 1234.0, "ask": 1500.0} when new costs less than this ad."""
    if not table or not title or price is None:
        return None
    try:
        ask = float(price)
    except (TypeError, ValueError):
        return None
    if ask <= 0 or _MULTI.search(title):
        return None
    toks = _tokens(title)
    best = None  # longest matching model name wins
    for n in range(min(_MAX_WORDS, len(toks)), 0, -1):
        for i in range(len(toks) - n + 1):
            new = table.get(tuple(toks[i:i + n]))
            if new:
                best = new
                break
        if best:
            break
    if not best or ask <= best or ask > best * _MAX_RATIO:
        return None
    return {"new": round(best, 2), "ask": round(ask, 2)}
