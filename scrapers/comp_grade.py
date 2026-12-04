"""Comp trust grade: A / B / C for how much to trust the used value behind a
"% under" badge. Uses only what is already stored in market_prices (samples,
spread, fetched_at). Show-time only; no network."""
import time
from datetime import datetime, timezone

OLD_DAYS = 10     # CACHE_DAYS is 14, so past this the value is getting stale
WIDE = 2.0        # p75/p25 spread; market.py calls over 2.5 "mixed"
_TTL = 600
_cache = {"at": 0.0, "rows": {}}


def grade(samples, spread_ratio, age_days) -> str:
    """Count weak points: few samples, wide spread, old. 0 -> A, 1 -> B, 2+ -> C.
    Missing data counts as a weak point except where noted."""
    weak = 0
    try:
        if samples is None or samples < 3:
            weak += 1
        if samples is not None and samples < 2:
            weak += 1
    except TypeError:
        weak += 1
    try:
        if spread_ratio is not None and spread_ratio > WIDE:
            weak += 1
        if spread_ratio is not None and spread_ratio > 2.5:
            weak += 1
    except TypeError:
        pass
    try:
        if age_days is not None and age_days > OLD_DAYS:
            weak += 1
    except TypeError:
        pass
    return "A" if weak == 0 else ("B" if weak == 1 else "C")


def reasons(samples, spread_ratio, age_days) -> str:
    out = []
    if samples is not None and samples < 3:
        out.append("only %d comparable ad%s" % (samples, "" if samples == 1 else "s"))
    if spread_ratio is not None and spread_ratio > WIDE:
        out.append("the prices behind it vary a lot")
    if age_days is not None and age_days > OLD_DAYS:
        out.append("the price check is %d days old" % age_days)
    return "Weak comparison: " + ", ".join(out) + "." if out else ""


def _rows():
    now = time.time()
    if now - _cache["at"] < _TTL and _cache["rows"]:
        return _cache["rows"]
    rows = {}
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            for key, samples, spread, at in conn.execute(
                    "SELECT model_key, samples, spread, fetched_at FROM market_prices WHERE typical IS NOT NULL"):
                rows[key] = (samples, spread, at)
    except Exception:
        rows = _cache["rows"]
    _cache.update(at=now, rows=rows)
    return rows


def _age_days(at):
    try:
        d = datetime.fromisoformat(at)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - d).days)
    except Exception:
        return None


def weak_note(title):
    """Tooltip text when the stored comp for this title grades C, else ''. Fails safe."""
    try:
        from scrapers.enrich import value_key
        key = value_key(title)
        row = _rows().get(key) if key else None
        if not row:
            return ""
        samples, spread, at = row
        age = _age_days(at)
        if samples is None and spread is None and age is None:
            return ""
        if grade(samples, spread, age) != "C":
            return ""
        return reasons(samples, spread, age)
    except Exception:
        return ""


def value_check(title):
    """('solid'|'thin'|'guess', tooltip) from how many saved comps back this model's used value,
    or None when the data is not loaded. Reads the cached market_prices rows only. Fails safe."""
    try:
        from scrapers.enrich import value_key
        key = value_key(title)
        row = _rows().get(key) if key else None
        if not row or row[0] is None:
            return None
        n = int(row[0])
        word = "solid" if n >= 8 else ("thin" if n >= 3 else "guess")
        return word, "Used value is based on %d saved comparable ad%s" % (n, "" if n == 1 else "s")
    except Exception:
        return None
