"""Favorites page: "Active seller: price changed 3 days ago" / "Quiet seller: price unchanged for 20 days".
Show-time only, from stored price history. Says nothing when the history is too thin to know."""
from datetime import datetime, timezone

WINDOW_DAYS = 14


def _ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _days(n):
    return "today" if n <= 0 else ("1 day ago" if n == 1 else f"{n} days ago")


def line(listing, history, now=None) -> str:
    """history: [(at, value), ...] oldest first. '' when unknown."""
    pts = []
    for a, v in history or []:
        t = _ts(a)
        if t is None or not v:
            continue
        pts.append((t, v))
    if not pts:
        return ""
    now = now or datetime.now(timezone.utc)
    last_change = pts[0][0]
    for i in range(1, len(pts)):
        if pts[i][1] != pts[i - 1][1]:
            last_change = pts[i][0]
    changed = last_change != pts[0][0] or any(
        pts[i][1] != pts[i - 1][1] for i in range(1, len(pts)))
    age = max(0, (now - last_change).days)
    if changed and age < WINDOW_DAYS:
        return f"Active seller: price changed {_days(age)}"
    if age >= WINDOW_DAYS and (not changed and (now - pts[0][0]).days >= WINDOW_DAYS or changed):
        return f"Quiet seller: price unchanged for {age} days"
    return ""


def sort_active_first(listings, lines) -> list:
    """Stable: listings whose line starts with 'Active seller' first, rest keep their order."""
    lines = lines or {}
    return sorted(listings or [], key=lambda l: 0 if str(
        lines.get(l.get("global_id"), "")).startswith("Active seller") else 1)


def lines_for(listings, history_by_id) -> dict:
    out = {}
    for l in listings or []:
        try:
            t = line(l, (history_by_id or {}).get(l.get("global_id")))
        except Exception:
            t = ""
        if t:
            out[l.get("global_id")] = t
    return out
