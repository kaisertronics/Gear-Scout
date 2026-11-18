from scrapers import near_miss as NM


def brand_of(t):
    return t.split()[0]


def price_of(p):
    return float(p) if p else None


def judge(title, price):
    used = 1000.0
    return {"used": used, "pct": round((1 - price / used) * 100)}


def r(title, price, url):
    return {"title": title, "price": price, "url": url, "source_name": "Craigslist"}


cands = [
    r("Vanguard V13", "700", "u1"),        # 30% -> in
    r("Vanguard V4", "510", "u2"),         # 49% -> in
    r("Vanguard V1", "480", "u3"),         # 52% -> real Best deal, not a near miss
    r("Vanguard V2", "800", "u4"),         # 20% -> too small
    r("Neumann U87", "650", "u5"),         # not a starred maker
    r("Vanguard V5 case", "650", "u6"),    # junk
    r("Vanguard V6", None, "u7"),          # no price
]
hits = NM.pick(cands, {"Vanguard"}, brand_of, price_of, judge, lambda row: "case" in row["title"])
assert [h["url"] for h in hits] == ["u2", "u1"], hits   # biggest saving first
assert all(NM.MIN_PCT <= h["saving_pct"] <= NM.MAX_PCT for h in hits)

rows = NM.limit_rows(hits, {"u1"}, lambda t: t, 10)     # only fresh survive
assert [x["url"] for x in rows] == ["u1"] and "_row" not in rows[0]

# per-model cap
many = [dict(title="Vanguard V13", url="x%d" % i, price=600, source="s", used=1000, saving_pct=40, brand="Vanguard")
        for i in range(5)]
assert len(NM.limit_rows(many, {h["url"] for h in many}, lambda t: t)) == NM.PER_MODEL

# real build never raises and gives the right shape
rep = NM.build_report()
assert "rows" in rep and isinstance(rep["rows"], list)
print("near-miss rows now:", len(rep["rows"]), "makers:", rep.get("brands"))
print("ok")
