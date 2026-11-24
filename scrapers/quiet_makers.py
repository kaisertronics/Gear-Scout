"""Makers going quiet: the boutique makers the owner stars (scrapers.clone_makers.MAKERS)
that used to turn up in new ads but have had none in the last ~14 days, with the date
of the last one. Read-only: one cheap query on the saved listings, cached for an hour.
No network calls, sends nothing, changes no rule."""
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

QUIET_DAYS = 14
MIN_ADS = 3          # "used to have" listings: at least this many ever seen
_TTL = 3600
_cache: dict = {"at": 0.0, "val": []}


def _parse(s: str) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def pick(rows: list, now: Optional[datetime] = None) -> list:
    """Pure. rows need title, first_seen. Quiet makers, longest-quiet first."""
    from scrapers.clone_makers import MAKERS, _generic_ok, maker_of
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=QUIET_DAYS)
    stats: dict = {}
    for r in rows:
        k, t = maker_of(r.get("title")), _parse(r.get("first_seen"))
        if not k or not t or not _generic_ok(k, r.get("title")):
            continue
        s = stats.setdefault(k, {"count": 0, "last": t})
        s["count"] += 1
        s["last"] = max(s["last"], t)
    out = [{"maker": MAKERS[k][0], "last_seen": s["last"].date().isoformat(), "ads": s["count"],
            "days_quiet": (now - s["last"]).days}
           for k, s in stats.items() if s["count"] >= MIN_ADS and s["last"] < cutoff]
    out.sort(key=lambda m: -m["days_quiet"])
    return out


def find(now: Optional[datetime] = None) -> list:
    if now is None and time.time() - _cache["at"] < _TTL:
        return _cache["val"]
    from scrapers.clone_makers import MAKERS
    from scrapers.store import _conn
    pats = ["%vanguard%", "%peluso%", "%audioscape%", "%audio scape%", "%advanced audio%", "%united%", "%serrano%",
            "%silent%arts%", "%se electronics%", "%se vr%", "%se voodoo%", "%se 2200%", "%se 4400%", "%se gemini%",
            "%se rnr1%", "%se t2%", "%ut47%", "%ut 47%", "%ut67%", "%ut 67%", "%ut87%", "%ut 87%"]
    like = " OR ".join(["LOWER(title) LIKE ?"] * len(pats))
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(f"SELECT title, first_seen FROM seen WHERE {like}", pats)]
    val = pick(rows, now)
    if now is None:
        _cache.update(at=time.time(), val=val)
    return val
