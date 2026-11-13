"""Universal Audio Reverb pulse: the cheapest FRESH Universal Audio (UA) ads that came
from Reverb, each next to what that model usually sells for used.

pulse() is a pure function: it is handed stored listings, a "keep the fresh ones"
function (scrapers.freshness.keep) and a used-value function (market_value.value), and
returns up to `limit` rows, cheapest first. Nothing fresh = an empty list (the panel
hides). No database, no network of its own."""
import re

_UA = re.compile(r"universal audio|\burei\b|\buad[- ]?\d|\buad\b", re.I)
MIN_RATIO = 0.30   # under 30% of used value is almost always parts or a mislabelled ad


def _price(l):
    from scrapers.enrich import parse_price
    p = parse_price(l.get("price"))
    if isinstance(p, bool) or not isinstance(p, (int, float)) or p <= 0:
        return None
    return float(p)


def is_ua_reverb(l) -> bool:
    return (str(l.get("source_name") or "").lower().startswith("reverb")
            and bool(_UA.search(l.get("title") or "")) and bool(l.get("url")))


def pulse(listings, keep_fn, value_fn, limit=5) -> list:
    """[{title, url, price, value, pct, verdict, image_url}] cheapest first."""
    try:
        seen, cands = set(), []
        for l in listings or []:
            if not hasattr(l, "get") or not is_ua_reverb(l) or l["url"] in seen:
                continue
            if _price(l) is None:
                continue
            seen.add(l["url"])
            cands.append(l)
        fresh = keep_fn(cands) if cands else []   # freshness.keep: the one rule, never loosened here
        out = []
        for l in fresh:
            price = _price(l)
            try:
                val = value_fn(l.get("title"))
                val = val[0] if isinstance(val, (tuple, list)) else val
            except Exception:
                val = None
            val = float(val) if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 0 else None
            if not val or price < MIN_RATIO * val:
                continue   # no used value = nothing to compare against (a $25 "UA" ad is usually a part)
            pct = round((price - val) / val * 100)
            if pct <= -5:
                verdict = f"{-pct}% under used value"
            elif pct >= 5:
                verdict = f"{pct}% over used value"
            else:
                verdict = "about used value"
            out.append({"title": l.get("title"), "url": l["url"], "price": price, "value": val,
                        "pct": pct, "verdict": verdict, "image_url": l.get("image_url")})
        out.sort(key=lambda r: r["price"])
        return out[:limit]
    except Exception:
        return []
