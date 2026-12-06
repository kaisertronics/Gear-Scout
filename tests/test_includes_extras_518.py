import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import includes_extras as ie

CASES = [
    # (title, description, expected)
    ("Universal Audio 1176 with original case and power supply", None, "includes case + PSU"),
    ("Neve 1073 DPX in flight case", None, "includes case"),
    ("Moog Subsequent 37 with hard case", None, "includes case"),
    ("Roland Juno-60 includes original box", None, "includes box"),
    ("Apollo Twin comes with power supply", None, "includes PSU"),
    ("Dave Smith OB-6 w/ road case + PSU", None, "includes case + PSU"),
    ("Neumann U87", "Comes with original hard case and the original box.", "includes case + box"),
    ("Shure SM7B no case", None, None),
    ("Focusrite Clarett without box", None, None),
    ("Pelican case", None, None),
    ("Power supply for Neve 500 series rack", None, None),
    ("Hard case only for Moog", None, None),
    ("PSU only for API lunchbox", None, None),
    ("Case for Prophet 6", None, None),
    ("Box only for Mackie console", None, None),
    ("Empty case for SM57", None, None),
    ("Power cable only", None, None),
    ("Great condition mic", "case not included", None),
    ("Plain old preamp", None, None),
    ("", None, None),
    (None, None, None),
]


def run():
    bad = []
    for title, desc, want in CASES:
        got = ie.extras(title, desc)
        if got != want:
            bad.append((title, desc, want, got))
    return bad


if __name__ == "__main__":
    b = run()
    print(f"{len(CASES) - len(b)}/{len(CASES)} passed")
    for x in b:
        print("FAIL", x)
    sys.exit(1 if b else 0)
