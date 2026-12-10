"""
Push-usefulness log: what kind of phone pushes were sent, and which ones the
owner opened. Opens can only be seen for pushes whose link goes to the
dashboard (the link carries ?gspush=<id>). Every function here swallows its
own errors so logging can never break sending or page loads.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

logger = logging.getLogger(__name__)

# First match wins; checked against the lower-cased title.
_RULES = [
    (("price cut", "price drop"), "Price drop"),
    (("mic focus", "\U0001F3A4"), "Mic"),
    (("auction",), "Auction"),
    (("sellers you watch", "listed:"), "Seller watch"),
    (("still thinking",), "Star nudge"),
    (("wanted", "new:"), "Wanted"),
    (("facebook", "paused", "test"), "System"),
]


def push_type(title: Optional[str]) -> str:
    t = (title or "").lower()
    for words, label in _RULES:
        if any(w in t for w in words):
            return label
    return "Other"


def _ensure(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS push_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sent_at TEXT, type TEXT, title TEXT, opened_at TEXT)""")
    try:  # older tables lack the ad link (kept server-side for the /pl/<id> redirect)
        conn.execute("ALTER TABLE push_log ADD COLUMN link TEXT")
    except Exception:
        pass


def _conn():
    from scrapers.store import _conn as c
    return c()


def log_sent(title: str, link: Optional[str] = None) -> Optional[int]:
    """Record a push; returns its row id (or None if logging failed)."""
    try:
        conn = _conn()
        try:
            _ensure(conn)
            cur = conn.execute("INSERT INTO push_log (sent_at, type, title, link) VALUES (?,?,?,?)",
                               (datetime.now(timezone.utc).isoformat(), push_type(title), (title or "")[:120],
                                link[:1000] if link else None))
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()
    except Exception as e:
        logger.debug("push log failed: %s", e)
        return None


def forget(row_id: Optional[int]) -> None:
    """Remove a row for a push that turned out not to send."""
    if not row_id:
        return
    try:
        conn = _conn()
        try:
            conn.execute("DELETE FROM push_log WHERE id=?", (row_id,))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        pass


def is_dashboard_url(url: Optional[str], dashboard_url: Optional[str]) -> bool:
    try:
        a, b = urlparse(url or ""), urlparse(dashboard_url or "")
        return bool(a.hostname and b.hostname and a.hostname.lower() == b.hostname.lower())
    except Exception:
        return False


def tag_url(url: str, row_id: int) -> str:
    try:
        p = urlparse(url)
        q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != "gspush"]
        q.append(("gspush", str(row_id)))
        return urlunparse(p._replace(query=urlencode(q)))
    except Exception:
        return url


def link_for(row_id) -> Optional[str]:
    """The ad link stored for a push row, only if it is a plain http(s) URL."""
    try:
        conn = _conn()
        try:
            _ensure(conn)
            r = conn.execute("SELECT link FROM push_log WHERE id=?", (int(row_id),)).fetchone()
        finally:
            conn.close()
        link = (r[0] or "").strip() if r else ""
        return link if link.lower().startswith(("http://", "https://")) else None
    except Exception:
        return None


def mark_opened(row_id) -> None:
    try:
        rid = int(row_id)
        conn = _conn()
        try:
            _ensure(conn)
            conn.execute("UPDATE push_log SET opened_at=? WHERE id=? AND opened_at IS NULL",
                         (datetime.now(timezone.utc).isoformat(), rid))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        pass


def tracking_check() -> dict:
    """Self-test of push-open tracking on a throwaway database (never touches the real one)."""
    import os
    import sqlite3
    import tempfile
    global _conn
    real = _conn
    tmpdir = None
    try:
        tmpdir = tempfile.mkdtemp(prefix="gs_pushcheck_")
        path = os.path.join(tmpdir, "t.db")
        _conn = lambda: sqlite3.connect(path)  # noqa: E731
        link = "https://example.com/x"
        rid = log_sent("selftest", link)
        if not rid:
            return {"ok": False, "note": "Tracking looks broken: a test push could not be recorded."}
        mark_opened(rid)
        conn = sqlite3.connect(path)
        try:
            r = conn.execute("SELECT opened_at FROM push_log WHERE id=?", (rid,)).fetchone()
        finally:
            conn.close()
        if not r or not r[0]:
            return {"ok": False, "note": "Tracking looks broken: a test push link was not marked as opened."}
        if link_for(rid) != link:
            return {"ok": False, "note": "Tracking looks broken: the saved ad link could not be read back."}
        if ("gspush=%s" % rid) not in tag_url("https://x.test/a", rid):
            return {"ok": False, "note": "Tracking looks broken: push links are not being tagged for tracking."}
        return {"ok": True, "note": "Tracking works: a test push link was recorded as opened."}
    except Exception as e:
        return {"ok": False, "note": "Tracking looks broken: the self-test hit an error (%s)." % type(e).__name__}
    finally:
        _conn = real
        if tmpdir:
            try:
                import shutil
                shutil.rmtree(tmpdir, ignore_errors=True)
            except Exception:
                pass


def real_tap_status() -> dict:
    """Read-only: how many real pushes were sent and how many were ever tapped."""
    out = {"sent": 0, "opened": 0, "newest_opened": None, "note": "Not enough pushes yet to tell."}
    try:
        conn = _conn()
        try:
            r = conn.execute("SELECT COUNT(*), SUM(CASE WHEN opened_at IS NOT NULL THEN 1 ELSE 0 END), "
                             "MAX(opened_at) FROM push_log").fetchone()
        finally:
            conn.close()
        sent, opened, newest = int(r[0] or 0), int(r[1] or 0), r[2]
        out.update(sent=sent, opened=opened, newest_opened=newest)
        if opened > 0:
            day = (newest or "")[:10]
            out["note"] = "%d of %d pushes were tapped; newest tap %s." % (opened, sent, day or "unknown")
        elif sent >= 100:
            out["note"] = ("No phone-alert taps have ever been recorded after %d pushes: "
                           "tracking may not be reaching the site." % sent)
    except Exception:
        pass
    return out


def summary(days: int = 14) -> list:
    """[{type, sent, opened}] for the last `days` days, most-sent first."""
    try:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        conn = _conn()
        try:
            _ensure(conn)
            rows = conn.execute(
                "SELECT type, COUNT(*), SUM(CASE WHEN opened_at IS NOT NULL THEN 1 ELSE 0 END) "
                "FROM push_log WHERE sent_at >= ? GROUP BY type", (since,)).fetchall()
        finally:
            conn.close()
        out = [{"type": t or "Other", "sent": n, "opened": o or 0} for t, n, o in rows]
        out.sort(key=lambda r: (-r["sent"], r["type"]))
        return out
    except Exception:
        return []
