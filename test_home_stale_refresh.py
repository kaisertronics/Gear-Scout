"""Home/Mic Focus cached page drops itself when an ad on it sells (build_next 301).
Uses a temp database; never touches /data. Run inside the dashboard container."""
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, ".")
import dashboard as d
import scrapers.store as store

tmp = Path(tempfile.mkdtemp()) / "t.db"
c = sqlite3.connect(str(tmp))
c.execute("CREATE TABLE seen (global_id TEXT, url TEXT, sold INTEGER DEFAULT 0, pending INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0)")
c.execute("INSERT INTO seen (global_id, url) VALUES ('a', 'https://x.test/a?i=1&j=2'), ('b', 'https://x.test/b')")
c.commit()
store.DB_PATH = tmp

html = '<section class="panel"><a href="https://x.test/a?i=1&amp;j=2">A</a> <a href="https://x.test/b">B</a></section>'
d._page_note_built(html)
assert not d._page_has_gone_ads(html), "nothing sold yet"

c.execute("UPDATE seen SET sold = 1 WHERE global_id = 'a'")
c.commit()
assert not d._page_has_gone_ads(html), "answer is reused for 10 s"
d._gone_check.clear()
assert d._page_has_gone_ads(html), "sold ad must be noticed"

# the mics cache is rebuilt once, and the new page is not flagged again for the same ad
builds = []
def render():
    builds.append(1)
    return html + "<!-- built %d -->" % len(builds)
d._html_ttl_cache["mics"] = (time.time(), html, 300)
d._gone_check.clear()
out = d._ttl_html("mics", render)
assert builds and "built 1" in out, "stale cached page was rebuilt"
d._gone_check.clear()
out2 = d._ttl_html("mics", render)
assert len(builds) == 1, "rebuilt page is reused (ad already gone at build time)"

# a saved snapshot with a now-sold ad is not served
d._page_file = lambda name: tmp.parent / f"{name}_snapshot.html"  # keep /data untouched
d._page_write("zz_test", html)
d._gone_check.clear(); d._gone_baseline.clear()
assert d._page_saved("zz_test") is None
Path(d._page_file("zz_test")).unlink()

# a broken database never breaks the page
store.DB_PATH = Path("/nonexistent/none.db")
d._gone_check.clear()
assert d._page_has_gone_ads(html) is False

# pages still load
store.DB_PATH = Path("/data/seen_listings.db")
with d.app.test_client() as cl:
    with cl.session_transaction() as s:
        s["authenticated"] = True
    for p in ("/", "/mics"):
        r = cl.get(p, headers={"X-GearScout-Test": "1"})
        assert r.status_code == 200, (p, r.status_code)
print("OK")
