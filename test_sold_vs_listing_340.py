import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import sold_low

T = "Peluso P12 Tube Microphone"

# listings say 50% under, sold median 1326, price 1220 -> 8% under: show
r = sold_low.vs_sold(T, 1220, 50, sold=(1326, 4))
assert r and r["pct"] == 8 and r["text"] == "vs sold ~$1,326: only 8% under", r
# gap under 15 points: hidden
assert sold_low.vs_sold(T, 700, 50, sold=(1326, 4)) is None
# too few sales: hidden
assert sold_low.vs_sold(T, 1220, 50, sold=(1326, 2)) is None
# asking above sold
r = sold_low.vs_sold(T, 1400, 50, sold=(1326, 3))
assert r and r["text"] == "vs sold ~$1,326: no discount", r
# bad input never raises
assert sold_low.vs_sold(None, 100, 50, sold=(1, 3)) is None
assert sold_low.vs_sold(T, None, 50, sold=(1326, 3)) is None
assert sold_low.vs_sold(T, 100, None, sold=(1326, 3)) is None
print("ok")
