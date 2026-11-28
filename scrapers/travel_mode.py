"""Travel mode for Local: "I'm in <ZIP> until <date>". Kept in its own small file
(/data/travel.json) so settings and config.yaml are never touched. Once the
date has passed it quietly stops applying."""
import json
import os
import re
from datetime import date, datetime
from typing import Optional

PATH = "/data/travel.json"


def _path(path: Optional[str] = None) -> str:
    return path or os.environ.get("GEARSCOUT_TRAVEL_FILE") or PATH


def valid_zip(z) -> Optional[str]:
    z = str(z or "").strip()
    return z if re.fullmatch(r"\d{5}", z) else None


def valid_date(s) -> Optional[date]:
    try:
        return datetime.strptime(str(s or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def get(path: Optional[str] = None, today: Optional[date] = None) -> Optional[dict]:
    """{"zip","until"} while travel mode is on, else None (missing, bad or expired)."""
    try:
        with open(_path(path), encoding="utf-8") as f:
            d = json.load(f)
        z, until = valid_zip(d.get("zip")), valid_date(d.get("until"))
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    if not z or not until or until < (today or date.today()):
        return None
    return {"zip": z, "until": until.isoformat()}


def set(zip_code, until: str, path: Optional[str] = None, today: Optional[date] = None) -> bool:  # noqa: A001
    """Save the trip. False (nothing written) if the ZIP or date is bad or already past."""
    z, until_d = valid_zip(zip_code), valid_date(until)
    if not z or not until_d or until_d < (today or date.today()):
        return False
    p = _path(path)
    try:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"zip": z, "until": until_d.isoformat()}, f)
        os.replace(tmp, p)
    except OSError:
        return False
    return True


def clear(path: Optional[str] = None) -> None:
    try:
        os.remove(_path(path))
    except OSError:
        pass
