from scrapers.odd_gear import is_sports_card, drop_odd_gear
from scrapers.enrich import _NOT_AUDIO

drops = [
    "Topps 2026 NFL Topps Chrome Pulsar Refractor 4-Card Lot Beck Ward Tua Shough",
    "5 Card Lot- Wild Card Matte C. Beck, C. Ward, Tet McMillan, D. Gabriel, Bowers",
    "2026 Topps chrome Activators NFL 3-Card Lot David Bailey Carson Beck Cam Ward",
]
keeps = [
    "Ward-Beck M345 mic preamp",
    "RME HDSPe AIO PCIe sound card",
    "Universal Audio UAD-2 DSP card",
    "Focusrite RedNet Dante card for Pro Tools HD",
    "Avid HDX expansion card",
    "Neve 1073 preamp",
    "Digigram card reader audio interface",
]
for t in drops:
    assert is_sports_card({"title": t}), t
    assert _NOT_AUDIO.search(t), t
    assert drop_odd_gear([{"title": t, "wanted": ["Ward-Beck"]}], lambda l: True) == [], t
for t in keeps:
    it = [{"title": t}]
    assert not is_sports_card(it[0]), t
    assert not _NOT_AUDIO.search(t), t
    assert drop_odd_gear(it) == it, t
print("OK")
