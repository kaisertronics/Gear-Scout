"""Hide-by-lookalike (item 540): Reverb and eBay cards whose title words closely
match 3+ ads the owner already hid, and none they starred, are shown dimmed
with a small note. Display only: nothing is hidden, deleted or written.
Reads the DB read-only; the hidden/starred word sets are cached 5 minutes.
"""
import logging
import re
import time

logger = logging.getLogger(__name__)

MIN_MATCHES = 3
MIN_SIMILAR = 0.7  # share of the words two titles have in common (Jaccard)
_TTL = 5 * 60
_cache: dict = {"at": 0.0, "data": ((), ())}
_STOP = frozenset("""the and for with in of a an to on at by or w mint great good used new
excellent condition free shipping ship shipped fast only very like open box rare vintage
pre owned preowned sale look nice""".split())

NOTE = "Looks like ads you hid"


def words(title) -> frozenset:
    ws = re.findall(r"[a-z0-9]+", str(title or "").lower())
    return frozenset(w for w in ws if w not in _STOP and (len(w) > 1 or w.isdigit()))


def _similar(a: frozenset, b: frozenset) -> bool:
    if len(a) < 2 or len(b) < 2:
        return False
    inter = len(a & b)
    return inter >= 2 and inter / len(a | b) >= MIN_SIMILAR


def is_target(listing) -> bool:
    s = str(listing.get("source_name") or listing.get("source") or "").lower()
    return "reverb" in s or "ebay" in s


def compute(rows) -> tuple:
    """rows: (title, hidden, favorite, source) -> (hidden word sets, starred word sets)."""
    hid, star = [], []
    for title, hidden, fav, source in rows:
        w = words(title)
        if len(w) < 2:
            continue
        if fav:
            star.append(w)
        elif hidden and is_target({"source_name": source}):
            hid.append(w)
    return tuple(hid), tuple(set(star))


def sets() -> tuple:
    now = time.time()
    if now - _cache["at"] < _TTL:
        return _cache["data"]
    data = ((), ())
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            rows = conn.execute(
                "SELECT title, hidden, favorite, source_name FROM seen "
                "WHERE hidden = 1 OR favorite = 1").fetchall()
        finally:
            conn.close()
        data = compute(rows)
    except Exception:
        logger.exception("Couldn't learn hidden lookalikes")
    _cache["at"], _cache["data"] = now, data
    return data


def is_lookalike(listing, data=None) -> bool:
    """True for a Reverb/eBay, un-starred card matching 3+ hidden ads and no starred one."""
    if listing.get("favorite") or not is_target(listing):
        return False
    hid, star = sets() if data is None else data
    if len(hid) < MIN_MATCHES:
        return False
    w = words(listing.get("title"))
    if len(w) < 2:
        return False
    if any(_similar(w, s) for s in star):
        return False
    n = 0
    for h in hid:
        if _similar(w, h):
            n += 1
            if n >= MIN_MATCHES:
                return True
    return False
