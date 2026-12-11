"""Link auto-fill for the ad checker: a shared Reverb or eBay link is looked up in the
ads Gear Scout already stored, so the checker's boxes fill themselves.

Read-only and offline: opens the database read-only, makes no web calls, writes nothing.
Returns None when the link is not a Reverb/eBay item or is not stored (boxes stay as they are).
"""
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

DB_PATH = Path("/data/seen_listings.db")

_URL_IN_TEXT = re.compile(r"https?://[^\s<>\"']+", re.I)


def find_url(*texts):
    """First http(s) link found in the given strings (or None)."""
    for t in texts:
        m = _URL_IN_TEXT.search(t or "")
        if m:
            return m.group(0).rstrip(".,);]")
    return None


def _parse(url):
    """('reverb'|'ebay', item number, cleaned url) or None. Query string and trailing slash dropped."""
    try:
        parts = urlsplit((url or "").strip())
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path.rstrip("/")
    if host == "reverb.com":
        m = re.search(r"/item/(\d+)", path)
        if m:
            return "reverb", m.group(1), "https://reverb.com" + path
    elif host == "ebay.com":
        m = re.search(r"/itm/(?:[^/]+/)?(\d{9,14})(?:/|$)", path)
        if m:
            return "ebay", m.group(1), "https://www.ebay.com" + path
    return None


def _prefixes(kind, item, clean):
    """Stored-link beginnings to look for (all use the url index as a range, never a full scan)."""
    if kind == "reverb":
        return ["https://reverb.com/item/" + item, "https://www.reverb.com/item/" + item, clean]
    return ["https://www.ebay.com/itm/" + item, "https://ebay.com/itm/" + item, clean]


def _id_of(kind, url):
    m = re.search(r"/item/(\d+)" if kind == "reverb" else r"/itm/(?:[^/]+/)?(\d{9,14})", url or "")
    return m.group(1) if m else None


def _price_number(price):
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(price or ""))
    return m.group(0).replace(",", "") if m else ""


def lookup_by_url(url, db_path=None):
    """Stored ad for a Reverb/eBay link: {"title", "price", "description", "url", "source_name"}
    or None. Matches the link without its query string / trailing slash; item number as a fallback."""
    p = _parse(url)
    if not p:
        return None
    kind, item, clean = p
    path = Path(db_path) if db_path else DB_PATH
    if not path.exists():
        return None
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
    except sqlite3.Error:
        return None
    try:
        conn.row_factory = sqlite3.Row
        rows = []
        for pre in _prefixes(kind, item, clean):
            rows += conn.execute(
                "SELECT title, price, description, url, source_name FROM seen"
                " WHERE url >= ? AND url < ? ORDER BY first_seen DESC LIMIT 20",
                (pre, pre + "\U0010ffff")).fetchall()
    except sqlite3.Error:
        return None
    finally:
        conn.close()
    for r in rows:
        if _id_of(kind, r["url"]) == item and (r["title"] or "").strip():
            return {"title": (r["title"] or "").strip()[:200], "price": _price_number(r["price"]),
                    "description": (r["description"] or "").strip()[:5000], "url": r["url"],
                    "source_name": r["source_name"] or ""}
    return None
