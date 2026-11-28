"""Test for the 'lowest ask we've seen for this model' card note (item 330)."""
import time
from scrapers import ask_floor, market_value as mv

K = mv._key("Neve 1073 preamp")
assert K, "model key should exist"
asks = {K: [900.0, 1000.0, 1100.0, 1200.0, 1300.0]}


def ad(title="Neve 1073 preamp", price="$900", **kw):
    return {"title": title, "price": price, **kw}


# own ask 900 is in the stored list; 4 others all higher -> tag
r = ask_floor.floor_for(ad(), asks)
assert r and r["n"] == 4 and r["next"] == 1000, r
# below everything stored (own not stored yet) -> tag
assert ask_floor.floor_for(ad(price="$850"), asks)
# not the lowest -> none
assert ask_floor.floor_for(ad(price="$1,000"), asks) is None
# fewer than 4 others -> none
assert ask_floor.floor_for(ad(), {K: [900.0, 1000.0, 1100.0, 1200.0]}) is None
# pair / lot / accessory / under $100 / auction / sold / already-lowest -> none
assert ask_floor.floor_for(ad("Neve 1073 preamp pair"), asks) is None
assert ask_floor.floor_for(ad("Neve 1073 preamp lot of 4"), asks) is None
assert ask_floor.floor_for(ad("Neve 1073 power cable"), asks) is None
assert ask_floor.floor_for(ad(price="$60"), {K: [60.0, 150.0, 160.0, 170.0, 180.0]}) is None
assert ask_floor.floor_for(ad(is_auction=True), asks) is None
assert ask_floor.floor_for(ad(sold=True), asks) is None
assert ask_floor.floor_for(ad(model_lowest={"x": "y"}), asks) is None
assert ask_floor.floor_for(ad(lowest_for=["x"]), asks) is None
# unknown model / no price -> none
assert ask_floor.floor_for(ad("Some random thing"), asks) is None
assert ask_floor.floor_for(ad(price=None), asks) is None

# attach() sets the field and never raises
items = [ad(), ad(price="$1,000")]
mv._cache["samples"] = {"asks": asks}
mv._cache["idx"] = mv._cache.get("idx") or {}
mv._cache["at"] = time.time()
ask_floor.attach(items)
assert items[0]["ask_floor"] and items[1]["ask_floor"] is None

# speed: 2000 cards well under 0.1 s
big = [ad(price=f"${900 + i}") for i in range(2000)]
t = time.time()
ask_floor.attach(big)
dt = time.time() - t
print("2000 cards:", round(dt, 3), "s")
assert dt < 0.5
print("OK")
