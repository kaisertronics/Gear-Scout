import dashboard
from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import fold_model_stacks

DAY = "2026-11-16T10:00:00"


def ad(title, price, n, **kw):
    return {"title": title, "price": "$%s" % price,"url": "https://x/%s" % n, "first_seen": DAY, **kw}


items = [ad("Avantone CLA-10 monitors", p, i) for i, p in enumerate((300, 280, 320, 310))]
items += [ad("Phonic T8100 mixer", p, 10 + i) for i, p in enumerate((200, 210, 190))]
items += [ad("Hairball Lola preamp", p, 20 + i) for i, p in enumerate((500, 520))]
items.append(ad("Avantone CLA-10 mic", 100, 30, mic=True))

kept, stacks = fold_model_stacks(items, model_key, lambda l: parse_price(l.get("price")))
ok = True
sizes = sorted(len(s["items"]) for s in stacks)
print("stacks:", [(s["model"], len(s["items"])) for s in stacks])
for cond, name in ((len(kept) + sum(sizes) == len(items), "nothing deleted"),
                   (sizes == [1, 2], "CLA-10 folds 2, T8100 folds 1"),
                   (any(l["title"].startswith("Hairball") for l in kept), "pair of 2 stays"),
                   (any(l.get("mic") for l in kept), "mic never folded")):
    print("PASS" if cond else "FAIL", name)
    ok = ok and cond

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("PASS" if r.status_code == 200 else "FAIL", "GET / status", r.status_code)
ok = ok and r.status_code == 200
print("ALL OK" if ok else "SOME FAILED")
