"""Tests for scrapers/hidden_brand_peek.py pure logic (fake data, no database)."""
from scrapers import hidden_brand_peek as H

BRANDS = {"acme": 5}
brand_of = lambda t: "acme" if "acme" in (t or "").lower() else ("other" if t else None)
parse = lambda p: float(p) if p not in (None, "") else None
VAL = {"Acme A": 1000, "Acme B": 1000, "Acme C": 1000}


def judge(title, unit):
    used = 1000 if "Acme" in title or "Other" in title else None
    if not used:
        return {"used": None, "pct": None, "kind": "no_value"}
    pct = round((1 - unit / used) * 100)
    kind = "too_good" if pct > 75 else ("deal" if pct >= 50 else None)
    return {"used": used, "pct": pct, "kind": kind}


def ad(title, price, url):
    return {"title": title, "price": price, "url": url, "source_name": "x"}


def main():
    cands = [
        ad("Acme A", 300, "u1"),          # 70% ok
        ad("Acme A", 100, "u2"),          # 90% too_good ok, biggest
        ad("Acme A", 350, "u3"),          # 65% ok (third of same model)
        ad("Acme B", 500, "u4"),          # 50% not enough
        ad("Other thing", 100, "u5"),     # brand not hidden
        ad("Acme C case", 100, "u6"),     # junk
        ad("Acme D", None, "u7"),         # no price
        ad("Nobody", 100, "u8"),          # no value / not hidden
    ]
    hits = H.pick(cands, BRANDS, brand_of, parse, judge, lambda t: "case" in t)
    assert [h["url"] for h in hits] == ["u2", "u1", "u3"], hits
    assert hits[0]["saving_pct"] == 90 and hits[0]["used"] == 1000
    rows = H.limit_rows(hits, {"u1", "u2", "u3"}, lambda t: t.lower(), 10)
    assert [r["url"] for r in rows] == ["u2", "u1"], rows  # max 2 per model
    assert "_row" not in rows[0]
    rows = H.limit_rows(hits, {"u1"}, lambda t: t.lower(), 10)  # stale dropped
    assert [r["url"] for r in rows] == ["u1"]
    assert H.limit_rows(hits, {"u1", "u2"}, lambda t: t.lower(), 1)[0]["url"] == "u2"
    assert isinstance(H.build_report(), dict) and "rows" in H.build_report()
    print("hidden_brand_peek: all tests passed")


main()
