"""Page-safe background cache (same idea as nickname_learner.cached_report).

get(key, compute, secs, default) returns the last result at once and, when it is older than
`secs`, refreshes it in a daemon thread. The very first call (nothing computed yet) returns
`default`; the next page view has the real answer. Used by /health so slow, read-only reports
never make the page wait."""
import logging
import threading
import time

_lock = threading.Lock()
_state: dict = {}


def get(key, compute, secs, default=None):
    with _lock:
        st = _state.setdefault(key, {"at": 0.0, "busy": False, "data": default})
        due = (not st["busy"]) and (time.time() - st["at"] > secs)
        if due:
            st["busy"] = True
        data = st["data"]

    if due:
        def work():
            try:
                result = compute()
                with _lock:
                    st["data"] = result
            except Exception as e:
                # warning, not debug: a report that keeps failing just shows empty on the page, so the log is the only clue
                # (one short line, no traceback: it can repeat every few minutes)
                logging.getLogger(__name__).warning("bg_cache %s failed (keeping the last answer): %s: %s",
                                                    key, type(e).__name__, str(e)[:200])
            finally:
                with _lock:
                    st["at"] = time.time()
                    st["busy"] = False
        threading.Thread(target=work, daemon=True, name="bg-" + str(key)).start()
    return data


def filled(key) -> bool:
    """True once the background job for `key` has finished at least once (so an empty answer is real)."""
    with _lock:
        st = _state.get(key)
        return bool(st and st["at"])


_first_build = threading.RLock()


def refresh_if_stale(cache: dict, secs: float, rebuild) -> None:
    """For page lookups kept in `cache` (a dict with "at", which `rebuild` updates). The first
    use builds now. Later, an out-of-date answer keeps being used while ONE background thread
    rebuilds it, so a click never waits for it."""
    with _lock:
        first = not cache.get("at")
        # First use too builds in the background (the page shows no note meanwhile) so a cold
        # restart never makes a page wait on a full scan; callers start with an empty index.
        due = not cache.get("busy") and (first or time.time() - cache["at"] > secs)
        if due:
            cache["busy"] = True
    if not due:
        return

    def work():
        try:
            rebuild()
        except Exception:
            logging.getLogger(__name__).exception("background lookup refresh failed")
            cache["at"] = time.time()  # keep the old answer; try again next period
        finally:
            cache["busy"] = False
    threading.Thread(target=work, daemon=True, name="bg-lookup").start()


def wait_idle(timeout=60.0):
    """For tests and timing scripts: wait until no refresh is running."""
    end = time.time() + timeout
    while time.time() < end:
        with _lock:
            if not any(s["busy"] for s in _state.values()):
                return True
        time.sleep(0.2)
    return False
