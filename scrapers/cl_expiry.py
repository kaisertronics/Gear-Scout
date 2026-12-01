"""Craigslist ads vanish after about 7 days. For a Craigslist ad that is 3-7
days old, say roughly how long is left. Tag only; fails open (None)."""
from datetime import datetime, timezone

LIFETIME = 7
MIN_AGE = 3


def _age(l):
    a = l.get("age_days")
    if a is not None:
        return float(a)
    for field in ("posted_at", "first_seen"):
        try:
            d = datetime.fromisoformat(l.get(field) or "")
        except (TypeError, ValueError):
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - d).total_seconds() / 86400)
    return None


def expiry_note(listing):
    try:
        if not (listing.get("source_name") or "").lower().startswith("craigslist"):
            return None
        age = _age(listing)
        if age is None or age < MIN_AGE or age > LIFETIME:
            return None
        n = max(1, LIFETIME - int(age))
        if n <= 1:
            return "likely expires today" if age >= LIFETIME else "likely expires tomorrow"
        return "likely expires in %d days" % n
    except Exception:
        return None
