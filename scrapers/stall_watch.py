"""When a page has been loading for 20 seconds or more, write down what every part of the
dashboard is doing at that moment (/data/logs/stalls.log), so a hang can be traced to its
cause instead of guessed at. Costs nothing while pages are quick. Records code locations
only: no page contents, addresses or settings."""
import gc
import logging
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

LOG = Path("/data/logs/stalls.log")
SLOW_SECONDS = 20
EVERY_SECONDS = 45        # at most one record per this long
MAX_BYTES = 2_000_000
FRAMES = 16
_active: dict = {}        # thread id -> (path, start)
_gc = {"total": 0.0, "t0": 0.0, "full": 0}


def begin(path: str) -> None:
    _active[threading.get_ident()] = (path, time.time())


def end() -> None:
    _active.pop(threading.get_ident(), None)


def _on_gc(phase, info):
    if phase == "start":
        _gc["t0"] = time.perf_counter()
    else:
        _gc["total"] += time.perf_counter() - _gc["t0"]
        if info.get("generation") == 2:
            _gc["full"] += 1


def snapshot(now: float, cpu_share: float) -> str:
    """The record as text: slow pages, then each thread's current place in the code."""
    names = {t.ident: t.name for t in threading.enumerate()}
    slow = ", ".join(f"{p} {now - t:.0f}s" for p, t in list(_active.values()))
    out = [f"=== {datetime.now():%Y-%m-%d %H:%M:%S} pages: {slow or 'none'} | cpu {cpu_share:.0%} | "
           f"memory cleanup {_gc['total']:.0f}s total, {_gc['full']} full | {len(names)} threads"]
    me = threading.get_ident()
    for ident, frame in sys._current_frames().items():
        if ident == me:
            continue
        chain = []
        while frame is not None and len(chain) < FRAMES:
            c = frame.f_code
            chain.append(f"{c.co_filename.replace('/usr/local/lib/python3.12/', '')}:{frame.f_lineno} {c.co_name}")
            frame = frame.f_back
        page = _active.get(ident)
        out.append(f"-- {names.get(ident, ident)}{' [' + page[0] + ']' if page else ''}")
        out += ["   " + line for line in chain]
    return "\n".join(out) + "\n"


def _watch() -> None:
    last_dump = 0.0
    wall, cpu = time.time(), time.process_time()
    while True:
        time.sleep(5)
        now = time.time()
        share = (time.process_time() - cpu) / max(now - wall, 0.001)
        wall, cpu = now, time.process_time()
        try:
            if now - last_dump < EVERY_SECONDS or not any(now - t >= SLOW_SECONDS for _p, t in list(_active.values())):
                continue
            last_dump = now
            LOG.parent.mkdir(parents=True, exist_ok=True)
            if LOG.exists() and LOG.stat().st_size > MAX_BYTES:
                LOG.replace(LOG.with_suffix(".log.1"))
            with LOG.open("a") as f:
                f.write(snapshot(now, share))
        except Exception:
            logging.getLogger(__name__).exception("stall record failed")


def start() -> None:
    gc.callbacks.append(_on_gc)
    threading.Thread(target=_watch, name="stall-watch", daemon=True).start()
