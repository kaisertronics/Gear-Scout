"""Local strip: ads with no stored photo go after ads with photos (stable, nothing dropped)."""
from scrapers.no_photo_tag import photos_first


def test_photos_first_stable():
    rows = [{"id": 1, "image_url": ""}, {"id": 2, "image_url": "http://x/a.jpg"},
            {"id": 3, "image_url": None}, {"id": 4, "image_url": "http://x/b.jpg"},
            {"id": 5, "image_url": "none"}, {"id": 6, "image_url": "http://x/c.jpg"}]
    out = photos_first(rows)
    assert [r["id"] for r in out] == [2, 4, 6, 1, 3, 5]
    assert len(out) == len(rows)


def test_edge_cases():
    assert photos_first([]) == []
    assert photos_first(None) == []
    same = [{"id": 1, "image_url": "http://x/a.jpg"}, {"id": 2, "image_url": "http://x/b.jpg"}]
    assert photos_first(same) == same


if __name__ == "__main__":
    test_photos_first_stable()
    test_edge_cases()
