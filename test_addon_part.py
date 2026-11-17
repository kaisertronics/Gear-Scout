"""Checks for scrapers/addon_part.py (plain asserts)."""
from scrapers.addon_part import addon_part

YES = [
    "Yamaha MY16-AE optional card",
    "Allen & Heath option card for SQ",
    "Midas expansion card DN32",
    "Behringer X-LIVE expansion module",
    "Dante card for Soundcraft Vi",
    "Digico option board",
    "Neutrik NC3FXX connector",
    "XLR connector",
    "NC3MXX",
    "Neutrik NC3MXX-B male XLR connector",
]
NO = [
    "Behringer X32",
    "Behringer X32 Digital Mixer with Dante card installed",
    "Neutrik Dante card installed X32 mixer",
    "Yamaha CL5 includes option card",
    "Yamaha QL1 with expansion card",
    "Neve 1073 preamp",
    "Shure SM57 microphone with XLR connector",
    "",
    None,
]

for t in YES:
    assert addon_part(t), "should tag: %r" % (t,)
for t in NO:
    assert not addon_part(t), "should NOT tag: %r" % (t,)
print("addon_part OK: %d tagged, %d untagged" % (len(YES), len(NO)))
