"""Offer-window hint for the model page: which weekday offers on this model have
most often been accepted (from the owner's offer log), or failing that, which
weekday ads of this model most often went off the market (sold/gone ads).
Stored data only, no network. The sold-ads scan runs at most every 6 hours and
is cached per model, so a page load only does a dictionary lookup plus a read of
the small offers file. Shows nothing with fewer than MIN_SAMPLES samples."""
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

MIN_SAMPLES = 5
TTL = 6 * 3600
DAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]

_cache: dict = {"at": 0.0, "sold": {}}


def _weekday(iso) -> Optional[int]:
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(ZoneInfo("America/Los_Angeles")).weekday()  # the owner's weekday, not the server's (UTC)


def _base(title) -> str:
    from scrapers.enrich import model_key
    return ((model_key(title or "") or "").split("|")[0]).strip()


def _top(days: list) -> Optional[tuple]:
    """(weekday, count, total) for the most common day, or None if too thin."""
    days = [d for d in days if d is not None]
    if len(days) < MIN_SAMPLES:
        return None
    day, n = Counter(days).most_common(1)[0]
    return day, n, len(days)


def _sold_by_model(force: bool = False) -> dict:
    now = time.time()
    if not force and _cache["at"] and now - _cache["at"] < TTL:
        return _cache["sold"]
    out: dict = {}
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            rows = conn.execute("SELECT title, sold_at FROM seen WHERE sold = 1 AND sold_at IS NOT NULL").fetchall()
        for r in rows:
            wd = _weekday(r[1])
            if wd is None:
                continue
            b = _base(r[0])
            if b:
                out.setdefault(b, []).append(wd)
    except Exception:
        out = _cache["sold"]
    _cache["at"], _cache["sold"] = now, out
    return out


def hint(base: str, offers: Optional[list] = None, sold: Optional[dict] = None) -> Optional[str]:
    """Plain-English line for a model base key, or None when data is thin."""
    if not base:
        return None
    if offers is None:
        try:
            from scrapers import offer_log
            offers = offer_log.load()
        except Exception:
            offers = []
    acc = [_weekday(o.get("replied_at") or o.get("at")) for o in offers
           if o.get("reply") == "accepted" and _base(o.get("title")) == base]
    t = _top(acc)
    if t:
        return f"Offers on this model have most often been accepted on {DAYS[t[0]]} ({t[1]} of {t[2]})."
    if sold is None:
        sold = _sold_by_model()
    t = _top(sold.get(base, []))
    if t:
        return f"Ads for this model have most often sold or gone off the market on {DAYS[t[0]]} ({t[1]} of {t[2]})."
    return None
