from scrapers import home_junk_check as h

r = h.find(["Neve 1073 preamp", "Funko Pop lot", "Baseball card lot 1990", "NFL jersey XL",
            "Toyota stereo", "Toy piano", "toy piano", {"title": "Lego Technic"}, None, 5, ""])
words = {g["word"]: g for g in r}
assert "funko" in words and words["funko"]["count"] == 1
assert "baseball" in words and "card lot" in words and "jersey" in words and "nfl" in words
assert "lego" in words and "toy" in words
assert words["toy"]["count"] == 1, "duplicate title counted once; Toyota not matched"
assert all(len(g["examples"]) <= 2 for g in r)
assert h.find([]) == [] and h.find(None) == []
assert h.find(["Universal Audio 1176", "API 500 rack"]) == []
print("PASS")
