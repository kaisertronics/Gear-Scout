"""Item 184: Deals strips show one card per model (cheapest stays)."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import one_card_per_model, fold_title

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def ad(title, price, url):
    return {"title": title, "price": price, "url": url}


M1 = "Neumann M 147 Large Diaphragm Cardioid Tube Condenser Microphone 1999 - Present - Nickel"
strips = [
    ("steals_band", [ad(M1, "$1,250", "a")], None),
    ("trusted", [ad(M1, "$1,231", "b"), ad("Avantone Pro CLA-10A Active Studio Monitor Pair", "$650", "c1"),
                 ad("Avantone Pro CLA-10A Limited Edition Wood Studio Monitors", "$800", "c2"),
                 ad("Shure SM7B Dynamic Microphone", "$300", "ctl")], None),
]
res = one_card_per_model(strips, model_key, lambda l: parse_price(l.get("price")))
kept = [l["url"] for n in res for l in res[n][0]]
check("unit: M147 shows once (cheapest)", [u for u in kept if u in ("a", "b")] == ["b"])
check("unit: CLA-10 shows once (cheapest)", [u for u in kept if u in ("c1", "c2")] == ["c1"])
check("unit: control stays", "ctl" in kept)

import dashboard
from flask import template_rendered

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
seen = []


def grab(sender, template, context, **extra):
    if template.name == "deals.html":
        seen.append({k: context.get(k) for k in ("steals_band", "steals_old", "trusted", "rough")})


template_rendered.connect(grab, dashboard.app)
r = c.get("/deals", headers={"X-GearScout-Test": "1"})
check("render: /deals 200", r.status_code == 200)
if seen:
    owner = {}
    dups = []
    for name, items in seen[0].items():
        for l in items or []:
            if l.get("favorite"):
                continue
            k = model_key(fold_title(l.get("title")))
            if not k:
                continue
            if k in owner:
                dups.append((k, owner[k], name))
            owner[k] = name
    print("cards with a model:", len(owner), "dups:", dups[:5])
    check("render: no duplicate model cards across strips", not dups)
else:
    print("note: template context not captured")
print("FAILED:" if fails else "ALL OK", fails)
sys.exit(1 if fails else 0)
