"""Nightly copy of the database (build_queue 492).

Makes one safe copy a day of /data/seen_listings.db into /data/backups and
keeps the newest 14. Uses SQLite's own backup call, so the copy is consistent
even while Gear Scout is running. Never raises.
"""
import json
import logging
import os
import re
import sqlite3
from datetime import datetime

log = logging.getLogger(__name__)

_NAME_RE = re.compile(r"^seen_listings-\d{4}-\d{2}-\d{2}\.db$")
_INFO = "last_backup.json"


def _prune(dest_dir, keep):
    names = sorted(n for n in os.listdir(dest_dir) if _NAME_RE.match(n))
    for n in names[:-keep] if keep > 0 else names:
        try:
            os.remove(os.path.join(dest_dir, n))
        except OSError:
            log.exception("nightly backup: could not remove %s", n)


def run_backup(db_path="/data/seen_listings.db", dest_dir="/data/backups", keep=14):
    """Copy the database once per day. Returns the copy's path, or None."""
    try:
        os.makedirs(dest_dir, exist_ok=True)
        final = os.path.join(dest_dir, "seen_listings-%s.db" % datetime.now().strftime("%Y-%m-%d"))
        if os.path.exists(final):
            return final
        tmp = final + ".tmp"
        if os.path.exists(tmp):
            os.remove(tmp)
        src = sqlite3.connect(db_path, timeout=60)
        dst = sqlite3.connect(tmp)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        os.replace(tmp, final)
        info = {
            "finished": datetime.now().isoformat(timespec="seconds"),
            "file": os.path.basename(final),
            "size_bytes": os.path.getsize(final),
        }
        info_tmp = os.path.join(dest_dir, _INFO + ".tmp")
        with open(info_tmp, "w") as f:
            json.dump(info, f)
        os.replace(info_tmp, os.path.join(dest_dir, _INFO))
        _prune(dest_dir, keep)
        log.info("nightly backup: wrote %s (%d bytes)", final, info["size_bytes"])
        return final
    except Exception:
        log.exception("nightly backup failed")
        return None


def last_backup_info(dest_dir="/data/backups"):
    """The small json from the last copy, or None."""
    try:
        with open(os.path.join(dest_dir, _INFO)) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except Exception:
        return None
