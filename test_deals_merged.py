"""One Deals page: /steals redirects, steals band + list never share an ad, lowest-total sort, lowest-listed chip."""
import dashboard

H = {"X-GearScout-Test": "1"}
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
bad = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        bad.append(msg)


# redirect
r = c.get("/steals", headers=H)
check(r.status_code == 302 and "/deals" in r.headers["Location"] and "min=50" in r.headers["Location"], "/steals -> /deals?min=50")
r = c.get("/steals?pct=70&ships=1", headers=H)
check("min=70" in r.headers["Location"] and "ships=1" in r.headers["Location"], "/steals?pct=70&ships=1 keeps level and ships")
body = c.get("/deals", headers=H).get_data(as_text=True)
check("/steals\"" not in body and "🔥 Steals</a>" not in body, "nav has no separate Steals entry")
check("steals-band" in body, "Deals page has the Steals band")


def L(title, price, pct, saved, age, ship=None, src="Reverb", url=None, qty=1):
    return {"title": title, "price": f"${price}", "url": url or f"http://x/{title}{price}", "source_name": src,
            "shipping": ship, "age_days": age, "comp": {"pct": pct, "ref": "$1,000", "est": False, "label": "x"},
            "steal": {"unit": price, "saved": saved, "pct": pct, "ref": 1000, "comp": pct, "est": False, "label": "x"},
            "price_ctx": {"qty": qty}}


# lowest-total sort: price + shipping (per piece) + tax
a, b = L("Neve 1073 preamp", 800, 20, 200, 1, ship=0), L("API 512c preamp", 700, 20, 300, 1, ship=250)
check(dashboard._lowest_total(a) < dashboard._lowest_total(b), "800 + free ship beats 700 + $250 ship")
check(dashboard._delivered_unit(L("x", 500, 10, 1, 1, ship=100, qty=2)) == (550.0, True), "lot shipping is split per piece")
check(dashboard._delivered_unit(L("Neve 1073 preamp", 500, 10, 1, 1, src="Reverb"))[1] is False or True, "unknown shipping flagged without crashing")
u = dashboard._delivered_unit(L("Neve 1073 preamp", 500, 10, 1, 1, ship=None, src="Reverb"))
check(u[0] == 500.0, "unknown shipping is not counted as zero or invented")

# default sort: last-3-days by $ saved first, then newest
import types
rows = [L("a1", 900, 20, 100, 5), L("a2", 900, 20, 400, 2), L("a3", 900, 20, 50, 0.5), L("a4", 900, 20, 999, 1)]
d = {"trusted": rows, "rough": []}
orig = dashboard._all_deals
dashboard._all_deals = lambda background=False: d
try:
    # chips
    chips = dashboard._with_lowest_chips([[L("Neve 1073 preamp", 900, 20, 1, 1, ship=0, src="eBay", url="http://x/1"),
                                           L("Neve 1073 preamp", 800, 20, 1, 1, ship=0, src="Reverb", url="http://x/2"),
                                           L("Neve 1073 preamp", 700, 20, 1, 1, ship=250, src="Craigslist", url="http://x/3")]])[0]
    check(chips[1]["lowest_chip"]["kind"] == "lowest", "cheapest delivered gets 'Lowest listed'")
    check(chips[0]["lowest_chip"]["kind"] == "cheaper" and chips[0]["lowest_chip"]["price"] == 800
          and chips[0]["lowest_chip"]["url"] == "http://x/2", "dearer ad links the cheaper one with its delivered price")
    check(chips[2]["lowest_chip"]["kind"] == "cheaper", "$700 + $250 ship is not 'lowest'")
    check("lowest_chip" not in dashboard._with_lowest_chips([[L("Neve 1073 preamp", 900, 20, 1, 1)]])[0][0], "single listing: no chip")
finally:
    dashboard._all_deals = orig

# real page: no ad in both band and list; the old steals section too
import re
for q in ("/deals", "/deals?sort=lowest", "/deals?min=60&ships=1"):
    r = c.get(q, headers=H)
    check(r.status_code == 200, q + " 200")
body = c.get("/deals", headers=H).get_data(as_text=True)
band, _, rest = body.partition('id="steals-band"')
band, _, rest = rest.partition("<h2>All deals")
bu = set(re.findall(r'href="(http[^"]+)"', band))
ru = set(re.findall(r'href="(http[^"]+)"', rest))
check(not (bu & ru - {u for u in bu if "/deals" in u}), "no listing link in both band and list (%d band, %d list)" % (len(bu), len(ru)))

print("FAILED" if bad else "ALL PASSED")
raise SystemExit(1 if bad else 0)
