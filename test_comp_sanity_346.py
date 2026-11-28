from scrapers import comp_sanity_check as c

fake = {"Neve 1073 preamp": "neve:1073", "Shure SM7B mic": "neumann:u87ai", "Teletronix LA-2A": "teletronix:la2a",
        "Mystery box": None}
of = lambda t: fake.get(t)
rows = [{"title": "Neve 1073 preamp", "price": 2000}, {"title": "Shure SM7B mic", "price": 300},
        {"title": "Teletronix LA-2A", "price": 1500}, {"title": "Mystery box", "price": 50},
        {"title": "Shure SM7B mic", "price": 300}]
r = c.find(rows, comp_of=of)
assert len(r) == 1 and r[0]["title"] == "Shure SM7B mic" and r[0]["comp"] == "neumann:u87ai" and r[0]["price"] == 300, r
assert c.find([{"title": "Neve 1073 preamp", "price": 1}], comp_of=of) == [], "matching pair not flagged"
assert c.find([]) == [] and c.find(None) == []
assert c.find([None, 5, "x", {"title": None}, {"title": "  "}, {"price": 3}, {"title": "Shure SM7B mic", "price": "bad"}],
              comp_of=of)[0]["title"] == "Shure SM7B mic"
assert c.find([{"title": "Shure SM7B mic", "price": 1}], comp_of=lambda t: 1 / 0) == []
print("PASS")
