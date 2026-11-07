from scrapers.enrich import is_not_audio

JUNK = [
    "2006 Ford F150 Instrument Cluster Speedometer",
    "Chevy 350 Crate Engine",
    "Honda Civic Automatic Transmission",
    "Manual Transmission Toyota Tacoma",
    "Transmission Assembly 4L60E",
    "Transmission Control Module TCM",
    "Dodge Ram Gauge Cluster",
    "Ford Engine Block 5.0",
    "Engine Motor Mount Kit",
    "Engine Assembly LS3",
    "Engine Control ECM Module",
    "Ford ECM Computer",
    "Engine Harness Wiring Honda",
    "Alternator GM 160 amp",
    "Catalytic Converter Honda Accord",
    "Radiator Chevy Silverado",
    "Fuel Pump Assembly Ford",
    "Brake Caliper Front Left",
    "Rear Axle Assembly Jeep",
    "Holley Carburetor 600 cfm",
    "Turbocharger Garrett GT28",
    "Speedometer Cluster Mustang",
]

REAL = [
    "Roland Fantom sound engine",
    "Kemper Profiler engine",
    "Kemper Profiler Head",
    "Wireless transmission system Sennheiser",
    "Shure transmitter ULX-D",
    "Cluster of mics Neumann U87",
    "Neve 1073 preamp",
    "Universal Audio Apollo Twin X",
    "Focusrite Scarlett 18i20",
    "API 512c mic preamp",
]

bad = [t for t in JUNK if not is_not_audio(t)]
assert not bad, "junk not caught: %s" % bad
bad = [t for t in REAL if is_not_audio(t)]
assert not bad, "real gear wrongly blocked: %s" % bad
print("test_car_parts OK: %d junk, %d real" % (len(JUNK), len(REAL)))
