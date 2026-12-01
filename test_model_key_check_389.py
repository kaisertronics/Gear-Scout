from scrapers import model_key_check as m

fake = {"A": "x:wide", "B": "x:tight", "C": "x:few"}
of = lambda t: fake.get(t)
rows = [{"title": "A", "price": p} for p in (100, 200, 500, 150, 120, 0, -5)]
rows += [{"title": "B", "price": p} for p in (100, 120, 140, 150, 160)]
rows += [{"title": "C", "price": p} for p in (10, 1000, 20, 30)]
r = m.find(rows, key_of=of)
assert len(r) == 1, r
assert r[0]["key"] == "x:wide" and r[0]["count"] == 5 and r[0]["low"] == 100 and r[0]["high"] == 500, r
assert r[0]["example"] == "A"
assert m.find([], key_of=of) == [] and m.find(None, key_of=of) == []
assert m.find([None, 5, {"title": None}, {"title": "A", "price": "bad"}], key_of=of) == []
assert m.find(rows, key_of=lambda t: 1 / 0) == []
many = [{"title": "k%d" % i, "price": p} for i in range(30) for p in (1, 10, 10, 10, 10)]
assert len(m.find(many, key_of=lambda t: t)) == 20
print("PASS")
