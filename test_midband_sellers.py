"""Synthetic test for scrapers/midband_sellers.py (no database, no network)."""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import midband_sellers as m

now = datetime.now(timezone.utc)


def ad(title, price, seller, days=1, src="Facebook Marketplace", **kw):
    d = {"title": title, "price": price, "seller": seller, "source_name": src,
         "url": "http://x/" + title.replace(" ", "_"), "first_seen": (now - timedelta(days=days)).isoformat(),
         "description": ""}
    d.update(kw)
    return d


ads = [
    ad("Neve 1073 clone", "$950", "Pat"),
    ad("API 512c preamp", "$1,000", "Pat"),
    ad("Distressed LA2A", "$1,200", "Lee"),
    ad("Old Pultec", "$925", "Sam", days=10),
    ad("Black Friday SALE Apogee Duet", "$950", "Music Shop", src="Reverb"),
    ad("UAD Apollo", "$900", "Dealer", src="Reverb", description="Brand New · mint"),
    ad("Mic cable", "$899", "Cy"),
    ad("Telefunken ELA M251", "$990", "Kim", src="eBay"),
]
res = m.find_midband(ads, fresh_fn=lambda a: True, skip_fn=lambda t: "cable" in t.lower())
names = [g["seller"] for g in res]
assert names[0] == "Pat" and res[0]["count"] == 2, res
assert "Kim" in names
for bad in ("Lee", "Sam", "Music Shop", "Dealer", "Cy"):
    assert bad not in names, bad
assert len(res) == 2, names
# freshness helper can veto
assert m.find_midband(ads, fresh_fn=lambda a: False) == []
print("midband_sellers OK")
