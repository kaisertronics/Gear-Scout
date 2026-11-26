from scrapers.untested_tag import tag, untested, LABEL

pos = [
    {"title": "Neve 1073 preamp untested"},
    {"title": "API 512c", "description": "Sold as is, not tested."},
    {"title": "Compressor", "body": "I haven't tested it, came from a studio"},
    {"title": "Compressor", "description": "Havent tested it"},
    {"title": "LA-2A", "description": "Never tested since I bought it"},
    {"title": "UNTESTED Tube mic"},
    {"title": "Mic", "description": "Haven’t tested"},
]
neg = [
    {"title": "Fully tested Neve 1073"},
    {"title": "API 512c", "description": "Tested and working great"},
    {"title": "Mic", "description": "Works perfectly, sold as is"},
    {"title": "Mic", "description": "tested"},
    {"title": "Mic", "description": "Fully tested, works"},
    {"title": "Mic", "description": "Tested working, never had issues"},
    {},
    {"title": None, "description": 5},
]
for l in pos:
    assert untested(l) is True, l
    assert tag(l) == LABEL, l
for l in neg:
    assert untested(l) is False, l
    assert tag(l) is None, l
for bad in (None, "untested", 5, ["untested"], 3.2):
    assert untested(bad) is False
    assert tag(bad) is None
print("ok")
