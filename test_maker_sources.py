from datetime import datetime, timedelta, timezone

from scrapers import maker_sources as MS

NOW = datetime(2026, 11, 18, 12, 0, tzinfo=timezone.utc)


def ago(d):
    return (NOW - timedelta(days=d)).isoformat()


def row(title, d, site):
    return {"title": title, "first_seen": ago(d), "source_name": site}


rows = [
    row("Vanguard V13 mic", 1, "Craigslist"),
    row("Vanguard V4 pair", 5, "Craigslist"),
    row("Vanguard V1", 10, "eBay"),
    row("Peluso 22 251", 3, "eBay"),
    row("AudioScape LA-2A", 40, "Reverb"),        # too old
    row("Neumann U87", 2, "Reverb"),               # not a starred maker
]
res = MS.pick(rows, NOW)
by = {m["maker"]: m for m in res["rows"]}
assert by["Vanguard"]["total"] == 3
assert by["Vanguard"]["counts"] == {"Craigslist": 2, "eBay": 1}
assert by["Peluso"]["counts"]["eBay"] == 1
assert res["sites"] == ["Craigslist", "eBay"], res["sites"]     # Reverb has no maker ads in 30 days
assert by["AudioScape"]["total"] == 0 and by["Serrano"]["total"] == 0   # zero rows still show
assert res["rows"][0]["maker"] == "Vanguard"                    # sorted by total, biggest first
assert len(res["rows"]) == 8

# collapse: 8 sites, top 6 kept, rest folded into "other"
many = [row("Vanguard V%d" % i, 1, "Site%d" % i) for i in range(8)]
many += [row("Peluso 22", 1, "Site0")]
res = MS.pick(many, NOW)
assert len(res["sites"]) == MS.TOP_SITES + 1 and res["sites"][-1] == "other"
assert res["sites"][0] == "Site0"
v = {m["maker"]: m for m in res["rows"]}["Vanguard"]
assert v["total"] == 8 and v["counts"]["other"] == 2
assert sum(v["counts"].values()) == v["total"]

print("OK")
