from scrapers import gone_fast as G


def row(src, first, sold, t="Ad"):
    return {"source_name": src, "title": t, "url": "http://x/" + t, "first_seen": first, "sold_at": sold}


def main():
    rows = [
        row("eBay", "2026-11-01T00:00:00+00:00", "2026-11-01T10:00:00+00:00", "a"),
        row("eBay", "2026-11-02T00:00:00+00:00", "2026-11-02T20:00:00+00:00", "b"),
        row("Reverb", "2026-11-01T00:00:00+00:00", "2026-11-05T00:00:00+00:00", "c"),
        row("Reverb", "bad", "2026-11-05T00:00:00+00:00", "d"),
        row("Reverb", "2026-11-05T00:00:00+00:00", "2026-11-01T00:00:00+00:00", "e"),
    ]
    r = G.summarize(rows)
    assert r["ok"] and r["total"] == 3, r
    assert [s["name"] for s in r["sources"]] == ["eBay", "Reverb"], r
    assert r["sources"][0]["median_hours"] == 15.0
    assert r["sources"][0]["median_text"] == "about 15 hours"
    assert r["sources"][1]["median_text"] == "about 4.0 days"
    assert r["sources"][0]["examples"][0]["title"] == "a"
    e = G.summarize([])
    assert not e["ok"] and e["note"] and e["sources"] == []
    assert G.find(db_path="/nonexistent/x.db")["ok"] is False
    print("ok")


main()
