"""Where each starred maker shows up: for every boutique maker in scrapers.clone_makers.MAKERS,
how many ads were first seen in the last 30 days on each site. Read-only: one cheap query on
the saved listings, cached for an hour. No network calls, sends nothing, changes no rule."""
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

DAYS = 30
TOP_SITES = 6        # keep the table narrow on a phone: the rest fold into "other"
OTHER = "other"
_TTL = 3600
_cache: dict = {"at": 0.0, "val": {"sites": [], "rows": []}}


def _parse(s: str) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def pick(rows: list, now: Optional[datetime] = None) -> dict:
    """Pure. rows need title, first_seen, source_name.
    Returns {"sites": [site names, biggest first, maybe "other"], "rows": [{"maker", "counts": {site: n}, "total"}]}.
    Every maker gets a row, even with 0 ads. Sites with no maker ads are left out."""
    from scrapers.clone_makers import MAKERS, maker_of
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=DAYS)
    per: dict = {k: {} for k in MAKERS}
    site_totals: dict = {}
    for r in rows:
        k, t = maker_of(r.get("title")), _parse(r.get("first_seen"))
        if not k or not t or t < cutoff or t > now:
            continue
        site = (r.get("source_name") or "").strip() or "unknown"
        per[k][site] = per[k].get(site, 0) + 1
        site_totals[site] = site_totals.get(site, 0) + 1
    ranked = sorted(site_totals, key=lambda s: (-site_totals[s], s))
    keep, rest = ranked[:TOP_SITES], ranked[TOP_SITES:]
    sites = list(keep) + ([OTHER] if rest else [])
    out = []
    for k, by_site in per.items():
        counts = {s: by_site.get(s, 0) for s in keep}
        if rest:
            counts[OTHER] = sum(by_site.get(s, 0) for s in rest)
        out.append({"maker": MAKERS[k][0], "counts": counts, "total": sum(by_site.values())})
    out.sort(key=lambda m: (-m["total"], m["maker"]))
    return {"sites": sites, "rows": out}


def find(now: Optional[datetime] = None) -> dict:
    if now is None and time.time() - _cache["at"] < _TTL:
        return _cache["val"]
    from scrapers.store import _conn
    since = ((now or datetime.now(timezone.utc)) - timedelta(days=DAYS + 1)).date().isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT title, first_seen, source_name FROM seen WHERE first_seen >= ?", (since,))]
    val = pick(rows, now)
    if now is None:
        _cache.update(at=time.time(), val=val)
    return val
