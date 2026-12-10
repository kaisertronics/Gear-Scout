from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_maker_of_known_and_extra():
    assert HB.maker_of("Peluso 22 251 mic") == "peluso"
    assert HB.maker_of("Warm Audio WA-87 R2") == "warm-audio"
    assert HB.maker_of("Vanguard V13 condenser") == "vanguard"
    assert HB.maker_of("sE Electronics sE2200 mic") == "se-electronics"
    assert HB.maker_of("sE2200a II") == "se-electronics"
    assert HB.maker_of("Advanced Audio CM-1") == "advanced-audio"
    assert HB.maker_of("Random thing") is None


def test_starred_makers_needs_two_and_skips_lane_makers():
    stars = ["Peluso 22 251", "Peluso 2247", "Vanguard V13", "Warm Audio WA-87", "Warm Audio WA-14",
             "Neumann U87", "Neumann TLM 103", "Pultec EQP-1A", "Pultec MEQ-5", "Neve 1073"]
    got = HB.starred_makers(stars)
    assert got == {"peluso": 2, "warm-audio": 2}
    assert list(HB.starred_makers(stars + ["Peluso 12"]))[0] == "peluso"


def test_maker_select_cheapest_spread_and_filters():
    rows = [row("Peluso 22 251 mic preamp", "$2,400"), row("Peluso 2247 LE compressor", "$1,300"),
            row("Peluso flight case", "$200"), row("WTB Peluso 22 251", "$900"),
            row("Peluso lot of 3 mics", "$900"), row("Peluso P-87", "$20"),
            row("Warm Audio WA-87 R2", "$500"), row("Warm Audio WA73 preamp", "$400"),
            row("Vanguard V13", "$700"), row("Neumann U87", "$3,000")]
    out = HB.maker_select(rows, {"peluso": 2, "warm-audio": 2}, junk_fn=nojunk)
    assert [x["hunt"]["price"] for x in out["peluso"]] == [1300, 2400]
    assert [x["title"] for x in out["warm-audio"]] == ["Warm Audio WA-87 R2"]  # WA73 belongs to the 1073 lane
    assert "vanguard" not in out
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None and x["hunt"]["kind"] == "maker"
               for x in out["peluso"])


def test_maker_select_caps_ads_and_dedupes():
    rows = [row("Warm Audio WA-87 R2 #%d" % i, "$%d" % (500 + i)) for i in range(20)]
    rows.append(row("Warm Audio WA-87 R2 #0", "$500"))
    out = HB.maker_select(rows, {"warm-audio": 2}, junk_fn=nojunk)
    assert len(out["warm-audio"]) == HB.MAKER_MAX_ADS
    assert out["warm-audio"][0]["hunt"]["price"] == 500


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
