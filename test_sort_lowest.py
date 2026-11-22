"""Lowest-price sort on every ad page: the shared helper (delivered price, lots, no price last),
and each page's Sort control + ordering (?sort=lowest)."""
import dashboard
from dashboard import _delivered_unit, _lowest_total, sort_lowest

H = {"X-GearScout-Test": "1"}
bad = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        bad.append(msg)


def L(title, price, ship=None, qty=1, src="Reverb", **kw):
    return {"title": title, "url": f"http://x/{title}", "price": price, "shipping": ship, "source_name": src,
            "price_ctx": {"qty": qty}, **kw}


# ---- helper ordering
cheap_far = L("A", "$700", ship=250)       # 950 delivered
dear_free = L("B", "$800", ship=0)         # 800 delivered
nope = L("C", None)                        # no price
free = L("D", "Free")                      # unparsable
lot = L("E", "$900", ship=100, qty=2)      # (900/2)+(100/2) = per piece
check(_delivered_unit(dear_free) == (800.0, True), "own price + free shipping")
check(_delivered_unit(cheap_far)[0] == 950.0, "price + listed shipping")
check(_delivered_unit(L("x", "$500", ship=100, qty=2, price_ctx={"qty": 2, "unit_value": 250.0}))[0] == 300.0,
      "pair: unit price + shipping split per piece")
check(_delivered_unit(lot)[0] == 500.0, "lot priced per piece from the total (no unit_value)")
check(_delivered_unit(L("F", 450.0))[0] == 450.0 and _delivered_unit(L("G", 0.0))[0] is None, "a numeric price (not text) works")
check(_delivered_unit(nope)[0] is None and _delivered_unit(free)[0] is None, "missing/unparsable price has no delivered price")
check(_delivered_unit({"title": "x", "url": "u", "price": "$100", "steal": {"unit": 90}})[0] == 90.0, "Deals' steal unit still wins")
order = [x["title"] for x in sorted([nope, cheap_far, free, dear_free, lot], key=_lowest_total)]
check(order == ["E", "B", "A", "C", "D"], f"cheapest delivered first, no price last (got {order})")
check(_lowest_total(L("a", "$100")) < _lowest_total(L("b", "$100", ship=5)), "shipping breaks a price tie")

# ---- grouped data: sort inside every group, input untouched
page = {"new": [cheap_far, dear_free, nope],
        "groups": [("Reverb", [dear_free, lot]), ("eBay", [nope, cheap_far])],
        "pairs": [(cheap_far, "why"), (dear_free, "why")],
        "view": [{"term": "t", "fresh": [cheap_far, lot], "old": [nope, dear_free]}],
        "n": 3, "q": "x"}
out = sort_lowest(page)
t = lambda xs: [x["title"] for x in xs]
check(t(out["new"]) == ["B", "A", "C"], "single list sorted whole")
check([t(g[1]) for g in out["groups"]] == [["E", "B"], ["A", "C"]] and [g[0] for g in out["groups"]] == ["Reverb", "eBay"],
      "per-source groups sort inside, group order kept")
check([p[0]["title"] for p in out["pairs"]] == ["B", "A"], "(ad, why) pairs sort by the ad")
check(t(out["view"][0]["fresh"]) == ["E", "A"] and t(out["view"][0]["old"]) == ["B", "C"], "folds inside dicts sort")
check(out["n"] == 3 and out["q"] == "x", "non-ad data untouched")
check(t(page["new"]) == ["A", "B", "C"] and t(page["groups"][0][1]) == ["B", "E"], "input (cached data) not modified")

# ---- every ad page: control shown, every list of ads ascending
final = {}
orig = dashboard._flask_render_template


def grab(name, **ctx):
    final["name"], final["ctx"] = name, ctx
    return orig(name, **ctx)


dashboard._flask_render_template = grab
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

PAGES = ["/", "/?inbox=1", "/?all=1", "/deals", "/mics", "/search?q=neve", "/favorites", "/telex", "/lowest",
         "/outboard", "/starred-new", "/second-chance", "/meetup", "/sweetwater", "/overseas", "/fb-posts",
         "/model?q=neve", "/wanted"]


def ad_lists(v, depth=0, out=None):
    out = [] if out is None else out
    if depth > 6:
        return out
    if isinstance(v, dict) and not dashboard._is_ad(v):
        for x in v.values():
            ad_lists(x, depth + 1, out)
    elif isinstance(v, (list, tuple)):
        rows = [dashboard._row_ad(x) for x in v]
        if len(v) > 1 and all(rows):
            out.append(rows)
        else:
            for x in v:
                ad_lists(x, depth + 1, out)
    return out


for url in PAGES:
    sep = "&" if "?" in url else "?"
    final.clear()
    r = c.get(url + sep + "sort=lowest", headers=H)
    ok = r.status_code == 200 and "name" in final
    check(ok or r.status_code in (302, 404), f"{url}?sort=lowest loads ({r.status_code})")
    if not ok:
        continue
    body = r.get_data(as_text=True)
    has_list = bool(ad_lists(final["ctx"]))
    if has_list:
        check('id="sort-bar"' in body or "Lowest price" in body, f"{url}: Sort control with Lowest price")
        bad_lists = [ls for ls in ad_lists(final["ctx"])
                     if [_lowest_total(x) for x in ls] != sorted(_lowest_total(x) for x in ls)]
        check(not bad_lists, f"{url}: {len(ad_lists(final['ctx']))} ad lists all ascending by delivered price")
    else:
        print(f"note {url}: no ads on the page right now ({final['name']}); control checked only")
        check('id="sort-bar"' in body or "Lowest price" in body, f"{url}: Sort control with Lowest price (empty page)")
    # the usual order link must come back without the sort param
    if 'id="sort-bar"' in body:
        check("sort=lowest" in body, f"{url}: Lowest price link is ?sort=lowest")

r = c.get("/sources", headers=H)
check('id="sort-bar"' not in r.get_data(as_text=True), "/sources (lists sites, not ads) has no Sort bar")

# ---- sorted requests reuse the usual page's saved data and never rebuild or overwrite it
import time as _t
built = []
_orig_flask_render = dashboard._flask_render_template
def _route_probe(name, **ctx):
    built.append(name)
    return _orig_flask_render(name, **ctx)
dashboard._flask_render_template = _route_probe
dashboard._ctx_cache.clear()
c.get("/mics?term=zzz", headers=H)           # usual page: builds and saves its data
key = ("/mics", (("term", "zzz"),))
check(key in dashboard._ctx_cache, "usual page saved its data for the sorted view")
saved_at = dashboard._ctx_cache[key][0]
saved_ctx = dashboard._ctx_cache[key][2]
calls = []
real_mics = dashboard._mics_render
dashboard._mics_render = lambda *a, **k: calls.append(1) or real_mics(*a, **k)
r = c.get("/mics?term=zzz&sort=lowest", headers=H)
check(r.status_code == 200 and not calls, "sorted page did not rebuild the page (route not run)")
check(dashboard._ctx_cache[key][0] == saved_at and dashboard._ctx_cache[key][2] is saved_ctx,
      "sorted request left the saved data untouched")
check(('id="sort-bar"' in r.get_data(as_text=True)) or "Lowest price" in r.get_data(as_text=True),
      "sorted page served from saved data still has the Sort bar")
# too old: rebuilds once, then is reused again
dashboard._ctx_cache[key] = (_t.time() - dashboard._CTX_TTL - 5, dashboard._ctx_cache[key][1], saved_ctx)
c.get("/mics?term=zzz&sort=lowest", headers=H)
check(len(calls) == 1, "data older than the limit: page builds once")
c.get("/mics?term=zzz&sort=lowest", headers=H)
check(len(calls) == 1, "...and the next sorted view reuses it")
dashboard._mics_render = real_mics
dashboard._flask_render_template = _orig_flask_render

print("\nFAILED: %d" % len(bad) if bad else "\nall passed")
raise SystemExit(1 if bad else 0)
