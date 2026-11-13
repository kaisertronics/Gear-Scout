import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scrapers import buy_packet

fake = {"title": "Neve 1073 preamp", "price": "$1,200", "source_name": "Reverb",
        "seller": "Bob", "url": "https://example.com/x", "image_url": "",
        "description": "works great", "global_id": "fake:1"}
pk = buy_packet.build(fake)
assert pk["title"] == "Neve 1073 preamp"
assert pk["price"] == 1200 and pk["price_text"] == "$1,200", pk
assert pk["return_note"], pk
assert isinstance(pk["checklist"], list)
empty = buy_packet.build(None)
assert empty["title"] == "" and empty["price_text"]
print("unit ok:", {k: v for k, v in pk.items() if v})

import dashboard
app = dashboard.app
H = {"X-GearScout-Test": "1"}
with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/packet?id=nope", headers=H)
    assert r.status_code == 200 and b"isn't in your saved list" in r.data, r.status_code
    favs = dashboard.favorite_listings(limit=300)
    if favs:
        f = favs[0]
        r = c.get("/packet?id=" + f["global_id"], headers=H)
        assert r.status_code == 200, r.status_code
        from markupsafe import escape
        assert str(escape(f["title"])).encode() in r.data, "title missing"
        print("real favorite ok:", f["title"][:50])
    else:
        print("no favorites to test")
    for p in ("/", "/favorites", "/compare"):
        r = c.get(p, headers=H)
        assert r.status_code == 200, (p, r.status_code)
        print(p, r.status_code)
print("ALL OK")
