from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_ua610_matches():
    for t in ["Universal Audio 610 tube preamp", "UA 610-B Tube Preamp", "Universal Audio 2-610 Dual Tube Preamp",
              "Teletronix LA-610 mic preamp compressor", "UA LA-610 MkII", "Universal Audio 610B vintage"]:
        assert HB.kind_of(t) == "ua610", t


def test_ua610_others_excluded():
    for t in ["Teletronix LA-2A leveling amplifier", "Universal Audio LA-3A", "Neve 1073 preamp",
              "UA 610 plug-in bundle", "UAD 610 software", "Universal Audio 610 clone", "610 tube preamp replica",
              "Universal Audio 610 tubes only", "WTB UA 610", "2-610 wanted", "UA 610 for parts",
              "Universal Audio 610 power supply", "Universal Audio Apollo Twin X", "Shure SM57 610 ft cable",
              "Tascam 610 mixer", "Teletronix style 610 preamp"]:
        assert HB.kind_of(t) in (None, "la2a", "n1073", "apollo"), t
        assert HB.kind_of(t) != "ua610", t


def test_la2a_keeps_its_ads():
    assert HB.kind_of("Teletronix LA-2A") == "la2a"
    assert HB.kind_of("Universal Audio LA-2A and 610 preamp") == "la2a"


def test_ua610_select_cheapest_no_budget():
    out = HB.select([row("UA 610-B preamp", "$1,500"), row("Universal Audio 2-610", "$1,100"),
                     row("Teletronix LA-610", "$1,800")], junk_fn=nojunk)
    a = out["ua610"]
    assert [x["hunt"]["price"] for x in a] == [1100, 1500, 1800]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    assert out["la2a"] == [] and out["apollo"] == [] and out["n1073"] == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
