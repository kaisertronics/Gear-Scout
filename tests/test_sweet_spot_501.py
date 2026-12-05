import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers import sweet_spot as S


def brand(t):
    return (t or "").split()[0].lower() if t else None


def fav(t, p):
    return {"title": t, "price": p, "url": "f" + t + str(p)}


def test_bands_need_three():
    st = [fav("neve a", 100), fav("neve b", 200), fav("neve c", 300), fav("api x", 500), fav("api y", 600)]
    b = S.bands(st, brand)
    assert "api" not in b
    assert b["neve"] == (150.0, 250.0)


def test_pick_filters():
    bm = {"neve": (150.0, 250.0)}
    c = [
        {"url": "1", "title": "neve ok", "price": "$200"},
        {"url": "2", "title": "neve high", "price": 900},
        {"url": "3", "title": "neve starred", "price": 200},
        {"url": "4", "title": "neve stale", "price": 200},
        {"url": "5", "title": "neve hidden", "price": 200, "hidden": 1},
        {"url": "6", "title": "api ok", "price": 200},
    ]
    out = S.pick(c, bm, brand, {"3"}, lambda r: r["url"] != "4")
    assert [o["url"] for o in out] == ["1"]


def test_limit():
    bm = {"neve": (1.0, 999.0)}
    c = [{"url": str(i), "title": "neve", "price": 100} for i in range(20)]
    assert len(S.pick(c, bm, brand, set(), lambda r: True)) == S.MAX_SHOWN


if __name__ == "__main__":
    test_bands_need_three()
    test_pick_filters()
    test_limit()
    print("ok")
