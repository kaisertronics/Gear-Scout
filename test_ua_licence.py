from scrapers.ua_licence import note, applies, NOTE

pos = [
    {"title": "Universal Audio Apollo Twin X Duo plugins included"},
    {"title": "UAD-2 Satellite", "description": "Comes with plug-ins, all registered"},
    {"title": "Universal Audio Arrow", "description": "Includes UAD plugins"},
    {"title": "UA Apollo Solo USB w/ plugins"},
    {"title": "Universal Audio Volt 276 interface", "description": "plug-ins included"},
    {"title": "UAD-2 Quad PCIe card", "description": "comes with plugins"},
]
neg = [
    {"title": "Universal Audio Apollo Twin", "description": "Works great, no plugins"},
    {"title": "Focusrite Scarlett 2i2 plugins included"},
    {"title": "Neve 1073 preamp", "description": "includes plugins"},
    {"title": "Universal Audio 1176 compressor", "description": "plugins included"},
    {"title": "Universal Audio Apollo Twin X", "description": "clean, boxed"},
    {},
    {"title": None, "description": 5},
]
for l in pos:
    assert applies(l) is True, l
    assert note(l) == NOTE, l
for l in neg:
    assert applies(l) is False, l
    assert note(l) is None, l
for bad in (None, "plugins included", 5, ["UAD plugins"], 3.2):
    assert applies(bad) is False
    assert note(bad) is None
print("ok")
