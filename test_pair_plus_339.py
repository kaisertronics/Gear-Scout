from scrapers.mixed_lot import multi_item_lot

YES = [
    "Avantone Pro CLA-10 Passive Studio Monitor Pair + CLA-200 Amp",
    "Yamaha NS-10M Pair & Amp",
    "Mackie HR824 Set + Mixer",
]
NO = [
    "Neumann U87 with case",
    "Rode NT5 matched pair",
    "KRK Rokit 5 pair + stands",
    "Shure SM57 pair + case",
    "Genelec 8030 pair & stands",
    "Rode NT5 Set + cables",
    "Avantone Mixcubes pair + original box",
    "Yamaha HS8 pair + power supply",
    "Focal Alpha 65 pair + cables",
    "Shure SM7B microphone",
]
for t in YES:
    assert multi_item_lot(t), t
for t in NO:
    assert not multi_item_lot(t), t
print("PASS")
