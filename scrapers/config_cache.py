"""config.yaml for read-only use, parsed once per change. The "still for sale?" checks made as
a page opens were re-reading the whole file for every ad, which slowed every click (Nov 29).
Callers must not change what they get back."""
import os
import threading

import yaml

PATH = "/config/config.yaml"
_Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # the fast reader when installed
_cache: dict = {}
_lock = threading.Lock()


def load(path: str = PATH) -> dict:
    """The settings as a dict ({} for an empty file). Raises OSError if the file can't be read."""
    st = os.stat(path)
    stamp = (st.st_mtime_ns, st.st_size)
    with _lock:
        got = _cache.get(path)
        if not got or got[0] != stamp:
            with open(path) as f:
                got = _cache[path] = (stamp, yaml.load(f, Loader=_Loader) or {})
        return got[1]
