import sqlite3
from scrapers import accessory_terms as at

rows = [
    ("Neutrik TRS patch cable 3ft", "$12.00"),
    ("Neutrik TRS patch cable 6ft", "$15"),
    ("Mogami patch cable TRS", "$20"),
    ("Neve 1073 preamp", "$2,000"),
    ("Neutrik TRS patchbay", "$250"),
    ("TRS cable canadian", "C$30"),
]
out = at.report(rows, ["trs", "neve 1073", "mogami"])
assert [d["term"] for d in out] == ["trs"], out
assert out[0]["count"] == 3, out

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (title TEXT, price TEXT, hidden INTEGER, source_name TEXT)")
for t, p in rows:
    conn.execute("INSERT INTO seen VALUES (?,?,1,'Reverb - All Used')", (t, p))
conn.execute("INSERT INTO seen VALUES ('TRS cable','$5',1,'Craigslist')")
assert at.from_db(conn, ["trs"])[0]["count"] == 3
print("accessory_terms ok")
