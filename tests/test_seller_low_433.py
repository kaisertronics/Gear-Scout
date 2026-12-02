import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers.seller_rep import low_flag

MSG = "low seller rating - check before buying"

for v in ("0|22", "85.5|10"):
    assert low_flag(v) == MSG, v
for v in ("89|9", "99.8|1200", "|50", None, "", "garbage", "90|50"):
    assert low_flag(v) is None, v

print("ok")
