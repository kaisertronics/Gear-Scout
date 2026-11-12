"""AKG C414 generations get their own model keys (B-ULS, TL II, LTD);
XLS / XLII keep theirs and a plain C414 stays 'akg:c414'.
Run: python test_c414_generations.py"""
from scrapers.enrich import model_key, model_query

CASES = [
    ("AKG C414 B-ULS Condenser Microphone", "akg:c414buls"),
    ("AKG C414 B ULS Large Diaphragm", "akg:c414buls"),
    ("AKG C 414 BULS 90S - GOLD", "akg:c414buls"),
    ("AKG C414B-ULS Multi-Pattern Large Capsule", "akg:c414buls"),
    ("Vintage AKG C414B ULS microphone", "akg:c414buls"),
    ("AKG C414 B-ULS Large Diaphragm Cardioid Pad XLR Mic", "akg:c414buls"),
    ("AKG C414 TL-II Large Diaphragm", "akg:c414tlii"),
    ("AKG C414 TLII", "akg:c414tlii"),
    ("AKG C 414 TL II", "akg:c414tlii"),
    ("AKG C414 B-TL-2", "akg:c414tlii"),
    ("AKG C414 B ULS TLII Condenser Microphone", "akg:c414tlii"),
    ("AKG C414 LTD Reference Recording Microphone 60th Anniversary", "akg:c414ltd"),
    ("AKG C414 XLS", "akg:c414xls"),
    ("AKG C414 XLII matched pair", "akg:c414xlii"),
    ("AKG C414 XL II Condenser Microphone", "akg:c414xl"),
    ("AKG C414B XLS Large Diaphragm", "akg:c414bxls"),
    ("AKG C414 B XLS Condenser", "akg:c414"),
    ("AKG C414", "akg:c414"),
    ("AKG C414 Condenser Microphone", "akg:c414"),
]

for title, want in CASES:
    got = model_key(title)
    assert got == want, f"{title!r}: expected {want}, got {got}"

assert model_query("AKG C414 B-ULS Condenser Microphone").lower() == "AKG C414 B-ULS".lower(), model_query("AKG C414 B-ULS Condenser Microphone")
assert model_query("AKG C414B-ULS Multi-Pattern").lower() == "AKG C414 B-ULS".lower(), model_query("AKG C414B-ULS Multi-Pattern")
assert model_query("AKG C414 TLII").lower() == "AKG C414 TL II".lower(), model_query("AKG C414 TLII")
assert model_query("AKG C414 XLS").lower() == "AKG C414 xls".lower(), model_query("AKG C414 XLS")
print("ok", len(CASES), "cases")
