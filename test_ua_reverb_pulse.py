import sys
from datetime import datetime, timezone

sys.path.insert(0, "/tmp/gs")
from scrapers import ua_reverb_pulse as U

now = datetime.now(timezone.utc).isoformat()


def L(title, price, src="Reverb — All Used", url=None):
    return {"title": title, "price": price, "source_name": src, "url": url or "https://reverb.com/item/" + title[:12] + price}


rows = [
    L("Universal Audio Apollo x8 Heritage Edition", "$1,650"),
    L("Universal Audio Volt 4 Max Audio Interface", "$429"),
    L("Universal Audio Apollo Twin X", "$30"),               # parts-like: under 30% of value
    L("Universal Audio LA-2A", "no price"),                  # no usable price
    L("Universal Audio 4-710d", "$900", src="Craigslist"),   # not Reverb
    L("Fender Telecaster", "$500"),                          # not UA
    L("Universal Audio Apollo x8 Heritage Edition", "$1,650"),  # duplicate url
]
vals = {**{"Universal Audio X%d" % i: 150 for i in range(9)},
"Universal Audio Apollo x8 Heritage Edition": 1900, "Universal Audio Volt 4 Max Audio Interface": 430,
        "Universal Audio Apollo Twin X": 800}
vf = lambda t: (vals.get(t), 5)

out = U.pulse(rows, lambda xs: list(xs), vf)
assert [r["price"] for r in out] == [429.0, 1650.0], out
assert out[0]["verdict"] == "about used value", out[0]
assert out[1]["verdict"] == "13% under used value", out[1]

# freshness is the only gate: if keep drops everything, the panel is empty
assert U.pulse(rows, lambda xs: [], vf) == []
# keep_fn that blows up: empty, never an error
def boom(xs):
    raise RuntimeError("x")
assert U.pulse(rows, boom, vf) == []
# unknown value: nothing to compare against, so not shown
assert U.pulse([L("Universal Audio Satellite", "$700")], lambda xs: list(xs), lambda t: (None, 0)) == []
# limit and empty input
assert len(U.pulse([L("Universal Audio X%d" % i, "$%d" % (100 + i)) for i in range(9)], lambda xs: list(xs), vf, limit=3)) == 3
assert U.pulse([], lambda xs: list(xs), vf) == [] and U.pulse(None, lambda xs: list(xs), vf) == []
print("ok")
