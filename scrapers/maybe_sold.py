"""'May be sold' tag for cards whose ad has probably vanished from its source (tag only, show-time).

Uses only the saved last_seen times: no network calls, nothing sent, hidden or deleted.
Each scrape stamps last_seen on every ad it still finds. If a source was scraped
recently but this ad was not stamped for many hours, the ad has probably been
taken down or sold. Per-source newest scrape time is cached for 5 minutes.
"""
import threading
import time
from datetime import datetime, timedelta, timezone

BEHIND_HOURS = 6      # card must be this far behind its source's newest scrape
MIN_ROWS_24H = 20     # only trust sources that were actively scraped in the last day
_cache: dict = {"at": 0.0, "map": {}}


def _parse(ts):
    try:
        t = datetime.fromisoformat(str(ts))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def is_maybe_sold(l, newest_by_source):
    """True when the card's last_seen is >BEHIND_HOURS behind its source's newest scrape.
    newest_by_source = {source_name: datetime of newest last_seen} (only trusted sources)."""
    try:
        if l.get("sold") or l.get("pending") or l.get("favorite"):
            return False
        # Latest sign of life: a scrape OR the sold-check seeing the ad still listed.
        signs = [t for t in (_parse(l.get("last_seen")) if l.get("last_seen") else None,
                             _parse(l.get("confirmed_live_at")) if l.get("confirmed_live_at") else None) if t]
        seen = max(signs) if signs else None
        newest = (newest_by_source or {}).get(l.get("source_name"))
        if seen is None or newest is None:
            return False
        return newest - seen > timedelta(hours=BEHIND_HOURS)
    except Exception:
        return False


def _load_map():
    age = time.time() - _cache["at"]
    if _cache["at"] and age < 300:
        return _cache["map"]
    if _cache["at"]:
        # The scan over the whole listings table takes ~2.5 s. A copy exists, so show it at once and
        # refresh in the background; the answer only moves when a scrape lands, so a few minutes old is fine.
        if not _cache.get("busy"):
            _cache["busy"] = True

            def _work():
                try:
                    _scan()
                except Exception:
                    pass
                finally:
                    _cache["busy"] = False
            threading.Thread(target=_work, name="maybe-sold-map", daemon=True).start()
        return _cache["map"]
    return _scan()


def _scan():
    from scrapers.store import _conn
    day_ago = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    out: dict = {}
    with _conn() as conn:
        found = conn.execute(
            "SELECT source_name, MAX(last_seen), SUM(last_seen >= ?) FROM seen"
            " WHERE last_seen IS NOT NULL AND source_name IS NOT NULL GROUP BY source_name", (day_ago,)).fetchall()
    for name, newest, n24 in found:
        t = _parse(newest)
        if t and (n24 or 0) >= MIN_ROWS_24H:
            out[name] = t
    _cache.update(at=time.time(), map=out)
    return out


def maybe_sold(l):
    """True for a listing dict that should get the tag."""
    try:
        if l.get("sold") or l.get("pending") or l.get("favorite") or not l.get("last_seen"):
            return False
        return is_maybe_sold(l, _load_map())
    except Exception:
        return False
