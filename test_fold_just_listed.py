from scrapers.home_new_filter import fold_model_stacks
from scrapers.enrich import model_key, parse_price

DAY = "2026-11-16 08:00:00"


def ad(title, price, n):
    return {"title": title, "price": price, "url": "http://x/%d" % n, "first_seen": DAY}


items = [
    ad("Just listed, Phonic T8100 Active Studio Monitors", "$300", 1),
    ad("Phonic T8100 Pair", "$350", 2),
    ad("just listed, Phonic T8100", "$400", 3),
    ad("Just listed, Avantone CLA-10 Active Monitors", "$500", 4),
    ad("Avantone CLA-10 Pair", "$520", 5),
    ad("Avantone CLA-10", "$540", 6),
    ad("Just listed, Avantone CLA-10A Active", "$560", 7),
]
kept, stacks = fold_model_stacks(items, model_key, lambda l: parse_price(l.get("price")))
for s in stacks:
    print(s["model"], len(s["items"]))
print("kept:", [l["title"] for l in kept])
ok = len(stacks) >= 2 and len(kept) <= 5 and all(len(s["items"]) >= 1 for s in stacks)
ok = ok and len(kept) + sum(len(s["items"]) for s in stacks) == len(items)  # nothing lost
ok = ok and kept[0]["title"] == items[0]["title"]  # shown titles untouched
print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
