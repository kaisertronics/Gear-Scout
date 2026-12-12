"""Home lighting / decor (pendant, swag lights) is dropped from Home like other odd gear; real gear stays."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from odd_gear import drop_odd_gear, is_lighting_decor  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


PENDANT = "VINTAGE MID CENTURY 1960S DANISH MODERN WALNUT & Amber Glass SWAG PENDANT LIGHT"
SWAG = "Mid Century Modern Brutatist Vintage Hanging Swag Light Pull Chain Red Orange"
assert is_lighting_decor({"title": PENDANT})
assert not kept(PENDANT)
assert not kept(SWAG)
assert kept(PENDANT, favorite=True)
assert kept(SWAG, mic=True)
assert kept(SWAG, wanted=["swag light"])
assert kept("Neumann U87 Ai Large Diaphragm Condenser Microphone")
assert kept("Rane Light Meter")
assert kept("Mackie Onyx 1640i")
assert kept("Avalon VT-737SP Tube Preamp Compressor")
assert kept("Shure XLR gooseneck microphone with light ring")
assert not is_lighting_decor({"title": None})
print("ok")
