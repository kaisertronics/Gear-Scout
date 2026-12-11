"""Tests for scrapers/link_autofill.py using a temporary sqlite db. Run: python test_link_autofill.py"""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import link_autofill as la

tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "t.db")
c = sqlite3.connect(db)
c.execute("CREATE TABLE seen (global_id TEXT PRIMARY KEY, source_name TEXT, title TEXT, first_seen TEXT,"
          " url TEXT, price TEXT, description TEXT)")
c.execute("CREATE INDEX seen_url ON seen(url)")
rows = [
    ("1", "Reverb", "Neve 1073 preamp", "2026-12-01", "https://reverb.com/item/123456-neve-1073", "$1,250.00", "Nice"),
    ("2", "Reverb", "Other", "2026-12-01", "https://reverb.com/item/1234567-other", "$99", "x"),
    ("3", "eBay", "API 512c", "2026-12-01", "https://www.ebay.com/itm/123456789012?hash=abc", "$800.00", "Mint"),
]
c.executemany("INSERT INTO seen VALUES (?,?,?,?,?,?,?)", rows)
c.commit()
c.close()

ok = True


def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond


r = la.lookup_by_url("https://reverb.com/item/123456-neve-1073?show_sold=true/", db)
check("reverb match", r and r["title"] == "Neve 1073 preamp" and r["price"] == "1250.00")
r = la.lookup_by_url("https://www.reverb.com/item/123456", db)
check("reverb id only, not prefix of longer id", r and r["title"] == "Neve 1073 preamp")
check("reverb not stored", la.lookup_by_url("https://reverb.com/item/999-x", db) is None)
r = la.lookup_by_url("https://www.ebay.com/itm/123456789012", db)
check("ebay matches stored link with query", r and r["title"] == "API 512c" and r["price"] == "800.00")
r = la.lookup_by_url("https://www.ebay.com/itm/Some-Title/123456789012?x=1", db)
check("ebay title-in-path form", r and r["title"] == "API 512c")
check("other site", la.lookup_by_url("https://example.com/itm/123456789012", db) is None)
check("junk", la.lookup_by_url("not a url", db) is None and la.lookup_by_url("", db) is None)
check("missing db", la.lookup_by_url("https://reverb.com/item/123456", os.path.join(tmp, "no.db")) is None)
check("find_url", la.find_url("look https://reverb.com/item/1-a, wow") == "https://reverb.com/item/1-a")
sys.exit(0 if ok else 1)
