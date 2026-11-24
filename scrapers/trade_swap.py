"""Trade-swap hint (show-time only, read-only, sends nothing).

When an ad says the seller is open to trades, suggest up to 2 pieces of gear
the owner already bought (flips tracker status "bought") that they could offer.
Prefers items whose used value is closest to, but not above ~120% of, the asking
price. Never raises.
"""
import time

_TTL = 60
_MAX_OVER = 1.2
_cache = {"at": 0.0, "owned": None}


def _price(listing):
    try:
        p = listing.get("price")
        if p is None or isinstance(p, bool):
            return None
        p = float(str(p).replace("$", "").replace(",", "").strip())
        return p if p > 0 else None
    except Exception:
        return None


def _owned_with_values(loader, value_fn):
    out = []
    seen = set()
    for it in loader() or []:
        if not hasattr(it, "get") or it.get("status") != "bought":
            continue
        title = str(it.get("title") or "").strip()
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        try:
            v = value_fn(title)
            v = v[0] if isinstance(v, (tuple, list)) else v
            v = float(v) if v is not None else None
        except Exception:
            v = None
        if v and v > 0:
            out.append({"title": title, "value": int(round(v))})
    return out


def suggestions(listing, loader, value_fn):
    """Up to 2 {"title","value"} owned items to offer. Owned list cached 60s."""
    try:
        if not hasattr(listing, "get"):
            return []
        now = time.time()
        if _cache["owned"] is None or now - _cache["at"] >= _TTL:
            _cache["owned"] = _owned_with_values(loader, value_fn)
            _cache["at"] = now
        owned = list(_cache["owned"])
        if not owned:
            return []
        price = _price(listing)
        if price:
            fits = [o for o in owned if o["value"] <= price * _MAX_OVER]
            fits.sort(key=lambda o: price - o["value"] if o["value"] <= price
                      else (o["value"] - price) + 0.001)
            owned = fits
        else:
            owned.sort(key=lambda o: -o["value"])
        return owned[:2]
    except Exception:
        return []
