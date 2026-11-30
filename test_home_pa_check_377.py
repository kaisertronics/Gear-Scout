import sys
import os
if os.path.isdir("/tmp/pk"):
    sys.path.insert(0, "/tmp/pk")  # container test copy: /tmp/pk/scrapers -> /tmp/gs
from scrapers import home_junk_check

bad = ["Karaoke machine with 2 mics", "Pair of 12 inch PA speakers", "Numark DJ controller"]
good = ["Yamaha HS8 powered studio monitor", "Neumann U87 microphone",
        "Focusrite Scarlett speaker output interface"]
res = home_junk_check.find(bad + good)
flagged_titles = [t for g in res for t in g["examples"]]
print("flagged:", [g["word"] for g in res])
for t in bad:
    assert t in flagged_titles, (t, flagged_titles)
for t in good:
    assert t not in flagged_titles, (t, flagged_titles)
print("PASS")
