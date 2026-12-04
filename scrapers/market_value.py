"""
Used market value per exact model: the middle of what single, used, US
listings of that model have asked over the last year, with the extreme
highs and lows trimmed. Needs 3+ listings, else there's no value.

Why (Oct 31 audit): a quarter of the old values were 50%+ off: Telex List
target prices and new prices used as "used", pairs priced as one mic,
bundles and vintage/reissue/clone models lumped together. This leaves out
pairs, lots, bundles, kits, new-in-box ads, parts and accessories, and
counts an ad posted on several sites once.

Also builds the landing page's "best deals": everything on your Wanted list
posted in the last LANDING_DAYS days, judged the same way.
"""
import logging
import re
import sqlite3
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

logger = logging.getLogger(__name__)

MIN_N = 3              # listings needed before a value counts
YEAR_DAYS = 365
DEAL_PCT = 50          # a deal is at least this far under the used value
TOO_GOOD_PCT = 75      # past this it's usually a scam or a mix-up: "check these"
MIN_DEAL_PRICE = 100   # 50% off a $60 item isn't worth a slot
CHEAP_DEAL_PCT = 20    # ...but a Telex List item under MIN_DEAL_PRICE (cables, small gear) counts at this much off
CHEAP_MIN_PRICE = 20
LANDING_DAYS = 150

_SKIP = re.compile(
    r"\bpairs?\b|\(2\)|\b2\s?x\b|\bx\s?2\b|\b\d\s?-?(?:pack|pk)\b|\blot\b|\bset of\b|\bbundle\b|\bkit\b|"
    r"\bbrand new\b|\bnew in box\b|\bnib\b|\[new\]|\bsealed\b|\bunopened\b|\bmatched\b|\bquad\b|\btrio\b|"
    r"&|\bwith .*\band\b", re.I)

_PAIR = re.compile(r"\b(?:matched )?pairs?\b|\bstereo pair\b", re.I)

_cache: dict = {"at": 0.0, "idx": None, "sold": None, "tiers": None, "pairs": None,
          "sold_newest": {}}
_build_lock = threading.Lock()

_MINT = re.compile(r"\bmint\b|\blike[- ]new\b|\bexcellent condition\b|\bpristine\b|\bbarely used\b|\bopen[- ]box\b", re.I)
_ROUGH = re.compile(r"\bas[- ]is\b|\bcosmetic (?:wear|damage)\b|\bheavy wear\b|\bscratched\b|\bdents?\b|\bwell used\b|"
                    r"\brough\b|\bbeat[- ]up\b|\bworn\b", re.I)


def _tier(title: Optional[str], desc: Optional[str] = None) -> str:
    """'mint', 'rough' or 'normal' from the title, then the first 300 chars
    of the description. Rough beats mint."""
    text = (title or "") + "\n" + (desc or "")[:300]
    if _ROUGH.search(text):
        return "rough"
    return "mint" if _MINT.search(text) else "normal"


def _ensure_sales(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS confirmed_sales (url TEXT PRIMARY KEY, title TEXT, price REAL, at TEXT)")


def record_sale(url: str, amount) -> None:
    """A Reverb listing that really sold (its API says "sold", not "ended"):
    keep its last price. Reverb no longer shows accepted-offer prices or its
    price guide, so these are the best sold prices there are."""
    from scrapers.store import _conn
    try:
        price = float(amount)
    except (TypeError, ValueError):
        return
    with _conn() as conn:
        _ensure_sales(conn)
        row = conn.execute("SELECT title FROM seen WHERE url = ?", (url,)).fetchone()
        if row and row[0]:
            conn.execute("INSERT OR IGNORE INTO confirmed_sales VALUES (?, ?, ?, ?)",
                         (url, row[0], price, datetime.now(timezone.utc).isoformat()))
            conn.commit()


# A channel strip, module or fader from a console isn't the console.
_MODULE = re.compile(r"\bchannel ?strips?\b|\bmodules?\b|\bbuckets?\b|\bchannels?\b(?! ?(?:mic|pre))|\bcards?\b", re.I)
_PART_WORDS = re.compile(r"\bfaders?\b|\bknobs?\b|\bmeters?\b|\bbezel\b|\bpcb\b|\bfaceplate\b|\bpower supply\b|"
                         r"\bpsu\b|\bcapsule\b|\bschematics?\b|\bmanual\b|\bbrochure\b", re.I)
# "3 brand new in box…", "lot of 4": a price for several that can't be split reliably
_SEVERAL = re.compile(r"^\s*\(?\d+\)?\s+(?:brand new|new|nos|x\b)|\blot\b|\bset of [3-9]\b|\b[3-9]\s?x\b|\bx\s?[3-9]\b", re.I)


def _key(title: str) -> Optional[str]:
    from scrapers.enrich import model_key
    k = (model_key(title) or "").split("|")[0] or None
    if k and _MODULE.search(title):
        k += ":module"
    return k


def skip_listing(title: str) -> bool:
    """Parts, and ads selling several at one price — judged neither way."""
    if _PART_WORDS.search(title) or _SEVERAL.search(title):
        return True
    from scrapers.stuffed_title import is_stuffed  # keyword-stuffed Neumann/AKG titles (item 350)
    return is_stuffed(title)


def index(max_age: float = 1800) -> dict:
    """{model key: (value, n)} — rebuilt at most every 30 minutes."""
    if _cache["idx"] is None:
        _load_saved()  # first use since a restart: last saved copy (served as stale, rebuilt behind it)
    if _cache["idx"] is not None and time.time() - _cache["at"] < max_age:
        return _cache["idx"]
    # One thread rebuilds; the rest serve the old index (or wait on first build)
    # instead of all rebuilding at once and stalling the dashboard.
    if _cache["idx"] is not None:
        # Stale: whoever asks gets the old index at once; one background thread rebuilds
        # it (a build is ~20 s of work and used to make that one page open wait for it).
        if _build_lock.acquire(blocking=False):
            def _rebuild():
                try:
                    _build_index()
                except Exception:
                    logger.exception("market value index rebuild failed")
                finally:
                    _build_lock.release()
            threading.Thread(target=_rebuild, name="market-value-index", daemon=True).start()
        return _cache["idx"]
    else:
        _build_lock.acquire()
    try:
        if _cache["idx"] is not None and time.time() - _cache["at"] < max_age:
            return _cache["idx"]
        return _build_index()
    finally:
        _build_lock.release()


_SAVED_KEYS = ("idx", "sold", "tiers", "pairs", "sold_newest", "samples")


def _load_saved() -> None:
    """Reload the index saved by the last build (under /data/cache) so the first page after a
    restart doesn't wait ~30 s for a rebuild. Loaded as already-stale: index() rebuilds it behind."""
    try:
        from scrapers import diskcache
        got = diskcache.load("market_value_index", max_age=24 * 3600)
        if got and _cache["idx"] is None and isinstance(got[0], dict) and got[0].get("idx") is not None:
            _cache.update(got[0])
            _cache["at"] = got[1]
    except Exception:
        logger.exception("market value index: saved copy unreadable")


def _save_index() -> None:
    try:
        from scrapers import diskcache
        diskcache.save("market_value_index", {k: _cache.get(k) for k in _SAVED_KEYS})
    except Exception:
        logger.debug("market value index: couldn't save", exc_info=True)


def _build_index() -> dict:
    from scrapers.enrich import is_accessory_only, is_partial, needs_repair, parse_price
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(days=YEAR_DAYS)).isoformat()
    asks: dict = {}
    tier_asks: dict = {}
    seen_ads = set()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT title, price, description FROM seen WHERE first_seen >= ? AND price IS NOT NULL"
            " AND duplicate = 0 AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND COALESCE(description, '') NOT LIKE 'Auction%'", (cut,)).fetchall()
    pair_asks: dict = {}
    seen_pairs = set()
    for title, price, desc in rows:
        if title and _PAIR.search(title) and not _SEVERAL.search(title) and not _SKIP.search(_PAIR.sub(" ", title)) \
                and not _PART_WORDS.search(title) and not is_partial(title) and not is_accessory_only(title) \
                and not needs_repair(title, desc):
            pv = parse_price(price)
            pk = _key(title) if pv and pv >= 50 else None
            pad = (re.sub(r"\s+", " ", title.lower()).strip(), round(pv)) if pk else None
            if pk and pad not in seen_pairs:
                seen_pairs.add(pad)
                pair_asks.setdefault(pk, []).append(pv)
        if not title or _SKIP.search(title) or _PART_WORDS.search(title) or is_partial(title) or is_accessory_only(title) \
                or needs_repair(title, desc):
            continue
        v = parse_price(price)
        if not v or v < 25:
            continue
        ad = (re.sub(r"\s+", " ", title.lower()).strip(), round(v))
        if ad in seen_ads:
            continue
        seen_ads.add(ad)
        k = _key(title)
        if k:
            asks.setdefault(k, []).append(v)
            tier_asks.setdefault(k, {}).setdefault(_tier(title, desc), []).append(v)
    with _conn() as conn:
        _ensure_sales(conn)
        sales = conn.execute("SELECT title, price, at FROM confirmed_sales WHERE at >= ?", (cut,)).fetchall()
    sold: dict = {}
    sold_newest: dict = {}
    for title, v, sat in sales:
        if title and v and not _SKIP.search(title) and not is_partial(title) and not is_accessory_only(title):
            k = _key(title)
            if k:
                sold.setdefault(k, []).append(v)
                if sat and (k not in sold_newest or str(sat) > sold_newest[k]):
                    sold_newest[k] = str(sat)
    _cache["sold_newest"] = sold_newest
    _cache["sold"] = {k: (round(statistics.median(vs)), len(vs)) for k, vs in sold.items()}
    # Fantasy asks (> 3x the model's median) would inflate the value; drop them.
    for k, vs in list(asks.items()):
        if len(vs) < 5:
            continue
        lim = 3 * statistics.median(vs)
        kept = [x for x in vs if x <= lim]
        if len(kept) < 3 or len(kept) == len(vs):
            continue
        asks[k] = kept
        for t, tv in tier_asks.get(k, {}).items():
            tk = [x for x in tv if x <= lim]
            if tk:
                tier_asks[k][t] = tk
    idx = {}
    for k, vs in asks.items():
        vs.sort()
        cut_n = len(vs) // 10 if len(vs) >= 10 else (1 if len(vs) >= 5 else 0)
        core = vs[cut_n:len(vs) - cut_n] if cut_n else vs
        idx[k] = (round(statistics.median(core)), len(vs))
    tiers = {}
    for k, by in tier_asks.items():
        tiers[k] = {t: (round(statistics.median(vs)), len(vs)) for t, vs in by.items()}
    pairs = {}
    for k, vs in pair_asks.items():
        if len(vs) >= 5:
            lim = 3 * statistics.median(vs)
            kept = [x for x in vs if x <= lim]
            if len(kept) >= 3:
                vs = kept
        pairs[k] = (round(statistics.median(vs)), len(vs))
    _cache.update(at=time.time(), idx=idx, tiers=tiers, pairs=pairs,
                  samples={"sold": {k: sorted(vs) for k, vs in sold.items()},
                           "asks": {k: sorted(vs) for k, vs in asks.items()}})
    _save_index()
    return idx


def pair_value(title: str) -> tuple[Optional[float], int]:
    """(median TOTAL price of genuine 2-piece pair ads of this model, n); (None, 0) under 3."""
    try:
        k = _key(title or "")
        if not k:
            return None, 0
        index()
        v, n = (_cache.get("pairs") or {}).get(k, (None, 0))
        return (v, n) if v and n >= 3 else (None, 0)
    except Exception:
        return None, 0


def _fair_bounds(title: str) -> Optional[tuple[int, int, int]]:
    """(lo, hi, n): 25th/75th percentile of sold (else asking) samples; None under 3."""
    k = _key(title or "")
    return key_bounds(k) if k else None


def key_bounds(k: str) -> Optional[tuple[int, int, int]]:
    """_fair_bounds for a model key ("shure:p10r")."""
    index()
    s = _cache.get("samples") or {}
    for src in ("sold", "asks"):
        vs = (s.get(src) or {}).get(k) or []
        if len(vs) >= 3:
            q = statistics.quantiles(vs, n=4, method="inclusive")
            return round(q[0]), round(q[2]), len(vs)
    return None


def fair_range(title: str) -> Optional[tuple[str, int]]:
    """('$X–$Y', comps) = 25th–75th percentile of confirmed sales (else asking
    prices) of this model; None with fewer than 3 samples. Display only."""
    b = _fair_bounds(title)
    if not b:
        return None
    lo, hi, n = b
    return (f"${lo:,}–${hi:,}" if hi > lo else f"about ${lo:,}"), n


def fair_range_wide(title: str) -> bool:
    """True when the fair range's top is over 2.5x its bottom. Display only."""
    b = _fair_bounds(title)
    return bool(b and b[0] > 0 and b[1] > 2.5 * b[0])


def value(title: str, desc: Optional[str] = None) -> tuple[Optional[float], int]:
    """(used value, listings behind it) — value is None under MIN_N.
    3+ confirmed Reverb sales of the model beat asking prices (and only ever
    lower the value: what sold is the real market).
    A mint or rough ad is compared with same-condition ads when there are
    MIN_N+ of them, never above the overall value (rough) or below it (mint)."""
    k = _key(title or "")
    if not k:
        return None, 0
    v, n = index().get(k, (None, 0))
    base, bn = _overall(k, v, n)
    t = _tier(title, desc)
    # A pair ad (no "each" wording) is priced and compared per piece, so its
    # per-piece value is half the typical pair ad price when we have one —
    # not the pooled single/pair median, which made a fair pair look 55% under.
    if t == "normal" and base and _PAIR.search(title or ""):
        try:
            from scrapers.enrich import _EACH_RE, quantity
            if quantity(title, desc) == 2 and not _EACH_RE.search(f"{title or ''} {desc or ''}"):
                pv, pn = pair_value(title)
                if pv:
                    return round(pv / 2), pn
        except Exception:
            pass
    if t != "normal" and base:
        tv, tn = ((_cache.get("tiers") or {}).get(k) or {}).get(t, (None, 0))
        if tv and tn >= MIN_N:
            sv, sn = (_cache.get("sold") or {}).get(k, (None, 0))
            if sn >= MIN_N:
                tv = min(tv, sv)
            tv = min(tv, base) if t == "rough" else max(tv, base)
            return tv, tn
    return base, bn


def _overall(k, v, n):
    sv, sn = (_cache.get("sold") or {}).get(k, (None, 0))
    if sn >= MIN_N:
        return (min(sv, v) if v and n >= MIN_N else sv), sn
    return (v if n >= MIN_N else None), n


DATED_DAYS = 90  # newest confirmed sale older than this = "value may be dated"
THIN_COMPS = 4  # fewer comparable asking ads than this, with no sold price, = a rough value


def support_for_key(k: Optional[str]) -> dict:
    """{'n': asking ads behind the value, 'sold_n': confirmed sold prices,
    'thin': True when the value rests on few ads and no sold price}.
    thin is False when the model isn't in the index at all (n == 0): that
    means the value came from somewhere else, not from a few comps."""
    if not k:
        return {"n": 0, "sold_n": 0, "thin": False}
    n = index().get(k, (None, 0))[1]
    sn = (_cache.get("sold") or {}).get(k, (None, 0))[1]
    return {"n": n, "sold_n": sn, "thin": 0 < n < THIN_COMPS and sn < 1,
            "dated": sn >= MIN_N and _newest_sale_is_dated(k)}


def _newest_sale_is_dated(k: str) -> bool:
    """True when the newest confirmed sale behind model k is over DATED_DAYS old."""
    try:
        iso = (_cache.get("sold_newest") or {}).get(k)
        if not iso:
            return False
        dt = datetime.fromisoformat(str(iso).strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) - dt > timedelta(days=DATED_DAYS)
    except Exception:
        return False


def value_support(title: str) -> dict:
    """support_for_key for the model named in a listing title."""
    return support_for_key(_key(title or ""))


def basis(title: str) -> str:
    k = _key(title or "")
    sn = (_cache.get("sold") or {}).get(k, (None, 0))[1] if k else 0
    return f"{sn} sales" if sn >= MIN_N else f"{index().get(k, (None, 0))[1] if k else 0} asking prices"


def judge(title: str, unit: float, desc: Optional[str] = None) -> dict:
    """{'used', 'n', 'pct', 'kind'}: kind is 'deal' (50–75% under), 'too_good'
    (over 75%), 'no_value' (too few listings) or None (not a deal)."""
    used, n = value(title, desc)
    if not used:
        return {"used": None, "n": n, "pct": None, "kind": "no_value", "basis": ""}
    pct = round((1 - unit / used) * 100)
    kind = "too_good" if pct > TOO_GOOD_PCT else ("deal" if pct >= DEAL_PCT else None)
    return {"used": used, "n": n, "pct": pct, "kind": kind, "basis": basis(title), "tier": _tier(title, desc),
            "thin": value_support(title)["thin"]}


def landing_deals(cfg: dict) -> list[dict]:
    """Best deals on everything you hunt: live US listings matching your
    Wanted list, posted in the last LANDING_DAYS days, 50–75% under their
    used value, biggest discount first."""
    from scrapers import wanted
    from scrapers.enrich import (exclude_match, is_accessory_only, is_not_audio, is_partial, item_form, needs_repair,
                                 parse_price, price_basis, title_says_sold, wants_pedals)
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(days=LANDING_DAYS)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url LIKE 'http%' AND hidden = 0 AND duplicate = 0"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 AND price IS NOT NULL"
            " AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND url NOT LIKE '%search/posts%' AND COALESCE(description, '') NOT LIKE 'Auction%'"
            " AND COALESCE(posted_at, first_seen) >= ?", (cut,))]
    terms = wanted.matchers(cfg)
    exclude_words = cfg.get("exclude_words") or []
    pedals_ok = wants_pedals(cfg)
    out, seen_ads = [], set()
    for r in rows:
        title = r.get("title") or ""
        src = (r.get("source_name") or "").lower()
        if "kijiji" in src or "mcquade" in src:
            continue
        if skip_listing(title) or title_says_sold(title) or exclude_match(title, exclude_words) or is_accessory_only(title) \
                or is_partial(title) or is_not_audio(title) or needs_repair(title, r.get("description")):
            continue
        form = item_form(title)
        if form == "plugin" or (form == "pedal" and not pedals_ok):
            continue
        value_ = parse_price(r.get("price"))
        cheap = bool(value_) and CHEAP_MIN_PRICE <= value_ < MIN_DEAL_PRICE
        if not value_ or (value_ < MIN_DEAL_PRICE and not cheap):
            continue
        if not wanted.match(title, r.get("price"), terms, r.get("source_name")):
            continue
        _, qty, unit = price_basis(title, None, value_)
        unit = unit or value_
        ship = r.get("shipping") if isinstance(r.get("shipping"), (int, float)) else 0
        delivered = round(unit + (ship or 0) / max(int(qty or 1), 1), 2)
        j = judge(title, delivered, r.get("description"))
        if cheap and j["pct"] is not None and CHEAP_DEAL_PCT <= j["pct"] <= TOO_GOOD_PCT:
            j = dict(j, kind="deal")  # a cheap Telex item isn't held to the 50% rule
        if j["kind"] != "deal":
            continue
        ad = (title.lower().strip(), round(value_))
        if ad in seen_ads:
            continue
        seen_ads.add(ad)
        r["deal"] = dict(j, delivered=delivered)
        out.append(r)
    out.sort(key=lambda r: -r["deal"]["pct"])
    return out


def star_offer_notes(favs: list) -> list[dict]:
    """For each SOLD starred listing that has other live stars of the same model:
    {"sold_title", "sold_price", "median", "n", "ask", "others"}. Reuses sold prices
    (confirmed sale, else the last asking price) and the confirmed-sale median; no new data."""
    from scrapers.enrich import parse_price
    from scrapers.store import _conn
    index()  # make sure the confirmed-sale medians are loaded
    med = _cache.get("sold") or {}
    live: dict = {}
    for l in favs:
        if not l.get("sold") and l.get("title"):
            k = _key(l["title"])
            if k:
                live.setdefault(k, []).append(l["title"])
    out = []
    for l in favs:
        if not l.get("sold") or not l.get("title") or skip_listing(l["title"]):
            continue
        k = _key(l["title"])
        if not k or k not in live:
            continue
        with _conn() as conn:
            _ensure_sales(conn)
            r = conn.execute("SELECT price FROM confirmed_sales WHERE url = ?", (l.get("url"),)).fetchone()
        sp = r[0] if r and r[0] else parse_price(l.get("price"))
        if not sp:
            continue
        m, n = med.get(k, (None, 0))
        has_m = bool(m and n >= MIN_N)
        out.append({"sold_title": l["title"], "sold_price": round(sp), "median": m if has_m else None,
                    "n": n if has_m else 0, "ask": round(m if has_m else sp), "others": live[k][:3]})
    return out
