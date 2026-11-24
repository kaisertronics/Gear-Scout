from scrapers.voltage_warning import needs_converter

POS = [
    ("Neve 1073 220V", None),
    ("Vintage preamp", "Runs on 230v, EU unit"),
    ("Tube compressor 240 V", ""),
    ("Teac reel to reel 100V Japan", None),
    ("Console", "100 volt Japanese unit"),
    ("Studio monitor", "This is an export model"),
    ("Amp", "export voltage version"),
]
NEG = [
    ("Preamp 100-240V", None),
    ("Compressor", "120V/240V switchable"),
    ("Mixer 110/220", None),
    ("Synth", "universal power supply"),
    ("Synth", "auto-switching 100V to 240V"),
    ("Pultec EQ", "115/230V selectable"),
    ("Plain ad", "no voltage info, 120V"),
    ("", None),
    (None, None),
    ("", ""),
]

bad = 0
for t, d in POS:
    if not needs_converter(t, d):
        print("MISSED", t, d)
        bad += 1
for t, d in NEG:
    if needs_converter(t, d):
        print("FALSE POSITIVE", t, d)
        bad += 1
print("FAILED" if bad else "OK", len(POS) + len(NEG), "cases")
raise SystemExit(1 if bad else 0)
