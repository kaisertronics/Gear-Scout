"""Standalone test: python test_thin_comps_224.py"""
from scrapers import market_value, thin_comps

orig = (market_value._key, market_value.skip_listing, market_value.support_for_key)

SUP = {"a": (5, 0), "b": (2, 0), "c": (9, 2), "d": (1, 5), "e": (3, 0)}


def fake_key(t):
    t = (t or "").lower()
    if t.startswith("zzz"):
        return None
    return t.split()[0]


def fake_support(k):
    n, s = SUP[k]
    return {"n": n, "sold_n": s, "thin": False}


try:
    market_value._key = fake_key
    market_value.skip_listing = lambda t: t.startswith("skipme")
    market_value.support_for_key = fake_support
    titles = ["C one", "A two", "A dupe", "B three", "D four", "zzz nokey", "skipme x", "E five", None]
    SUP["skipme"] = (0, 0)
    out = thin_comps.thin_models(titles)
    names = [d["title"] for d in out]
    # sort: sold_n asc, then n asc, then title
    assert names == ["B three", "E five", "A two", "C one"], names
    assert all(d["sold_n"] < 3 for d in out)
    assert "A dupe" not in names and "zzz nokey" not in names and "skipme x" not in names
    assert "D four" not in names  # 5 sold prices: not a guess
    assert len(thin_comps.thin_models(titles, limit=2)) == 2
    assert thin_comps.thin_models([]) == [] and thin_comps.thin_models(None) == []
    # support lookup blowing up must not raise
    market_value.support_for_key = lambda k: 1 / 0
    assert thin_comps.thin_models(titles) == []
finally:
    market_value._key, market_value.skip_listing, market_value.support_for_key = orig
print("ok")
