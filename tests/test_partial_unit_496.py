"""Item 496: ads that are only PART of a full unit must not get Steal tags."""
from scrapers.steals import _PARTIAL_UNIT


def test_partial_titles_match():
    assert _PARTIAL_UNIT.search("Yamaha NS-10M (Pair) Cabinets/Crossovers")
    assert _PARTIAL_UNIT.search("Yamaha PM 1000 racked 1 channel with DI")


def test_normal_titles_do_not_match():
    for t in ("Neumann U87 Ai", "API 512c preamp", "Yamaha NS-10M studio monitors pair",
              "Focusrite ISA 428 4 channel preamp", "SSL 4000 channel strip"):
        assert not _PARTIAL_UNIT.search(t), t


if __name__ == "__main__":
    test_partial_titles_match()
    test_normal_titles_do_not_match()
    print("ok")
