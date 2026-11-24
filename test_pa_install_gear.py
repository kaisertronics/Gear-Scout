from scrapers.odd_gear import is_pa_install_gear, drop_odd_gear

hits = [
    "BSS Soundweb London BLU-100 Signal Processor 12x8 BLU link Audio DSP Working",
    "DBX driver Rack PX",
    "dbx DriveRack 260",
    "ART SLA1 power amplifier & FX audio Tube 01 preamp",
    "Crown XLS 1002 power amplifier",
    "QSC GX3 power amp",
    "Behringer EP2500 amplifier",
    "JBL line array speakers",
    "Speaker processor rack unit",
]
misses = [
    "Avalon VT-737sp Tube Channel Strip",
    "Dangerous Music D-BOX+ Monitor Controller & Summing Mixer",
    "dbx 160A compressor",
    "Neve 1073 preamp",
    "Universal Audio 6176",
    "RME Babyface Pro FS",
    "Rupert Neve 5057 Orbit Summing Mixer",
]
for t in hits:
    assert is_pa_install_gear({"title": t}), t
for t in misses:
    assert not is_pa_install_gear({"title": t}), t
assert not is_pa_install_gear({})

items = [{"title": t} for t in hits]
assert drop_odd_gear(items) == []
assert drop_odd_gear(items, lambda l: True) == items
keep = [{"title": t} for t in misses]
assert drop_odd_gear(keep) == keep
fav = {"title": hits[0], "favorite": True}
assert drop_odd_gear([fav]) == [fav]
mic = {"title": hits[0], "mic": "x"}
assert drop_odd_gear([mic]) == [mic]
print("OK")
