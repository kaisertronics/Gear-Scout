"""Keeps the Starred ads (/favorites) page ready so a cache miss never makes you wait (item 616).

What was slow: on a cold start the page's "Ads you may like" step (sweet_spot.panel) asks
freshness.keep about ~500 recent ads, and that first reads the whole 120-day `seen` table to
find relists (freshness._first_seen_by_sig, ~80-160 s on a big copy). That index lasts 15 minutes,
so whoever opened the page next after it expired paid for the scan.

This module (show-time only, reads only, sends nothing, freshness rules untouched):
  prime_first_seen()  rebuilds that index in the background BEFORE it expires.
  warm(render, store) primes, then builds the page and hands it to `store`.
  kick(...)           starts warm() in a daemon thread via bg_cache (never two at once).
  scrape_marker()/changed()  tell when a scrape finished, so the page is rebuilt right after."""
import logging
import time
from pathlib import Path

from scrapers import bg_cache

KEY = "favorites-warm"
MARKERS = ("/data/last_sweep.json", "/data/last_run.json", "/data/manual_scrape_finished")
REFRESH_AFTER = 600  # seconds; the index itself is valid for 900


def prime_first_seen(max_age: float = REFRESH_AFTER) -> bool:
    """Refresh freshness' relist index when it is older than max_age. Returns True if it ran."""
    from scrapers import freshness as FR
    age = time.time() - FR._relists["at"]
    if age < max_age:
        return False
    with FR._lock:
        FR._relists["at"] = 0.0  # make the next call rebuild instead of reusing
    FR._first_seen_by_sig()
    return True


def warm(render, store) -> bool:
    """Prime, build the page with render(), give the HTML to store(html). Never raises."""
    t0 = time.time()
    try:
        prime_first_seen()
        try:  # the slow scan behind the "lowest seen" notes (it was ~80 s of a cold build)
            from scrapers import starred_lowest as SL
            SL.rows_cached(max_age=240)
        except Exception:
            logging.exception("favorites warm: lowest-seen rows")
        store(render())
        logging.info("Cache warm-up: favorites ready in %.1f s", time.time() - t0)
        return True
    except Exception:
        logging.exception("Cache warm-up: favorites failed")
        return False


def kick(render, store, secs: float = 60.0):
    """Start warm() in the background unless one ran in the last `secs`. Returns at once."""
    return bg_cache.get(KEY, lambda: warm(render, store), secs, False)


def scrape_marker(paths=MARKERS) -> float:
    """Newest change time of the files a finished scrape/sweep writes (0 when none exist)."""
    best = 0.0
    for p in paths:
        try:
            best = max(best, Path(p).stat().st_mtime)
        except OSError:
            pass
    return best


def watch(render, store, interval: float = 60.0, paths=MARKERS, stop=lambda: False, sleep=time.sleep) -> None:
    """Loop for a daemon thread: warm once at start, then again whenever a scrape finishes."""
    seen = None
    while not stop():
        try:
            now = scrape_marker(paths)
            if seen is None or now > seen:
                seen = now
                warm(render, store)
        except Exception:
            logging.exception("favorites watch")
        sleep(interval)
