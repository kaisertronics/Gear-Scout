"""Craigslist garage-sale (gms) section, slice 1 (build_next item 463).

A callable only: nothing here is wired into the scheduler or any page, and nothing is
written to the database. It reads ONE city's garage-sale page ("gms", which also holds
estate sales) with ONE request, using the same normal browser headers the main
Craigslist reader uses. On any non-200 answer, captcha, bot wall, block page or a
redirect to a login page it stops and returns [] (never retries, never bypasses).
Rows are kept only if they look like studio gear (shared junk filters) and are provably
fresh (shared freshness window in scrapers/freshness.py; an ad with no posted time is
dropped). At most the same small number of ad-page reads as the barter reader are made
to find posted times.

Live-page note: a request to https://<city>.craigslist.org/search/gms?query=microphone
redirects to https://www.craigslist.org/search/area/<city>?cat=gms&query=microphone and
answers 200 with a small (~8 KB) page that is filled in by JavaScript, so it has no ad
rows in the HTML. With no parsable rows this reader honestly returns [] (it does not
run a browser or look for a hidden API). It only returns ads if Craigslist serves the
static result list for this section.
"""
import logging
import time
from datetime import datetime
from typing import Optional
from urllib.parse import quote_plus

import requests

from .cl_barter_free import (MAX_AD_FETCHES, GAP_SECONDS, first_city_slug,  # noqa: F401
                             is_block_page, parse_rows, keep_studio_fresh,
                             parse_ad_posted_at, enrich_posted_times)
from .html_scraper import HEADERS

logger = logging.getLogger(__name__)

DEFAULT_QUERY = "microphone"  # one word per request
CATEGORY = "gms"
SECTION = "garage sale"
_CACHE: dict = {}
CACHE_SECONDS = 3600


def _redirected_to_login(resp) -> bool:
    url = str(getattr(resp, "url", "") or "").lower()
    return any(w in url for w in ("/login", "/accounts/", "/account/", "signin"))


def fetch_garage_sale(city: str, query: str = DEFAULT_QUERY, now: Optional[datetime] = None,
                      sleep=time.sleep, get=None, use_cache: bool = True, enrich: bool = True) -> list:
    """Read the garage-sale page for one city. Returns kept rows, or [] on any block."""
    key = (city, query)
    hit = _CACHE.get(key)
    if use_cache and hit and time.time() - hit[0] < CACHE_SECONDS:
        return list(hit[1])
    get = get or requests.get
    url = f"https://{city}.craigslist.org/search/{CATEGORY}?sort=date&query={quote_plus(query)}"
    try:
        resp = get(url, headers=HEADERS, timeout=20)
    except Exception as e:
        logger.info("CL garage sale fetch failed: %s", type(e).__name__)
        return []
    if resp.status_code != 200 or is_block_page(resp.text) or _redirected_to_login(resp):
        logger.info("CL garage sale blocked or unavailable (HTTP %s); stopping", resp.status_code)
        return []
    collected = parse_rows(resp.text, city, SECTION, now)
    if not collected:
        logger.info("CL garage sale page had no readable ad rows (likely JavaScript-filled)")
        _CACHE[key] = (time.time(), [])
        return []
    if enrich:
        from .home_new_filter import strip_filter
        # junk filter first so the few ad-page reads go to real studio gear only
        candidates = strip_filter(list(collected), "feed")
        if any(not r.get("posted_at") for r in candidates):
            sleep(GAP_SECONDS)
            enrich_posted_times(candidates, sleep=sleep, get=get, max_fetches=MAX_AD_FETCHES)
        collected = candidates
    result = keep_studio_fresh(collected, now)
    _CACHE[key] = (time.time(), result)
    return list(result)
