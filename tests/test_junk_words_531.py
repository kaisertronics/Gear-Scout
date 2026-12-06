"""Plain script: python3 tests/test_junk_words_531.py"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.junk_word_suggestions import suggest, load_titles

hidden = ["Guitar Pedal Boss 123", "Cheap pedal bundle", "Pedal board case", "Fuzz Pedal", "Wah pedal mint",
          "Pedal 2", "Neve 1073 clone", "Neve 1073 kit", "Neve 1073 kit b", "Neve 1073 kit c", "Neve 1073 kit d",
          "kit shipping with"]
starred = ["Neve 1073 real"]
r = dict(suggest(hidden, starred))
assert r.get("pedal") == 6, r
assert "neve" not in r and "1073" not in r, r        # starred word excluded
assert "kit" not in r                                # under 4 chars
assert "with" not in r and "shipping" not in r       # stopwords
assert "boss" not in r                               # only 1 hidden ad
assert "pedal" not in dict(suggest(hidden, starred, skip_words=["pedal"]))
assert suggest([], []) == [] and suggest(None, None) == []
assert len(suggest(["word%s alpha" % chr(97 + i) * 1 for i in range(0)], [])) == 0

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (title TEXT, hidden INTEGER, favorite INTEGER)")
conn.execute("INSERT INTO seen VALUES ('A hid', 1, 0)")
conn.execute("INSERT INTO seen VALUES ('B star', 0, 1)")
conn.execute("INSERT INTO seen VALUES ('C none', 0, 0)")
assert load_titles(conn) == (["A hid"], ["B star"])
print("ok")
