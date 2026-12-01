"""Read-only report for /health: of the cards Home showed last time (/data/shown_home.txt),
how many have (a) no comparison price, (b) only an estimate (similar-ads guess), or (c) a
real comparison backed by fewer than 3 confirmed sales. Up to 8 example titles for each.
Stored data only: no network, nothing is written or sent."""
import logging
import sqlite3
import threading
import time

MIN_SALES = 3
MAX_EXAMPLES = 8
_CACHE_SECS = 900
_EMPTY = {"total": 0, "none": {"count": 0, "examples": []}, "estimate": {"count": 0, "examples": []},
          "few_sales": {"count": 0, "examples": []}}
_cache: dict = {"at": 0.0, "data": None}
_lock = threading.Lock()


def classify(cards, comp_of, sales_of, min_sales=MIN_SALES, max_examples=MAX_EXAMPLES):
    """cards: dicts with "title". comp_of(card) -> comp dict (with "est") or None.
    sales_of(card) -> number of confirmed sales behind the model's comp.
    Each card lands in at most one bucket (none, then estimate, then few_sales).
    Never raises on a bad card or a failing lookup (a failing lookup counts as no comp)."""
    out = {"total": 0, "none": {"count": 0, "examples": []}, "estimate": {"count": 0, "examples": []},
           "few_sales": {"count": 0, "examples": []}}
    seen = set()
    for c in cards or []:
        if not isinstance(c, dict):
            continue
        title = str(c.get("title") or "").strip()
        if not title:
            continue
        key = c.get("url") or title
        if key in seen:
            continue
        seen.add(key)
        out["total"] += 1
        try:
            comp = comp_of(c)
        except Exception:
            comp = None
        bucket = None
        if not comp:
            bucket = "none"
        elif comp.get("est"):
            bucket = "estimate"
        else:
            try:
                n = sales_of(c) or 0
            except Exception:
                n = 0
            if n < min_sales:
                bucket = "few_sales"
        if bucket:
            b = out[bucket]
            b["count"] += 1
            if len(b["examples"]) < max_examples:
                b["examples"].append(title)
    return out


def _shown_cards(chunk=400):
    """Cards for the ad links Home showed last time, read-only from the stored ads."""
    from scrapers.store import DB_PATH
    urls = [u for u in open("/data/shown_home.txt").read().split("\n") if u.startswith("http")]
    urls = list(dict.fromkeys(urls))
    rows = []
    if not urls:
        return rows
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=1)
    conn.row_factory = sqlite3.Row
    try:
        for i in range(0, len(urls), chunk):
            part = urls[i:i + chunk]
            q = "SELECT url, title, price, description FROM seen WHERE url IN (%s)" % ",".join("?" * len(part))
            rows += [dict(r) for r in conn.execute(q, part)]
    finally:
        conn.close()
    return rows


def report(cfg=None):
    """Cached 15 minutes. Uses the same comparison lookup the cards use (scrapers/comps.py and
    scrapers/market_value.py). Safe empty summary on any error."""
    with _lock:
        if _cache["data"] is not None and time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import comps, market_value
        from scrapers.market import load_market
        market, index, similar = load_market(), comps.price_index(), comps.similar_index()

        def comp_of(c):
            return comps.evaluate(c.get("title"), c.get("price"), c.get("description"), c.get("url"),
                                  market=market, index=index, similar=similar)

        def sales_of(c):
            return market_value.value_support(c.get("title") or "").get("sold_n", 0)

        data = classify(_shown_cards(), comp_of, sales_of)
    except Exception:
        logging.exception("Couldn't build the Home comp strength report")
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in _EMPTY.items()}
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
