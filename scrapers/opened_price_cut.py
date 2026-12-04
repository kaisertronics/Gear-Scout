"""Saved page: muted note when an ad you opened 2+ times has dropped in price since your last look.

The Saved page (/favorites) only lists STARRED ads, so this applies to starred ads
opened 2+ times (the page's real contents), not to un-starred ones.

Read-only. Sends nothing, writes nothing (apart from making sure the table exists).
"""
from datetime import datetime, timezone

MIN_OPENS = 2
MIN_DROP = 10.0
MIN_PCT = 5.0


def _parse(ts):
    d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def notes_for(listings, now=None) -> dict:
    try:
        from scrapers import store
        ids = [l.get("global_id") for l in (listings or []) if l.get("global_id")]
        if not ids:
            return {}
        opened = {}
        with store._conn() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                q = "SELECT global_id, opens, last_open FROM ad_opens WHERE global_id IN (%s)" % ",".join("?" * len(chunk))
                for gid, opens, last_open in conn.execute(q, chunk).fetchall():
                    if (opens or 0) >= MIN_OPENS and last_open:
                        opened[gid] = last_open
        if not opened:
            return {}
        hist = store.price_history_for(list(opened))
        out = {}
        for gid, last_open in opened.items():
            try:
                lo = _parse(last_open)
                rows = hist.get(gid) or []
                if not rows:
                    continue
                then = None
                for at, value in rows:
                    if _parse(at) <= lo:
                        then = float(value)
                if then is None or then <= 0:
                    continue
                latest = float(rows[-1][1])
                drop = then - latest
                if drop >= MIN_DROP and drop / then * 100 >= MIN_PCT:
                    out[gid] = "price dropped $%d since you opened it" % round(drop)
            except Exception:
                continue
        return out
    except Exception:
        return {}
