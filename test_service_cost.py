"""Checks scrapers.service_cost.service_hint."""
from scrapers.service_cost import service_hint as sh

r = sh("Vintage Coles 4038 ribbon microphone")
assert r and "$150-$300" in r and "ribbon" in r, r
r = sh("1960s Tube Compressor rack unit")
assert r and "May need" in r, r
r = sh("Vintage preamp untested")
assert r and "May need" in r, r
r = sh("Untested vintage tube preamp")
assert r and "tubes" in r, r
assert sh("Shure SM7B dynamic microphone") is None
assert sh("Warm Audio WA-76 compressor") is None
assert sh("Warm Audio WA-76 vintage-style compressor") is None
assert sh("Mogami XLR cable 25ft") is None
assert sh("Vintage XLR cable 1970s") is None
assert sh("") is None and sh(None) is None
assert sh("Fender Stratocaster 1965 vintage guitar") is None
print("ok")
