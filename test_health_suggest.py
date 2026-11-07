"""Pure-logic test for scrapers.telex_suggest brand-only suggestions. No network."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.telex_suggest import brand_only_terms, suggest_brand_models, suggest_terms


def term_for(title):
    words = title.split()
    return " ".join(words[:3])


def check(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


terms = ["stam", "phoenix audio", "ssl", "neve 1073", "vintage compressor", "api, neve"]
check(brand_only_terms(terms) == ["stam", "phoenix audio", "ssl"], brand_only_terms(terms))

titles = ["Phoenix Audio DRS-8 preamp", "SSL XLogic G384 channel", "Stam SA 273 pair",
          "SSL Fusion", "Neve 1073 clone", "Phoenix Audio Phoenix Audio"]
out = suggest_brand_models(terms, titles, term_for=term_for)
got = [(o["broad"], o["term"]) for o in out]
check(("phoenix audio", "Phoenix Audio DRS-8") in got, got)
check(("ssl", "SSL XLogic G384") in got, got)
check(("stam", "Stam SA 273") in got, got)
check(not any(t == "SSL Fusion" for _, t in got), "no-digit term must not be suggested: %s" % got)
check(not any(b == "neve 1073" for b, _ in got), got)

check(len(suggest_brand_models(["ssl"], ["SSL A%d 1" % i for i in range(30)], term_for=term_for)) <= 8, "cap")
check(suggest_brand_models([], titles, term_for) == [], "empty")
check(suggest_brand_models(terms, [], term_for) == [], "no titles")
check(suggest_brand_models(["ssl"], ["SSL G384 x"], term_for=lambda t: 1 / 0) == [], "errors swallowed")

# existing behaviour untouched
old = suggest_terms(["ssl"], ["SSL XLogic G384"], term_for=term_for)
check(old and old[0]["term"] == "SSL XLogic G384", old)
print("OK")
