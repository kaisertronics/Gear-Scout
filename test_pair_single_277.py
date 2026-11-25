"""Home gems / preamp strips compare a pair or set ad per piece, not its whole price against ONE unit's value.
Run in the container: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_pair_single_277.py"""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import gem_lane, preamp_lane
from scrapers.pair_guard import per_piece_cost

# helper: pair priced for both -> per piece; single / each / blank -> untouched
assert per_piece_cost("Neumann Km184 stereo microphone pair", None, 350) == (175, 2)
assert per_piece_cost("Neumann KM184 microphone", None, 350) == (350, 1)
assert per_piece_cost("Pair of Neumann KM184 mics $350 each", None, 350) == (350, 1)
assert per_piece_cost(None, None, 350) == (350, 1)
assert per_piece_cost("Pair of mics", None, None) == (None, 1)

VAL = lambda t: 645
OK = lambda t: True

# Pair of $645 mics asked $350 total: per piece $175 = 73% under (was shown as 46% under)
pair = {"url": "p", "title": "Neumann Km184 stereo microphone pair", "price": "$350"}
out = gem_lane.pick([pair], VAL, OK)
assert len(out) == 1, out
assert out[0]["lane"]["pct"] == 73, out[0]["lane"]
assert "each" in out[0]["finder_note"] and "for 2" in out[0]["finder_note"], out[0]["finder_note"]

# Pair asked $800 total ($400 each, 38% under): was dropped as "24% over", is now a gem
pair2 = {"url": "p2", "title": "Neumann Km184 stereo microphone pair", "price": "$480"}
out = gem_lane.pick([pair2], VAL, OK)
assert len(out) == 1 and out[0]["lane"]["pct"] == 63, out

# A single mic is unchanged: $350 vs $645 = 46% under, plain "ask" wording
single = {"url": "s", "title": "Neumann Km184 microphone", "price": "$350"}
out = gem_lane.pick([single], VAL, OK)
assert len(out) == 1 and out[0]["lane"]["pct"] == 46, out
assert "$350 ask" in out[0]["finder_note"]

# Same for the preamp strip
pre = {"url": "pp", "title": "Pair of Warm Audio WA73 preamps", "price": "$400"}
out = preamp_lane.pick([pre], lambda t: 600, OK)
assert len(out) == 1 and out[0]["lane"]["pct"] == 67, out
sp = {"url": "ps", "title": "Warm Audio WA73 preamp", "price": "$400"}
out = preamp_lane.pick([sp], lambda t: 600, OK)
assert len(out) == 1 and out[0]["lane"]["pct"] == 33, out
print("ok")
