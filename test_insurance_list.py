from scrapers import insurance_list as il

items = [
    {"id": "a", "title": "Neumann U87", "url": "http://x/1", "source": "Reverb", "paid": 1500,
     "status": "bought", "at": "2026-03-02T10:00:00+00:00"},
    {"id": "b", "title": "Sold thing", "paid": 300, "status": "sold", "at": "2026-01-01T00:00:00+00:00"},
    {"id": "c", "title": "API 512c", "paid": "$700.50", "status": "bought", "at": "2026-01-05T00:00:00+00:00",
     "serial": " 12345 "},
    {"id": "d", "title": "No date", "paid": 100, "status": "bought"},
]
out = il.rows(items)
assert [r["title"] for r in out["rows"]] == ["API 512c", "Neumann U87", "No date"], out
assert out["total"] == 2300.5, out["total"]
assert out["rows"][0]["serial"] == "12345"
assert out["rows"][1]["serial"] == ""
assert out["rows"][2]["date"] == ""
assert il.rows([]) == {"rows": [], "total": 0}
assert il.rows(None)["rows"] == []
print("ok")
