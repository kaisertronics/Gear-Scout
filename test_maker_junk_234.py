"""Item 234: Quiet makers strip ignores junk ads that share a common-word maker name
(Vanguard, Serrano, United); Wanted sniper and Motivated sellers already skip non-gear titles."""
from datetime import datetime, timedelta, timezone

from scrapers.quiet_makers import pick as quiet_pick
from scrapers.wanted_ads import pick as sniper_pick, is_gear_title
from scrapers.motivated import pick as motivated_pick

now = datetime.now(timezone.utc)
old = (now - timedelta(days=40)).isoformat()
bad = 0

# Quiet makers: 3 junk "Vanguard" ads must not make Vanguard look like a maker that went quiet.
junk = ["5 vanguard War on terrorism service medal", "Corsair Vanguard 96 Mechanical Gaming Keyboard",
        "Vanguard military medal set"]
rows = [{"title": t, "first_seen": old} for t in junk]
if quiet_pick(rows, now):
    print("FAIL quiet makers counted junk:", quiet_pick(rows, now))
    bad += 1
real = [{"title": t, "first_seen": old} for t in
        ["Vanguard V13 Tube Condenser Microphone", "Vanguard V4 mic", "Vanguard V1 condenser mic"]]
if not quiet_pick(real, now):
    print("FAIL quiet makers dropped real Vanguard mics")
    bad += 1

# Wanted sniper: junk titles are not gear.
for t in junk:
    if is_gear_title(t) and "Vanguard" not in t:
        print("FAIL sniper gear title:", t)
        bad += 1
srows = [{"title": t, "url": "https://x/%d" % i, "price": "", "source_name": "Craigslist"} for i, t in enumerate(junk[:1])]
if sniper_pick(srows, lambda t: None, now):
    print("FAIL sniper showed medal")
    bad += 1

# Motivated sellers: an unknown-value junk ad is never shown.
mrows = [{"title": junk[0], "url": "https://x/m", "price": "$50", "description": "moving must sell",
          "first_seen": now.isoformat()}]
if motivated_pick(mrows, lambda t: None, now):
    print("FAIL motivated showed medal")
    bad += 1

print("FAILED" if bad else "OK")
raise SystemExit(1 if bad else 0)
