"""Local section on Home: fresh, in-budget ads close enough to drive to. Reads
the listings table, so the dashboard calls it only through its cached finder.
An ad with no town can't be placed, so it isn't shown. The only thing written
is the list of ads the sold check should look at first."""
from datetime import datetime, timedelta, timezone
from typing import Optional

DAYS = 3                # by the seller's post date when we have one
LIVE_HOURS = 24         # still for sale: seen or checked this recently
SHOWN_FILE = "/data/shown_local.txt"
MIN_PRICE = 100         # below this it's mostly cables and small accessories
MAX_PRICE = 2000        # top of the owner's usual budget
DEFAULT_ZIP = "98026"
DEFAULT_RADIUS = 25


def area(cfg: dict) -> dict:
    """The ZIP and radius in use (Settings > Your location)."""
    try:
        radius = int(cfg.get("local_radius_miles") or DEFAULT_RADIUS)
    except (TypeError, ValueError):
        radius = DEFAULT_RADIUS
    zip_code = str(cfg.get("local_zip") or DEFAULT_ZIP)
    try:
        from scrapers import travel_mode
        trip = travel_mode.get()
        if trip:  # "I'm away until <date>": same radius, different centre
            zip_code = trip["zip"]
    except Exception:
        pass
    return {"zip": zip_code, "radius": radius}


def _when(value) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def posted(r: dict) -> Optional[datetime]:
    """The seller's post date, or first seen when the site doesn't give one."""
    return _when(r.get("posted_at")) or _when(r.get("first_seen"))


def confirmed(r: dict, now: Optional[datetime] = None) -> bool:
    """Seen in a search or checked by the sold check in the last LIVE_HOURS."""
    cut = (now or datetime.now(timezone.utc)) - timedelta(hours=LIVE_HOURS)
    return any(d and d >= cut for d in map(_when, (r.get("first_seen"), r.get("last_seen"), r.get("confirmed_live_at"))))


def pick(rows: list, home: Optional[tuple], radius: int, coords, dist, cost, now: Optional[datetime] = None) -> list:
    """Pure. Newest post first; one ad per link."""
    cut = (now or datetime.now(timezone.utc)) - timedelta(days=DAYS)
    out, seen = [], set()
    for r in rows:
        url, there, total = r.get("url"), coords(r.get("location")), cost(r)
        when = posted(r)
        if not url or url in seen or not home or not there or total is None or not when or when < cut:
            continue
        if MIN_PRICE <= total <= MAX_PRICE and dist(home, there) <= radius:
            seen.add(url)
            out.append(r)
    return sorted(out, key=posted, reverse=True)


def find(cfg: dict) -> list:
    """Fresh nearby ads, one windowed read. confirmed() decides which are shown,
    and all of them go to the sold check so unconfirmed ones get a look."""
    from scrapers import finder_rows
    from scrapers.geo import miles_between, place_coords, zip_coords
    a = area(cfg)
    rows = finder_rows.clean(finder_rows.recent_rows(DAYS, [], priced=True, local_only=True, limit=8000), cfg)
    found = pick(rows, zip_coords(a["zip"]), a["radius"], place_coords, miles_between, finder_rows.total_cost)
    try:  # show-time only: cheap non-studio mixers are not what the owner hunts
        from scrapers.cheap_mixer import keep_rows
        found = keep_rows(found, finder_rows.total_cost)
    except Exception:
        pass
    try:
        with open(SHOWN_FILE, "w") as f:
            f.write("\n".join(r["url"] for r in found))
    except OSError:
        pass
    return found
