"""Saves a slow-to-build result (market values, scarcity, shopping list, price index) to /data
so a restart reloads it instead of recomputing it while the site is trying to start."""
import logging
import os
import pickle
import tempfile
import time
from pathlib import Path
from typing import Any, Optional, Tuple

DIR = Path(os.environ.get("GEARSCOUT_CACHE_DIR", "/data/cache"))
logger = logging.getLogger(__name__)


def load(name: str, max_age: float = 6 * 3600) -> Optional[Tuple[Any, float]]:
    """(saved object, when it was saved) or None if missing, too old or unreadable."""
    path = DIR / f"{name}.pkl"
    try:
        saved = path.stat().st_mtime
        if time.time() - saved > max_age:
            return None
        with open(path, "rb") as f:
            return pickle.load(f), saved
    except Exception:
        return None


def save(name: str, obj: Any) -> None:
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=DIR, delete=False, suffix=".tmp") as f:
            pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(f.name, DIR / f"{name}.pkl")
    except Exception:
        logger.debug("couldn't save %s cache", name, exc_info=True)
