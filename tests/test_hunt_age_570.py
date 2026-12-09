from scrapers import hunt_board as HB


def test_labels():
    assert HB.age_label(0) == "posted today"
    assert HB.age_label(1) == "1 day ago"
    assert HB.age_label(2) == "2 days ago"
    assert HB.age_label(12) == "12 days ago"


def test_unknown():
    assert HB.age_label(None) is None
    assert HB.age_label(-1) is None
    assert HB.age_label("x") is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
