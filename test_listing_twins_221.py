"""Item 221: "(Listing 1 of 2)" / "(Listing 2 of 2)" twins fold into one Home card."""
import sys
sys.path.insert(0, "/tmp/g2")
sys.path.insert(0, ".")
from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import fold_title, one_card_per_model, listing_twin_key

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def ad(title, price, url):
    return {"title": title, "price": price, "url": url}


A = "AudioScape EQP-A Tube Equalizer 'Train-wrecked Series' 2022 - Single Unit, One of a Matched Pair (Listing 1 of 2)"
B = "AudioScape EQP-A Tube Equalizer 'Train-wrecked Series' 2022 - Single Unit, One of a Matched Pair (Listing 2 of 2)"
G = "AudioScape G Series Buss Compressor"
for t in (A, B, G):
    print(repr(t), "->", model_key(fold_title(t)))

check("twins share one key", listing_twin_key(A) == listing_twin_key(B) and listing_twin_key(A))
check("different AudioScape model has another key", listing_twin_key(G) != listing_twin_key(A))

new = [ad(A, "$1,800", "a"), ad(B, "$1,500", "b"), ad(G, "$1,200", "g")]
res = one_card_per_model([("new", new, [])], model_key, lambda l: parse_price(l.get("price")))
kept, stacks = res["new"]
urls = [l["url"] for l in kept]
check("one EQP-A card, the cheapest", [u for u in urls if u in "ab"] == ["b"])
check("other twin in +N more", sum(len(s["rows"]) for s in stacks) == 1)
check("G Series stays separate", "g" in urls)

print("FAILED" if fails else "ALL OK")
