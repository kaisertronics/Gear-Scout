"""Craigslist barter (bar) and free (zip) audio sections, slice 1 (build_next item 416).

A callable only: nothing here is wired into the scheduler or any page, and nothing is
written to the database. It reads ONE city's barter page and free page, one request
each, 2+ seconds apart, with the same normal browser headers the main Craigslist
reader uses. On any non-200 answer, captcha, bot wall or block page it stops and
returns [] (it never retries, never switches to a browser, never bypasses anything).
Rows are kept only if they look like studio gear (shared junk filters) and are
provably fresh (shared freshness window; an ad with no posted time is dropped).
"""
import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from .html_scraper import HEADERS, _cl_date_map, _cl_parse_dt, _cl_row_posted_at

logger = logging.getLogger(__name__)

DEFAULT_QUERY = "microphone"  # one word per request
SECTIONS = (("bar", "barter"), ("zip", "free"))
GAP_SECONDS = 2.5
MAX_AD_FETCHES = 5  # ad pages read per run, to find posted times
_CACHE: dict = {}
CACHE_SECONDS = 3600

_BLOCK_WORDS = ("captcha", "are you a robot", "unusual traffic", "access denied",
                "verify you are human", "blocked", "this ip has been automatically blocked")


def first_city_slug(config: dict) -> Optional[str]:
    """Area slug of the first craigslist source in the config dict, e.g. 'seattle'."""
    for s in (config or {}).get("sources") or []:
        if str(s.get("type", "")).startswith("craigslist"):
            m = re.search(r"https?://([a-z0-9-]+)\.craigslist\.org/", s.get("url", ""))
            if m and m.group(1) != "www":
                return m.group(1)
            m = re.search(r"/search/area/([a-z0-9-]+)", s.get("url", ""))
            if m:
                return m.group(1)
    return None


def is_block_page(html: str) -> bool:
    """True when the page looks like a captcha / bot wall / block notice."""
    low = (html or "")[:6000].lower()
    if "<title" in low:
        m = re.search(r"<title[^>]*>(.*?)</title>", low, re.S)
        if m and any(w in m.group(1) for w in _BLOCK_WORDS):
            return True
    return any(w in low for w in ("captcha", "are you a robot", "unusual traffic",
                                  "verify you are human", "automatically blocked"))


def parse_rows(html: str, city: str, section: str, now: Optional[datetime] = None) -> list:
    """Craigslist search HTML -> list of dicts (title, url, price_text, location, posted_at)."""
    soup = BeautifulSoup(html, "html.parser")
    rows = (soup.select("li.cl-static-search-result") or soup.select("li.cl-search-result")
            or soup.select("li.result-row") or soup.select("li[data-pid]"))
    date_map = _cl_date_map(soup)
    out = []
    for row in rows:
        t = row.select_one(".title") or row.select_one(".titlestring") or row.select_one(".result-title")
        a = row.select_one("a[href]")
        title = t.get_text(strip=True) if t else ""
        if not title or not a:
            continue
        p = row.select_one(".price") or row.select_one(".result-price")
        loc = row.select_one(".location") or row.select_one(".result-hood")
        out.append({
            "title": title[:120], "url": a["href"],
            "price_text": p.get_text(strip=True) if p else "",
            "location": loc.get_text(strip=True).strip("()") if loc else "",
            "posted_at": _cl_row_posted_at(row, title, date_map, now),
            "source_name": f"Craigslist {section} — {city}", "section": section,
        })
    return out


def keep_studio_fresh(rows: list, now: Optional[datetime] = None) -> list:
    """Shared junk filters, then the shared freshness window (never loosened)."""
    from datetime import timedelta
    from .freshness import max_days
    from .home_new_filter import strip_filter
    now = now or datetime.now(timezone.utc)
    rows = strip_filter(list(rows), "feed")
    kept = []
    for r in rows:
        posted = r.get("posted_at")
        if not posted:
            continue  # cannot prove it is fresh
        if now - posted <= timedelta(days=max_days(r.get("source_name"))):
            kept.append(r)
    return kept


def parse_ad_posted_at(html: str) -> Optional[datetime]:
    """Posted time from one Craigslist ad page: <time class="date timeago" datetime=...>,
    else any <time datetime=...>, else JSON-LD datePosted. None when nothing readable."""
    soup = BeautifulSoup(html or "", "html.parser")
    for el in soup.select("time.date[datetime], time.timeago[datetime]") + soup.select("time[datetime]"):
        dt = _cl_parse_dt(el.get("datetime"))
        if dt:
            return dt
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(s.get_text())
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict):
            dt = _cl_parse_dt(data.get("datePosted") or data.get("datePublished"))
            if dt:
                return dt
    return None


def enrich_posted_times(rows: list, sleep=time.sleep, get=None, max_fetches: int = MAX_AD_FETCHES) -> list:
    """Give rows that lack posted_at a time read from their own ad page. At most
    max_fetches ad pages per call, GAP_SECONDS apart, same headers. Stops at the first
    non-200, block page or error (no retry). Rows still without a time are left as is
    (keep_studio_fresh then drops them). Changes rows in place and returns them."""
    get = get or requests.get
    fetched = 0
    for r in rows:
        if r.get("posted_at") or not str(r.get("url", "")).startswith("https://"):
            continue
        if fetched >= max_fetches:
            break
        if fetched:
            sleep(GAP_SECONDS)
        fetched += 1
        try:
            resp = get(r["url"], headers=HEADERS, timeout=20)
        except Exception as e:
            logger.info("CL ad fetch failed: %s", type(e).__name__)
            break
        if resp.status_code != 200 or is_block_page(resp.text):
            logger.info("CL ad page blocked or unavailable (HTTP %s); stopping", resp.status_code)
            break
        r["posted_at"] = parse_ad_posted_at(resp.text)
    return rows


def fetch_barter_free(city: str, query: str = DEFAULT_QUERY, now: Optional[datetime] = None,
                      sleep=time.sleep, get=None, use_cache: bool = True, enrich: bool = True) -> list:
    """Read the barter and free pages for one city. Returns kept rows, or [] on any block."""
    key = (city, query)
    hit = _CACHE.get(key)
    if use_cache and hit and time.time() - hit[0] < CACHE_SECONDS:
        return list(hit[1])
    get = get or requests.get
    collected = []
    for i, (cat, section) in enumerate(SECTIONS):
        if i:
            sleep(GAP_SECONDS)
        url = f"https://{city}.craigslist.org/search/{cat}?sort=date&query={quote_plus(query)}"
        try:
            resp = get(url, headers=HEADERS, timeout=20)
        except Exception as e:
            logger.info("CL %s fetch failed: %s", section, type(e).__name__)
            return []
        if resp.status_code != 200 or is_block_page(resp.text):
            logger.info("CL %s blocked or unavailable (HTTP %s); stopping", section, resp.status_code)
            return []
        collected += parse_rows(resp.text, city, section, now)
    if enrich:
        from .home_new_filter import strip_filter
        # junk filter first so the few ad-page reads go to real studio gear only
        candidates = strip_filter(list(collected), "feed")
        if any(not r.get("posted_at") for r in candidates):
            sleep(GAP_SECONDS)
            enrich_posted_times(candidates, sleep=sleep, get=get)
        collected = candidates
    result = keep_studio_fresh(collected, now)
    _CACHE[key] = (time.time(), result)
    return list(result)
