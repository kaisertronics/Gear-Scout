"""Item 487: 500-series price per slot / per module (stored data only)."""
from scrapers.slot_price import slot_line


def test_six_slot_chassis():
    assert slot_line("API 500-6B 6 slot 500 series lunchbox", 600) == "$100 per slot"
    assert slot_line("500 series lunchbox 6-slot chassis", "$600") == "$100 per slot"
    assert slot_line("Lunchbox 10 slot 500 series", 1000) == "$100 per slot"
    assert slot_line("500 series rack 8 space", 800) == "$100 per slot"


def test_module_lot():
    assert slot_line("Lot of 8 500 series modules", 800) == "$100 per module"
    assert slot_line("(8) 500 series modules API Neve", 1600) == "$200 per module"


def test_negatives():
    assert slot_line("API 512c 500 series mic preamp", 400) == ""
    assert slot_line("19 inch 6 slot rack mount case", 100) == ""
    assert slot_line("Used guitar pedal lot of 8", 200) == ""
    assert slot_line("Lot of 1 500 series module", 200) == ""


def test_missing_price():
    for p in (None, 0, "", "abc", -5):
        assert slot_line("6 slot 500 series lunchbox", p) == ""
    assert slot_line("", 500) == ""
    assert slot_line(None, 500) == ""


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
