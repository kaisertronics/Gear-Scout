"""
Typical used prices ("market value") from Reverb and, when eBay API keys are
set, eBay — for every listing Gear Scout hasn't seen often enough locally
(fewer than 4 priced listings of that model).

Items with a recognized model number are looked up by brand + model. Items
without one (e.g. "Soundcraft 12 channel analog mixer") are looked up by the
meaningful words of their title; if too few listings match all of them, the
last word is dropped and it tries again. Those title-word values are rough
gauges: shown on the listing, never used to call something a deal.

Both sites give current ASKING prices, which run a little higher than what
gear actually sells for; the deal threshold is stricter for them.

Lookups are cached in the listings database for CACHE_DAYS, including
"not enough matches" results, so each item is fetched at most once per
cache period.
"""
import logging
import re
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import requests

from scrapers.enrich import is_lot, is_partial, model_key, parse_price, value_key, value_query
from scrapers.store import _conn

logger = logging.getLogger(__name__)

API_URL = "https://api.reverb.com/api/listings/all"
HEADERS = {
    "Accept-Version": "3.0",
    "Accept": "application/hal+json",
    "Content-Type": "application/hal+json",
    "User-Agent": "GearScout/1.0 (self-hosted gear alerts)",
}
CACHE_DAYS = 14
MIN_SAMPLES = 3
# A Reverb/eBay value this far above the upper end (75th percentile) of the
# prices saved for the same model is a mix-up, not a value: a Shure P10R
# receiver was priced at ~$3,992 (whole systems) against ~$1,200 ads.
MAX_OVER_OWN_ADS = 1.5
# "1*p10t+2*p10r": a system listed as a count of each piece.
_PIECE_COUNT = re.compile(r"\b\d\s?[*×]\s?[a-z]+\d", re.I)
_SKIP_CONDITIONS = {"brand new", "non functioning"}


class MarketIndex(dict):
    """{value_key: typical price}, plus .sources {value_key: 'Reverb' | 'eBay' | 'Reverb + eBay'}
    and .rough (keys valued from only one or two listings)."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sources: dict[str, str] = {}
        self.rough: set[str] = set()
        self.bstock: dict[str, tuple[float, str]] = {}  # key -> (B-stock value, how it was found)
        self.mixed: set[str] = set()       # comps built from very different prices
        self.distrusted: set[str] = set()  # comps you disputed by hiding flagged deals
        self.sold: dict[str, float] = {}   # key -> price Gear Scout watched it sell at (3+ sales)


def _ensure_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS market_prices (
            model_key TEXT PRIMARY KEY,
            query TEXT,
            typical REAL,
            samples INTEGER,
            fetched_at TEXT
        )
    """)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(market_prices)")}
    if "source" not in cols:
        conn.execute("ALTER TABLE market_prices ADD COLUMN source TEXT")
    if "spread" not in cols:
        # p75 / p25 of the prices the value came from — a big spread means
        # the search mixed different things (vintage + reissue, parts + units).
        conn.execute("ALTER TABLE market_prices ADD COLUMN spread REAL")
    if "bstock" not in cols:
        conn.execute("ALTER TABLE market_prices ADD COLUMN bstock REAL")
        conn.execute("ALTER TABLE market_prices ADD COLUMN bstock_basis TEXT")
    if "loose" not in cols:
        # 1 = found only after loosening the search — shown as a rough estimate.
        conn.execute("ALTER TABLE market_prices ADD COLUMN loose INTEGER DEFAULT 0")


def _title_fits(title: str, query: str) -> bool:
    """A result counts when it has the query's model number and brand (its
    first word) and most of its other words — every word is too strict
    ("Tascam TEAC 22-2" vs Reverb's "TEAC 22-2 Reel to Reel")."""
    from scrapers.base import _word_matches, fix_brand_spelling
    text = fix_brand_spelling(title.lower())
    words = [w for w in query.lower().split() if w not in _GENERIC] or query.lower().split()
    if not words:
        return False
    models = [w for w in words if _is_model_token(w) or (w.isdigit() and len(w) >= 3)]
    must = set(models) or {words[0]}
    if not all(_word_matches(w, text) for w in must):
        return False
    rest = [w for w in words if w not in must]
    if not rest:
        return True
    hit = sum(1 for w in rest if _word_matches(w, text))
    return hit / len(rest) >= 0.6


def _same_form(title: str, query: str) -> bool:
    """A pedal/kit/plugin search only counts pedals/kits/plugins, and a
    regular search leaves them out. 500-series is only enforced one way (a
    500 module's price comes from 500 modules): many real 500-series units
    don't say "500" in their titles."""
    from scrapers.enrich import item_form
    want, got = item_form(query), item_form(title)
    if want == "500":
        return got == "500"
    if got == "500":
        return True
    return want == got


def _usable(title: str, query: str, value: Optional[float]) -> bool:
    from scrapers.base import keyword_match
    from scrapers.enrich import is_bundle
    return bool(value and value >= 5 and not is_partial(title) and not is_lot(title) and not is_bundle(title)
                and not _PIECE_COUNT.search(title)
                and _same_form(title, query)
                and (keyword_match(title, [query]) or _title_fits(title, query)))


_by_condition_cache: dict[str, tuple[float, dict]] = {}


def _reverb_by_condition(query: str) -> dict[str, list[float]]:
    """{condition: [prices]} for Reverb listings that really match `query`
    — one API call serves both the used value and the B-stock value."""
    cached = _by_condition_cache.get(query)
    if cached and time.time() - cached[0] < 600:
        return cached[1]
    from scrapers.reverb_api import reverb_get
    resp = reverb_get(API_URL, params={"query": query, "per_page": 50},
                      headers=HEADERS, timeout=20)
    resp.raise_for_status()
    out: dict[str, list[float]] = {}
    for item in resp.json().get("listings", []) or []:
        title = item.get("title") or ""
        price = item.get("price") or {}
        condition = ((item.get("condition") or {}).get("display_name") or "").lower()
        if price.get("currency") != "USD":
            continue
        value = parse_price(str(price.get("amount") or ""))
        if _usable(title, query, value):
            out.setdefault(condition, []).append(value)
    if len(_by_condition_cache) > 2000:
        _by_condition_cache.clear()
    _by_condition_cache[query] = (time.time(), out)
    return out


def _reverb_prices(query: str) -> list[float]:
    return [v for c, vs in _reverb_by_condition(query).items() if c not in _SKIP_CONDITIONS for v in vs]


def bstock_value(query: str, used_typical: Optional[float] = None) -> tuple[Optional[float], Optional[str]]:
    """What a dealer B-stock / open-box unit goes for: Reverb's B-Stock
    listings (2+), else 85% of the Brand New price (3+ listings) — dealer
    B-stock usually runs 10–20% under new. None for gear with no new or
    B-stock equivalent (vintage). A "new" price far under the used value is
    accessories or clones, not the item, and is ignored."""
    import statistics
    d = _reverb_by_condition(query)
    b, new = d.get("b-stock") or [], d.get("brand new") or []
    if len(b) >= 2:
        value, basis = statistics.median(b), "B-stock listings"
    elif len(new) >= 3:
        value, basis = statistics.median(new) * 0.85, "new price −15%"
    else:
        return None, None
    if used_typical and value < used_typical * 0.6:
        return None, None
    return value, basis


def _ebay_prices(query: str, api_cfg: dict) -> list[float]:
    """Used / open-box / refurbished asking prices on eBay (Browse API)."""
    from scrapers.ebay_api import CONDITION_FILTER, SEARCH_URL, _get_token
    token = _get_token(api_cfg["client_id"].strip(), api_cfg["client_secret"].strip())
    from scrapers.ebay_api import ebay_get
    resp = ebay_get(
        SEARCH_URL, job="lookups",
        params={"q": query, "limit": 50, "filter": f"{CONDITION_FILTER},buyingOptions:{{FIXED_PRICE}}"},
        headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"},
        timeout=20,
    )
    from scrapers.ebay_api import _check_response
    _check_response(resp)
    resp.raise_for_status()
    prices = []
    for item in resp.json().get("itemSummaries", []) or []:
        price = item.get("price") or {}
        if price.get("currency") != "USD":
            continue
        try:
            value = float(price.get("value"))
        except (TypeError, ValueError):
            continue
        if _usable(item.get("title") or "", query, value):
            prices.append(value)
    return prices


def reverb_typical(query: str) -> tuple[Optional[float], int]:
    """Median used asking price on Reverb for listings whose title matches
    every word of `query` (model-number aware, same rule as live search)."""
    prices = _reverb_prices(query)
    if len(prices) < MIN_SAMPLES:
        return None, len(prices)
    return statistics.median(prices), len(prices)


# Words that describe what kind of thing it is, not which one — dropped
# when a lookup finds too few matches ("Blue Microphones Nessie" -> "blue
# nessie"; "Takstar SGC-598 Condenser Microphone" -> "takstar sgc-598").
_GENERIC = {
    "microphone", "microphones", "mic", "mics", "audio", "interface", "usb", "usb-c", "rackmount",
    "rack", "handheld", "wireless", "wired", "condenser", "dynamic", "ribbon", "studio", "pro",
    "professional", "black", "white", "silver", "gold", "nickel", "series", "recorder", "player",
    "card", "sd", "acoustic-electric", "cutaway", "glossy", "mount", "available", "dual", "stereo",
    "powered", "active", "passive", "portable", "digital", "analog", "tube", "lavalier", "cardioid",
    "large", "small", "diaphragm", "capsule", "head", "unit", "system", "kit", "edition", "limited",
    "mixing", "console", "channel", "power", "cord", "with", "vintage", "original", "rare",
    "gear", "equipment", "music", "stuff", "various", "misc", "assorted", "bundle", "lot",
}
_MISSPELLED_BRANDS = {"sure": "shure", "nueman": "neumann", "nuemann": "neumann", "neuman": "neumann",
                      "senheiser": "sennheiser", "sennhieser": "sennheiser", "akg's": "akg"}


# Specs, not model numbers: "24-bit", "192khz", "2x2", "16x16", "1/4", "3.5".
_SPEC = re.compile(r"^(?:\d+(?:-?bit|khz|hz|v|w|mm|ft|u|ch|in|out|x\d+)|\d+/\d+|\d+\.\d+|usb-?c?\d*|mk-?i+)$")


def _is_model_token(w: str) -> bool:
    return bool(re.search(r"\d", w) and re.search(r"[a-z]", w) and not _SPEC.match(w))


def lookup_plan(query: str) -> list[str]:
    """Searches to try, most exact first. Loosening never drops so much that
    it matches unrelated gear: it keeps the brand and model number (or at
    least three descriptive words), and a model number on its own is only
    tried when it's distinctive ("urec5", "sgc-598" — not "c1la" or "24-bit")."""
    words = [_MISSPELLED_BRANDS.get(w, w) for w in query.lower().split()]
    words = [w for w in words if not _SPEC.match(w)] or words
    plan = [" ".join(words)]
    specific = [w for w in words if w not in _GENERIC]
    model = next((w for w in specific if _is_model_token(w)), None)
    if len(specific) >= 3:
        for cut in (specific[:4], specific[:3]):
            if not model or model in cut:
                plan.append(" ".join(cut))
    elif len(specific) == 2 and model:
        plan.append(" ".join(specific))
    if model and specific and specific[0] != model:
        plan.append(f"{specific[0]} {model}")  # brand + model: "shure sm11"
    if model and len(model.replace("-", "")) >= 5:
        plan.append(model)
    # A pedal/kit/plugin/500-series search stays one in every fallback.
    from scrapers.enrich import item_form
    form = item_form(query)
    form_word = {"500": "500 series"}.get(form, form)
    out = []
    for q in plan:
        if form and item_form(q) != form:
            q = f"{q} {form_word}"
        if q and q not in out:
            out.append(q)
    return out


def market_typical(query: str, ebay_cfg: Optional[dict] = None,
                   loosen: bool = False) -> tuple[Optional[float], int, Optional[str], str]:
    """(median, samples, source label, query used) pooling Reverb and eBay.
    Tries the exact query first; with `loosen`, falls back through
    lookup_plan. If no search finds 3+ listings, the best one with 1–2 is
    used (the caller marks those as rough)."""
    best = (None, 0, None, query)
    for i, q in enumerate(lookup_plan(query) if loosen else [query]):
        if i:
            time.sleep(0.5)
        reverb = _reverb_prices(q)
        ebay = []
        # eBay only when Reverb alone is thin — the daily eBay allowance is
        # better spent finding listings than confirming prices.
        from scrapers.ebay_api import ebay_paused_until
        if (len(reverb) < 5 and not ebay_paused_until()
                and ebay_cfg and ebay_cfg.get("client_id") and ebay_cfg.get("client_secret")):
            try:
                ebay = _ebay_prices(q, ebay_cfg)
            except Exception as e:
                logger.warning("eBay price lookup failed for %r: %s", q, e)
        prices = reverb + ebay
        if not prices:
            continue
        label = " + ".join(n for n, p in (("Reverb", reverb), ("eBay", ebay)) if p)
        result = (statistics.median(prices), len(prices), label, q)
        if len(prices) >= MIN_SAMPLES:
            return result
        if len(prices) > best[1]:
            best = result
    return best


_market_cache: dict = {"at": 0.0, "m": None}
_market_lock = threading.Lock()


def load_market() -> MarketIndex:
    """{value_key: typical asking price} for fresh, usable cache entries.
    Cached 60 s: concurrent page loads share one build."""
    if _market_cache["m"] is not None and time.time() - _market_cache["at"] < 60:
        return _market_cache["m"]
    with _market_lock:
        if _market_cache["m"] is not None and time.time() - _market_cache["at"] < 60:
            return _market_cache["m"]
        from scrapers import diskcache
        if _market_cache["m"] is None:  # first use since a restart: the saved copy, rebuilt in a minute
            saved = diskcache.load("market")
            if saved:
                _market_cache.update(at=time.time(), m=saved[0])
                return saved[0]
        m = _load_market_uncached()
        _market_cache.update(at=time.time(), m=m)
        diskcache.save("market", m)
        return m


def _load_market_uncached() -> MarketIndex:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=CACHE_DAYS)).isoformat()
    with _conn() as conn:
        _ensure_table(conn)
        rows = conn.execute(
            "SELECT model_key, typical, source, samples, loose, bstock, bstock_basis, spread FROM market_prices"
            " WHERE typical IS NOT NULL AND fetched_at >= ?",
            (cutoff,),
        ).fetchall()
    market = MarketIndex()
    for key, typical, source, samples, loose, bstock, bstock_basis, spread in rows:
        market[key] = typical
        market.sources[key] = source or "Reverb"
        if spread and spread > 2.5:
            market.rough.add(key)
            market.mixed.add(key)
        if bstock and not loose:
            market.bstock[key] = (bstock, bstock_basis or "")
        if (samples or 0) < MIN_SAMPLES or loose:
            market.rough.add(key)
    try:
        from scrapers.learning import distrusted_comps, sale_stats
        market.distrusted = distrusted_comps()
        market.sold = {k: v["price"] for k, v in sale_stats().items() if v["n"] >= 3}
    except Exception:
        logger.exception("Couldn't load learned comp signals")
    try:
        _drop_mixed_up(market)
    except Exception:
        logger.exception("Couldn't check market values against saved ads")
    return market


def _drop_mixed_up(market: MarketIndex) -> list[str]:
    """Removes looked-up values (and their B-stock values) that sharply
    disagree with saved ads of the same model — no value beats a wrong one,
    which would flag ordinary prices as deals. Needs 3+ saved ads or sales.
    Title-word, part and pedal/500-series keys aren't comparable this way."""
    from scrapers.market_value import key_bounds
    dropped = []
    for key in list(market):
        if key[:2] in ("t:", "p:") or "|" in key:
            continue
        bounds = key_bounds(key)
        if bounds and market[key] > bounds[1] * MAX_OVER_OWN_ADS:
            del market[key]
            market.sources.pop(key, None)
            market.bstock.pop(key, None)
            dropped.append(key)
    return dropped


def refresh_market_prices(titles: list[str], local_index: dict[str, float],
                          max_lookups: int = 60, pause: float = 1.0,
                          cfg: Optional[dict] = None, force: bool = False) -> int:
    """Looks up every item in `titles` that has no local typical price and
    no fresh cached lookup — model-number items first, then title-word ones.
    Capped per call and paced, so a run never floods Reverb or eBay.
    Returns how many items got a usable price."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=CACHE_DAYS)).isoformat()
    ebay_cfg = (cfg or {}).get("ebay_api") or {}
    with _conn() as conn:
        _ensure_table(conn)
        fresh = set() if force else {k for (k,) in conn.execute(
            "SELECT model_key FROM market_prices WHERE fetched_at >= ?", (cutoff,))}
    models: dict[str, str] = {}
    by_title: dict[str, str] = {}
    for title in titles:
        from scrapers.enrich import is_bundle, is_not_audio
        if is_bundle(title) or is_not_audio(title):  # no eBay or Reverb lookups spent on non-gear
            continue
        mkey = model_key(title)
        if mkey and mkey in local_index and not is_partial(title):
            continue
        key = value_key(title)
        if not key or key in fresh or key in models or key in by_title:
            continue
        if key[:2] in ("t:", "p:"):
            by_title[key] = key[2:]
        else:
            models[key] = value_query(title)
    todo = list(models.items()) + list(by_title.items())
    todo = todo[:max_lookups]

    title_for: dict[str, str] = {}
    for t in titles:
        title_for.setdefault(value_key(t), t)

    def lookup(key: str, query: str):
        typical, n, label, used = market_typical(query, ebay_cfg, loosen=True)
        loose = used != lookup_plan(query)[0]
        if not typical and ":" in key and key[:2] not in ("t:", "p:"):
            # Brand + model found nothing — try the title's words.
            from scrapers.enrich import title_query
            tq = title_query(title_for.get(key))
            if tq:
                typical, n, label, used = market_typical(tq, ebay_cfg, loosen=True)
                loose = True
        spread = None
        try:
            prices = sorted(_reverb_prices(used))
            if len(prices) >= 4:
                spread = prices[(len(prices) * 3) // 4] / max(prices[len(prices) // 4], 1)
        except Exception:
            pass
        bstock, basis = (None, None)
        if typical and not loose and key[:2] not in ("t:", "p:"):
            try:
                bstock, basis = bstock_value(used, typical)
            except Exception:
                pass
        time.sleep(pause)
        return key, typical, n, label, used, loose, bstock, basis, spread

    # Three lookups at a time — several times faster, still gentle on
    # Reverb and eBay. Results are written as they arrive.
    from concurrent.futures import ThreadPoolExecutor, as_completed
    found = 0
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="market") as pool:
        futures = {pool.submit(lookup, k, q): q for k, q in todo}
        for fut in as_completed(futures):
            try:
                key, typical, n, label, used, loose, bstock, basis, spread = fut.result()
            except Exception as e:
                logger.warning("Market price lookup failed for %r: %s", futures[fut], e)
                continue
            with _conn() as conn:
                _ensure_table(conn)
                conn.execute(
                    "INSERT OR REPLACE INTO market_prices"
                    " (model_key, query, typical, samples, fetched_at, source, loose, bstock, bstock_basis, spread)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (key, used, typical, n, datetime.now(timezone.utc).isoformat(), label, int(loose),
                     bstock, basis, spread),
                )
                conn.commit()
            if typical:
                found += 1
    if todo:
        logger.info("Market prices: looked up %d items, %d usable", len(todo), found)
    return found


def refresh_telex_term_values(terms: list[str], max_age_days: int = 7) -> int:
    """Reverb used price for each specific Telex term itself ("Cascade
    Fathead", "Audioscape 260VU") — the yardstick for listings matching the
    term that don't name a model Gear Scout can look up on its own. Broad
    terms ("Tube mic") get none: they cover very different gear."""
    from scrapers.enrich import is_generic_term
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).isoformat()
    with _conn() as conn:
        _ensure_table(conn)
        fresh = {k for (k,) in conn.execute("SELECT model_key FROM market_prices WHERE fetched_at >= ?", (cutoff,))}
    found = 0
    for term in terms:
        key = "telex:" + term.strip().lower()
        if is_generic_term(term) or key in fresh:
            continue
        try:
            prices = sorted(_reverb_prices(term))
        except Exception as e:
            logger.warning("Telex term price lookup failed for %r: %s", term, e)
            continue
        typical = statistics.median(prices) if len(prices) >= MIN_SAMPLES else None
        spread = (prices[(len(prices) * 3) // 4] / max(prices[len(prices) // 4], 1)) if len(prices) >= 4 else None
        with _conn() as conn:
            _ensure_table(conn)
            conn.execute(
                "INSERT OR REPLACE INTO market_prices"
                " (model_key, query, typical, samples, fetched_at, source, loose, spread) VALUES (?,?,?,?,?,?,?,?)",
                (key, term, typical, len(prices), datetime.now(timezone.utc).isoformat(), "Reverb", 0, spread))
            conn.commit()
        found += bool(typical)
        time.sleep(0.3)
    return found
