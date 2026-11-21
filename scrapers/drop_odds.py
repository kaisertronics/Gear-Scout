"""Saved page: "Similar ads on Reverb dropped price within 7 days about 30% of the time (based on 12 ads)".

Read-only and local: one pass over the stored ads and their price history (no network, no
writes). "Similar" = same site and same maker/model key. Nothing is shown for fewer than 5
similar ads."""
import sqlite3
from datetime import datetime, timedelta, timezone

MIN_ADS = 5
WINDOW = timedelta(days=7)


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _key(title):
    try:
        from scrapers.enrich import model_key
        return (model_key(title or "") or "").split("|")[0] or None
    except Exception:
        return None


def _open_ro():
    from scrapers.store import DB_PATH
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10)


def stats(wanted, conn=None) -> dict:
    """wanted: {(site, model key), ...}. Returns {(site, key): (dropped, total)}.
    An ad counts as dropped if a later recorded price is lower than its first one and
    was seen within 7 days of when the ad was first seen."""
    if not wanted:
        return {}
    own = conn is None
    if own:
        conn = _open_ro()
    try:
        sites = {s for s, _ in wanted}
        marks = ",".join("?" * len(sites))
        ads = {}
        for gid, site, title, first in conn.execute(
                f"SELECT global_id, source_name, title, first_seen FROM seen "
                f"WHERE source_name IN ({marks})", list(sites)):
            k = _key(title)
            if k and (site, k) in wanted:
                ads[gid] = ((site, k), _ts(first))
        if not ads:
            return {}
        hist = {}
        for gid, at, value in conn.execute(
                "SELECT global_id, at, value FROM price_history WHERE value IS NOT NULL "
                "ORDER BY at, rowid"):
            if gid in ads:
                hist.setdefault(gid, []).append((_ts(at), value))
        out = {}
        for gid, pts in hist.items():
            sk, first = ads[gid]
            first = first or pts[0][0]
            base = pts[0][1]
            dropped = any(v < base and t and first and t <= first + WINDOW for t, v in pts[1:])
            d, n = out.get(sk, (0, 0))
            out[sk] = (d + (1 if dropped else 0), n + 1)
        return out
    finally:
        if own:
            conn.close()


def lines_for(listings, conn=None) -> dict:
    """{global_id: text} for ads with at least 5 similar ads of history. One query pass."""
    out = {}
    try:
        keyed = {}
        for l in listings or []:
            k = _key(l.get("title"))
            if k and l.get("source_name"):
                keyed[l.get("global_id")] = (l["source_name"], k)
        res = stats(set(keyed.values()), conn)
        for gid, sk in keyed.items():
            d, n = res.get(sk, (0, 0))
            if n >= MIN_ADS:
                out[gid] = (f"Similar ads on {sk[0]} dropped price within 7 days "
                            f"about {round(100 * d / n)}% of the time (based on {n} ads)")
    except Exception:
        return {}
    return out
