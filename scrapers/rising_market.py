"""
Rising-market watch (show-time only): starred models whose typical asking
price ROSE 15%+ over the last 30 days. Mirror of falling_market.py and uses
its exact same data rules (dated ads in the `seen` table, MIN_N ads per side,
same windows), so the two lists always agree. Reads only; sends nothing.
"""
from scrapers import falling_market as fm

RISE_PCT = fm.DROP_PCT

_cache = {"at": 0.0, "rows": [], "busy": False}
CACHE_SECS = fm.CACHE_SECS


def cached_rising(db_path):
    """Page-safe version: returns the last result at once and refreshes it in a
    background thread."""
    import threading
    import time

    def work():
        try:
            _cache["rows"] = rising_models(db_path)
            _cache["at"] = time.time()
        except Exception:
            _cache["at"] = time.time()
        finally:
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]


def rising_models(db, now=None, min_rise=RISE_PCT):
    """db: a sqlite3 connection or a path. Returns a list of dicts
    {model, old, new, rise_pct, old_n, new_n}, biggest rise first."""
    # falling_models() with a hugely negative threshold returns every starred
    # model that has enough ads on both sides, with drop_pct negative for rises.
    out = []
    for r in fm.falling_models(db, now=now, min_drop=-10 ** 9):
        old_v, new_v = r["old"], r["new"]
        if old_v <= 0:
            continue
        pct = (new_v - old_v) / old_v * 100
        if pct >= min_rise:
            out.append({"model": r["model"], "old": old_v, "new": new_v,
                        "rise_pct": round(pct), "old_n": r["old_n"], "new_n": r["new_n"]})
    out.sort(key=lambda d: -d["rise_pct"])
    return out
