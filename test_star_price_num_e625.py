"""Saved-ad numeric price (proposal e625c1fb). Temporary database only."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import store, star_snapshot as S

tmp = Path(tempfile.mkdtemp()) / "t.db"
store.DB_PATH = tmp
store._schema_ready = False

with store._conn() as c:
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, favorite) "
              "VALUES ('g1','Reverb','Neve','2026-11-01','http://x/1','$1,250.00',0)")
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, favorite) "
              "VALUES ('g2','eBay','Old star','2026-10-01','http://x/2','$900 OBO',1)")
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, favorite) "
              "VALUES ('g3','Craigslist','Free one','2026-10-01','http://x/3','Free',1)")
    c.commit()

store.set_favorite("g1", True)
assert S.get_snapshot("http://x/1")["price_num"] == 1250.0
assert S.get_snapshot("http://x/2")["price_num"] == 900.0  # backfilled
assert S.get_snapshot("http://x/3")["price_num"] is None
assert S.get_snapshot_listing("g1")["price_num"] == 1250.0
print("OK test_star_price_num_e625")
