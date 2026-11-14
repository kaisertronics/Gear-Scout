from scrapers import quiet_sellers as q


def ad(title, seller, price, url=None):
    return {"title": title, "seller": seller, "price": price, "url": url or "u/" + title + seller, "source": "FB"}


ads = [
    ad("Peluso 22 251 mic", "Ann", 900),                 # one ad, under value -> listed
    ad("Vanguard V13 mic", "Bob", 700),                  # Bob has two -> out
    ad("Vanguard V4 mic", "Bob", 600),
    ad("Dachman Tuner stack", "Cy", 1500),               # over value -> out
    ad("Peluso shock mount", "Di", 40),                  # accessory/too cheap -> out
    ad("Advanced Audio CM-47", "Ed", 800),               # stale -> out
    ad("Neumann U87", "Fay", 500),                       # not a boutique maker -> out
    ad("United Studio 1176 clone", "Gus", 400),
]
values = {"Peluso 22 251 mic": 1500, "Dachman Tuner stack": 1200, "Advanced Audio CM-47": 1500,
          "United Studio 1176 clone": 450, "Peluso shock mount": 100}
out = q.find_quiet(ads, lambda t: values.get(t),
                   lambda a: a["seller"] != "Ed",
                   lambda t: "shock mount" in t.lower())
names = [o["seller"] for o in out]
assert names == ["Ann", "Gus"], names
assert out[0]["saving_pct"] == 40 and out[0]["value"] == 1500
assert q.find_quiet([], lambda t: 1, lambda a: True) == []
print("quiet_sellers ok")
