import sqlite3
from scrapers import sold_snapshots as S, star_snapshot as SS

conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
SS._ensure(conn)
SS._backfilled.add("x")
SS.save_snapshot(conn, {"url": "u2", "global_id": "g2", "title": "Saved copy title",
                        "price": "$900", "source_name": "craigslist", "image_url": "a.jpg|b.jpg"})

favs = [{"global_id": "g1", "url": "u1", "title": "Kept"},
        {"global_id": "g2", "url": "u2", "title": "Row title", "price": "$1"},
        {"global_id": "g3", "url": "u3", "title": "Fallback", "price": "$50",
         "source_name": "ebay", "image_url": "z.jpg|y.jpg"}]
kept = [favs[0]]

# patch snapshot lookup to use the in-memory db
real = SS.get_snapshot
SS.get_snapshot = lambda url, c=None: real(url, conn)
out = S.build(favs, kept)
SS.get_snapshot = lambda url, c=None: None  # no real database in the later cases

assert [o["global_id"] for o in out] == ["g2", "g3"], out
assert out[0]["title"] == "Saved copy title" and out[0]["image_url"] == "a.jpg"
assert out[0]["source"] == "craigslist" and out[0]["label"] == "sold or removed"
assert out[1]["title"] == "Fallback" and out[1]["source"] == "ebay" and out[1]["image_url"] == "z.jpg"

many = [{"global_id": "x%d" % i, "url": "ux%d" % i, "title": "t"} for i in range(30)]
assert len(S.build(many, [])) == 12
assert S.build(None, None) == []
assert S.build(5, 5) == []
print("ok")
