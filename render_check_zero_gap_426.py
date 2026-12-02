import sys, importlib.util
sys.path[:0] = ["/tmp/gs", "/app"]
import scrapers
for name in ("strip_recheck", "zero_gap"):
    spec = importlib.util.spec_from_file_location("scrapers." + name, "/tmp/gs/scrapers/" + name + ".py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["scrapers." + name] = m
    spec.loader.exec_module(m)
from scrapers import zero_gap as z


def card(price, comp, n=4, fav=0):
    return {"title": "x", "price": f"${price}", "favorite": fav, "sale": {"price": f"${comp}", "n": n}}


assert not z.keep(card(699, 700)), "699 vs 700 must be dropped"
assert z.keep(card(560, 700)), "20% under must stay"
assert z.keep(card(699, 700, fav=1)), "starred must stay"
assert z.keep(card(699, 700, n=2)), "comp under 3 sales is not judged"
assert z.keep({"title": "x", "price": "$699"}), "no comp stays"
assert [c["price"] for c in z.filter_strip([card(699, 700), card(560, 700)])] == ["$560"]
print("zero_gap OK")
