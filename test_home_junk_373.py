import sys
import os
if os.path.isdir("/tmp/pk"):
    sys.path.insert(0, "/tmp/pk")  # container test copy: /tmp/pk/scrapers -> /tmp/gs
from scrapers import home_junk_check

res = home_junk_check.find([
    "Powermatic table saw 10 inch",
    "Delta drill press 12 speed",
    "DeWalt air compressor 6 gallon",
    "2020 Prizm rookie card lot",
    "Neumann U87 microphone mint",
    "Neve 1073 preamp with pump router drill words",
    "Shure SM7B microphone",
])
words = [g["word"] for g in res]
print("flagged:", words)
assert "table saw" in words, words
assert "drill press" in words, words
assert "air compressor" in words, words
assert "rookie card" in words, words
flagged_titles = [t for g in res for t in g["examples"]]
assert not any("Neumann" in t or "SM7B" in t or "Neve" in t for t in flagged_titles), flagged_titles
assert home_junk_check.find(None) == []
print("PASS")
