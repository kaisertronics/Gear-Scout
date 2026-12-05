"""Best time to message a seller: from the offers you logged, finds the time of day
when sellers answered quickest. Reads stored offers only (nothing is sent or fetched).
Only speaks up once there are MIN_REPLIES answers with usable timing."""
import statistics
from datetime import datetime, timezone
from typing import Optional

MIN_REPLIES = 8
MIN_IN_WINDOW = 3     # answers needed inside a window before it can win
WINDOW_HOURS = 3
MAX_DELAY_H = 24 * 7  # a "reply" logged weeks later says nothing about speed


def _parse(v) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _hour_label(h: int) -> str:
    h %= 24
    return f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"


def _window_label(start: int) -> str:
    a, b = _hour_label(start), _hour_label(start + WINDOW_HOURS)
    if a[-2:] == b[-2:]:
        a = a[:-3]
    return f"{a}-{b}"


def best_reply_time(items: list[dict], tz=None) -> Optional[dict]:
    """Returns {"label", "n"} or None. Only offers with a logged reply time count; the
    quickest 3-hour stretch (by when the offer was sent, in local time) wins."""
    if tz is None:  # the container runs on UTC; the owner reads Los Angeles time
        from scrapers.peak_hours import TZ as tz
    samples = []  # (hour offer was sent, hours until reply)
    for o in items or []:
        if not isinstance(o, dict) or not o.get("replied_at"):
            continue
        sent, replied = _parse(o.get("at")), _parse(o.get("replied_at"))
        if not sent or not replied:
            continue
        delay = (replied - sent).total_seconds() / 3600
        if delay < 0 or delay > MAX_DELAY_H:
            continue
        samples.append((sent.astimezone(tz).hour, delay))
    if len(samples) < MIN_REPLIES:
        return None
    best = None
    for start in range(24):
        hrs = {(start + i) % 24 for i in range(WINDOW_HOURS)}
        delays = [d for h, d in samples if h in hrs]
        if len(delays) < MIN_IN_WINDOW:
            continue
        key = (statistics.median(delays), -len(delays), start)
        if best is None or key < best[0]:
            best = (key, start)
    if best is None:
        return None
    return {"label": _window_label(best[1]), "n": len(samples)}
