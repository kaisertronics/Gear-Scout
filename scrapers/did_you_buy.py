"""
"Did you buy it?" box for the Flips page. The owner buys outside the site, so
nothing is ever marked bought on its own. This lists ads the owner OPENED in
the last 30 days that are now marked sold, pending or gone, so a single tap
("I bought it") can record the purchase through the existing Bought-it button.

Read-only, stored data only, sends nothing, never raises (returns [] on any
problem). At most 8 rows; ads already marked bought are left out.
"""
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

DAYS = 30
MAX_ROWS = 8


def did_you_buy(conn=None, bought_urls=None, days: int = DAYS, now=None, limit: int = MAX_ROWS) -> list:
    """[{url, title, source, price, status, last_open}] newest open first. [] on any problem."""
    own = False
    try:
        if conn is None:
            from scrapers.store import _conn
            conn = _conn()
            own = True
        if bought_urls is None:
            from scrapers import flips
            bought_urls = flips.bought_urls()
        bought_urls = set(bought_urls or ())
        cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
        has_opens = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ad_opens'").fetchone()
        if not cols or not has_opens or "global_id" not in cols or "url" not in cols:
            return []
        now = now or datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        sold = "s.sold" if "sold" in cols else "0"
        pend = "s.pending" if "pending" in cols else "0"
        if sold == "0" and pend == "0":
            return []
        pick = lambda c: "s." + c if c in cols else "NULL"
        sql = ("SELECT s.url, %s, %s, %s, %s, %s, o.last_open FROM seen s JOIN ad_opens o ON o.global_id = s.global_id "
               "WHERE o.last_open >= ? AND (%s = 1 OR %s = 1) ORDER BY o.last_open DESC"
               % (pick("title"), pick("source_name"), pick("price"), sold, pend, sold, pend))
        out, seen = [], set()
        for url, title, src, price, s, p, last_open in conn.execute(sql, (since,)):
            if not url or url in seen or url in bought_urls:
                continue
            seen.add(url)
            out.append({"url": url, "title": title or "", "source": str(src or ""), "price": price or "",
                        "status": "sold" if s else "pending", "last_open": last_open})
            if len(out) >= limit:
                break
        return out
    except Exception as e:
        logger.debug("did you buy failed: %s", e)
        return []
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
