from scrapers.new_cheaper import build_table, new_cheaper

cache = {
    "v12:capi vp28": {"p": {"new": 1000.0, "new_basis": "Reverb new, median of 3"}, "at": 1},
    "v12:sm7b": {"p": {"new": 450.0, "new_basis": "Reverb new, median of 4"}, "at": 1},
    "v12:neve": {"p": {"new": 900.0, "new_basis": "x"}, "at": 1},
    "v12:rough thing 5": {"p": {"new": 300.0, "new_basis": "Reverb new, median of 1 (rough)"}, "at": 1},
    "v12:no new 9": {"p": {"new": None, "new_basis": "none"}, "at": 1},
    "bad": {"p": None},
}
t = build_table(cache)
assert ("capi", "vp28") in t and ("sm7b" in str(t))
assert ("neve",) not in t, "vague one-word model skipped"
assert ("rough", "thing", "5") not in t
assert all(k != ("no", "new", "9") for k in t)

assert new_cheaper("CAPI VP28 preamp", 1200, t) == {"new": 1000.0, "ask": 1200.0}
assert new_cheaper("Shure SM7B mic", 500, t)["new"] == 450.0
assert new_cheaper("CAPI VP28 preamp", 900, t) is None, "below new"
assert new_cheaper("CAPI VP28 preamp", 1000, t) is None, "equal to new"
assert new_cheaper("CAPI VP28 pair", 1200, t) is None, "not a single unit"
assert new_cheaper("CAPI VP28 x 2", 1200, t) is None
assert new_cheaper("CAPI VP28 preamp", None, t) is None, "no price"
assert new_cheaper("CAPI VP28 preamp", "abc", t) is None
assert new_cheaper("CAPI VP28 preamp", 5000, t) is None, "absurdly high"
assert new_cheaper("Some other mic", 5000, t) is None, "no match"
assert new_cheaper("Shure SM7B", 500, {}) is None, "no data"
assert new_cheaper("Shure SM7Bx", 500, t) is None, "whole word only"
assert new_cheaper("CAPI VP28 (2-pack)", 1200, t) is None
assert new_cheaper("Vintage CAPI VP28", 1200, t) is None
assert new_cheaper("CAPI VP28 with case & cables", 1200, t) is None
print("ok")
