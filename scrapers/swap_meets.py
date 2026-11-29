"""Swap meets and studio sales near home, from a small list the owner edits.

Reads /data/swap_meets.json (a list of {"name","date","city","zip","url","note"}).
Saved data only: no network, sends nothing. Missing or bad file means no entries.
"""
import json
import logging
import os
from datetime import date, datetime

from scrapers import geo

FILE = "/data/swap_meets.json"


def _load(path=None):
    path = path or FILE
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        logging.exception("swap_meets: could not read %s", path)
        return []
    return data if isinstance(data, list) else []


def upcoming(cfg, today=None, radius=150, entries=None, path=None):
    """Entries dated today or later within `radius` miles of home, soonest first."""
    if entries is None:
        entries = _load(path)
    today = today or date.today()
    if isinstance(today, datetime):
        today = today.date()
    home = geo.zip_coords((cfg or {}).get("home_zip"))
    if not home:
        return []
    out = []
    for e in entries or []:
        try:
            if not isinstance(e, dict) or not e.get("name"):
                continue
            d = datetime.strptime(str(e.get("date")), "%Y-%m-%d").date()
            if d < today:
                continue
            pt = geo.zip_coords(e.get("zip"))
            if not pt:
                continue
            miles = int(round(geo.miles_between(home, pt)))
            if miles > radius:
                continue
            out.append(dict(e, miles=miles, _d=d))
        except Exception:
            continue
    out.sort(key=lambda x: (x["_d"], x["miles"]))
    for x in out:
        x["date_label"] = x["_d"].strftime("%a %b ") + str(x["_d"].day)
        x["days_away"] = (x.pop("_d") - today).days
    return out
