from scrapers.pickup_checks import checklist_for

r = checklist_for("Telefunken ELA M 251 tube condenser microphone")
assert r and r["kind"] == "tube mic" and 4 <= len(r["items"]) <= 6, r
r = checklist_for("Royer R-121 ribbon mic")
assert r and r["kind"] == "ribbon mic" and any("phantom" in i for i in r["items"]), r
r = checklist_for("Neumann TLM 103 large diaphragm condenser mic with case")
assert r and r["kind"] == "large-diaphragm condenser", r
r = checklist_for("Neve 1073 mic preamp")
assert r and r["kind"] == "mic preamp", r
r = checklist_for("UREI 1176 compressor limiter")
assert r and r["kind"] == "compressor", r
r = checklist_for("Pultec EQP-1A equalizer")
assert r and r["kind"] == "EQ", r
r = checklist_for("Universal Audio Apollo Twin X Duo")
assert r and r["kind"] == "audio interface", r
assert checklist_for("Hosa XLR cable 25ft") is None
assert checklist_for("Boss DS-1 distortion guitar pedal") is None
assert checklist_for("Mic stand boom") is None
assert checklist_for("") is None
assert checklist_for(None) is None
assert checklist_for(123) is None
print("pickup_checks tests passed")
