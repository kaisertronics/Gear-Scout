from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_phase2_matches():
    for t in ["Peluso 14 tube microphone", "Peluso Model 14 mic", "Vanguard V12 condenser microphone",
              "Advent microphone vintage", "Great American Audio GAP ribbon mic", "GAP ribbon microphone",
              "Neumann U47 FET microphone", "Neumann U 47 fet mic", "Neumann U47fet", "Peluso 14 like new",
              "Sony C-56 microphone"]:
        assert HB.is_phase2_mic(t), t


def test_phase2_negatives():
    for t in ["Peluso 22 47 tube mic", "Peluso 2247 LE", "Peluso 14 clone", "Peluso 14 style microphone",
              "Vanguard V12 shock mount only", "Vanguard V12 case only", "Vanguard V12 cable for",
              "Neumann U47 FET capsule only", "Neumann U47 FET replacement capsule", "Neumann U47 FET for parts",
              "WTB Neumann U47 FET", "Wanted: Peluso 14", "Neumann U47 FET replica", "U47 FET type mic",
              "Neumann U47 FET plugin", "Advent calendar", "Advent speakers", "Neumann U87 Ai",
              "Neumann U47 tube", "GAP preamp", "Peluso preamp"]:
        assert not HB.is_phase2_mic(t), t


def test_overlap_rules():
    assert HB.kind_of("Neumann U47 FET microphone") == "phase2"
    assert HB.kind_of("Peluso 14 microphone") == "phase2"
    assert HB.kind_of("Vanguard V12 microphone") == "phase2"
    assert HB.kind_of("Neumann U87 Ai") == "u87"
    assert HB.kind_of("Sony C-56 microphone") == "sonyc"  # earlier lane keeps it: not listed twice
    assert HB.kind_of("Studer A80 RC reel to reel") == "tape"
    assert HB.kind_of("Pultec MEQ-5") == "eq"


def test_phase2_select_cheapest_no_budget_no_double_list():
    out = HB.select([row("Neumann U47 FET microphone", "$5,500"), row("Peluso 14 tube mic", "$3,500"),
                     row("Vanguard V12 microphone", "$1,200"), row("Peluso 14 clone", "$300"),
                     row("Sony C-56 microphone", "$2,000")], junk_fn=nojunk)
    a = out["phase2"]
    assert [x["hunt"]["price"] for x in a] == [1200, 3500, 5500]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    assert [x["hunt"]["price"] for x in out["sonyc"]] == [2000]
    assert not any("C-56" in x["title"] for x in a)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
