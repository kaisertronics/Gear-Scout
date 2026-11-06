"""One shared pause for the background photo jobs on the free Gemini key (the
Serial plate reader and Gear Flip's picture analysis). When Gemini says it's
busy, both stop for a while, leaving the quota to the features you use directly."""
import re
from datetime import datetime, timedelta, timezone

PAUSE_FILE = "/data/gemini_pause"
PAUSE_HOURS = 3


def busy(error: Exception) -> bool:
    """Gemini saying try later, as opposed to a problem with one photo."""
    return bool(re.search(r"limit|overload|429|503|try again", str(error), re.I))


def paused() -> bool:
    try:
        return datetime.now(timezone.utc) < datetime.fromisoformat(open(PAUSE_FILE).read().strip())
    except (OSError, ValueError):
        return False


def pause() -> None:
    try:
        with open(PAUSE_FILE, "w") as f:
            f.write((datetime.now(timezone.utc) + timedelta(hours=PAUSE_HOURS)).isoformat())
    except OSError:
        pass
