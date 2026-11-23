"""Items 231/232: accessory titles are hidden on every list that uses the shared filter
(Home Local/Hot, Deals, Steals, digest); real mics bundled with a mount stay."""
from scrapers.home_new_filter import strip_filter

JUNK = [
    "Boom arm and shock mount kit",
    "Rode PSA1 Boom Arm and Shock Mount",
    "Mic stand and boom arm bundle",
    "Samson MBA38 Desktop Boom Arm and Pop Filter",
    "Vanguard PH-22 pan head",
    "sE Electronics sE8 Omni Capsule for Small-Diaphragm Condenser Microphones",
]
KEEP = [
    "Neumann U87 with shock mount",
    "Shure SM7B with boom arm",
    "Neumann M147 with K47 capsule",
    "Rode NT1-A condenser mic and shock mount",
    "AKG C414 XLII + boom arm",
    "Neumann TLM 103 Microphone",
]

bad = 0
for strip in ("local", "hot", "deals", "digest"):
    rows = [{"title": t} for t in JUNK + KEEP]
    kept = [r["title"] for r in strip_filter(rows, strip)]
    for t in JUNK:
        if t in kept:
            print("FAIL", strip, "still shown:", t)
            bad += 1
    for t in KEEP:
        if t not in kept:
            print("FAIL", strip, "wrongly dropped:", t)
            bad += 1
print("FAILED" if bad else "OK")
raise SystemExit(1 if bad else 0)
