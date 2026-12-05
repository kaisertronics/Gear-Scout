"""
Daily push budget, REPORT ONLY (queue item 502). Shows how many phone pushes
went out each of the last few days and which 5 a daily cap would have kept
(best deal score first). It reads the push log and changes nothing about
sending.
"""
import re
from datetime import datetime, timedelta, timezone

_PCT_UNDER = re.compile(r"(\d{1,3})\s*%\s*under", re.I)
_SCORE = re.compile(r"score\s*[:=]?\s*(\d{1,3})", re.I)


def title_score(title):
    """A deal score found in the title ('34% under', 'score 80'), else None."""
    t = title or ""
    m = _PCT_UNDER.search(t) or _SCORE.search(t)
    return int(m.group(1)) if m else None


def _parse(ts):
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def report(rows, days=7, keep=5, now=None, tz=None):
    """rows: iterable of (sent_at_iso_utc, title). Returns, newest day first,
    [{day: 'YYYY-MM-DD', label, total, kept: [titles], over_cap, scored}]
    for each of the last `days` days (days with no pushes show total 0)."""
    if tz is None:  # the container runs on UTC; the owner's days are Los Angeles days
        from scrapers.peak_hours import TZ as tz
    now = (now or datetime.now(timezone.utc)).astimezone(tz)
    today = now.date()
    wanted = [today - timedelta(days=i) for i in range(days)]
    buckets = {d: [] for d in wanted}
    for sent_at, title in rows or []:
        d = _parse(sent_at)
        if d is None:
            continue
        day = d.astimezone(tz).date()
        if day in buckets:
            buckets[day].append((d, title or ""))
    out = []
    for day in wanted:
        items = buckets[day]
        # scored ads first (highest score), then unscored by earliest sent
        items.sort(key=lambda it: (
            0 if title_score(it[1]) is not None else 1,
            -(title_score(it[1]) or 0),
            it[0]))
        kept = []
        for _, t in items[:keep]:
            s = title_score(t)
            kept.append(t if s is not None else t + " (no score)")
        out.append({"day": day.isoformat(), "label": day.strftime("%a"),
                    "total": len(items), "kept": kept,
                    "over_cap": max(0, len(items) - keep),
                    "scored": sum(1 for _, t in items if title_score(t) is not None)})
    return out


def report_from_db(days=7, keep=5):
    """Same report from the push log; one small time-limited query."""
    from scrapers import push_log
    since = (datetime.now(timezone.utc) - timedelta(days=days + 1)).isoformat()
    conn = push_log._conn()
    try:
        push_log._ensure(conn)
        rows = conn.execute(
            "SELECT sent_at, title FROM push_log WHERE sent_at >= ? "
            "ORDER BY id DESC LIMIT 3000", (since,)).fetchall()
    finally:
        conn.close()
    return report([(r[0], r[1]) for r in rows], days=days, keep=keep)
