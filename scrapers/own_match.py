"""Already-own warning (show-time only, read-only).

Turns the titles of gear marked "bought" in the flips tracker into model keys,
so a listing card can say "You own one of these". Conservative: every
brand/model token (letters+digits, with a digit, 3+ characters) of the owned
title must appear in the listing title. A brand word alone never matches.
"""
import re
import time

_TOKEN = re.compile(r"[a-z0-9]+")
_TTL = 60
_cache = {"at": 0.0, "keys": None}


def _model_tokens(title):
    toks = _TOKEN.findall(str(title or "").lower())
    return frozenset(t for t in toks if len(t) >= 3 and any(c.isdigit() for c in t))


def owned_model_keys(items):
    """Set of frozensets of model tokens, one per bought item."""
    keys = set()
    try:
        for it in items or []:
            if not hasattr(it, "get") or it.get("status") != "bought":
                continue
            k = _model_tokens(it.get("title"))
            if k:
                keys.add(k)
    except Exception:
        return set()
    return keys


def owns(title, keys):
    try:
        if not keys or not title:
            return False
        have = set(_TOKEN.findall(str(title).lower()))
        return any(k and k <= have for k in keys)
    except Exception:
        return False


def owns_cached(title, loader):
    """Same as owns(), with the owned set cached for 60 seconds."""
    try:
        now = time.time()
        if _cache["keys"] is None or now - _cache["at"] >= _TTL:
            _cache["keys"] = owned_model_keys(loader())
            _cache["at"] = now
        return owns(title, _cache["keys"])
    except Exception:
        return False
