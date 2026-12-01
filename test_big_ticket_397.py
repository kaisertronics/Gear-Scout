from scrapers.big_ticket import pick, is_big_title

VALUE = {"v": 6000}
SALES = {"n": 4}


def val(t, d=None):
    return VALUE["v"]


def sales(t):
    return SALES["n"]


def ad(**kw):
    d = {"title": "Neve 1073 Preamp", "price": "$4,200", "shipping": 0, "url": "u1", "source_name": "Reverb"}
    d.update(kw)
    return d


def run(rows, v=val, s=sales, scam=None):
    return pick(rows, v, s, scam)


# kept: $4,200 vs $6,000 = 30% under, 4 sales
out = run([ad()])
assert len(out) == 1 and out[0]["lane"]["pct"] == 30
# shipping counts: 4,200 + 700 = 4,900 -> 18% under -> dropped
assert run([ad(shipping=700)]) == []
# under 25%
assert run([ad(price="$5,000")]) == []
# too cheap / too dear for the lane
assert run([ad(price="$1,500")], v=lambda t, d=None: 3000) == []
assert run([ad(price="$8,500")], v=lambda t, d=None: 15000) == []
# too few sales
assert run([ad()], s=lambda t: 2) == []
# no comp
assert run([ad()], v=lambda t, d=None: None) == []
# absurdly far under = wrong model / scam
assert run([ad(price="$2,100")], v=lambda t, d=None: 12000) == []
# sold / pending / auction
assert run([ad(sold=1)]) == [] and run([ad(pending=1)]) == []
assert run([ad(is_auction=True)]) == [] and run([ad(description="Auction ends soon")]) == []
# Canadian
assert run([ad(price="C$4,200")]) == [] and run([ad(country="CA")]) == []
# accessories / parts / lots
for t in ("Neve 1073 rack ears", "Neve 1073 for parts", "Neve 1073 lot of 3", "Neve 1073 pair",
          "SSL fader knobs", "Neve 1073 power supply", "WTB Neve 1073"):
    assert not is_big_title(t), t
    assert run([ad(title=t)]) == []
# not studio brand
assert not is_big_title("Fender Stratocaster")
assert is_big_title("Studer A807 tape machine") and is_big_title("ATC SCM20 monitors")
# scam flag
assert run([ad()], scam=lambda r, v, c: ["stolen photo"]) == []
# duplicates by url and best discount first
rows = [ad(url="a", price="$4,500"), ad(url="b", price="$3,600"), ad(url="a", price="$4,500")]
out = run(rows)
assert [r["url"] for r in out] == ["b", "a"]
print("OK")
