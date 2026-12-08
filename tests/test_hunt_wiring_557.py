from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_wiring_matches():
    for t in ["Neutrik patch bay 48 point", "Switchcraft TT patchbay", "ADC PBJ48 patch bay",
              "Whirlwind 24 channel snake 100ft", "XLR multicore snake 16 channel",
              "Middle Atlantic rack rails", "Studio rack shelf 19 inch audio", "Raxxess rack shelf"]:
        assert HB.kind_of(t) == "wiring", t


def test_wiring_junk_excluded():
    for t in ["Patch cable 6ft", "Guitar pedalboard with patch cables", "Drum rack hardware",
              "DJ rack mount case", "Server rack rails 4 post", "Rack rails for network cabinet",
              "Rack shelf", "MOTU Express XT USB MIDI Interface & Patchbay",
              "Lot of XLR Panel Mount Connector Heads Rack/Patchbay", "3.28ft DB25 to XLR Snake Cable","Patch bay wanted", "6ft Snake Cable, 4-Channel XLR",
              "Shure SCM262 Mic Mixer Rack Mount", "Neve summing mixer pro audio rack rails", "Patch bay for parts", "Snake plant in pot"]:
        assert HB.kind_of(t) is None, t


def test_wiring_other_lanes_win():
    assert HB.kind_of("Neve 1073 preamp") == "n1073"
    assert HB.kind_of("API 500 series lunchbox") == "api500"


def test_wiring_select_cheapest_and_floor():
    out = HB.select([row("Neutrik patch bay", "$90"), row("Switchcraft patchbay", "$250"),
                     row("Studio patch bay tiny", "$20"), row("Whirlwind 24 channel snake", "$300")],
                    junk_fn=nojunk)
    w = out["wiring"]
    assert [x["hunt"]["price"] for x in w] == [90, 250, 300]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in w)
    assert out["u87"] == [] and out["sonyc"] == [] and out["n1073"] == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
