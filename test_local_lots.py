from scrapers.mixed_lot import multi_item_lot

LOTS = [
    "Huge Lot Of 27 Rupert Neve Designs SwiftMix Rev Fader Module *SEE *READ",
    "Lot of 5 Shure SM57",
    "12 units Behringer ADA8200",
    "Huge lot of preamps",
]
SINGLES = [
    "Neve 1073 DPA Preamp",
    "Universal Audio 610-B Tube Preamp",
    "API 500 series 16 channel rack",
    "Pair of Neumann KM184",
    "Lot of 2 SM57",
]

bad = [t for t in LOTS if not multi_item_lot(t)] + [t for t in SINGLES if multi_item_lot(t)]
for t in bad:
    print("WRONG:", t)
print("FAIL" if bad else "PASS")
raise SystemExit(1 if bad else 0)
