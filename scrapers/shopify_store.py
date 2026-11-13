"""
Any Shopify store collection (e.g. Alto Music's "Pre-Owned / Refurbished &
More"), read through Shopify's public collection JSON
(<collection url>/products.json) — no browser, no account.

Collections aren't sorted newest-first in that JSON, so every page is read
(250 products per request, capped) and filtered by the keyword list; a live
search filters the same data by its one term. Sold-out products are skipped.
"""
import json
import logging
import re
import threading
import time
from datetime import datetime
from urllib.parse import urlparse

import requests

from .base import Listing, ScrapeResult, keyword_match, truncate

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
}
MAX_PAGES = 12
# Several of the owner's shops sit on Shopify, which answers 429 when they're read close
# together (Nov 12: four at once). So every Shopify request, whatever the store, goes one at a
# time and at least GAP_SECONDS apart; a 429 rests that store BACKOFF_MIN+ minutes (or longer if
# it says Retry-After). While resting, the source reports as rate-limited, not as an error, until
# it has been rate-limited ERROR_AFTER runs in a row.
GAP_SECONDS = 4
BACKOFF_MIN = 30
ERROR_AFTER = 4          # 429s in a row before a shop counts as paused
PROBE_EVERY = 24 * 3600  # a paused shop is tried once a day
STATE_FILE = "/data/shopify_backoff.json"
_lock = threading.Lock()
_last = {"at": 0.0}


def _state() -> dict:
    try:
        return json.loads(open(STATE_FILE).read())
    except (OSError, ValueError):
        return {}


def _save(st: dict) -> None:
    try:
        with open(STATE_FILE, "w") as f:
            f.write(json.dumps(st))
    except OSError:
        pass


def _get(url: str, **kw):
    """One Shopify request: never two at once, never closer than GAP_SECONDS."""
    with _lock:
        wait = GAP_SECONDS - (time.time() - _last["at"])
        if wait > 0:
            time.sleep(wait)
        try:
            return requests.get(url, **kw)
        finally:
            _last["at"] = time.time()


def _retry_after(resp) -> int:
    try:
        return int(float(resp.headers.get("Retry-After") or 0))
    except (TypeError, ValueError):
        return 0


def _condition(product: dict) -> str:
    tags = " ".join(product.get("tags") or []).lower()
    title = (product.get("title") or "").lower()
    if "b-stock" in title or "b stock" in title or "b-stock" in tags:
        return "B-Stock"
    if "open box" in title or "open-box" in title or "open box" in tags:
        return "Open box"
    if "refurb" in title:
        return "Refurbished"
    if "demo" in title:
        return "Demo"
    return "Used / refurbished"


def _rate_limited(name: str, url: str, rest: dict, start: float) -> ScrapeResult:
    runs = int(rest.get("runs", 1))
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/Los_Angeles")
    except Exception:
        tz = None
    until = datetime.fromtimestamp(rest.get("until", time.time()), tz)
    if runs >= ERROR_AFTER:
        since = datetime.fromtimestamp(rest.get("since") or time.time(), tz).strftime("%b %-d")
        error = f"Paused (rate-limited) since {since}; checked once a day, next {until.strftime('%b %-d %-I:%M %p')}"
    else:
        error = f"Rate-limited by the shop, retrying after {until.strftime('%-I:%M %p')}" + (
            f" ({runs} runs in a row)" if runs > 1 else "")
    return ScrapeResult(
        source_name=name, source_url=url, success=False,
        blocked=True,  # resting or paused, not broken: it doesn't count as a digest error
        error=error,
        fix_hint="The shop asked Gear Scout to slow down. It waits and tries again by itself, and comes back "
                 "on its own once it answers normally.",
        duration_seconds=time.time() - start,
    )


def paused_shops() -> list:
    """[(host, since, next check)] for shops paused after repeated 429s (the Settings page lists them)."""
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/Los_Angeles")
    except Exception:
        tz = None
    out = []
    for host, rest in _state().items():
        if int(rest.get("runs", 0)) >= ERROR_AFTER:
            out.append((host, datetime.fromtimestamp(rest.get("since") or rest.get("until", 0), tz).strftime("%b %-d"),
                        datetime.fromtimestamp(rest.get("until", 0), tz).strftime("%b %-d %-I:%M %p")))
    return sorted(out)


def scrape_shopify_collection(source: dict, keywords: list[str]) -> ScrapeResult:
    name = source["name"]
    start = time.time()
    url = source["url"].split("?")[0].rstrip("/")
    base = f"{urlparse(url).scheme}://{urlparse(url).netloc}"

    host = urlparse(url).netloc
    st = _state()
    rest = st.get(host) or {}
    if rest.get("until", 0) > time.time():
        return _rate_limited(name, url, rest, start)

    products = []
    try:
        for page in range(1, int(source.get("max_pages") or MAX_PAGES) + 1):
            resp = _get(f"{url}/products.json", params={"limit": 250, "page": page},
                        headers=HEADERS, timeout=40)
            if resp.status_code == 429:
                runs = int(rest.get("runs", 0)) + 1
                # 30 min, doubling while it's still limited; after ERROR_AFTER runs in a row the shop
                # is paused and checked once a day (one request, no retries) until it answers again.
                wait = PROBE_EVERY if runs >= ERROR_AFTER else min(BACKOFF_MIN * 60 * 2 ** (runs - 1), 12 * 3600)
                rest = {"until": time.time() + max(wait, _retry_after(resp)), "runs": runs,
                        "since": rest.get("since") or time.time()}
                st[host] = rest
                _save(st)
                if not products:
                    return _rate_limited(name, url, rest, start)
                break
            resp.raise_for_status()
            if host in st:  # answered normally: the rest is over
                st.pop(host, None)
                _save(st)
            batch = resp.json().get("products") or []
            products.extend(batch)
            if len(batch) < 250:
                break
            time.sleep(0.5)
    except Exception as e:
        if not products:
            return ScrapeResult(
                source_name=name, source_url=url, success=False,
                error=f"Couldn't read the store's product list: {e}",
                fix_hint="Usually temporary. If it keeps failing, check the collection link on the Sources page.",
                duration_seconds=time.time() - start,
            )

    term = keywords[0].strip() if len(keywords) == 1 and keywords[0].strip() else ""
    listings = []
    for p in products:
        title = (p.get("title") or "").strip()
        variants = p.get("variants") or []
        available = [v for v in variants if v.get("available")]
        if not title or not available or not keyword_match(title, keywords):
            continue
        price = min(float(v.get("price") or 0) for v in available)
        posted_at = None
        try:
            posted_at = datetime.fromisoformat((p.get("published_at") or p.get("created_at") or ""))
        except ValueError:
            pass
        images = p.get("images") or []
        body = re.sub(r"<[^>]+>", " ", p.get("body_html") or "")
        listings.append(Listing(
            source_name=name,
            title=truncate(title, 120),
            url=f"{base}/products/{p.get('handle')}",
            price=f"${price:,.2f}".replace(".00", "") if price else None,
            description=truncate(f"{_condition(p)} · {body}", 250),
            image_url=images[0].get("src") if images else None,
            posted_at=posted_at,
            listing_id=str(p.get("id")),
        ))

    return ScrapeResult(
        source_name=name,
        source_url=f"{url}?q={requests.utils.quote(term)}" if term else url,
        success=True, listings=listings, duration_seconds=time.time() - start,
    )
