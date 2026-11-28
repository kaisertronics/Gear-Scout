from scrapers.odd_gear import is_pa_install_gear

POS = [
    "Sure VocalMaster Tube PA with 6X10 Speaker Cabs. Works Great!",
    "Peavey PA head with 4x12 speaker cabinets",
    "Pair of speaker cabs for PA system",
    "Shure Vocal Master PA head",
]
NEG = [
    "Neve 1073 Mic Pre",
    "Yamaha NS-10 monitors",
    "Genelec monitors",
    "Avalon VT-737SP Tube Channel Strip",
    "Universal Audio 610 tube preamp",
    "Empirical Labs Distressor",
]
bad = 0
for t in POS:
    if not is_pa_install_gear({"title": t}):
        print("FAIL pos", t)
        bad += 1
for t in NEG:
    if is_pa_install_gear({"title": t}):
        print("FAIL neg", t)
        bad += 1
print("OK" if not bad else "FAILED %d" % bad)
