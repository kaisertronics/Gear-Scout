"""Checks for scrapers/unnamed_outboard.py. Run: python test_unnamed_outboard_311.py"""
from scrapers.unnamed_outboard import identify

# Positive cases
r = identify("Vintage tube preamp rack")
assert r and r["guesses"] and len(r["guesses"]) <= 3, r
r = identify("Rack compressor", "Optical design, made in USA")
assert r and "opto" in r["reason"], r
r = identify("Studio EQ", "500 series lunchbox module")
assert r and "500-series" in r["reason"], r
r = identify("Channel strip", "Neve style, transformer, discrete")
assert r and r["guesses"][0].startswith("Neve"), r
r = identify("2 channel mic pre", "FET, made in England")
assert r and len(r["guesses"]) <= 3, r
r = identify("Opto compressor")
assert r and any("LA-2A" in g for g in r["guesses"]), r
r = identify("Vari-mu compressor rack")
assert r and "variable-mu" in r["reason"], r

# Branded -> None
for t in ["Neve 1073 preamp", "API 512c mic preamp", "Universal Audio 1176 compressor", "dbx 160 compressor",
          "Warm Audio WA73 preamp", "Behringer rack compressor", "ART Pro MPA tube preamp",
          "Distressor compressor", "Pultec style EQ"]:
    assert identify(t, "500 series, discrete, opto") is None, t

# Mics, cables, cases, parts, mixers -> None
for t in ["Tube microphone preamp cable", "Condenser mic with tube preamp", "Preamp rack case",
          "Compressor for parts", "Mixer with preamp and compressor", "Audio interface with mic preamps",
          "Preamp parts lot", "Studio monitor speaker EQ"]:
    assert identify(t, "discrete opto FET") is None, t

# No clue -> None
assert identify("Rack compressor") is None
assert identify("Studio EQ", "Works great, ships fast") is None
assert identify("Guitar") is None

# None / empty title
assert identify(None) is None
assert identify("") is None
print("ok")
