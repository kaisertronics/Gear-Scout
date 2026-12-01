import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import lot_overcomp as LO, market_value as mv

mv.value = lambda title, desc=None: (342.0, 10)

big = {"title": "Just listed, 4 Sennheiser 421 Microphones", "price": "$1,500"}
ok = {"title": "4 Sennheiser 421 Microphones", "price": "$900"}
nocount = {"title": "Sennheiser 421 Microphone", "price": "$1,500"}
star = dict(big, favorite=True)
noprice = {"title": "4 Sennheiser 421 Microphones", "price": ""}

assert LO.count("4 Sennheiser 421") == 4
assert LO.count("Neumann U87 x3") == 3
assert LO.count("lot of 5 mics") == 5
assert LO.count("set of 3 preamps") == 3
assert LO.count("matched pair SM81") == 2
assert LO.count("Sennheiser 421") is None
assert LO.count("2 channel preamp") is None
assert LO.keep_rows([big, ok, nocount, star, noprice]) == [ok, nocount, star, noprice]
assert LO.keep_rows([{"title": None}]) == [{"title": None}]
print("OK")
