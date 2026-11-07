"""
Overseas bargain finder (step 3): looks for your STARRED boutique mics, ribbon
mics and outboard gear on eBay UK and eBay Germany (official eBay API only).

Runs only in a background job (run_once), a few searches every 6 hours, and only
when eBay's daily allowance has room. Results are saved in the database so the
/overseas page never calls eBay. Only listings that ship to the US and land at
least 30% under the US used value are kept.
"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
from datetime import datetime, timedelta, timezone

from .overseas import SITES, true_cost, worth_it, describe

logger = logging.getLogger(__name__)

JOB = "overseas"
MAX_TERMS = 6          # starred items searched per run
MAX_CALLS = 12         # hard cap on eBay calls per run
CACHE_HOURS = 6
MIN_UNDER = 0.30
PER_SEARCH = 50

# Starred ads worth searching abroad: ribbon / boutique mics and outboard gear.
_WORTH_SEARCHING = re.compile(
    r"\bribbon\b|\br-?(?:10|121|122|84)\b|\broyer\b|\baea\b|\bcoles\b|\bbeyer\b|"
    r"\btelefunken\b|\bsoyuz\b|\blauten\b|\bpeluso\b|\bjosephson\b|\bbrauner\b|\bgefell\b|"
    r"\bwunder\b|\bsontronics\b|\bshure\s*(?:sm7|ksm)|\bneumann\b|\bakg\s*c\s?12|\bu\s?47\b|\bu\s?67\b|"
    r"\bpreamps?\b|\bcompressors?\b|\blimiters?\b|\bequali[sz]ers?\b|\beq\b|\bchannel strip\b|\boutboard\b|"
    r"\b1176\b|\bla-?2a\b|\bneve\b|\bapi\s?\d{3}\b|\bmanley\b|\bavalon\b|\buniversal audio\b|\bdbx\b|"
    r"\bgrace design\b|\bmillennia\b|\bfmr\b|\bsummit audio\b|\btube-?tech\b|\bchandler\b",
    re.I)
_JUNK = re.compile(r"\$\s?[\d,]+|\b(?:obo|shipped|free shipping|local|pickup|mint|great|excellent|"
                   r"like new|used|condition|works?|clean)\b|[()\[\]!*|,]", re.I)


def _conn():
    from scrapers.store import _conn as store_conn
    return store_conn()


def _ensure(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS overseas_results (url TEXT PRIMARY KEY, data TEXT, at TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS overseas_runs (id INTEGER PRIMARY KEY CHECK (id = 1), at TEXT)")


def search_terms(favorites: list, limit: int = MAX_TERMS) -> list:
    """Short search phrases from starred ads that are worth looking for abroad
    (one per model, newest first)."""
    out, seen = [], set()
    for f in favorites or []:
        title = (f.get("title") if isinstance(f, dict) else str(f)) or ""
        if not _WORTH_SEARCHING.search(title):
            continue
        words = _JUNK.sub(" ", title).split()
        term = " ".join(words[:6]).strip()
        key = re.sub(r"\W+", "", term.lower())
        if len(term) < 4 or key in seen:
            continue
        seen.add(key)
        out.append(term)
        if len(out) >= limit:
            break
    return out


def _price_ship(item: dict, currency: str):
    """(price, shipping-to-US in the same currency or None) from a Browse item."""
    try:
        price = float((item.get("price") or {}).get("value"))
    except (TypeError, ValueError):
        return None, None
    ships = []
    for o in item.get("shippingOptions") or []:
        c = o.get("shippingCost") or {}
        if c.get("currency", currency) != currency:
            continue
        try:
            ships.append(float(c.get("value")))
        except (TypeError, ValueError):
            pass
    return price, (min(ships) if ships else None)


def evaluate(item: dict, site: dict, term: str, value_fn, key_fn=None, rates=None):
    """One eBay item -> result dict, or None when it isn't a bargain (or unknown)."""
    title = item.get("title") or ""
    url = item.get("itemWebUrl") or ""
    cur = ((item.get("price") or {}).get("currency") or site["currency"]).upper()
    price, ship = _price_ship(item, cur)
    if not title or not url or not price:
        return None
    if key_fn:
        a, b = key_fn(term), key_fn(title)
        if not a or a != b:
            return None  # not clearly the same model
    us_value, n = value_fn(title)
    if not us_value:
        return None
    tc = true_cost(price, cur, ship_to_us=ship or 0.0, rates=rates)
    ok, pct = worth_it(tc["total_usd"], us_value, MIN_UNDER)
    if not ok:
        return None
    return {"title": title[:140], "url": url, "price_local": price, "currency": cur,
            "landed_usd": tc["total_usd"], "pct_under": pct, "us_value": round(us_value),
            "site": site["name"], "search": term, "description": describe(tc),
            "notes": tc["notes"], "image_url": (item.get("image") or {}).get("imageUrl")}


def _fetch(site: dict, term: str, api_cfg: dict) -> list:
    """One official eBay Browse API call for `term` on a foreign marketplace."""
    from scrapers import ebay_api as e
    token = e._get_token(api_cfg["client_id"].strip(), api_cfg["client_secret"].strip())
    resp = e.ebay_get(
        e.SEARCH_URL, job=JOB,
        params={"q": term, "limit": str(PER_SEARCH),
                "filter": f"{e.CONDITION_FILTER},buyingOptions:{{FIXED_PRICE}},deliveryCountry:US"},
        headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": site["marketplace_id"]},
        timeout=30,
    )
    e._check_response(resp)
    resp.raise_for_status()
    return resp.json().get("itemSummaries", []) or []


def last_run():
    try:
        with _conn() as conn:
            _ensure(conn)
            r = conn.execute("SELECT at FROM overseas_runs WHERE id = 1").fetchone()
        return datetime.fromisoformat(r[0]) if r else None
    except Exception:
        return None


def _save(results: list) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        _ensure(conn)
        conn.execute("DELETE FROM overseas_results")
        for r in results:
            conn.execute("INSERT OR REPLACE INTO overseas_results VALUES (?, ?, ?)",
                         (r["url"], json.dumps(r), now))
        conn.execute("INSERT OR REPLACE INTO overseas_runs VALUES (1, ?)", (now,))
        conn.commit()


def cached_results() -> list:
    """Saved bargains, best first. Database only; never calls eBay."""
    try:
        with _conn() as conn:
            _ensure(conn)
            rows = conn.execute("SELECT data FROM overseas_results").fetchall()
        out = [json.loads(r[0]) for r in rows]
    except (sqlite3.Error, ValueError):
        return []
    return sorted(out, key=lambda r: -(r.get("pct_under") or 0))


def run_once(cfg: dict, force: bool = False) -> int:
    """Background refresh. Returns the number of bargains saved (-1 = skipped)."""
    from scrapers import ebay_api as e
    api_cfg = (cfg or {}).get("ebay_api") or {}
    if not (api_cfg.get("client_id") and api_cfg.get("client_secret")):
        return -1
    last = last_run()
    if not force and last and datetime.now(timezone.utc) - last < timedelta(hours=CACHE_HOURS):
        return -1
    if e.ebay_paused_until() or not e.budget_allows(JOB):
        return -1
    from scrapers.store import favorite_listings
    from scrapers import market_value
    try:
        from scrapers.enrich import model_key
    except Exception:
        model_key = None
    terms = search_terms(favorite_listings(limit=300))
    results, calls, answered = {}, 0, 0
    for term in terms:
        for site in SITES:
            if site.get("how") != "api" or not site.get("marketplace_id"):
                continue
            if calls >= MAX_CALLS or e.ebay_paused_until() or not e.budget_allows(JOB):
                break
            calls += 1
            try:
                items = _fetch(site, term, api_cfg)
            except Exception as ex:
                logger.warning("Overseas search skipped (%s): %s", site["name"], str(ex)[:120])
                continue
            answered += 1
            for it in items:
                r = evaluate(it, site, term, market_value.value, model_key)
                if r and (r["url"] not in results or r["landed_usd"] < results[r["url"]]["landed_usd"]):
                    results[r["url"]] = r
    if answered:  # if eBay never answered, keep the last saved bargains instead of wiping them
        _save(list(results.values()))
    return len(results) if answered else -1
