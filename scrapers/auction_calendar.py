"""Calendar feed (iCalendar) of when starred auctions end.

Pure and read-only: takes saved listings, returns text. Sends nothing.
"""
import re
import time
from datetime import datetime, timezone
from typing import Optional

END_RE = re.compile(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})")


def _esc(text) -> str:
    """Escape text per RFC 5545 (backslash, semicolon, comma, newlines)."""
    s = str(text or "")
    s = s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return s.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")


def _stamp(ts) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _end_ts(description) -> Optional[int]:
    """Epoch of the auction end, or None. Uses the dashboard's own parser."""
    if not END_RE.search(description or ""):
        return None
    from dashboard import auction_countdown  # late import: dashboard imports this module's caller
    return _countdown(auction_countdown, description)


def _countdown(fn, description):
    c = fn(description)
    if not c or c.get("label") == "ended":
        return None
    return c.get("ts")


def build_ics(listings, now=None, countdown=None) -> str:
    """One VEVENT per listing with a future auction end time.

    countdown: optional function(description)->{"ts","label"} (defaults to the
    dashboard's auction_countdown); lets tests run without importing Flask.
    """
    now = int(now if now is not None else time.time())
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Gear Scout//Auction ends//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Gear Scout auctions",
    ]
    for l in listings or []:
        desc = l.get("description")
        if countdown is not None:
            ts = _countdown(countdown, desc)
        else:
            ts = _end_ts(desc)
        if not ts or ts <= now:
            continue
        title = l.get("title") or "Auction"
        uid = f"{l.get('global_id') or l.get('url') or ts}@gearscout"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{_esc(uid)}",
            f"DTSTAMP:{_stamp(now)}",
            f"DTSTART:{_stamp(ts)}",
            f"DTEND:{_stamp(ts + 30 * 60)}",
            f"SUMMARY:{_esc('Auction ends: ' + title)}",
        ]
        if l.get("url"):
            lines.append(f"URL:{l['url']}")
            lines.append(f"DESCRIPTION:{_esc(l['url'])}")
        lines += [
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "DESCRIPTION:Auction ends in 15 minutes",
            "TRIGGER:-PT15M",
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
