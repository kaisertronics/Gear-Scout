from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_eq_detector_matches():
    for t in ["Pultec EQP-1A tube equalizer", "Pultec MEQ-5 midrange EQ", "Pultec HLF-3C filter", "Pultec EQH-2",
              "API 550A 3 band EQ", "API 550b equalizer", "Neve 1081 EQ module", "Neve 1084 rack EQ",
              "Neve 1073 EQ module", "Neve 31102 EQ", "Lang PEQ-2 equalizer", "Lang PEQ2", "Vintage Lang EQ"]:
        assert HB.is_outboard_eq(t), t


def test_eq_negatives():
    for t in ["Pultec style EQ clone", "Warm Audio EQP-WA", "Behringer Pultec-style EQ", "Pultec EQP-1A flight case",
              "Pultec rack ears", "Pultec tubes only", "Pultec replacement tubes 12AX7", "Pultec cable",
              "Pultec plugin", "API 550A for parts", "WTB Pultec EQP-1A", "Neve 1081 knobs", "Neve 1073 power supply",
              "Neve 8068 console with 1081 EQ", "Lang Guitars acoustic", "Waves Pultec plugin bundle",
              "Neve 1073 preamp", "API 512c preamp", "Rupert Neve Shelford EQ"]:
        assert not HB.is_outboard_eq(t), t


def test_kind_eq_and_no_overlap_with_existing_lanes():
    for t in ["Pultec MEQ-5", "Neve 1081 EQ", "Neve 1084 EQ", "Lang PEQ-2 equalizer", "Pultec HLF-3C"]:
        assert HB.kind_of(t) == "eq", t
    assert HB.kind_of("Pultec EQP-1A") == "eqp1a"
    assert HB.kind_of("API 550A EQ") == "api500"
    assert HB.kind_of("Neve 1073 EQ module") == "n1073"
    assert HB.kind_of("Studer A80 RC reel to reel") == "tape"
    assert HB.kind_of("Neumann U87 Ai") == "u87"


def test_eq_select_cheapest_no_budget():
    out = HB.select([row("Pultec MEQ-5 midrange EQ", "$2,400"), row("Neve 1081 EQ module", "$1,300"),
                     row("Lang PEQ-2 equalizer", "$3,900"), row("Pultec style EQ clone", "$400"),
                     row("Pultec MEQ-5 flight case", "$200"), row("Pultec EQP-1A", "$3,000")], junk_fn=nojunk)
    a = out["eq"]
    assert [x["hunt"]["price"] for x in a] == [1300, 2400, 3900]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    assert [x["hunt"]["price"] for x in out["eqp1a"]] == [3000]


def test_value_kind_neve_still_priced():
    assert HB.value_kind("Neve 1081 EQ module") == "neve"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
