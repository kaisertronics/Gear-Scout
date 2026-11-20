import sqlite3
from datetime import datetime, timezone

from scrapers import starred_drops as SD
from scrapers import store

NOW = datetime.now(timezone.utc).isoformat()
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE seen (title TEXT, url TEXT, source_name TEXT, price TEXT, previous_price TEXT, "
           "price_dropped_at TEXT, hidden INT DEFAULT 0, duplicate INT DEFAULT 0, sold INT DEFAULT 0, "
           "pending INT DEFAULT 0, favorite INT DEFAULT 0)")


def add(title, url, price, prev, sold=0, fav=0, dropped=NOW):
    db.execute("INSERT INTO seen (title,url,source_name,price,previous_price,price_dropped_at,sold,favorite) "
               "VALUES (?,?,?,?,?,?,?,?)", (title, url, "Reverb", price, prev, dropped, sold, fav))


add("Neumann U87 Ai", "star1", "$2,000", "$2,000", fav=1)       # starred, no drop
add("Neumann U87 Ai", "star2", "$2,100", "$2,100", fav=1)
add("Neumann TLM 103", "in1", "$800", "$1,000")                  # included
add("Neumann TLM 103", "in2", "$900", "$1,000")                  # included, smaller drop
add("Shure SM7B", "out_brand", "$300", "$500")                   # not a starred maker
add("Neumann TLM 49", "out_sold", "$800", "$1,000", sold=1)      # sold
add("Neumann TLM 67", "out_rise", "$1,200", "$1,000")            # price went up
add("Neumann TLM 102", "out_shown", "$500", "$700")              # already in the email
db.commit()


class Keep:  # the code closes its connection; keep ours open for the test
    row_factory = None

    def __setattr__(self, k, v):
        setattr(db, k, v)

    def execute(self, *a):
        return db.execute(*a)

    def close(self):
        pass


store._conn = lambda: Keep()

got = SD.drops({}, skip_urls={"out_shown"})
assert [r["url"] for r in got] == ["in1", "in2"], [r["url"] for r in got]   # biggest % first
assert got[0]["drop_text"].startswith("down $200"), got[0]["drop_text"]

assert len(SD.drops({}, cap=1, skip_urls={"out_shown"})) == 1

html = SD.html_block(got, "http://x")
assert "Starred makers dropped" in html and "in1" in html and "line-through" in html
assert SD.html_block([], "http://x") == ""
print("ok")
