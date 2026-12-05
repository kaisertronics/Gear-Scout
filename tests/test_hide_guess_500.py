import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.hide_guess import guess_reason

assert guess_reason("Fender Stratocaster American Standard") == "guitar"
assert guess_reason("Gibson Les Paul Studio") == "guitar"
assert guess_reason("Yamaha upright piano") == "not studio gear"
assert guess_reason("Pearl drum kit 5 piece") == "not studio gear"
assert guess_reason("Mogami XLR cable 25ft") == "accessory"
assert guess_reason("Neve 1073 clone preamp $4,500") == "too pricey"
assert guess_reason("Neve 1073 clone preamp $1,500") is None
assert guess_reason("Universal Audio Apollo Twin") is None
assert guess_reason("") is None
assert guess_reason(None) is None
print("ok")
