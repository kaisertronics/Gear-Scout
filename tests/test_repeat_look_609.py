"""Item 609: repeat-look note on Saved. Uses a temp DB only."""
import os, sys, sqlite3, tempfile
from pathlib import Path
sys.path.insert(0, os.getcwd())
from scrapers import store, repeat_look

tmp = Path(tempfile.mkdtemp()) / "t.db"
store.DB_PATH = tmp
c = sqlite3.connect(tmp)
c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
c.execute("INSERT INTO ad_opens VALUES ('three', 3, '2026-01-01T00:00:00+00:00')")
c.execute("INSERT INTO ad_opens VALUES ('five', 5, '2026-01-01T00:00:00+00:00')")
c.execute("INSERT INTO ad_opens VALUES ('two', 2, '2026-01-01T00:00:00+00:00')")
c.execute("INSERT INTO ad_opens VALUES ('one', 1, '2026-01-01T00:00:00+00:00')")
c.commit(); c.close()

L = [{"global_id": g} for g in ("three", "five", "two", "one", "none")]
n = repeat_look.notes_for(L)
assert set(n) == {"three", "five"}, n
assert "opened 3 times" in n["three"] and "make an offer" in n["three"]
assert repeat_look.notes_for([]) == {}
assert repeat_look.notes_for(None) == {}
print("ALL OK")
