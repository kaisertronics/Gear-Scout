from scrapers.odd_gear import is_pump_hvac, is_midi_keyboard, drop_odd_gear, wanted_by_main_gear

drops = [
    "Koolair AC Pump PM1000-115 Magnetic Drive",
    "M-Audio Keystation 88 es",
    "Pool pump centrifugal 1HP",
    "Quiet air compressor 5 gallon",
    "HVAC refrigerant gauge set",
    "Midi keyboard controller 61 keys",
    "Weighted keys 88 key controller keyboard",
]
keeps = [
    "Yamaha PM1000 console",
    "dbx 160 compressor",
    "Empirical Labs Distressor",
    "Universal Audio 1176 compressor",
    "Neve 1073 preamp",
    "Shure SM7B microphone",
    "Manley Variable Mu stereo compressor",
]
for t in drops:
    assert drop_odd_gear([{"title": t, "wanted": ["Pm1000"]}]) == [], t
    assert drop_odd_gear([{"title": t}]) == [], t
for t in keeps:
    it = [{"title": t}]
    assert drop_odd_gear(it) == it, t
    assert not is_pump_hvac(it[0]) and not is_midi_keyboard(it[0]), t

# A Telex term that names the item itself rescues it; stars and mic-focus keep it too.
kb = {"title": "M-Audio Keystation 88 es", "wanted": ["keystation"]}
assert drop_odd_gear([kb]) == [kb]
pm = {"title": "Koolair AC Pump PM1000-115 Magnetic Drive", "wanted": ["ac pump"]}
assert drop_odd_gear([pm], wanted_by_main_gear) == [pm]
fav = {"title": "M-Audio Keystation 88 es", "favorite": True}
assert drop_odd_gear([fav]) == [fav]
assert not is_pump_hvac({}) and not is_midi_keyboard({})
print("OK")
