"""Item 192: Deals moves ads over $5,000 into a collapsed "Above your budget" section."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


import dashboard
from flask import template_rendered
from scrapers import freshness


def fake(title, price, url, pct=20):
    p = float(price.replace("$", "").replace(",", ""))
    return {"title": title, "price": price, "url": url, "source_name": "Reverb", "age_days": 1,
            "steal": {"unit": p, "saved": p * 0.2}, "comp": {"pct": pct, "ref": "$%d" % int(p * 1.25)},
            "description": "", "image": "", "mic": False}


BIG = fake("Sony C800G Tube Condenser Microphone", "$11,000", "https://x.test/big")
SMALL = fake("Shure SM7B Dynamic Microphone", "$1,500", "https://x.test/small")

dashboard._all_deals = lambda background=False: {"trusted": [dict(BIG), dict(SMALL)], "rough": []}
dashboard._verify_top_listings = lambda: None
freshness.stale_urls = lambda urls: set()  # test only: treat the fake ads as fresh

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
seen = []


def grab(sender, template, context, **extra):
    if template.name == "deals.html":
        seen.append({k: context.get(k) for k in ("steals_band", "steals_old", "trusted", "trusted_cables", "rough", "over_budget")})


template_rendered.connect(grab, dashboard.app)
r = c.get("/deals", headers={"X-GearScout-Test": "1"})
check("render: /deals 200", r.status_code == 200)
check("context captured", bool(seen))
if seen:
    ctx = seen[0]
    main = [l["url"] for k in ("steals_band", "steals_old", "trusted", "trusted_cables", "rough") for l in (ctx[k] or [])]
    over = [l["url"] for l in (ctx["over_budget"] or [])]
    check("$11,000 ad is in the above-budget list", "https://x.test/big" in over)
    check("$11,000 ad is NOT in any main list", "https://x.test/big" not in main)
    check("$1,500 ad stays in the main list", "https://x.test/small" in main)
    check("$1,500 ad is NOT in the above-budget list", "https://x.test/small" not in over)
html = r.get_data(as_text=True)
check("page has the Above your budget section", 'id="above-budget"' in html and "Above your budget" in html)
check("section is a collapsed <details>", "<details" in html.split('id="above-budget"')[-1])
check("$1,500 ad shows in page html", "Shure SM7B" in html)
print("FAILED:" if fails else "ALL OK", fails)
sys.exit(1 if fails else 0)
