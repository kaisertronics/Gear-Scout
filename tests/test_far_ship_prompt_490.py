from scrapers.far_ship_prompt import far_ship_prompt, PROMPT


def test_far_no_ship_word_shows_prompt():
    assert far_ship_prompt(2105, "Facebook Marketplace", "Neve 1073 preamp", "Cash local") == PROMPT
    assert far_ship_prompt(501, "Craigslist", "UAD Apollo", None) == PROMPT


def test_near_or_unknown_distance_hidden():
    assert far_ship_prompt(500, "Facebook Marketplace", "Neve 1073") == ""
    assert far_ship_prompt(20, "Craigslist", "Neve 1073") == ""
    assert far_ship_prompt(None, "Craigslist", "Neve 1073") == ""
    assert far_ship_prompt("far", "Craigslist", "Neve 1073") == ""


def test_already_says_ship_hidden():
    assert far_ship_prompt(900, "Craigslist", "Neve 1073", "will ship") == ""
    assert far_ship_prompt(900, "Facebook Marketplace", "Neve 1073 - shipping available") == ""


def test_ebay_reverb_and_empty_title_hidden():
    assert far_ship_prompt(900, "eBay", "Neve 1073") == ""
    assert far_ship_prompt(900, "Reverb", "Neve 1073") == ""
    assert far_ship_prompt(900, "Craigslist", "") == ""


if __name__ == "__main__":
    for _n, _f in list(globals().items()):
        if _n.startswith("test_"):
            _f()
    print("ok")
