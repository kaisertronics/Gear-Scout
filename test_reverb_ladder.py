"""Reverb ladder checks (plain asserts, no DB, no network)."""
from datetime import datetime, timedelta, timezone

from scrapers import reverb_ladder as RL

NOW = datetime(2026, 11, 7, tzinfo=timezone.utc)


def row(title="Universal Audio 610 Tube Preamp", price="$900", days=45, **kw):
    r = {"title": title, "url": "https://reverb.com/item/" + title.replace(" ", "-") + price + str(days),
         "source_name": "Reverb", "price": price,
         "first_seen": (NOW - timedelta(days=days)).isoformat(), "description": ""}
    r.update(kw)
    return r


def run(rows, used=1000.0, thin=False):
    return RL.pick(rows, NOW, lambda t, d: used, lambda t: not thin)


old = run([row()])
assert len(old) == 1 and old[0]["days_listed"] == 45 and old[0]["price"] == 900 and old[0]["used"] == 1000
assert "45 days" in old[0]["note"]
assert old[0]["offer"] == 810, old[0]["offer"]  # 10% under 900

assert run([row(days=10)]) == []                      # fresh
assert run([row(sold=1)]) == []                       # sold
assert run([row(pending=1)]) == []
assert run([row(hidden=1)]) == []
assert run([row()], thin=True) == []                  # thin value
assert run([row(price="$2,500")], used=3000) == []    # over budget
assert run([row(price="$300")], used=400) == []       # under budget
assert run([row(price="$1,200")], used=1000) == []    # above used value
assert run([row(source_name="eBay")]) == []           # not Reverb

# offer floor: never under 70% of the used value, never above the ask
assert RL.offer_for(1000, 1000) == 900
assert RL.offer_for(600, 1000) == 600   # 10% under = 540, floor = 700, capped at the ask
assert RL.offer_for(900, 1000) == 810
assert RL.offer_for(1000, 1500) == 1000  # floor 1050 > ask: capped at the ask
assert RL.offer_for(1000, 1300) == 910   # floor (70% of 1300) beats 10% under
assert RL.offer_for(1000, 1200) == 900

# sorted longest first, limited
many = run([row(days=40), row(days=90), row(days=60)])
assert [x["days_listed"] for x in many] == [90, 60, 40]
assert len(RL.pick([row(days=30 + i) for i in range(20)], NOW, lambda t, d: 1000, lambda t: True, limit=5)) == 5

# bad rows never raise
assert RL.pick([{}, {"title": None}, row(first_seen="garbage")], NOW, lambda t, d: 1, lambda t: True) == []
print("reverb ladder: all checks passed")
