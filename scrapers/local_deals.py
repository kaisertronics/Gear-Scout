"""Local section on Home: live, in-budget ads close enough to drive to. Reads
the listings table, so the dashboard calls it only through its cached finder.
An ad with no town can't be placed, so it isn't shown. Read-only."""
from typing import Optional

DAYS = 14               # fresh ads only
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
    return {"zip": str(cfg.get("local_zip") or DEFAULT_ZIP), "radius": radius}


def pick(rows: list, home: Optional[tuple], radius: int, coords, dist, cost) -> list:
    """Pure. Keeps the order of rows; one ad per link."""
    out, seen = [], set()
    for r in rows:
        url, there, total = r.get("url"), coords(r.get("location")), cost(r)
        if not url or url in seen or not home or not there or total is None:
            continue
        if MIN_PRICE <= total <= MAX_PRICE and dist(home, there) <= radius:
            seen.add(url)
            out.append(r)
    return out


def find(cfg: dict) -> list:
    """Newest first. One windowed read of the local-site ads."""
    from scrapers import finder_rows
    from scrapers.geo import miles_between, place_coords, zip_coords
    a = area(cfg)
    rows = finder_rows.clean(finder_rows.recent_rows(DAYS, [], priced=True, local_only=True, limit=8000), cfg)
    return pick(rows, zip_coords(a["zip"]), a["radius"], place_coords, miles_between, finder_rows.total_cost)
