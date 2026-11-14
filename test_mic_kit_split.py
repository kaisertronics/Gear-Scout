from scrapers.mic_kit_split import mic_alone

r = mic_alone("Neumann U87 microphone with shock mount and case", "", 2000, "mics")
assert r and r["alone"] == 1870 and r["parts"] == ["shock mount", "case"], r
assert "Mic alone" in r["label"]

r = mic_alone("Telefunken ELA M 251 tube microphone", "includes power supply, shock mount, flight case", 1500)
assert r and r["alone"] == 1500 - 165 - 70 - 60, r

assert mic_alone("Neumann U87 microphone", "just the mic", 2000) is None
assert mic_alone("Neumann U87 microphone no case", "shock mount included", 2000) is None
assert mic_alone("U87 mic without shock mount", "", 2000) is None
assert mic_alone("Neve 1073 preamp with case", "", 2000, "preamps") is None
assert mic_alone("Mic with shock mount", "", 100) is None
assert mic_alone("Tube mic with power supply and case", "", 150) is None  # would drop below 40%
assert mic_alone("Mic with case", "", None) is None
assert mic_alone(None, None, 500) is None
print("ok")
