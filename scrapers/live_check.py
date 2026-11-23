"""Show-time "is it still for sale?" check for the ads a page is about to show.

The hourly sold check can be hours behind, so a sold Reverb ad could sit at the very top of
Browse all. Before a page is drawn, the first ads on it (Reverb, Shopify, Craigslist, and a few
eBay) are checked in parallel with a short timeout. Answers are remembered 15 minutes (memory
and /data), so repeat page views cost nothing. Sold/ended ads are marked sold in the database
and dropped from that render. A page never waits more than `budget` seconds: checks that
haven't finished keep running in the background and `on_late` is called when they do.
"""
import json
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone, timedelta
from typing import Callable, Optional

logger = logging.getLogger(__name__)

CACHE_FILE = "/data/live_check_cache.json"
TTL = 900          # seconds an answer is reused
UNKNOWN_TTL = 120  # "couldn't tell" is retried sooner
EBAY_CAP = 30      # eBay's API has a daily allowance: few per page view
HTTP_TIMEOUT = 3

_lock = threading.Lock()
_mem: dict = {}        # url -> (time, True sold | False live | None unknown)
_inflight: dict = {}   # url -> Future
_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="live-check")
_loaded = [False]
_last_save = [0.0]

_GONE_TEXT = re.compile(
    r"this posting has been deleted|this posting has expired|this posting has been flagged for removal|"
    r"this ad is no longer available", re.I)


def kind(url: str) -> Optional[str]:
    if not url or "facebook.com" in url:
        return None
    if "reverb.com/item/" in url:
        return "reverb"
    if "ebay.com/itm" in url:
        return "ebay"
    if "craigslist.org" in url:
        return "craigslist"
    if "/products/" in url:
        return "shopify"
    return None


def _load():
    if _loaded[0]:
        return
    _loaded[0] = True
    try:
        with open(CACHE_FILE) as f:
            now = time.time()
            for u, (t, v) in json.load(f).items():
                if now - t < TTL:
                    _mem.setdefault(u, (t, v))
    except Exception:
        pass


def _save():
    if time.time() - _last_save[0] < 20:
        return
    _last_save[0] = time.time()
    try:
        now = time.time()
        with _lock:
            snap = {u: [t, v] for u, (t, v) in _mem.items() if now - t < TTL}
        with open(CACHE_FILE, "w") as f:
            json.dump(snap, f)
    except Exception:
        pass


def check_one(url: str) -> Optional[bool]:
    """True = sold/gone, False = still listed, None = couldn't tell. Never raises."""
    try:
        k = kind(url)
        if k == "reverb":
            m = re.search(r"/item/(\d+)", url)
            if not m:
                return None
            from scrapers.reverb_api import reverb_get
            r = reverb_get(f"https://api.reverb.com/api/listings/{m.group(1)}",
                           headers={"Accept-Version": "3.0", "Accept": "application/hal+json"},
                           timeout=HTTP_TIMEOUT)
            if r.status_code == 404:
                return True
            if not r.ok:
                return None
            slug = ((r.json().get("state") or {}).get("slug") or "").lower()
            return None if not slug else slug != "live"
        if k == "shopify":
            import requests
            from scrapers.sold_check import HEADERS
            r = requests.get(url.split("?")[0].rstrip("/") + ".js", headers=HEADERS, timeout=HTTP_TIMEOUT)
            if r.status_code in (404, 410):
                return True
            if r.ok and r.headers.get("content-type", "").startswith(("application/json", "text/javascript")):
                return not r.json().get("available", True)
            return None
        if k == "craigslist":
            import requests
            from scrapers.sold_check import HEADERS
            r = requests.get(url, headers=HEADERS, timeout=HTTP_TIMEOUT, allow_redirects=True)
            if r.status_code in (404, 410):
                return True
            if not r.ok:
                return None
            return bool(_GONE_TEXT.search(r.text))
        if k == "ebay":
            from scrapers.sold_check import check_url
            return check_url(url)
    except Exception:
        return None
    return None


def _task(url: str, checker: Callable) -> Optional[bool]:
    try:
        gone = checker(url)
    except Exception:
        gone = None
    with _lock:
        _mem[url] = (time.time(), gone)
        _inflight.pop(url, None)
    if gone is not None:
        try:
            from scrapers.sold_check import _record
            _record(url, gone)  # stamps the check; marks the ad sold when it's gone
        except Exception:
            logger.exception("Couldn't record a show-time check")
    _save()
    return gone


def _recently_checked(urls) -> set:
    """Ads the background checks already looked at in the last 15 minutes."""
    if not urls:
        return set()
    try:
        from scrapers.store import _conn
        cut = (datetime.now(timezone.utc) - timedelta(seconds=TTL)).isoformat()
        out = set()
        with _conn() as conn:
            for i in range(0, len(urls), 400):
                chunk = urls[i:i + 400]
                out |= {u for (u,) in conn.execute(
                    f"SELECT url FROM seen WHERE sold_checked_at >= ? AND url IN ({','.join('?' * len(chunk))})",
                    (cut, *chunk))}
        return out
    except Exception:
        return set()


def screen(urls, budget: float = 4.0, cap: int = 120, first: int = 40, on_late: Optional[Callable] = None,
           checker: Callable = check_one) -> set:
    """The links among `urls` (in page order) that are sold/ended right now. Checks at most
    `cap` ads that have no fresh answer. Only the first `first` of those (the top of the page, what
    you look at) are waited for, for at most `budget` seconds; the rest are checked in the
    background and `on_late` fires if one turns out sold. Never raises."""
    try:
        _load()
        now = time.time()
        urls = [u for u in dict.fromkeys(urls) if kind(u)]
        gone, todo = set(), []
        with _lock:
            for u in urls:
                c = _mem.get(u)
                ttl = TTL if c and c[1] is not None else UNKNOWN_TTL
                if c and now - c[0] < ttl:
                    if c[1]:
                        gone.add(u)
                else:  # (an ad already being checked is picked up again below and shares that check)
                    todo.append(u)
        # cheap site checks first (those are waited for); eBay's API is slower and has a daily
        # allowance, so a few of those go last and finish in the background
        picked = [u for u in todo if kind(u) != "ebay"][:cap]
        picked += [u for u in todo if kind(u) == "ebay"][:max(0, min(EBAY_CAP, cap - len(picked)))]
        picked = picked[:cap]
        futs = {}
        with _lock:
            for u in picked:
                f = _inflight.get(u)
                if f is None:
                    f = _inflight[u] = _pool.submit(_task, u, checker)
                futs[u] = f
        if not futs:
            return gone
        ordered = list(futs.items())
        top = [f for u, f in ordered[:first] if kind(u) != "ebay"]
        wait(top, timeout=budget)
        pending = []
        for u, f in ordered:
            if f.done():
                if f.result():
                    gone.add(u)
            else:
                pending.append(f)
        if pending and on_late:
            def finish():
                wait(list(pending))
                try:
                    if any(f.result() for f in pending):
                        on_late()
                except Exception:
                    logger.exception("Late live check failed")
            threading.Thread(target=finish, name="live-check-late", daemon=True).start()
        return gone
    except Exception:
        logger.exception("Show-time live check failed")
        return set()
