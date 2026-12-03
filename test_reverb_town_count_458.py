import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.reverb_town_count import count_from_conn

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (url TEXT, source_name TEXT, location TEXT)")
conn.executemany("INSERT INTO seen VALUES (?,?,?)", [
    ("a", "Reverb", "Seattle, WA"), ("b", "Reverb", ""), ("c", "Reverb", None),
    ("d", "Craigslist x", None), ("e", "eBay", None)])
assert count_from_conn(conn) == {"total": 3, "no_town": 2, "with_town": 1}
conn.execute("DELETE FROM seen")
assert count_from_conn(conn) == {"total": 0, "no_town": 0, "with_town": 0}
print("ok")
