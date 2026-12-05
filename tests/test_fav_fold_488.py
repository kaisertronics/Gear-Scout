"""Item 488: fold duplicate starred ads into one card (show-time only)."""
from scrapers.fav_fold import fold


def test_duplicate_merged():
    rows = [
        {"title": "Neumann U87 - Brooklyn", "price": "$2,000", "url": "http://a"},
        {"title": "Neumann U87 (Chicago)", "price": "$1,950", "url": "http://b"},
    ]
    out = fold(rows)
    assert len(out) == 1
    assert out[0]["copies"] == 2 and out[0]["copy_urls"] == ["http://b"]
    assert "copies" not in rows[0]  # input untouched


def test_different_items_kept():
    rows = [
        {"title": "Neumann U87", "price": 2000, "url": "http://a"},
        {"title": "Neumann U87", "price": 1500, "url": "http://b"},
        {"title": "Neumann U67", "price": 2000, "url": "http://c"},
    ]
    out = fold(rows)
    assert len(out) == 3
    assert all("copies" not in r for r in out)


def test_empty():
    assert fold([]) == []
    assert fold(None) == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
