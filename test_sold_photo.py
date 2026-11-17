import sqlite3
from scrapers.sold_photo import sold_photo_match

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE seen (url TEXT, image_url TEXT, source_name TEXT, seller TEXT, duplicate INTEGER DEFAULT 0)")
c.execute("CREATE TABLE confirmed_sales (url TEXT, title TEXT, price REAL, at TEXT)")


def add(url, img, src="Reverb", seller="a"):
    c.execute("INSERT INTO seen (url, image_url, source_name, seller) VALUES (?,?,?,?)", (url, img, src, seller))


add("https://reverb.com/item/1", "https://img.example/u87.jpg?w=300")
c.execute("INSERT INTO confirmed_sales VALUES ('https://reverb.com/item/1','U87',2000,'2026-11-01')")
add("https://reverb.com/item/2", "https://img.example/u87.jpg?w=800", seller="b")
add("https://reverb.com/item/3", "https://img.example/other.jpg")
add("https://www.ebay.com/itm/9", "https://img.example/u87.jpg", src="eBay", seller="c")
add("https://reverb.com/item/4", "https://img.example/placeholder.png")
add("https://reverb.com/item/5", "https://img.example/placeholder.png")
c.execute("INSERT INTO confirmed_sales VALUES ('https://reverb.com/item/5','x',500,'2026-11-01')")


def row(url, img, src="Reverb"):
    return {"url": url, "image_url": img, "source_name": src}


rows = [row("https://reverb.com/item/2", "https://img.example/u87.jpg?w=800"),
        row("https://reverb.com/item/1", "https://img.example/u87.jpg?w=300"),
        row("https://reverb.com/item/3", "https://img.example/other.jpg"),
        row("https://www.ebay.com/itm/9", "https://img.example/u87.jpg", "eBay"),
        row("https://reverb.com/item/4", "https://img.example/placeholder.png")]
out = sold_photo_match(c, rows)
assert out == {"https://reverb.com/item/2": 2000}, out
# stock photo on many sellers is ignored
for i in range(6):
    add(f"https://reverb.com/item/10{i}", "https://img.example/u87.jpg", seller=f"s{i}")
assert sold_photo_match(c, rows) == {}
assert sold_photo_match(c, []) == {}
print("ok")
