import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers.seller_trust import score

# other sources never get a chip
assert score("99.8|1200", "Craigslist") is None
# no data at all -> no chip
assert score(None, "eBay") is None
assert score("", "Reverb", [], None, None) is None

# great seller, no signs
r = score("99.8|1200", "eBay")
assert r["score"] == 100 and r["level"] == "good", r
assert "Missing" not in r["tip"]

# low seller
r = score("80|50", "Reverb")
assert r["score"] < 55 and r["level"] == "low", r

# thin history is called out
r = score("100|3", "eBay")
assert "under 10 sales" in r["tip"] and r["score"] < 100, r

# no feedback but a scam sign -> chip, says what is missing
r = score(None, "Reverb", ["wire transfer only"])
assert r is not None and r["score"] <= 70 and "no feedback data" in r["tip"], r

# serial repeat and stolen photo lower the score
a = score("99.8|1200", "eBay")["score"]
b = score("99.8|1200", "eBay", [], "dup serial", "stolen")["score"]
assert b < a, (a, b)

# always within 0-100
assert 0 <= score("0|500", "eBay", ["a", "b", "c", "d", "e"], "x", "y")["score"] <= 100

print("ok")
