import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.reverb_api import _to_listing, location_of

base = {"id": 1, "title": "Neve 1073", "price": {"display": "$1,000", "currency": "USD", "amount": "1000"}}

def mk(loc):
    d = dict(base)
    if loc is not ...:
        d["location"] = loc
    return d

assert _to_listing(mk({"display_location": "Seattle, WA", "country_code": "US"}), "Reverb").location == "Seattle, WA"
assert _to_listing(mk({"city": "Austin", "region": "TX", "country_code": "US"}), "Reverb").location == "Austin, TX"
assert _to_listing(mk({"city": "Austin", "state": "TX", "country_code": "us"}), "Reverb").location == "Austin, TX"
assert _to_listing(mk(...), "Reverb").location is None
assert _to_listing(mk({"display_location": "London, UK", "country_code": "GB"}), "Reverb").location is None
assert _to_listing(mk({"country_code": "US"}), "Reverb").location is None
for weird in ("Seattle", 5, [], None, {"country_code": None}):
    assert location_of({"location": weird}) is None
assert location_of(None) is None

# SQL clause
import scrapers.store as store
from scrapers import finder_rows
from datetime import datetime, timezone

tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "t.db")
store.DB_PATH = path if hasattr(store, "DB_PATH") else None
src = open(finder_rows.__file__).read()
assert "source_name LIKE 'Reverb%' AND COALESCE(location, '') != ''" in src

now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.execute("CREATE TABLE seen (url TEXT, source_name TEXT, location TEXT)")
rows = [("a", "Reverb", "Seattle, WA"), ("b", "Reverb", ""), ("c", "Reverb", None),
        ("d", "Craigslist x", None), ("e", "eBay", "Reno, NV")]
conn.executemany("INSERT INTO seen VALUES (?,?,?)", rows)
clause = ("(source_name LIKE 'FB %' OR source_name LIKE 'Facebook%' OR source_name LIKE 'Craigslist%'"
          " OR source_name LIKE 'OfferUp%' OR source_name LIKE 'Kijiji%' OR source_name LIKE 'seattle group%'"
          " OR (source_name LIKE 'Reverb%' AND COALESCE(location, '') != ''))")
got = sorted(r["url"] for r in conn.execute("SELECT url FROM seen WHERE " + clause))
assert got == ["a", "d"], got
print("ok")
