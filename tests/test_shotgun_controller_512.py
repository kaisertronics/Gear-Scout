"""Shotgun/camera mics and USB DAW controllers leave Home strips; real studio gear stays."""
from scrapers.odd_gear import is_shotgun_mic, is_usb_controller, drop_odd_gear

DROP = ("Sennheiser MKE 600 Shotgun Condenser Mic, Low Cut Filter, XLR 3-Pin, Black",
        "Yamaha Yamaha CC1 USB Controller with Motorized Fader and Stream Deck - 2026 Black")
KEEP = ("Neumann U87 Ai Large Diaphragm Condenser Microphone",
        "Sennheiser MD 421 Dynamic Microphone",
        "Avalon VT-737sp Tube Channel Strip",
        "Universal Audio Apollo x8p Audio Interface")


def test_detectors():
    assert is_shotgun_mic({"title": DROP[0]})
    assert is_usb_controller({"title": DROP[1]})
    for t in KEEP:
        assert not is_shotgun_mic({"title": t}), t
        assert not is_usb_controller({"title": t}), t


def test_drop_odd_gear():
    out = drop_odd_gear([{"title": t} for t in DROP + KEEP])
    assert [l["title"] for l in out] == list(KEEP)
    # favorite / Telex-wanted are kept
    assert len(drop_odd_gear([{"title": DROP[0], "favorite": True}])) == 1
    assert len(drop_odd_gear([{"title": DROP[1]}], wanted=lambda l: True)) == 1


if __name__ == "__main__":
    test_detectors()
    test_drop_odd_gear()
    print("ok")
