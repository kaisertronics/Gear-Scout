"""One shared pause for the background photo jobs on the free Gemini key (the
Serial plate reader and Gear Flip's picture analysis). When Gemini says it's
busy, both stop for a while, leaving the quota to the features you use directly."""
import fcntl
import json
import re
from datetime import datetime, timedelta, timezone

PAUSE_FILE = "/data/gemini_pause"
PAUSE_HOURS = 3
CALLS_FILE = "/data/gemini_calls.json"
FEATURES = {"scrapers.serial_plate": "Serial plate reader", "gearflip.source": "Gear Flip photos",
            "scrapers.deal_checks": "Deal checks"}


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


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def count(module: str) -> None:
    """One more Gemini request today, under the feature that asked. Never raises."""
    _add("calls", FEATURES.get(module, "Other"))


def count_model(model: str) -> None:
    """One more successful answer today from this model. Never raises."""
    _add("models", model.rsplit("/", 1)[-1])


def _add(group: str, name: str) -> None:
    try:
        with open(CALLS_FILE, "a+") as f:  # both containers write here
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                d = json.loads(f.read() or "{}")
            except ValueError:
                d = {}
            if d.get("day") != _today():
                d = {"day": _today()}
            d.setdefault(group, {})
            d[group][name] = d[group].get(name, 0) + 1
            f.seek(0)
            f.truncate()
            f.write(json.dumps(d))
    except OSError:
        pass


def calls_today() -> dict:
    """{"day", "total", "calls": [(feature, n)], "models": [(model, answers)]}, most used first. UTC day."""
    try:
        d = json.loads(open(CALLS_FILE).read())
    except (OSError, ValueError):
        d = {}
    today = d.get("day") == _today()
    calls, models = (d.get("calls", {}), d.get("models", {})) if today else ({}, {})
    return {"day": _today(), "total": sum(calls.values()), "calls": sorted(calls.items(), key=lambda x: -x[1]),
            "models": sorted(models.items(), key=lambda x: -x[1])}
