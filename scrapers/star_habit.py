"""Quiet-day star habit: when you usually star gear (hours, weekdays) and how old the ad
usually is when you star it. Read-only report from saved data. No network calls, sends
nothing, changes no rule.

Gear Scout does not yet save WHEN an ad was starred (the seen table has only a yes/no
'favorite' flag). If a 'starred_at' column ever exists it is used; until then the report
says so in plain words instead of guessing."""
import sqlite3
import statistics
import time
from datetime import datetime, timezone
from typing import Optional

_TTL = 3600
DAYNAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
NO_DATA_NOTE = ("Gear Scout doesn't save the moment you star an ad yet, so there is no star-time "
                "habit to show. Nothing is broken; this report fills in once star times are saved.")


def _parse(s) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _hour_label(h: int) -> str:
    return "%d %s" % (h % 12 or 12, "AM" if h < 24 and h < 12 else "PM")


def _age_text(hours: float) -> str:
    if hours < 1:
        return "under an hour old"
    if hours < 48:
        return "about %d hour%s old" % (round(hours), "" if round(hours) == 1 else "s")
    return "about %d days old" % round(hours / 24)


def summarize(rows: list, tz=None) -> dict:
    """Pure. rows: dicts with starred_at plus posted_at and/or first_seen (ISO text).
    tz: optional tzinfo for 'hour of day' (default: the computer's local time).
    Returns {"ok", "note", "count", "hours": [(label, n)], "days": [(name, n)],
    "median_age_hours", "age_text", "summary": [plain sentences]}."""
    stars, ages = [], []
    for r in rows or []:
        s = _parse(r.get("starred_at"))
        if not s:
            continue
        stars.append(s.astimezone(tz) if tz else s.astimezone())
        born = _parse(r.get("posted_at")) or _parse(r.get("first_seen"))
        if born and born <= s:
            ages.append((s - born).total_seconds() / 3600)
    if not stars:
        return {"ok": False, "note": NO_DATA_NOTE, "count": 0, "hours": [], "days": [],
                "median_age_hours": None, "age_text": "", "summary": []}
    hours = [0] * 24
    days = [0] * 7
    for d in stars:
        hours[d.hour] += 1
        days[d.weekday()] += 1
    top_h = sorted(range(24), key=lambda h: (-hours[h], h))[:3]
    top_h = [h for h in top_h if hours[h]]
    top_d = max(range(7), key=lambda i: (days[i], -i))
    out = {
        "ok": True, "note": "", "count": len(stars),
        "hours": [(_hour_label(h), hours[h]) for h in range(24) if hours[h]],
        "days": [(DAYNAMES[i], days[i]) for i in range(7)],
        "median_age_hours": None, "age_text": "", "summary": [],
    }
    out["summary"].append("You star most around %s." % ", ".join(_hour_label(h) for h in sorted(top_h)))
    out["summary"].append("%s is your busiest day for starring (%d of %d stars)." % (DAYNAMES[top_d], days[top_d], len(stars)))
    if ages:
        med = statistics.median(ages)
        out["median_age_hours"] = round(med, 1)
        out["age_text"] = _age_text(med)
        out["summary"].append("Typically an ad is %s when you star it (middle of %d stars)." % (out["age_text"], len(ages)))
    else:
        out["summary"].append("Not enough post-time data to say how old ads are when you star them.")
    return out


def find() -> dict:
    """Reads the saved listings once (cached an hour). Never raises."""
    if time.time() - _cache["at"] < _TTL:
        return _cache["val"]
    val = summarize([])
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            conn.row_factory = sqlite3.Row
            cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
            if "starred_at" in cols:
                rows = [dict(r) for r in conn.execute(
                    "SELECT starred_at, posted_at, first_seen FROM seen "
                    "WHERE favorite = 1 AND starred_at IS NOT NULL AND starred_at != ''")]
                from zoneinfo import ZoneInfo
                from scrapers.timefmt import DEFAULT_TZ  # the container clock is UTC; hours should be the owner's
                val = summarize(rows, ZoneInfo(DEFAULT_TZ))
    except Exception:
        pass
    _cache.update(at=time.time(), val=val)
    return val


_cache: dict = {"at": 0.0, "val": summarize([])}
