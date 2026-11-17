"""Pure-function checks for scrapers/learned_buy_price.py (no database needed)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import learned_buy_price as lb


def mk(title):
    t = (title or "").lower()
    if "u87" in t:
        return "neumann:u87"
    if "1176" in t:
        return "urei:1176"
    return None


def pp(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = "".join(c for c in str(v) if c.isdigit() or c == ".")
    return float(s) if s else None


stars = [{"title": "Neumann U87 ai", "price": "$2,000"}, {"title": "U87 Neumann", "price": "$2,400"},
         {"title": "Neumann U87", "price": "$2,200"}, {"title": "Neumann U87", "price": "$3,000"},
         {"title": "1176 Urei", "price": "$1,500"}, {"title": "1176 Urei", "price": "$1,600"}]
med = lb.medians(stars, mk, pp)
assert med == {"neumann:u87": 2300.0}, med  # 1176 has only 2 stars: not learned

cands = [{"title": "Neumann U87 mic", "price": "$1,800", "url": "a", "source_name": "Reverb"},
         {"title": "Neumann U87 mic", "price": "$2,500", "url": "b"},
         {"title": "Neumann U87 shock mount", "price": "$100", "url": "c"},
         {"title": "Urei 1176", "price": "$900", "url": "d"},
         {"title": "Neumann U87 cheap", "price": "$2,000", "url": "e"},
         {"title": "Guitar pedal", "price": "$10", "url": "f"}]
out = lb.under_median(cands, med, mk, pp, lambda t: "shock mount" in t)
assert [o["url"] for o in out] == ["a", "e"], out
assert out[0]["median"] == 2300 and out[0]["price"] == 1800 and out[0]["saving_pct"] == 22
assert lb.medians([], mk, pp) == {}
print("learned_buy_price tests passed")
