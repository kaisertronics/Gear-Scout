"""Starred models whose used value rests on fewer than 3 stored sold prices.
Stored data only: no network calls."""
import logging

from scrapers import market_value

log = logging.getLogger(__name__)

MIN_SOLD = 3


def thin_models(starred_titles, limit=10):
    seen = set()
    out = []
    try:
        for title in starred_titles or []:
            try:
                if not title:
                    continue
                key = market_value._key(title)
                if key is None or key in seen:
                    continue
                seen.add(key)
                if market_value.skip_listing(title):
                    continue
                sup = market_value.support_for_key(key) or {}
                sold_n = int(sup.get("sold_n") or 0)
                if sold_n < MIN_SOLD:
                    out.append({"title": str(title), "sold_n": sold_n, "n": int(sup.get("n") or 0)})
            except Exception:
                log.debug("thin_comps skip", exc_info=True)
        out.sort(key=lambda d: (d["sold_n"], d["n"], d["title"]))
        return out[:max(0, int(limit))]
    except Exception:
        log.exception("thin_models")
        return []
