"""Suggested driving order for the printable trip sheet (pure, show-time only).

plan(rows) -> {"stops": [...], "total_miles", "hours", "gas", "rough": True} or None.
Rows are the trip-sheet rows: "place" (town), optional "miles" (one-way miles from home,
from scrapers.meetup_bands) and "band" (its label). Towns go nearest first. When a town's
miles are missing its band decides the order (a guessed distance is used for the totals).
No network, no writes. All numbers are rough on purpose."""
from scrapers.drive_or_ship import RATE_PER_MILE  # gas: $0.20 per mile, round trip

AVG_MPH = 40  # rough average speed for local roads and highways mixed
# Guessed one-way miles for a band label when the real distance is unknown (middle of the band).
BAND_GUESS = {"Under 15 miles": 8, "15 to 40 miles": 28, "40 to 100 miles": 70,
              "Farther than 100 miles": 120}
_BAND_RANK = {"Under 15 miles": 0, "15 to 40 miles": 1, "40 to 100 miles": 2,
              "Farther than 100 miles": 3}


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        return None
    return float(v)


def plan(rows, mph: float = AVG_MPH, rate: float = RATE_PER_MILE):
    towns = {}
    for r in rows or []:
        place = str((r or {}).get("place") or "").strip()
        if not place:
            continue
        t = towns.setdefault(place.lower(), {"town": place, "ads": 0, "miles": None, "band": None})
        t["ads"] += 1
        m = _num(r.get("miles"))
        if m is not None and (t["miles"] is None or m < t["miles"]):
            t["miles"] = m
        if t["band"] is None and r.get("band") in _BAND_RANK:
            t["band"] = r.get("band")
    if not towns:
        return None
    stops = []
    for t in towns.values():
        guess = t["miles"] is None
        one_way = t["miles"] if not guess else BAND_GUESS.get(t["band"])
        stops.append(dict(t, one_way=one_way, guessed=guess and one_way is not None))

    def key(s):
        # known distance first (nearest to farthest); unknown ones follow in band order
        if not s["guessed"] and s["one_way"] is not None:
            return (0, s["one_way"], s["town"].lower())
        return (1, _BAND_RANK.get(s["band"], 9), s["town"].lower())
    # when every town lacks a real distance, band order alone decides (key group 1)
    stops.sort(key=key)
    for i, s in enumerate(stops, 1):
        s["order"] = i
    known = [s["one_way"] for s in stops if s["one_way"] is not None]
    total = 2 * max(known) if known else None  # out to the farthest town and back
    hours = (total / mph) if total is not None and mph else None
    gas = (total * rate) if total is not None else None
    return {"stops": stops, "total_miles": total, "hours": hours, "gas": gas, "rough": True,
            "mph": mph, "rate": rate}
