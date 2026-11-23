"""Item 230: Home strips drop pan heads, boom arms and replacement capsules, keep real mics."""
from scrapers.home_new_filter import strip_filter

JUNK = [
    "Vanguard PH-22 pan head",
    "Rode PSA1 Desk-mounted Broadcast Microphone Boom Arm",
    "sE Electronics sE8 Omni Capsule for Small-Diaphragm Condenser Microphones",
]
KEEP = [
    "Neumann TLM 103 Microphone",
    "Rode NT1-A Large Diaphragm Cardioid Condenser Microphone",
    "Neumann M147 with K47 capsule",
    "Shure SM7B with boom arm",
]

rows = [{"title": t, "mic": True} for t in JUNK + KEEP]
kept = [r["title"] for r in strip_filter(rows, "new")]
bad = 0
for t in JUNK:
    if t in kept:
        print("FAIL still shown:", t)
        bad += 1
for t in KEEP:
    if t not in kept:
        print("FAIL wrongly dropped:", t)
        bad += 1
print("FAILED" if bad else "OK")
raise SystemExit(1 if bad else 0)
