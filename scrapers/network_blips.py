"""Network blips: short windows when several sites failed at once because the
internet (name lookups / connections) dropped, and whether each site was read
fine afterwards. Stored data only; sends and posts nothing.

A tiny table (source_blips) gets one row whenever a site read fails with a
name-lookup or connection error. Rows older than 30 days are dropped.
"""
import logging
from datetime import datetime, timedelta, timezone

from scrapers.store import _conn

logger = logging.getLogger(__name__)

_NET_WORDS = (
    "nameresolution", "name resolution", "failed to resolve", "name or service not known",
    "nodename nor servname", "getaddrinfo", "temporary failure in name",
    "connectionerror", "connection error", "max retries exceeded", "connection refused",
    "connection reset", "connection aborted", "network is unreachable", "err_name_not_resolved",
    "err_internet_disconnected", "err_network_changed", "err_connection", "remotedisconnected",
    "timed out", "connecttimeout",
)
GAP_MIN = 10        # failures closer together than this belong to one blip
MIN_SOURCES = 2     # "several sources" at about the same time


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS source_blips (source_name TEXT, at TEXT, why TEXT)")
    conn.execute("CREATE INDEX IF NOT EXISTS source_blips_by_at ON source_blips (at)")


def is_network_error(text) -> bool:
    t = (text or "").lower()
    return any(w in t for w in _NET_WORDS)


def record_failures(results) -> None:
    """Called after a scrape: remember sites that failed with a network error."""
    try:
        now = datetime.now(timezone.utc).isoformat()
        rows = [(r.source_name, now, (r.error or "")[:120]) for r in results
                if not r.success and not getattr(r, "blocked", False) and is_network_error(r.error)]
        if not rows:
            return
        with _conn() as conn:
            _ensure(conn)
            conn.executemany("INSERT INTO source_blips VALUES (?,?,?)", rows)
            cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            conn.execute("DELETE FROM source_blips WHERE at < ?", (cutoff,))
            conn.commit()
    except Exception:
        logger.exception("Couldn't record network blips")


def cluster(rows, gap_min=GAP_MIN, min_sources=MIN_SOURCES):
    """rows: [(source_name, iso_time)] -> blips [{start, end, sources}] oldest first."""
    pts = sorted((datetime.fromisoformat(a), n) for n, a in rows)
    groups, cur = [], []
    for t, n in pts:
        if cur and (t - cur[-1][0]) > timedelta(minutes=gap_min):
            groups.append(cur)
            cur = []
        cur.append((t, n))
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        names = sorted({n for _, n in g})
        if len(names) >= min_sources:
            out.append({"start": g[0][0], "end": g[-1][0], "sources": names})
    return out


def report(days: int = 7):
    """Blips of the last `days` days, newest first. Each has per-source recovery:
    [{name, ok_at}] where ok_at is the first good read after the blip (or None)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _conn() as conn:
        _ensure(conn)
        rows = conn.execute("SELECT source_name, at FROM source_blips WHERE at >= ?", (cutoff,)).fetchall()
        blips = cluster(rows)
        for b in blips:
            b["recovery"] = []
            for name in b["sources"]:
                r = conn.execute(
                    "SELECT MIN(ran_at) FROM source_runs WHERE source_name = ? AND success = 1 AND ran_at > ?",
                    (name, b["end"].isoformat())).fetchone()
                b["recovery"].append({"name": name, "ok_at": r[0] if r and r[0] else None})
    blips.reverse()
    return blips


def _fmt(dt):
    return dt.astimezone().strftime("%a %b %d, %I:%M %p").replace(" 0", " ")


def lines(days: int = 7):
    """Plain-language rows for the page. [] means none recorded."""
    out = []
    for b in report(days):
        rec = []
        for r in b["recovery"]:
            if r["ok_at"]:
                ok = datetime.fromisoformat(r["ok_at"])
                ok = ok if ok.tzinfo else ok.replace(tzinfo=timezone.utc)
                rec.append({"name": r["name"], "ok": True, "when": _fmt(ok)})
            else:
                rec.append({"name": r["name"], "ok": False, "when": ""})
        out.append({"when": _fmt(b["start"]), "minutes": max(1, round((b["end"] - b["start"]).total_seconds() / 60)),
                    "recovery": rec, "all_ok": all(x["ok"] for x in rec)})
    return out
