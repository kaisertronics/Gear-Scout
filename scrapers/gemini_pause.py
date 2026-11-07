"""One shared pause for the background jobs on the free Gemini key (Serial plate
reader, Gear Flip's picture analysis, the mislabeled check). The free tier allows
about 20 requests a day per model, reset at midnight Pacific. Out of quota: they
stop until then. Only overloaded: they stop for a short while. Either way the
features you use directly keep what's left."""
import fcntl
import json
import re
from datetime import datetime, timedelta, timezone

PAUSE_FILE = "/data/gemini_pause"
OVERLOAD_MINUTES = 15
CALLS_FILE = "/data/gemini_calls.json"
FEATURES = {"scrapers.serial_plate": "Serial plate reader", "gearflip.source": "Gear Flip photos",
            "scrapers.deal_checks": "Deal checks", "scrapers.mislabeled": "Mislabeled check"}
# The day's requests for background jobs. Gear Flip photos always get their reserve; the
# other background jobs share the rest. What you ask for directly is never held back.
DAILY_BUDGET = 60
PHOTO_RESERVE = 15
PHOTOS = "Gear Flip photos"
SHARED = ("Serial plate reader", "Deal checks", "Mislabeled check")


def busy(error: Exception) -> bool:
    """Gemini saying try later, as opposed to a problem with one photo."""
    return bool(re.search(r"limit|overload|429|503|try again", str(error), re.I))


def paused() -> bool:
    try:
        return datetime.now(timezone.utc) < datetime.fromisoformat(open(PAUSE_FILE).read().strip())
    except (OSError, ValueError):
        return False


_failure = {"quota": False}


def note_failure(quota: bool) -> None:
    """The last failed call: out of daily quota (True) or only overloaded (False)."""
    _failure["quota"] = quota


def _pause_until(now: datetime) -> datetime:
    if not _failure["quota"]:
        return now + timedelta(minutes=OVERLOAD_MINUTES)
    from zoneinfo import ZoneInfo
    pacific = now.astimezone(ZoneInfo("America/Los_Angeles"))
    return (pacific + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)


def pause() -> None:
    try:
        with open(PAUSE_FILE, "w") as f:
            f.write(_pause_until(datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat())
    except OSError:
        pass


def _today() -> str:
    """Google's free quota resets at midnight Pacific, so the counters do too."""
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()


def _read() -> dict:
    try:
        d = json.loads(open(CALLS_FILE).read())
    except (OSError, ValueError):
        return {}
    return d if d.get("day") == _today() and d.get("pacific") else {}


def allowed(module: str) -> bool:
    """False once a background feature has used its share of today's requests."""
    name = FEATURES.get(module)
    if name not in SHARED and name != PHOTOS:
        return True
    calls = _read().get("calls", {})
    shared, photos = sum(calls.get(n, 0) for n in SHARED), calls.get(PHOTOS, 0)
    if name == PHOTOS:
        return photos < PHOTO_RESERVE or shared + photos < DAILY_BUDGET
    return shared < DAILY_BUDGET - PHOTO_RESERVE and shared + photos < DAILY_BUDGET


def model_out(model: str) -> None:
    """This model is finished for today: out of quota, or no longer exists."""
    _add("out", model)


def models_out() -> set:
    return set(_read().get("out", {}))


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
            if d.get("day") != _today() or not d.get("pacific"):  # files from before Pacific days start over
                d = {"day": _today(), "pacific": True}
            d.setdefault(group, {})
            d[group][name] = d[group].get(name, 0) + 1
            f.seek(0)
            f.truncate()
            f.write(json.dumps(d))
    except OSError:
        pass


def calls_today() -> dict:
    """{"day", "total", "calls": [(feature, n)], "models": [(model, answers)]}, most used first. Pacific day."""
    d = _read()
    calls, models = d.get("calls", {}), d.get("models", {})
    return {"day": _today(), "total": sum(calls.values()), "calls": sorted(calls.items(), key=lambda x: -x[1]),
            "models": sorted(models.items(), key=lambda x: -x[1]),
            "out": sorted(m.rsplit("/", 1)[-1] for m in d.get("out", {})),
            "photos": calls.get(PHOTOS, 0), "photo_reserve": PHOTO_RESERVE,
            "shared": sum(calls.get(n, 0) for n in SHARED), "shared_cap": DAILY_BUDGET - PHOTO_RESERVE}
