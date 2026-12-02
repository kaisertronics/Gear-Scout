from scrapers import drive_or_ship as d


def test_near_shows_gas():
    assert d.format_line(50, None) == "Drive ~$20 gas round trip"


def test_far_hides_gas():
    line = d.format_line(2000, None)
    assert "gas" not in line and "Too far" in line


def test_far_keeps_shipped_option():
    best = {"price": 800, "ship": 40, "total": 840, "site": "Reverb"}
    line = d.format_line(2000, best)
    assert "gas" not in line and "$800 + $40 on Reverb" in line


if __name__ == "__main__":
    test_near_shows_gas(); test_far_hides_gas(); test_far_keeps_shipped_option(); print("ok")
