from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_wardbeck_matches():
    for t in ["Ward Beck M446 console module", "WardBeck preamp modules pair", "Ward-Beck 24 channel console",
              "Vintage Ward Beck equalizer"]:
        assert HB.kind_of(t) == "wardbeck", t


def test_wardbeck_others_excluded():
    for t in ["WTB Ward Beck", "Ward Beck road case", "Ward Beck manual", "Ward Beck module for parts",
              "Ward Beck cable", "Ward beck wanted", "Neve 1073 preamp"]:
        assert HB.kind_of(t) != "wardbeck", t


def test_audioscape_matches():
    for t in ["AudioScape ribbon mic", "Audio Scape tube compressor", "Golden Age Project R1 ribbon mic",
              "GoldenAge Premier GA-73 preamp", "Golden Age compressor"]:
        assert HB.kind_of(t) == "audioscape", t


def test_audioscape_others_excluded():
    for t in ["Golden Age plug-in bundle", "WTB Golden Age preamp", "Golden Age Pre-73 MkII", "AudioScape cable",
              "Golden Age mic case"]:
        assert HB.kind_of(t) != "audioscape", t


def test_wardbeck_select_cheapest_no_budget():
    out = HB.select([row("Ward Beck M446 module", "$900"), row("Ward Beck console", "$600"),
                     row("Ward Beck preamp pair", "$1,400"),
                     row("Golden Age R1 ribbon", "$250"), row("AudioScape compressor", "$700")], junk_fn=nojunk)
    a = out["wardbeck"]
    assert [x["hunt"]["price"] for x in a] == [600, 900, 1400]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    b = out["audioscape"]
    assert [x["hunt"]["price"] for x in b] == [250, 700]
    assert all(x["hunt"]["limit"] is None for x in b)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
