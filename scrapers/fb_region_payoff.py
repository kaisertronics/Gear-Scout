"""
Facebook Marketplace region payoff table for the Health page: for each
Facebook Marketplace region Gear Scout searches (the "FB Marketplace - Texas"
style sources), over the last 30 days, how many ads were seen, how many were
fresh and in budget, and how many you starred, opened and hid. Read-only,
stored data only, suggests only (never edits settings), never raises (returns
[] on any problem).

A region is only called "lowest priority" when it has 30 or more ads to judge
and none were starred or opened; with fewer ads the note says it is too early.
"""
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

DAYS = 30
BUDGET = (500, 2000)
MIN_ADS = 30
_PREFIXES = ("FB Marketplace", "Facebook Marketplace")


def region_of(source_name):
    """Region label for a Facebook Marketplace source name, or None if it isn't one."""
    name = (source_name or "").strip()
    for p in _PREFIXES:
        if name.lower().startswith(p.lower()):
            rest = name[len(p):].strip(" -–—:")
            return rest or "Marketplace"
    return None


def _price(text):
    from scrapers.price_num import parse_price
    return parse_price(text)


def _rows(conn, since_iso):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
    if not cols:
        raise LookupError("no seen table")
    want = ["url", "title", "source_name", "seller", "location", "first_seen", "posted_at", "last_seen",
            "confirmed_live_at", "starred_at", "price", "duplicate", "live_only", "hidden"]
    has_opens = bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ad_opens'").fetchone())
    sel = ", ".join("s." + c if c in cols else "NULL AS " + c for c in want)
    sel += ", s.global_id" if "global_id" in cols else ", NULL AS global_id"
    opens = has_opens and "global_id" in cols
    if opens:
        sel += ", o.last_open AS last_open"
        frm = "seen s LEFT JOIN ad_opens o ON o.global_id = s.global_id"
    else:
        sel += ", NULL AS last_open"
        frm = "seen s"
    where = "(s.source_name LIKE 'FB Marketplace%' OR s.source_name LIKE 'Facebook Marketplace%') AND "
    if opens:
        where += "(s.first_seen >= ? OR s.starred_at >= ? OR o.last_open >= ?)"
        params = (since_iso, since_iso, since_iso)
    else:
        where += "(s.first_seen >= ? OR s.starred_at >= ?)"
        params = (since_iso, since_iso)
    names = [c.split(" AS ")[-1].split(".")[-1] for c in sel.split(", ")]
    return [dict(zip(names, r)) for r in conn.execute(f"SELECT {sel} FROM {frm} WHERE {where}", params)]


def region_payoff(conn=None, days: int = DAYS, budget=BUDGET, now=None) -> list:
    """[{region, ads, fresh, starred, opened, hidden, note, flag}] one row per Facebook region
    that has anything in the window, busiest first. [] on any problem."""
    own = False
    try:
        if conn is None:
            from scrapers.store import _conn
            conn = _conn()
            own = True
        from scrapers import freshness
        now = now or datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        out = {}
        seen_urls = set()
        for r in _rows(conn, since):
            url = r.get("url")
            reg = region_of(r.get("source_name"))
            if reg is None or url in seen_urls or r.get("duplicate") or r.get("live_only"):
                continue
            seen_urls.add(url)
            row = out.setdefault(reg, {"region": reg, "ads": 0, "fresh": 0, "starred": 0, "opened": 0, "hidden": 0})
            in_window = (r.get("first_seen") or "") >= since
            if in_window:
                row["ads"] += 1
                if r.get("hidden"):
                    row["hidden"] += 1
            if r.get("starred_at") and r["starred_at"] >= since:
                row["starred"] += 1
            if r.get("last_open") and r["last_open"] >= since:
                row["opened"] += 1
            p = _price(r.get("price"))
            fs = freshness._ts(r.get("first_seen"))
            if in_window and p and budget[0] <= p <= budget[1] and fs:
                # Fresh when Gear Scout found it? Ask the normal freshness rule as of that moment,
                # ignoring later sold/hidden marks (those say nothing about the region).
                rec = dict(r, sold=0, pending=0, hidden=0, last_seen=r.get("first_seen"),
                           confirmed_live_at=r.get("first_seen"))
                if not freshness.why_stale(rec, now=fs, relist_first={}, telex=False):
                    row["fresh"] += 1
        result = []
        for row in sorted(out.values(), key=lambda x: (-x["ads"], x["region"])):
            if row["ads"] < MIN_ADS:
                row["note"] = "too few ads to judge"
                row["flag"] = False
            elif row["starred"] == 0 and row["opened"] == 0:
                row["note"] = "no star or open in 30 days: lowest priority"
                row["flag"] = True
            else:
                row["note"] = ""
                row["flag"] = False
            result.append(row)
        return result
    except Exception as e:
        logger.debug("fb region payoff failed: %s", e)
        return []
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
