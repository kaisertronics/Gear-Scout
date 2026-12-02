"""Test for the auction 'bids climb' note (item 393). Run from the project folder."""
import sys

sys.path.insert(0, ".")
from scrapers import auction_note as an

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


NOW = 1_800_000_000


def ad(**kw):
    base = {"is_auction": True, "source_name": "eBay", "auction_left": {"ts": NOW + 10 * 86400, "label": "10 days left"}}
    base.update(kw)
    return base


check("far away, no comp: no note", an.note_for(ad(), NOW) == "")
check("under 3 days: note", an.note_for(ad(auction_left={"ts": NOW + 2 * 86400}), NOW) == an.NOTE)
check("exactly 3 days: no note", an.note_for(ad(auction_left={"ts": NOW + 3 * 86400}), NOW) == "")
check("31% under comp: note", an.note_for(ad(comp={"pct": 31}), NOW) == an.NOTE)
check("30% under comp: no note", an.note_for(ad(comp={"pct": 30}), NOW) == "")
check("ended: no note", an.note_for(ad(auction_left={"ts": NOW - 5}), NOW) == "")
check("not an auction: no note", an.note_for(ad(is_auction=False, comp={"pct": 50}), NOW) == "")
check("not eBay: no note", an.note_for(ad(source_name="Reverb", comp={"pct": 50}), NOW) == "")
check("sold: no note", an.note_for(ad(sold=1, comp={"pct": 50}), NOW) == "")
check("falls back to description date", an.note_for(
    {"is_auction": True, "source_name": "eBay", "description": "Auction ends 2030-01-01 10:00"}, 1_893_400_000) == an.NOTE)
check("bad input never raises", an.note_for(None) == "" and an.note_for({"is_auction": True, "comp": 5}, NOW) == "")
check("comp figure shown in note (434)", "~$1,058" in an.note_for(ad(comp={"pct": 48, "ref": "$1,058"}), NOW))

if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
