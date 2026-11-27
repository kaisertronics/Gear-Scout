"""Item 310: 'Sold as low as' line. Run inside the dashboard container."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import sold_low, market_value as mv

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


stars = ["Neumann U87 Ai Condenser Microphone", "Universal Audio 1176LN Limiting Amplifier"]
sales = [("Neumann U87 Ai Microphone", 1900), ("Neumann U87 Ai Condenser Mic", 1700),
         ("Shure SM58 Dynamic Microphone", 60), ("Neumann U87 Ai lot of 4", 100)]
m = sold_low.build_map(stars, sales)
k87 = mv._key(stars[0])
print("key", k87, m)
check("starred model with sales is kept", k87 in m)
check("lowest price wins", m.get(k87, {}).get("price") == 1700)
check("lot/several sale ignored", m.get(k87, {}).get("n") == 2)
check("unstarred model not included", mv._key("Shure SM58 Dynamic Microphone") not in m)
r = sold_low.for_title("Neumann U87 Ai Microphone for sale", m)
check("line text", bool(r) and r["text"] == "Sold as low as $1,700 (Reverb)")
check("no sale -> None", sold_low.for_title("Universal Audio 1176LN Limiter", m) is None)
check("empty title -> None", sold_low.for_title("", m) is None)
check("empty inputs", sold_low.build_map([], []) == {})

import dashboard
app = dashboard.app
app.config["TESTING"] = True
sold_low._cache.update(at=__import__("time").time(), map=m)
with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    for path in ("/starred-new", "/favorites", "/"):
        resp = c.get(path, headers={"X-GearScout-Test": "1"})
        check(path + " renders", resp.status_code == 200)
tpl = app.jinja_env.from_string("{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}")
with app.test_request_context("/"):
    base = {"url": "http://x/1", "price": "$1,500", "source_name": "Reverb", "age_days": 1,
            "first_seen": "2026-11-26T00:00:00+00:00", "distance": None}
    html = tpl.render(l=dict(base, title="Neumann U87 Ai Microphone"))
    check("card shows line", "Sold as low as $1,700 (Reverb)" in html)
    html = tpl.render(l=dict(base, title="Shure SM58"))
    check("card hides line when none", "Sold as low as" not in html)
print("FAILED" if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
