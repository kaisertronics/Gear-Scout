"""Keeps a copy of each container's log in the /data volume, so a restart (every
deploy recreates the container) doesn't wipe what happened. /data/logs/<name>.log,
rotated at 5 MB, 3 old copies kept. Web request lines are left out of the file."""
import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = "/data/logs"


class _NoRequests(logging.Filter):
    def filter(self, record):
        return not record.name.startswith("werkzeug")


def setup(name: str) -> None:
    root = logging.getLogger()
    if any(getattr(h, "_gear_scout_file", False) for h in root.handlers):
        return
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        h = RotatingFileHandler(os.path.join(LOG_DIR, f"{name}.log"), maxBytes=5 * 1024 * 1024, backupCount=3)
    except OSError:
        return
    h._gear_scout_file = True
    h.setLevel(logging.INFO)
    h.addFilter(_NoRequests())
    h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S"))
    root.addHandler(h)
    if root.level > logging.INFO or root.level == logging.NOTSET:
        root.setLevel(logging.INFO)
