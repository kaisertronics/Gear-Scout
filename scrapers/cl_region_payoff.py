"""
Craigslist region payoff table for the Health page: for each of the three big
Craigslist region searches (US West / Central / East), over the last 30 days,
how many ads you starred, how many you opened, and how many fresh in-budget
ads turned up. Read-only, stored data only, suggests only (never edits
settings), never raises (returns [] on any problem).

Where an ad's region comes from: Gear Scout stores each Craigslist ad under its
posted city, not under the region search that found it. So the region is read
from the link's Craigslist area name when there is one (seattle, chicago,
newyork). Ads found by the broad region searches use the shared www address
and carry no region, so they are counted on a separate "Not recorded" line.
A region is only called out as "no payoff yet" when it has ads of its own to
judge; otherwise the note says it can't tell yet.
"""
import logging
import re
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

DAYS = 30
BUDGET = (500, 2000)
UNKNOWN = "Not recorded (found by a region search)"
OTHER_AREA = "Other Craigslist areas"
# The three region searches, by Craigslist area name (see html_scraper._CRAIGSLIST_REGIONS).
REGIONS = (("US West", "seattle"), ("US Central", "chicago"), ("US East", "newyork"))
_HOST = re.compile(r"^https?://([a-z0-9-]+)\.craigslist\.org", re.I)


def region_of(url, regions=REGIONS) -> str:
    """Region name for an ad link, OTHER_AREA for another named area, UNKNOWN for the shared www address."""
    m = _HOST.match(url or "")
    sub = m.group(1).lower() if m else ""
    for name, slug in regions:
        if sub == slug:
            return name
    if sub and sub != "www":
        return OTHER_AREA
    return UNKNOWN


def _price(text):
    from scrapers.price_num import parse_price
    return parse_price(text)


def _rows(conn, since_iso):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
    if not cols:
        raise LookupError("no seen table")
    want = ["url", "title", "source_name", "seller", "location", "first_seen", "posted_at", "last_seen",
            "confirmed_live_at", "starred_at", "price", "duplicate", "live_only", "cl_region"]
    has_opens = bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ad_opens'").fetchone())
    sel = ", ".join("s." + c if c in cols else "NULL AS " + c for c in want) + (
        ", s.global_id" if "global_id" in cols else ", NULL AS global_id")
    if has_opens and "global_id" in cols:
        sel += ", o.last_open AS last_open"
        frm = "seen s LEFT JOIN ad_opens o ON o.global_id = s.global_id"
    else:
        sel += ", NULL AS last_open"
        frm = "seen s"
    where = ("(s.source_name LIKE 'Craigslist%' OR s.url LIKE '%craigslist.org%') AND "
             "(s.first_seen >= ? OR s.starred_at >= ? OR last_open >= ?)") if has_opens and "global_id" in cols else (
        "(s.source_name LIKE 'Craigslist%' OR s.url LIKE '%craigslist.org%') AND "
        "(s.first_seen >= ? OR s.starred_at >= ?)")
    params = (since_iso, since_iso, since_iso) if has_opens and "global_id" in cols else (since_iso, since_iso)
    names = [c.split(" AS ")[-1].split(".")[-1] for c in sel.split(", ")]
    return [dict(zip(names, r)) for r in conn.execute(f"SELECT {sel} FROM {frm} WHERE {where}", params)]


def region_payoff(conn=None, days: int = DAYS, budget=BUDGET, now=None, regions=REGIONS) -> list:
    """[{region, ads, starred, opened, fresh, note, flag}] one row per region (always the three
    region searches, then Other / Not recorded when they have anything). [] on any problem."""
    own = False
    try:
        if conn is None:
            from scrapers.store import _conn
            conn = _conn()
            own = True
        from scrapers import freshness
        now = now or datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        out = {n: {"region": n, "ads": 0, "starred": 0, "opened": 0, "fresh": 0} for n, _ in regions}
        seen_urls = set()
        for r in _rows(conn, since):
            url = r.get("url")
            if url in seen_urls or r.get("duplicate") or r.get("live_only"):
                continue
            seen_urls.add(url)
            stored = (r.get("cl_region") or "").strip()
            # Prefer the region saved when the ad was first found; older ads fall back to the link.
            reg = stored if stored in out else region_of(url, regions)
            row = out.setdefault(reg, {"region": reg, "ads": 0, "starred": 0, "opened": 0, "fresh": 0})
            if (r.get("first_seen") or "") >= since:
                row["ads"] += 1
            if r.get("starred_at") and r["starred_at"] >= since:
                row["starred"] += 1
            if r.get("last_open") and r["last_open"] >= since:
                row["opened"] += 1
            p = _price(r.get("price"))
            fs = freshness._ts(r.get("first_seen"))
            if p and budget[0] <= p <= budget[1] and fs and fs >= now - timedelta(days=days):
                # Was it fresh when Gear Scout found it? Ask the normal freshness rule as of that
                # moment, ignoring later sold/hidden marks (those say nothing about the region).
                rec = dict(r, sold=0, pending=0, hidden=0, last_seen=r.get("first_seen"),
                           confirmed_live_at=r.get("first_seen"))
                if not freshness.why_stale(rec, now=fs, relist_first={}, telex=False):
                    row["fresh"] += 1
        result = []
        for name in [n for n, _ in regions] + [OTHER_AREA, UNKNOWN]:
            row = out.get(name)
            if not row:
                continue
            if name in (OTHER_AREA, UNKNOWN) and not (row["ads"] or row["starred"] or row["opened"]):
                continue
            if name == UNKNOWN:
                row["note"] = "Ads from the region searches aren't labelled with their region yet, so they can't be split up."
                row["flag"] = False
            elif name == OTHER_AREA:
                row["note"] = ""
                row["flag"] = False
            elif row["starred"] == row["opened"] == row["fresh"] == 0 and row["ads"] > 0:
                row["note"] = "no payoff yet: consider trimming"
                row["flag"] = True
            elif row["ads"] == 0 and not (row["starred"] or row["opened"] or row["fresh"]):
                row["note"] = "can't tell yet: none of your saved ads are labelled with this region"
                row["flag"] = False
            else:
                row["note"] = ""
                row["flag"] = False
            result.append(row)
        return result
    except Exception as e:
        logger.debug("cl region payoff failed: %s", e)
        return []
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
