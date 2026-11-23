"""Item 233: clone-maker strip drops junk matching common-word makers (Vanguard, Serrano,
United) but keeps real gear."""
from datetime import datetime, timedelta, timezone

from scrapers.clone_makers import pick

JUNK = [
    "5 vanguard War on terrorism service medal",
    "Corsair Vanguard 96 Mechanical Gaming Keyboard",
]
KEEP = [
    "Vanguard V13 Tube Condenser Microphone",
    "Serrano 47 mic",
    "Peluso 22 251",
    "United Studio Technologies UT67",
]

now = datetime.now(timezone.utc)
rows = []
for i, t in enumerate(JUNK + KEEP):
    rows.append({"title": t, "url": f"https://example.com/{i}",
                 "first_seen": (now - timedelta(hours=i + 1)).isoformat()})
kept = [r["title"] for r in pick(rows, now)]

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
