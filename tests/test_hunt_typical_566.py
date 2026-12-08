from scrapers import hunt_board as HB

TABLE = [
    {"kind": "wardbeck", "label": "Ward Beck", "n": 8, "median": 1000, "low": 500, "high": 2000},
    {"kind": "api", "label": "API 500", "n": 4, "median": 300, "low": 200, "high": 400},
    {"kind": "neve", "label": "Neve module", "n": 6, "median": None, "low": None, "high": None},
]


def test_under():
    c = HB.typical_chip("Ward Beck M446 module", 800, False, TABLE)
    assert c["pct"] == 20 and c["median"] == 1000 and c["kind"] == "wardbeck"
    assert c["text"] == "20% under typical Ward Beck ($1,000)"


def test_over():
    c = HB.typical_chip("Ward Beck M446 module", 1300, False, TABLE)
    assert c["pct"] == -30
    assert c["text"] == "30% over typical Ward Beck ($1,000)"


def test_about():
    c = HB.typical_chip("Ward Beck M446 module", 970, False, TABLE)
    assert c["text"].startswith("about typical")


def test_none_cases():
    assert HB.typical_chip("Ward Beck M446 module", 800, True, TABLE) is None
    assert HB.typical_chip("Ward Beck M446 module", 0, False, TABLE) is None
    assert HB.typical_chip("API 512c preamp 500 series", 250, False, TABLE) is None  # n < 5
    assert HB.typical_chip("Neve 1073 preamp module", 2000, False, TABLE) is None  # no median
    assert HB.typical_chip("Shure SM57", 100, False, TABLE) is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
