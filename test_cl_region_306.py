"""Item 306: Craigslist region is stored on new ads and used by the Health region table."""
import os
import sys
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

tmp = tempfile.mkdtemp()
from scrapers import store
from pathlib import Path
store.DB_PATH = Path(tmp) / "t.db"
store._schema_ready = False

from scrapers.base import Listing
from scrapers import cl_region_payoff as p

now = datetime.now(timezone.utc)


def mk(i, region):
    l = Listing(source_name="Craigslist - Tacoma", title=f"Neve 1073 preamp {i}",
                url=f"https://www.craigslist.org/msa/d/x/{i}.html", price="$900", listing_id=str(i))
    l.cl_region = region
    return l


assert store.mark_seen(mk(1, "US West")) == "new"
assert store.mark_seen(mk(2, None)) == "new"
# repeat sighting with a different region must not overwrite
store.mark_seen(mk(1, "US East"))

conn = store._conn()
cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)")}
assert "cl_region" in cols
got = dict(conn.execute("SELECT listing_id_tmp, cl_region FROM (SELECT global_id AS listing_id_tmp, cl_region FROM seen)").fetchall())
assert got["Craigslist - Tacoma::1"] == "US West", got
assert got["Craigslist - Tacoma::2"] is None, got

rows = p.region_payoff(conn=conn, now=now)
by = {r["region"]: r for r in rows}
assert by["US West"]["ads"] == 1, by
assert p.UNKNOWN in by and by[p.UNKNOWN]["ads"] == 1, by
assert by["US East"]["ads"] == 0, by

# html_scraper tags listings with the region (no network: stub the fetch)
from scrapers import html_scraper as h
h._scrape_craigslist_listings = lambda *a, **k: ([mk(3, None)], None, None)
res = h.scrape_craigslist_region({"name": "Craigslist — US Central", "url": "x"}, [])
assert res.listings[0].cl_region == "US Central", res.listings[0].cl_region
print("PASS")
