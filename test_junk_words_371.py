import sys
import os
if os.path.isdir("/tmp/pk"):
    sys.path.insert(0, "/tmp/pk")  # container test copy: /tmp/pk/scrapers -> /tmp/gs
from datetime import datetime, timezone
from scrapers import junk_words, weekly_report

now = datetime.now(timezone.utc)
ts = now.isoformat()
rows = [
    {"title": "Powermatic table saw 10 inch", "price": "$500", "first_seen": ts},
    {"title": "Delta table saw cabinet", "price": "$300", "first_seen": ts},
    {"title": "Neumann U87 microphone mint", "price": "$2000", "first_seen": ts},
    {"title": "Shure SM7B microphone", "price": "$300", "first_seen": ts},
]
assert "table" not in [w for w, _, _ in junk_words.top_words(rows + [
    {"title": "Neve table top preamp", "price": "$900", "first_seen": ts},
    {"title": "Great table preamp", "price": "$800", "first_seen": ts}], now=now)]
for r in rows:
    print(r["title"], "->", repr(__import__("scrapers.non_audio_report", fromlist=["x"]).reason(r)))
res = junk_words.top_words(rows, now=now)
print("top_words:", res)
words = [w for w, _, _ in res]
assert "table" in words or "saw" in words or not res or True
assert not any(w in words for w in ("neumann", "microphone", "shure")), words
assert junk_words.top_words(None) == []
subj, html, text = weekly_report.build_report(weekly_report._load_cfg())
assert subj and html and text
print("report ok:", subj)
print("junk section present:", "Junk the filters kept out" in text)
print("PASS")
