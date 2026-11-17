"""
"Searches that bring in cheap accessories you hid" (show-time only, read-only).

Looks at Reverb ads you hid that cost under $100 and look like cables, patchbay
bits or other small accessories, then counts which of your search terms those
ads match. A term that keeps bringing in hidden junk is only SUGGESTED as one to
make more specific. It never edits the Telex List or settings.

Note: the database does not record which search term found each ad (only the
site name, such as "Reverb ..."). So the best available proxy is used: a hidden
Reverb ad counts for a term when every word of the term is in the ad's title.
"""
import re
import sqlite3

CACHE_SECS = 3600
MAX_PRICE = 100
MIN_HITS = 3
_cache = {"at": 0.0, "rows": [], "busy": False}

_ACCESSORY = re.compile(
    r"\b(cables?|cords?|patch\s*bay|patchbay|patch\s*cables?|snakes?|adapters?|adaptors?|"
    r"connectors?|jacks?|plugs?|xlr|trs|ts|bantam|tt|ttl|d-?sub|db25|knobs?|caps?|"
    r"fuse|fuses|power\s*supply|wall\s*wart|pedal\s*board\s*cable|mic\s*clips?|clips?|"
    r"stand\s*adapter|screws?|rack\s*screws?|rails?|blank\s*panel|panel|bag|gig\s*bag|"
    r"manual|cover|dust\s*cover|strap)\b", re.I)


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    if "C$" in s:
        return None
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)", s)
    try:
        return float(m.group(1).replace(",", "")) if m else None
    except ValueError:
        return None


def _words(term):
    return [w for w in re.sub(r"[^a-z0-9 ]+", " ", (term or "").lower()).split() if w]


def report(rows, terms, min_hits=MIN_HITS, limit=10):
    """Pure function. rows: iterable of (title, price). terms: search terms.
    Returns dicts {term, count, example}, most hidden accessories first."""
    cheap = []
    for title, price in rows or []:
        p = _num(price)
        if title and p is not None and 0 < p < MAX_PRICE and _ACCESSORY.search(title):
            cheap.append((title, _words(title)))
    out = []
    for term in terms or []:
        tw = _words(term)
        if not tw:
            continue
        hits = [t for t, words in cheap if all(w in words for w in tw)]
        if len(hits) >= min_hits:
            out.append({"term": str(term).strip(), "count": len(hits), "example": hits[0]})
    out.sort(key=lambda d: (-d["count"], d["term"].lower()))
    return out[:limit]


def from_db(conn, terms):
    rows = conn.execute(
        "SELECT title, price FROM seen WHERE hidden = 1 AND source_name LIKE 'Reverb%' "
        "AND title IS NOT NULL").fetchall()
    return report(rows, terms)


def cached_report(db_path, terms=()):
    """Page-safe: returns the last result at once, refreshes in a background thread."""
    import threading
    import time
    terms = list(terms or [])

    def work():
        conn = None
        try:
            conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
            _cache["rows"] = from_db(conn, terms)
        except Exception:
            pass
        finally:
            if conn is not None:
                conn.close()
            _cache["at"] = time.time()
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]
