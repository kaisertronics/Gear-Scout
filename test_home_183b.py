"""Item 183b: M 147 title variants must share one fold key and fold into one card."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import fold_title, one_card_per_model

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def ad(title, price, url):
    return {"title": title, "price": price, "url": url}


T = ["Neumann M 147 Tube original Germany", "Neumann M147 Tube Nickel", "Neumann M 147 tube microphone"]
for t in T:
    print(repr(t), "->", model_key(fold_title(t)))
keys = {model_key(fold_title(t)) for t in T}
check("three M 147 titles share one key", len(keys) == 1 and None not in keys)

new = [ad(T[0], "$1,900", "a"), ad(T[1], "$1,500", "b"), ad(T[2], "$1,700", "c"),
       ad("Neumann U 87 Ai microphone", "$1,600", "u87")]
res = one_card_per_model([("new", new, [])], model_key, lambda l: parse_price(l.get("price")))
kept, stacks = res["new"]
urls = [l["url"] for l in kept]
check("one M 147 card, cheapest", [u for u in urls if u in "abc"] == ["b"])
check("other two in +N more", sum(len(s["rows"]) for s in stacks) == 2)
check("different model stays separate", "u87" in urls)

print("FAILED" if fails else "ALL OK")
