import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import market_value, dated_values

DATED = {"neve 1073", "api 512c", "ssl xlogic"}


def fake_key(title):
    t = (title or "").lower()
    for k in ("neve 1073", "api 512c", "ssl xlogic", "fresh mic"):
        if k in t:
            return k
    return None


def fake_support(key):
    return {"dated": key in DATED, "sold_n": 2, "n": 5}


market_value._key = fake_key
market_value.support_for_key = fake_support
market_value.skip_listing = lambda t: "skipme" in (t or "")

titles = ["Neve 1073 pair", "NEVE 1073 single", "Fresh Mic U87", "API 512c", "API 512c skipme", "SSL xlogic", "", None, "unknown thing"]
out = dated_values.dated_models(titles)
names = [d["title"] for d in out]
assert "Neve 1073 pair" in names, names
assert "NEVE 1073 single" not in names, "dedupe failed"
assert "Fresh Mic U87" not in names, "non-dated included"
assert "API 512c skipme" not in names, "skipped listing included"
assert "API 512c" in names and "SSL xlogic" in names, names
assert len(out) == 3, out
assert set(out[0]) == {"title", "sold_n", "n"}
assert dated_values.dated_models(["API 512c skipme"]) == [], "skip_listing ignored"
assert len(dated_values.dated_models(titles, limit=2)) == 2
assert dated_values.dated_models(titles, limit=0) == []
assert dated_values.dated_models(None) == []


def boom(key):
    raise RuntimeError("x")


market_value.support_for_key = boom
assert dated_values.dated_models(titles) == []
print("OK test_dated_models_228")
