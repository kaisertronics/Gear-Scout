"""Tests for scrapers/reverb_hint.py with fake data. Run: python test_reverb_hint.py"""
from datetime import datetime, timedelta, timezone

from scrapers.reverb_hint import hint_text, lowest_reverb

NOW = datetime(2026, 11, 19, tzinfo=timezone.utc)


def ago(days):
    return (NOW - timedelta(days=days)).isoformat()


ROWS = {
    "neumann:u87ai": [(ago(2), 2400), (ago(5), 2100), (ago(30), 1500)],  # the $1500 one is too old
    "old:only": [(ago(40), 900)],
    "shure:sm7b": [(ago(1), 400)],
    "mod:key:module": [(ago(1), 100)],
}


def check(name, got, want):
    assert got == want, "%s: got %r, wanted %r" % (name, got, want)
    print("ok", name)


check("lowest ignores old", lowest_reverb("neumann:u87ai", ROWS, NOW), 2100)
check("lowest none when unknown", lowest_reverb("nope", ROWS, NOW), None)
check("lowest none when all old", lowest_reverb("old:only", ROWS, NOW), None)
check("lowest none on empty", lowest_reverb("x", {}, NOW), None)
check("fb shows", hint_text("FB Marketplace", "neumann:u87ai", 1500, ROWS, NOW), "Reverb lowest now: $2,100")
check("craigslist shows", hint_text("Craigslist — Seattle", "neumann:u87ai", 3000, ROWS, NOW), "Reverb lowest now: $2,100")
check("ebay skipped", hint_text("eBay", "neumann:u87ai", 1500, ROWS, NOW), None)
check("reverb skipped", hint_text("Reverb", "neumann:u87ai", 1500, ROWS, NOW), None)
check("close price skipped", hint_text("FB Marketplace", "neumann:u87ai", 2050, ROWS, NOW), None)
check("small dollars skipped", hint_text("FB Marketplace", "shure:sm7b", 380, ROWS, NOW), None)
check("module skipped", hint_text("FB Marketplace", "mod:key:module", 500, ROWS, NOW), None)
check("no key", hint_text("FB Marketplace", None, 500, ROWS, NOW), None)
check("no price", hint_text("FB Marketplace", "shure:sm7b", None, ROWS, NOW), None)
print("all passed")
