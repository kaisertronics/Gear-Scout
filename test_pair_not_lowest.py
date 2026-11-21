"""A pair/bundle must never be the 'Lowest <model>' pick; a single can be."""
from scrapers import models

PAIR = "AKG C214 Stereo Matched Pair Condenser Microphones w/ H85 Shockmounts & Case"
SINGLE = "AKG C214 Condenser Microphone"


def row(title, price, url):
    return {"title": title, "price": f"${price}", "description": "", "url": url, "unit": float(price)}


assert models.is_multi_unit(PAIR), "pair should be multi-unit"
assert not models.is_multi_unit(SINGLE), "single should be eligible"
ps = models.picks("AKG C214", [row(PAIR, 767, "u1"), row(SINGLE, 900, "u2")])
urls = [p["url"] for p in ps]
assert "u1" not in urls, urls
assert "u2" in urls, urls
assert models.picks("AKG C214", [row(PAIR, 767, "u1")]) == []
print("OK")
