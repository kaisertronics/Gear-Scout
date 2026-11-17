from scrapers.enrich import quantity

assert quantity("Shure VP64A microphone ×4") == 4
assert quantity("Shure VP64A microphone x4") == 4
assert quantity("AKG C414 mic ×2") == 2
assert quantity("Apollo x8 interface") == 1
assert quantity("Presonus Digimax 16x16") == 1
assert quantity("Lindell 17X preamp") == 1
assert quantity("Behringer X32 mixer") == 1
assert quantity("Shure SM57 microphone") == 1
print("ok")
