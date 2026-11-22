"""
Finds listings that have sold or been taken down, so the dashboard stops
showing them as available. Runs with every hourly refresh on a capped batch:
favorites first, then deals and the newest listings, skipping anything
checked in the last 12 hours.

How each site says "gone" (all checked live):
  Reverb           public API: state "sold" / "ended"
  Shopify stores   <product url>.js: "available": false (Alto Music, Rudy's…)
  Kijiji           "This ad is no longer available"
  Vintage King     product data: availability OutOfStock
  Forums           thread title marked SOLD (GroupDIY, The Gear Page…)
  Craigslist, OfferUp, Long & McQuade, everything else
                   page removed (404/410) or a "deleted / no longer available" notice
  Facebook         item page says sold / no longer available, or "Pending"
                   (Facebook hides pending items from searches and feeds, so
                   only the item page shows it; 60 per run, pending ones
                   re-checked every 3 hours)
"""
import logging
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import requests

from scrapers.store import _conn, mark_sold

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
RECHECK_HOURS = 12
REVERB_MAX = 250  # Reverb API checks per hourly run, on top of the other sites' 120
_GONE_TEXT = re.compile(
    r"this ad is no longer available|this posting has been deleted|this posting has expired|"
    r"this posting has been flagged for removal|listing (?:is no longer|isn'?t) available|"
    r"this listing (?:has ended|sold|is no longer available)|that listing sold|"
    r"this item is no longer available", re.I)
_SOLD_TITLE = re.compile(r"<title>[^<]*\b(?:sold|gone|pending)\b[^<]*</title>", re.I)


def _ensure(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
    if "sold_checked_at" not in cols:
        conn.execute("ALTER TABLE seen ADD COLUMN sold_checked_at TEXT")
    # When a check last actually confirmed the ad is still up (a page that
    # couldn't be read counts as checked, so it isn't retried every run, but
    # doesn't count as "still listed").
    if "confirmed_live_at" not in cols:
        conn.execute("ALTER TABLE seen ADD COLUMN confirmed_live_at TEXT")


def _ebay_gone(url: str) -> Optional[bool]:
    """eBay through its official API (eBay blocks reading its pages)."""
    import yaml
    from scrapers.ebay_api import SEARCH_URL, _check_response, _get_token, ebay_paused_until
    m = re.search(r"/itm/(?:[^/]+/)?(\d{9,})", url)
    if not m or ebay_paused_until():
        return None
    try:
        api = (yaml.safe_load(open("/config/config.yaml")) or {}).get("ebay_api") or {}
    except Exception:
        return None
    if not (api.get("client_id") and api.get("client_secret")):
        return None
    token = _get_token(api["client_id"].strip(), api["client_secret"].strip())
    from scrapers.ebay_api import _headers, shipping_of
    from scrapers.ebay_api import ebay_get
    r = ebay_get(SEARCH_URL.replace("item_summary/search", "item/get_item_by_legacy_id"), job="sold_check",
                 params={"legacy_item_id": m.group(1)}, headers=_headers(token), timeout=20)
    _check_response(r)
    if r.status_code in (404, 410):
        return True
    if r.status_code != 200:
        return None
    item = r.json()
    try:
        from scrapers.ebay_api import country_of
        from scrapers.store import set_country, set_shipping
        set_shipping(url, shipping_of(item))
        set_country(url, country_of(item))
    except Exception:
        pass
    end = item.get("itemEndDate")
    if end:
        try:
            if datetime.fromisoformat(end.replace("Z", "+00:00")) < datetime.now(timezone.utc):
                return True
        except ValueError:
            pass
    avail = [(a.get("estimatedAvailabilityStatus") or "") for a in (item.get("estimatedAvailabilities") or [])]
    return bool(avail) and all(a == "OUT_OF_STOCK" for a in avail)


def check_url(url: str) -> Optional[bool]:
    """True = sold/gone, False = still listed, None = couldn't tell."""
    if "ebay.com/itm" in url:
        try:
            return _ebay_gone(url)
        except RuntimeError:  # eBay budget / daily limit: can't tell now
            return None
    if "reverb.com/item/" in url:
        m = re.search(r"/item/(\d+)", url)
        if not m:
            return None
        from scrapers.reverb_api import reverb_get
        r = reverb_get(f"https://api.reverb.com/api/listings/{m.group(1)}",
                       headers={"Accept-Version": "3.0", "Accept": "application/hal+json"}, timeout=20)
        if r.status_code == 404:
            return True
        if not r.ok:
            return None
        try:
            from scrapers.reverb_api import country_of, shipping_of
            from scrapers.store import set_country, set_shipping
            set_shipping(url, shipping_of(r.json()))
            set_country(url, country_of(r.json()))
        except Exception:
            pass
        slug = ((r.json().get("state") or {}).get("slug") or "").lower()
        if slug == "sold":
            # A real sale (not "ended" = taken down): its last price is the
            # best sold price Reverb still shows — used values learn from these.
            try:
                from scrapers.market_value import record_sale
                record_sale(url, (r.json().get("price") or {}).get("amount"))
            except Exception:
                logger.exception("Couldn't record a Reverb sale")
        return None if not slug else slug != "live"
    if "/products/" in url and "facebook.com" not in url:
        # Shopify product: its .js twin says whether any variant is for sale.
        r = requests.get(url.split("?")[0].rstrip("/") + ".js", headers=HEADERS, timeout=20)
        if r.status_code in (404, 410):
            return True
        if r.ok and r.headers.get("content-type", "").startswith(("application/json", "text/javascript")):
            try:
                return not r.json().get("available", True)
            except ValueError:
                pass
    r = requests.get(url, headers=HEADERS, timeout=25, allow_redirects=True)
    if r.status_code in (404, 410):
        return True
    if not r.ok:
        return None
    html = r.text
    if "craigslist.org" in url:
        m = re.search(r'class="date timeago"[^>]*datetime="([^"]+)"', html) or re.search(r'datetime="(\d{4}-\d\d-\d\dT[^"]+)"', html)
        if m:
            try:
                from scrapers.store import set_posted_at
                set_posted_at(url, datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", m.group(1))))
            except ValueError:
                pass
    if "kijiji.ca" in url:
        # Every Kijiji page carries "no longer available" text somewhere; the
        # ad's own status field is what counts.
        m = re.search(r'"(?:adState|status)"\s*:\s*"([A-Z_]+)"', html)
        return None if not m else m.group(1) != "ACTIVE"
    if "vintageking.com" in url:
        return bool(re.search(r'"availability"\s*:\s*"https?://schema\.org/(?:OutOfStock|SoldOut|Discontinued)"', html))
    if re.search(r"groupdiy\.com|thegearpage\.net|audiokarma\.org|gearspace\.com", url):
        return bool(_SOLD_TITLE.search(html[:5000]))
    if "long-mcquade.com/GearHunter/" in url:
        m = re.search(r"/GearHunter/(\d+)", url)
        return bool(m and m.group(1) not in r.url)  # redirected away from the item
    return bool(_GONE_TEXT.search(html))


LOCAL_FILE = "/data/shown_local.txt"  # Home's Local section: checked first, it only shows ads confirmed in the last day
SHOWN_FILES = ("/data/shown_feed.txt", "/data/shown_mics.txt", "/data/shown_dashboard.txt", "/data/shown_steals.txt",
               "/data/shown_telex.txt", "/data/shown_telex_groups.txt", LOCAL_FILE,
               "/data/shown_home.txt", "/data/shown_older.txt")
SHOWN_RECHECK_HOURS = 4


def _shown_first(limit: int, include_fb: bool) -> list[str]:
    """Listings currently on your Dashboard / Telex (the dashboard notes
    them) that haven't been checked in the last few hours — checked first,
    so what you see doesn't linger after it sells."""
    shown = []
    for path in SHOWN_FILES:
        try:
            shown += [u for u in open(path).read().split("\n") if u.startswith("http")]
        except OSError:
            pass
    if not include_fb:
        shown = [u for u in shown if "facebook.com" not in u]
    else:
        shown = [u for u in shown if "facebook.com/marketplace/item" in u]
    if not shown:
        return []
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=SHOWN_RECHECK_HOURS)).isoformat()
    due = []
    with _conn() as conn:
        _ensure(conn)
        for i in range(0, len(shown), 400):
            chunk = shown[i:i + 400]
            due += conn.execute(
                f"SELECT url, MAX(COALESCE(sold_checked_at, '')) FROM seen WHERE url IN ({','.join('?' * len(chunk))})"
                " AND sold = 0 AND url NOT LIKE '%shopgoodwill.com%'"
                " AND (sold_checked_at IS NULL OR sold_checked_at < ?) GROUP BY url", (*chunk, cutoff)).fetchall()
    # Never-checked first, then the longest since a check — so nothing far
    # down the page waits forever behind the top listings.
    # Your Feed comes before the other pages — in Mic Focus, the Mics page's
    # "in your price range" list comes first (Oct 27: half of it waited
    # 5–19 h behind ~400 Feed ads the owner isn't looking at).
    order = {u: i for i, u in enumerate(shown)}
    try:
        feed = set(open(SHOWN_FILES[0]).read().split("\n"))
    except OSError:
        feed = set()
    top = set()
    try:
        import yaml
        from scrapers import mic_focus
        data = mic_focus.load()
        if data.get("rows") and mic_focus.enabled(yaml.safe_load(open("/config/config.yaml")) or {}):
            top = {r["url"] for r in data["rows"] if r["mic"]["hit"]}
            feed = {r["url"] for r in data["rows"]}  # the Mics page stands in for the Feed
    except Exception:
        logger.debug("Mic Focus order skipped", exc_info=True)
    local = set()
    for path in (LOCAL_FILE, "/data/shown_home.txt"):  # Local, then everything on Home: checked first
        try:
            local |= set(open(path).read().split("\n"))
        except OSError:
            pass
    return [u for u, _ in sorted(set(due), key=lambda r: (r[0] not in local, r[0] not in top, r[0] not in feed, r[1],
                                                           order.get(r[0], 0)))][:limit]


def _candidates(limit: int, include_fb: bool) -> list[tuple[str, str]]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()
    recheck = (datetime.now(timezone.utc) - timedelta(hours=RECHECK_HOURS)).isoformat()
    # Pending items change fast (sold, or back on the market): every 3 hours.
    pending_recheck = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    fb_clause = "" if include_fb else "AND url NOT LIKE '%facebook.com%'"
    with _conn() as conn:
        _ensure(conn)
        rows = conn.execute(
            f"""SELECT url, MAX(favorite) AS fav, MAX(first_seen) AS seen FROM seen
                WHERE url LIKE 'http%' AND sold = 0 AND hidden = 0 AND duplicate = 0
                AND (COALESCE(last_seen, first_seen) >= ? OR favorite = 1)
                AND (sold_checked_at IS NULL OR sold_checked_at < ?
                     OR (COALESCE(pending, 0) = 1 AND sold_checked_at < ?))
                AND url NOT LIKE '%shopgoodwill.com%' AND url NOT LIKE '%search/posts%'
                {fb_clause}
                GROUP BY url
                ORDER BY fav DESC, MAX(COALESCE(pending, 0)) DESC,
                         MAX(sold_checked_at) IS NULL DESC, MAX(sold_checked_at) ASC, seen DESC
                LIMIT ?""",
            (cutoff, recheck, pending_recheck, limit)).fetchall()
    return [(u, "fav" if f else "") for u, f, _ in rows]


def _record(url: str, gone: Optional[bool]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        _ensure(conn)
        conn.execute("UPDATE seen SET sold_checked_at = ? WHERE url = ?", (now, url))
        if gone is False:
            conn.execute("UPDATE seen SET confirmed_live_at = ? WHERE url = ?", (now, url))
        conn.commit()
    if gone:
        mark_sold(url)


def fb_listed_at(text: str):
    """When a Facebook Marketplace ad was posted, from "Listed 3 weeks ago"
    on its page (approximate, which is fine for "how fresh is this")."""
    from datetime import timedelta
    m = re.search(r"Listed\s+(?:about\s+|over\s+)?(an?|\d+)\s+(minute|hour|day|week|month|year)s?\s+ago", text, re.I)
    if not m:
        return None
    n = 1 if m.group(1).lower() in ("a", "an") else int(m.group(1))
    days = {"minute": 1 / 1440, "hour": 1 / 24, "day": 1, "week": 7, "month": 30, "year": 365}[m.group(2).lower()]
    return datetime.now(timezone.utc) - timedelta(days=n * days)


_US_STATES = frozenset(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT "
    "NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())
_CITY = r"[A-Za-z][A-Za-z .'\-]{1,40}?"
_FB_LOC_LISTED = re.compile(r"Listed[^\n]{0,60}?\bago\s+in\s+(" + _CITY + r"),\s*([A-Za-z]{2})\b", re.I)
_FB_LOC_LINE = re.compile(r"(?m)^\s*(" + _CITY + r"),\s*([A-Z]{2})\s*$")


def fb_location(text: str):
    """The town an ad is in ("Portland, OR"), read from the ad page's own text
    ("Listed 3 days ago in Portland, OR", or a line that is just the town).
    US states and DC only; returns None when unsure."""
    def clean(city, st):
        st = st.upper()
        city = " ".join(city.split())
        if st not in _US_STATES or len(city) < 2 or not re.search(r"[A-Za-z]{2}", city):
            return None
        return f"{city.title()}, {st}"

    m = _FB_LOC_LISTED.search(text or "")
    if m:
        return clean(m.group(1), m.group(2))
    for m in _FB_LOC_LINE.finditer((text or "")[:3000]):
        r = clean(m.group(1), m.group(2))
        if r:
            return r
    return None


_FB_AD_SHOWN = re.compile(r"(?m)^Listed .{1,40} ago|send seller a message|message seller", re.I)
_FB_LOGIN = re.compile(r"forgot (?:password|account)|create new account|log in to continue", re.I)


def check_fb(urls: list[str]):
    """Opens each Facebook listing in one paced browser and yields
    (url, gone) — gone is None when the page couldn't be read. Also notes
    "pending" sales."""
    if not urls:
        return
    from scrapers.fb_posts_background import facebook_paused
    if facebook_paused():  # Facebook asked the account to slow down
        return
    try:
        from scrapers.facebook_scraper import SESSION_FILE, _browser, _new_context
        if not SESSION_FILE.exists():
            return
        with _browser() as browser:
            page = _new_context(browser).new_page()
            for url in urls:
                gone = None
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=40000)
                    # Wait until the ad's "Listed … ago" line or a "gone" notice
                    # shows. (The page's first <h1> is often just "Notifications",
                    # so it can't be used to tell the ad has loaded.)
                    try:
                        page.wait_for_function(
                            "() => /\\nListed .{1,40} ago|no longer available|isn't available|this listing/i"
                            ".test(document.body.innerText.slice(0, 8000))", timeout=8000, polling=250)
                    except Exception:
                        pass
                    page.wait_for_timeout(300)
                    text = page.inner_text("body")[:8000]
                    gone = bool(_GONE_TEXT.search(text) or re.search(r"^\s*Sold\s*$", text, re.M)
                                or "/marketplace/item/" not in page.url)
                    if not gone and not _FB_AD_SHOWN.search(text):
                        # A deleted or sold ad usually doesn't say so: Facebook
                        # just shows Marketplace with no ad on it. Count that as
                        # gone — but only when the page clearly loaded logged in
                        # (a login wall or half-loaded page means "can't tell").
                        logged_in = "Marketplace" in text and not _FB_LOGIN.search(text)
                        gone = True if logged_in and len(text) > 500 else None
                    if gone is False:
                        from scrapers.store import set_pending
                        set_pending(url, bool(re.search(r"(?mi)^\s*pending\s*$|sale pending", text)))
                        posted = fb_listed_at(text)
                        if posted:
                            from scrapers.store import set_posted_at
                            set_posted_at(url, posted)
                        town = fb_location(text)
                        if town:
                            from scrapers.store import set_location
                            set_location(url, town)
                except Exception as e:
                    logger.debug("FB sold check failed for %s: %s", url, e)
                yield url, gone
                time.sleep(1.0)
    except Exception:
        logger.exception("Facebook sold check skipped")


def run_sold_check(max_http: int = 120, max_fb: int = 60) -> dict:
    """Website checks run 4 at a time while the Facebook checks (one
    browser, paced) run alongside them."""
    import threading
    from concurrent.futures import ThreadPoolExecutor
    start = time.time()
    checked = sold = 0
    lock = threading.Lock()
    shown = _shown_first(max_http * 3, include_fb=False)
    http = list(dict.fromkeys(shown + [u for u, _ in _candidates(max_http * 2, include_fb=False)]))
    # eBay is checked through its API, which counts against the daily
    # allowance: at most 10 per hour (was 40 = ~960 a day), the ones you can see first.
    ebay = [u for u in http if "ebay.com/itm" in u][:10]
    # Reverb's public API is quick and has no daily cap, so those checks
    # don't share the 120 slots (Oct 30: 124 of the Feed's 179 Reverb ads
    # were over 4 h unchecked, and a sold SSL Big Six stayed up a day).
    reverb = [u for u in http if "reverb.com/item/" in u][:REVERB_MAX]
    http = [u for u in http if "ebay.com/itm" not in u and "reverb.com/item/" not in u][:max_http] + reverb + ebay

    def check_one(url):
        nonlocal checked, sold
        try:
            gone = check_url(url)
        except Exception as e:
            logger.debug("Sold check failed for %s: %s", url, e)
            gone = None
        _record(url, gone)
        with lock:
            checked += 1
            sold += bool(gone)

    def fb_checks():
        nonlocal checked, sold
        fb = list(dict.fromkeys(_shown_first(max_fb, include_fb=True)
                            + [u for u, _ in _candidates(max_fb * 4, include_fb=True)
                               if "facebook.com/marketplace/item" in u]))[:max_fb]
        for url, gone in check_fb(fb):
            _record(url, gone)
            checked += 1
            sold += bool(gone)

    fb_thread = threading.Thread(target=fb_checks, name="sold-check-fb", daemon=True)
    fb_thread.start()
    with ThreadPoolExecutor(max_workers=4, thread_name_prefix="sold-check") as pool:
        list(pool.map(check_one, http))
    fb_thread.join()
    logger.info("Sold check: %d listings checked, %d sold or removed, %.0fs", checked, sold, time.time() - start)
    return {"checked": checked, "sold": sold}


# ---- Backlog clean-up (Nov 22: "many stale ads that are sold are showing up").
# The hourly check only reaches a few hundred ads, so thousands that sold or vanished stayed
# marked "for sale". Two bounded passes, run every 30 minutes by the scheduler.
EXPIRE_DAYS = 7  # a re-scanned site that hasn't shown an ad for this long no longer has it
BACKLOG_REVERB = 600  # Reverb's API is quick and has no daily cap
BACKLOG_OTHER = 80  # other websites: gentle
BACKLOG_RECHECK_HOURS = 24


def expire_unseen(days: int = EXPIRE_DAYS) -> int:
    """Marks sold (noting the last time it was seen as the "gone by" date) the ads on sites we
    re-scan every sweep that haven't been seen for `days`. Skips favorites (those get real checks),
    any site that hasn't had a sighting in the last 2 days (if a scraper is paused or broken, its ads
    aren't 'gone', we just haven't looked), and Reverb: its sweeps only read the newest pages, so
    an old ad can be live yet never re-seen (Nov 22 spot check: 3 of 5 were) -- Reverb ads are
    verified through its API instead (run_backlog_check). Only ads with a recorded sighting count:
    one never re-seen since it was first stored (no last_seen) may well still be up (Nov 22 sample:
    2 of 4 Craigslist, 1 of 2 Kijiji). Returns how many were marked."""
    from scrapers.freshness import _RESCANNED
    now = datetime.now(timezone.utc)
    cut = (now - timedelta(days=days)).isoformat()
    alive_cut = (now - timedelta(days=2)).isoformat()
    n = 0
    with _conn() as conn:
        _ensure(conn)
        last = {s: m for s, m in conn.execute(
            "SELECT source_name, MAX(COALESCE(last_seen, confirmed_live_at, first_seen)) FROM seen GROUP BY source_name")}
        live = [s for s, m in last.items()
                if s and _RESCANNED.match(s) and not s.startswith('Reverb') and m and m >= alive_cut]
        for i in range(0, len(live), 400):
            chunk = live[i:i + 400]
            cur = conn.execute(
                f"""UPDATE seen SET sold = 1, sold_at = COALESCE(sold_at, last_seen, confirmed_live_at, first_seen)
                    WHERE sold = 0 AND favorite = 0 AND last_seen IS NOT NULL AND source_name IN ({','.join('?' * len(chunk))})
                    AND MAX(COALESCE(last_seen, '0'), COALESCE(confirmed_live_at, '0'), COALESCE(first_seen, '0')) < ?""",
                (*chunk, cut))
            n += cur.rowcount
        conn.commit()
    if n:
        logger.info("Backlog: %d ads not seen for %d+ days marked sold", n, days)
    return n


def _backlog_candidates(reverb_cap: int, other_cap: int) -> tuple[list[str], list[str]]:
    """(Reverb links, other-website links) not checked in a day, never-checked first then the
    longest since a check. Only ads a page could still show (seen in the last 30 days)."""
    now = datetime.now(timezone.utc)
    seen_cut = (now - timedelta(days=30)).isoformat()
    due = (now - timedelta(hours=BACKLOG_RECHECK_HOURS)).isoformat()
    base = ("SELECT url FROM seen WHERE url LIKE 'http%' AND sold = 0 AND duplicate = 0"
            " AND MAX(COALESCE(last_seen, '0'), COALESCE(confirmed_live_at, '0'), COALESCE(first_seen, '0')) >= ?"
            " AND (sold_checked_at IS NULL OR sold_checked_at < ?) AND ")
    order = " GROUP BY url ORDER BY MAX(sold_checked_at) IS NULL DESC, MAX(sold_checked_at) ASC LIMIT ?"
    with _conn() as conn:
        _ensure(conn)
        reverb = [u for (u,) in conn.execute(base + "url LIKE '%reverb.com/item/%'" + order, (seen_cut, due, reverb_cap))]
        other = [u for (u,) in conn.execute(
            base + "url NOT LIKE '%reverb.com/item/%' AND url NOT LIKE '%ebay.com/%' AND url NOT LIKE '%facebook.com%'"
                   " AND url NOT LIKE '%shopgoodwill.com%' AND url NOT LIKE '%search/posts%'" + order,
            (seen_cut, due, other_cap))]
    return reverb, other


def run_backlog_check(reverb_cap: int = BACKLOG_REVERB, other_cap: int = BACKLOG_OTHER) -> dict:
    """Expire what vanished, then verify the oldest-checked ads. A page that can't be read is
    recorded as checked but never marks anything sold (check_url returns None for that)."""
    from concurrent.futures import ThreadPoolExecutor
    start = time.time()
    expired = expire_unseen()
    reverb, other = _backlog_candidates(reverb_cap, other_cap)
    checked = sold = 0
    lock = __import__("threading").Lock()

    def one(url):
        nonlocal checked, sold
        try:
            gone = check_url(url)
        except Exception as e:
            logger.debug("Backlog check failed for %s: %s", url, e)
            gone = None
        _record(url, gone)
        with lock:
            checked += 1
            sold += bool(gone)
        time.sleep(0.1)

    with ThreadPoolExecutor(max_workers=4, thread_name_prefix="backlog-check") as pool:
        list(pool.map(one, reverb + other))
    logger.info("Backlog check: %d marked sold for not being seen, %d checked, %d found sold or removed, %.0fs",
                expired, checked, sold, time.time() - start)
    return {"expired": expired, "checked": checked, "sold": sold}
