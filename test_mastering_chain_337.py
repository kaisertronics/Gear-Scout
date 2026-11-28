import sys
sys.path.insert(0, ".")
from scrapers.mastering_chain import is_chain_title, pick

good = ["SSL G Series Bus Compressor rack", "Smart Research C2 compressor", "Dangerous 2-Bus summing mixer",
        "Manley Massive Passive stereo EQ", "Neve 33609 compressor limiter", "API 2500 stereo compressor",
        "Folcrom passive summing", "Dbx 160 compressor", "Tube preamp Chandler"]
bad = ["SSL bus compressor cable", "Case for Dangerous 2-Bus", "WTB Massive Passive", "Neve 33609 for parts",
       "Summing mixer broken", "Neumann U87 tube mic", "Waves SSL bus compressor plugin", "Guitar tube preamp pedal",
       "Fairchild replacement tubes only", "", None, "Shure SM58"]
for t in good:
    assert is_chain_title(t), t
for t in bad:
    assert not is_chain_title(t), t

rows = [
    {"url": "a", "title": "SSL G Series Bus Compressor", "price": "$1,200"},   # 40% under 2000 -> keep
    {"url": "b", "title": "API 2500 compressor", "price": "$800"},             # under $1000 -> skip
    {"url": "c", "title": "Smart C2 compressor", "price": "$2,500"},           # over $2000 -> skip
    {"url": "d", "title": "Manley Massive Passive", "price": "$1,900"},        # 5% under 2000 -> skip
    {"url": "e", "title": "Neve 33609 compressor", "price": "$1,100"},         # 80% under? value 5000 -> 78% skip
    {"url": "f", "title": "Dangerous 2-Bus summing", "price": "$1,500"},       # unsupported -> skip
    {"url": "g", "title": "Dbx 160 cable", "price": "$1,500"},                 # junk -> skip
    {"url": "h", "title": "Folcrom summing", "price": "$1,000", "description": "Auction ends"},  # auction skip
    {"url": "i", "title": "Tube preamp Chandler", "price": "$1,300"},          # 35% under 2000 -> keep
    {"url": "a", "title": "SSL G Series Bus Compressor", "price": "$1,200"},   # duplicate url
]
values = {"SSL G Series Bus Compressor": 2000, "API 2500 compressor": 2000, "Smart C2 compressor": 3500,
          "Manley Massive Passive": 2000, "Neve 33609 compressor": 5000, "Dangerous 2-Bus summing": 2000,
          "Dbx 160 cable": 2000, "Folcrom summing": 2000, "Tube preamp Chandler": 2000}
out = pick(rows, lambda t: values.get(t), lambda t: "Dangerous" not in t)
assert [r["url"] for r in out] == ["a", "i"] or [r["url"] for r in out] == ["i", "a"], [r["url"] for r in out]
assert out[0]["lane"]["pct"] >= out[1]["lane"]["pct"]
assert out[0]["url"] == "a" and out[0]["lane"]["pct"] == 40
# per-piece guard: a pair ad at $3,000 total is out of range; a $1,800 pair is judged per piece (900 each vs 2000)
assert pick([{"url": "p", "title": "Pair of API 2500 compressors", "price": "$3,000"}], lambda t: 2000, lambda t: True) == []
print("ok")
