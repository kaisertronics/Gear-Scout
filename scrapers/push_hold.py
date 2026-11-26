"""
Overnight hold for low-priority phone pushes. Between the hold hours
(default 11 PM to 7 AM Pacific) seller-watch, star-nudge and other minor pushes
are stored here instead of buzzing the phone, then sent as ONE summary push
after the hold ends. Mic deals, price drops, auctions, wanted-list hits and
system messages are never held. Set notifications.push_hold_hours to
[start, end] (Pacific, 24h) or false in config.yaml to change or turn off.
Every function swallows its own errors so this can never block a push.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_HOURS = (23, 7)
HOLDABLE_TYPES = {"Star nudge", "Seller watch"}  # not "Other": that also holds "Your price" / new-lowest / sold / routine-stalled alarms


def hold_hours(cfg: Optional[dict]):
    """(start, end) Pacific hours, or None when holding is turned off."""
    ncfg = (cfg or {}).get("notifications") or {}
    if "push_hold_hours" in ncfg:
        span = ncfg.get("push_hold_hours")
        if not span:
            return None
        try:
            return int(span[0]), int(span[1])
        except Exception:
            return DEFAULT_HOURS
    return DEFAULT_HOURS


def in_hold_hours(cfg: Optional[dict]) -> bool:
    span = hold_hours(cfg)
    if not span:
        return False
    from zoneinfo import ZoneInfo
    start, end = span
    h = datetime.now(ZoneInfo("America/Los_Angeles")).hour
    return start <= h < end if start < end else (h >= start or h < end)


def is_holdable(title: Optional[str]) -> bool:
    if "test" in (title or "").lower():
        return False
    from scrapers.push_log import push_type
    return push_type(title) in HOLDABLE_TYPES


def _conn():
    from scrapers.store import _conn as c
    return c()


def _ensure(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS push_hold (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        held_at TEXT, title TEXT, message TEXT, url TEXT)""")


def hold(title: str, message: str, url: Optional[str] = None) -> bool:
    try:
        conn = _conn()
        try:
            _ensure(conn)
            conn.execute("INSERT INTO push_hold (held_at, title, message, url) VALUES (?,?,?,?)",
                         (datetime.now(timezone.utc).isoformat(), title or "", message or "", url))
            conn.commit()
            return True
        finally:
            conn.close()
    except Exception as e:
        logger.debug("push hold failed: %s", e)
        return False


def flush(cfg: dict) -> bool:
    """Send everything held as one summary push. Safe to call anytime: does
    nothing while still inside hold hours or when nothing is held."""
    try:
        if in_hold_hours(cfg):
            return False
        conn = _conn()
        try:
            _ensure(conn)
            rows = conn.execute("SELECT id, title, url FROM push_hold ORDER BY id").fetchall()
        finally:
            conn.close()
        if not rows:
            return False
        from scrapers.notify import send_push
        n = len(rows)
        titles = [r[1] for r in rows]
        lines = titles[:10]
        if n > 10:
            lines.append(f"...and {n - 10} more")
        url = next((r[2] for r in rows if r[2]), None)
        title = f"Overnight: {n} alert{'s' if n != 1 else ''}"
        if not send_push(cfg, title, "\n".join(lines), url, bypass_hold=True):
            return False  # keep the rows; try again next time
        conn = _conn()
        try:
            conn.executemany("DELETE FROM push_hold WHERE id=?", [(r[0],) for r in rows])
            conn.commit()
        finally:
            conn.close()
        return True
    except Exception as e:
        logger.warning("push hold flush failed: %s", e)
        return False
