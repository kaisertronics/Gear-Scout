"""One freshness rule for every place Gear Scout shows or sends an ad (Home and its
strips, Mics, Deals, Steals, Gear Flip, the digests, the morning emails and the
phone pushes). An ad passes when:
  - it isn't sold, pending or hidden;
  - it was posted recently: the seller's post date when we have one, else when
    Gear Scout first saw it. Facebook, Craigslist and other local sites: 3 days.
    eBay, Reverb and shops: 7 days. Telex List items get 4 more days;
  - it isn't a relist: the same title from the same seller (or town) was up
    before, longer ago than the limit;
  - it was seen or checked live in the last 24 hours.
Auctions skip the age and relist rules (they're timed). Read-only."""
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

LOCAL_DAYS = 3
OTHER_DAYS = 7
TELEX_EXTRA_DAYS = 4
LIVE_HOURS = 24
_LOCAL = re.compile(r"^(?:FB |Facebook|Craigslist|OfferUp|Kijiji|seattle group)", re.I)
_AUCTION = re.compile(r"hibid|municibid|shopgoodwill|auction", re.I)
_relists = {"at": 0.0, "first": {}}
_matchers = {"at": 0.0, "ms": None}
_lock = threading.Lock()
_build_lock = threading.Lock()  # held during the long relist scan; _lock (matchers) is never held that long


def _ts(v) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _norm(title) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _who(r: dict) -> str:
    return (r.get("seller") or "").strip().lower() or (r.get("location") or "").split(" @")[0].strip().lower()


def max_days(source_name: Optional[str], telex: bool = False) -> int:
    return (LOCAL_DAYS if _LOCAL.match(source_name or "") else OTHER_DAYS) + (TELEX_EXTRA_DAYS if telex else 0)


def is_auction(r: dict) -> bool:
    return bool(_AUCTION.search(r.get("source_name") or "")) or (r.get("description") or "").startswith("Auction")


def _first_seen_by_sig(force: bool = False) -> dict:
    """(title, seller or town) -> earliest first_seen over 120 days; refreshed every 15 minutes.
    force=True rebuilds even while the copy is still fresh (the background warm-up uses it, so
    pages keep reading the old copy instead of waiting on the long scan)."""
    if not force and time.time() - _relists["at"] < 900:
        return _relists["first"]
    with _build_lock:
        if not force and time.time() - _relists["at"] < 900:
            return _relists["first"]
        from scrapers.store import _conn
        since = (datetime.now(timezone.utc) - timedelta(days=120)).isoformat()
        first = {}
        with _conn() as conn:
            for title, seller, loc, fs in conn.execute(
                    "SELECT title, seller, location, first_seen FROM seen WHERE first_seen >= ?", (since,)):
                t, w = _norm(title), (seller or "").strip().lower() or (loc or "").split(" @")[0].strip().lower()
                if len(t) >= 10 and w and ((t, w) not in first or fs < first[(t, w)]):
                    first[(t, w)] = fs
        _relists.update(at=time.time(), first=first)
        return first


def _on_telex(title: str) -> bool:
    try:
        with _lock:
            if _matchers["ms"] is None or time.time() - _matchers["at"] > 600:
                from scrapers import config_cache, wanted
                cfg = config_cache.load()
                _matchers.update(at=time.time(), ms=wanted.matchers(cfg))
            ms = _matchers["ms"]
        from scrapers import wanted
        return bool(wanted.match(title or "", None, ms))
    except Exception:
        return False


def why_stale(r: dict, now: Optional[datetime] = None, live_only: bool = False, relist_first: Optional[dict] = None,
              telex: Optional[bool] = None) -> str:
    """'' when the ad passes, otherwise the reason. r needs the seen-table fields."""
    now = now or datetime.now(timezone.utc)
    if r.get("sold") or r.get("pending"):
        return "sold or pending"
    if r.get("hidden"):
        return "hidden"
    seen = [d for d in map(_ts, (r.get("last_seen"), r.get("confirmed_live_at"), r.get("first_seen"))) if d]
    if not seen or now - max(seen) > timedelta(hours=LIVE_HOURS):
        return "not confirmed live in 24 hours"
    if live_only or is_auction(r):
        return ""
    if telex is None:
        telex = _on_telex(r.get("title"))
    limit = timedelta(days=max_days(r.get("source_name"), telex))
    posted = _ts(r.get("posted_at")) or _ts(r.get("first_seen"))
    if posted and now - posted > limit:
        return "posted too long ago"
    first = _ts((relist_first if relist_first is not None else _first_seen_by_sig()).get((_norm(r.get("title")), _who(r))))
    if first and now - first > limit:
        return "relist of an older ad"
    return ""


_FIELDS = ("url", "title", "source_name", "seller", "location", "first_seen", "posted_at", "last_seen",
           "confirmed_live_at", "sold", "pending", "hidden", "description")


def _merge(a: dict, b: dict) -> dict:
    """One link can be stored more than once (found by two sources). Combine them: the
    earliest post and first-seen dates, the latest sightings, and any sold or hidden mark."""
    out = dict(a)
    for k in ("posted_at", "first_seen"):
        vals = [v for v in (a.get(k), b.get(k)) if v]
        out[k] = min(vals, key=lambda v: _ts(v) or datetime.max.replace(tzinfo=timezone.utc)) if vals else None
    for k in ("last_seen", "confirmed_live_at"):
        vals = [v for v in (a.get(k), b.get(k)) if v]
        out[k] = max(vals, key=lambda v: _ts(v) or datetime.min.replace(tzinfo=timezone.utc)) if vals else None
    for k in ("sold", "pending", "hidden"):
        out[k] = 1 if (a.get(k) or b.get(k)) else 0
    for k in ("seller", "location", "description", "title"):
        out[k] = a.get(k) or b.get(k)
    return out


def stale_urls(urls, live_only: bool = False) -> dict:
    """{url: reason} for the given links that fail the rule (read from the database)."""
    from scrapers.store import _conn
    urls = [u for u in dict.fromkeys(urls) if u]
    rows = {}
    with _conn() as conn:
        for i in range(0, len(urls), 400):
            chunk = urls[i:i + 400]
            for rec in conn.execute(f"SELECT {', '.join(_FIELDS)} FROM seen WHERE url IN ({','.join('?' * len(chunk))})",
                                    chunk):
                r = dict(zip(_FIELDS, rec))
                rows[r["url"]] = _merge(rows[r["url"]], r) if r["url"] in rows else r
    now = datetime.now(timezone.utc)
    first = {} if live_only else _first_seen_by_sig()
    out = {}
    for u in urls:
        r = rows.get(u)
        if r is None:
            continue  # not a stored listing (a shop page, a search link): left to its own rules
        why = why_stale(r, now, live_only, first)
        if why:
            out[u] = why
    return out


def posted_days(urls) -> dict:
    """{url: whole days since it was posted (else first seen)}, for showing an ad's age."""
    from scrapers.store import _conn
    urls = [u for u in dict.fromkeys(urls) if u]
    out, now = {}, datetime.now(timezone.utc)
    with _conn() as conn:
        for i in range(0, len(urls), 400):
            chunk = urls[i:i + 400]
            for u, p, f in conn.execute(f"SELECT url, posted_at, first_seen FROM seen WHERE url IN ({','.join('?' * len(chunk))})",
                                        chunk):
                d = _ts(p) or _ts(f)
                if d and (u not in out or (now - d).days > out[u]):
                    out[u] = (now - d).days
    return out


def _url(x):
    return x.get("url") if isinstance(x, dict) else getattr(x, "url", None)


def keep(items, live_only: bool = False) -> list:
    """The items (dicts or Listing objects with a url) that pass. Never raises:
    if the check itself fails, the items come back unchanged."""
    items = list(items or [])
    if not items:
        return items
    try:
        bad = stale_urls([_url(x) for x in items], live_only)
    except Exception:
        import logging
        logging.getLogger(__name__).exception("Freshness check failed")
        return items
    return [x for x in items if _url(x) not in bad]


# ---- Browse rule: a looser show-time check for pages you search or scroll (Search, Favorites,
# Mics, source pages, groups...). Unlike the rule above it has no "posted recently" test, so
# older ads still show -- but never ones that sold, or that their site stopped showing.
BROWSE_SEEN_HOURS = 72
BROWSE_MAX_DAYS = 30
# Sites we re-scan on every sweep: an ad that wasn't in the results for 72 hours is gone.
_RESCANNED = re.compile(r"^(?:Reverb|eBay|FB |FB$|Facebook|Craigslist|OfferUp|Kijiji|seattle group|ShopGoodwill)", re.I)


def is_rescanned(source_name: Optional[str]) -> bool:
    return bool(_RESCANNED.match(source_name or ""))


def why_unbrowsable(r: dict, now: Optional[datetime] = None) -> str:
    """'' when a browse page may show the ad, otherwise the reason."""
    now = now or datetime.now(timezone.utc)
    if r.get("sold") or r.get("pending"):
        return "sold or pending"
    seen = [d for d in map(_ts, (r.get("last_seen"), r.get("confirmed_live_at"), r.get("first_seen"))) if d]
    if not seen:
        return ""
    age = now - max(seen)
    if is_rescanned(r.get("source_name")) and age > timedelta(hours=BROWSE_SEEN_HOURS):
        return "not seen live in 72 hours"
    if age > timedelta(days=BROWSE_MAX_DAYS):
        return "no sighting in 30 days"
    return ""


def browse_stale_urls(urls) -> dict:
    """{url: reason} for the given links a browse page should hide (read from the database).
    A link stored twice counts as one ad: any sold mark or any live sighting applies to both."""
    from scrapers.store import _conn
    urls = [u for u in dict.fromkeys(urls) if u]
    rows = {}
    with _conn() as conn:
        for i in range(0, len(urls), 400):
            chunk = urls[i:i + 400]
            for rec in conn.execute(f"SELECT {', '.join(_FIELDS)} FROM seen WHERE url IN ({','.join('?' * len(chunk))})",
                                    chunk):
                r = dict(zip(_FIELDS, rec))
                rows[r["url"]] = _merge(rows[r["url"]], r) if r["url"] in rows else r
    now = datetime.now(timezone.utc)
    out = {}
    for u in urls:
        why = why_unbrowsable(rows[u], now) if u in rows else ""
        if why:
            out[u] = why
    return out


def keep_browsable(items) -> list:
    """The items (dicts or Listing objects with a url) a browse page may show. Never raises."""
    items = list(items or [])
    if not items:
        return items
    try:
        bad = browse_stale_urls([_url(x) for x in items])
    except Exception:
        import logging
        logging.getLogger(__name__).exception("Browse freshness check failed")
        return items
    return [x for x in items if _url(x) not in bad]


def context_urls(value, depth: int = 0) -> list:
    """Every ad link (a dict holding a url and a title) inside a page's template data."""
    out = []
    if depth > 6:
        return out
    if isinstance(value, dict):
        if isinstance(value.get("url"), str) and value.get("title"):
            out.append(value["url"])
        for v in value.values():
            if isinstance(v, (dict, list, tuple)):
                out += context_urls(v, depth + 1)
    elif isinstance(value, (list, tuple)):
        for x in value:
            if isinstance(x, (dict, list, tuple)):
                out += context_urls(x, depth + 1)
    return out


def filter_context(value, bad: dict, depth: int = 0):
    """A page's template data with every ad (a dict holding a url and a title) whose url is in
    `bad` taken out, however deep it sits (lists, tuples, groups, dicts of lists)."""
    if depth > 6:
        return value
    if isinstance(value, dict):
        return {k: filter_context(v, bad, depth + 1) if isinstance(v, (dict, list, tuple)) else v
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        kept = []
        for x in value:
            if isinstance(x, dict) and x.get("url") in bad and x.get("title"):
                continue
            # an (ad, label) pair goes as a whole: half a pair broke the Inbox and Telex pages
            if (isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], dict) and x[0].get("url") in bad
                    and x[0].get("title") and not isinstance(x[1], (dict, list, tuple))):
                continue
            y = filter_context(x, bad, depth + 1) if isinstance(x, (dict, list, tuple)) else x
            # a (site, [ads]) group whose ads all went: drop the empty heading too
            if (isinstance(x, tuple) and len(x) == 2 and isinstance(x[1], list) and x[1] and not y[1]
                    and context_urls(x[1])):
                continue
            kept.append(y)
        return kept if isinstance(value, list) else tuple(kept)
    return value
