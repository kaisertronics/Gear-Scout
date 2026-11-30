"""Typical ad life per starred model: "ads of this model last about N days".

Uses the saved first_seen and sold_at times of ads already marked sold, grouped
by model (the same model key the rest of Gear Scout uses). A model only gets a
line with 5 or more sold samples. One read-only query, remembered for 30
minutes; nothing is fetched online and nothing is sent.
"""
import logging
import time
from datetime import datetime, timezone
from statistics import median

logger = logging.getLogger(__name__)

MIN_SAMPLES = 5
MAX_DAYS = 180      # ignore absurd gaps (stale data)
_TTL = 30 * 60
_cache: dict = {"at": 0.0, "map": {}}


def _ts(v):
    try:
        dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def compute(rows) -> dict:
    """rows: (title, first_seen, sold_at) -> {model_key: (median_days, samples)}
    for models with MIN_SAMPLES+ sold ads."""
    from scrapers.enrich import model_key
    days: dict = {}
    for title, first, sold in rows:
        a, b = _ts(first), _ts(sold)
        if not a or not b:
            continue
        d = (b - a).total_seconds() / 86400
        if d < 0 or d > MAX_DAYS:
            continue
        k = model_key(title)
        if k and ":" in k:
            days.setdefault(k, []).append(d)
    return {k: (median(v), len(v)) for k, v in days.items() if len(v) >= MIN_SAMPLES}


def _load() -> dict:
    now = time.time()
    if now - _cache["at"] < _TTL:
        return _cache["map"]
    out: dict = {}
    try:
        from scrapers.store import _conn
        conn = _conn()
        try:
            rows = conn.execute(
                "SELECT title, first_seen, sold_at FROM seen "
                "WHERE sold = 1 AND sold_at IS NOT NULL AND first_seen IS NOT NULL").fetchall()
        finally:
            conn.close()
        out = compute([tuple(r) for r in rows])
    except Exception:
        logger.exception("Couldn't work out typical ad life")
    _cache["at"], _cache["map"] = now, out
    return out


def text_for(days: float, n: int) -> str:
    if days < 1:
        when = "under a day"
    else:
        d = max(1, round(days))
        when = "{} day{}".format(d, "" if d == 1 else "s")
    return "Ads of this model last about {} ({} sold ads)".format(when, n)


def build(view: list, stats=None) -> dict:
    """{term: note text} for a Telex view (dicts with "term"). Never raises.
    stats is for tests."""
    try:
        from scrapers.enrich import model_key
        stats = _load() if stats is None else stats
        if not stats:
            return {}
        out = {}
        for v in view:
            k = model_key(v.get("term"))
            if k and k in stats:
                out[v["term"]] = text_for(*stats[k])
        return out
    except Exception:
        return {}
