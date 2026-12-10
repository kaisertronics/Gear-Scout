from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_tape_matches():
    for t in ["Studer A80 RC 2-track reel to reel", "Studer A810 mastering recorder", "Studer A820 1/4 tape machine",
              "Studer B67 tube tape recorder", "Studer J37 4-track", "Studer A800 24 track",
              "Ampex ATR-102 1/2 inch mastering deck", "Ampex ATR 102", "Ampex MM-1200 24 track", "Ampex 351 tube recorder",
              "Ampex 440 reel to reel 2 track", "Ampex AG-440B", "Otari MX-5050 BII 8 track", "Otari MTR-90 II",
              "Otari MTR-10 1/4 inch", "Otari MX-5050 reel to reel"]:
        assert HB.kind_of(t) == "tape", t
        assert HB.is_tape_machine(t), t


def test_tape_negatives():
    for t in ["blank reel to reel tape", "Ampex 456 tape 10.5 reels", "Studer A80 head assembly", "Studer A80 headblock",
              "Otari MX-5050 pinch roller", "Ampex ATR-102 replacement heads", "Studer A810 belts and motors",
              "WTB Studer A80", "Otari MTR-90 for parts", "Studer A80 manual", "Ampex 350 circuit boards",
              "Studer mixing console", "Otari reel to reel", "Reel to reel tape recorder", "Ampex 456 blank tape"]:
        assert HB.kind_of(t) != "tape", t


def test_other_lanes_not_here():
    for t in ["Neumann U87 Ai", "Empirical Labs Distressor", "Teletronix LA-2A", "UREI 1176LN", "Pultec EQP-1A",
              "Neve 1073 preamp", "Ward Beck M446 module", "Universal Audio 610-B preamp", "Apollo Twin X Duo",
              "AudioScape ribbon mic", "API 512c 500 series module", "Sony C-37A mic", "Patch bay 48 point"]:
        assert HB.kind_of(t) != "tape", t
    assert HB.kind_of("Ward Beck M446 module") == "wardbeck"
    assert HB.kind_of("Universal Audio 610-B preamp") == "ua610"


def test_tape_select_cheapest_no_budget():
    out = HB.select([row("Studer A80 RC reel to reel", "$4,500"), row("Otari MX-5050 BII", "$1,200"),
                     row("Ampex ATR-102", "$5,800"), row("Studer A80 head assembly", "$300"),
                     row("blank reel to reel tape", "$60"), row("Ward Beck M446 module", "$900")], junk_fn=nojunk)
    a = out["tape"]
    assert [x["hunt"]["price"] for x in a] == [1200, 4500, 5800]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    assert [x["hunt"]["price"] for x in out["wardbeck"]] == [900]


def test_tape_freight_note():
    from scrapers import heavy_ship
    r = {"title": "Studer A80 RC reel to reel", "description": "Will ship freight, shipping available", "source_name": "eBay"}
    n = heavy_ship.note(r)
    assert n is None or "freight" in n


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
