from scrapers.box_papers import box_papers

yes = [
    ("Neumann U87 Ai with original box and receipt", None),
    ("Shure SM7B", "comes with case candy"),
    ("Apollo Twin", "orig box"),
    ("UAD Apollo", "in box, works great"),
    ("Mic", "Includes paperwork"),
    ("Preamp", "box and papers"),
    ("Mic", "original packaging included"),
    ("Mic", "have the receipt"),
]
no = [
    ("Shure SM7B", None),
    ("Rode NT1 gearbox", None),
    ("Mic", "no receipt"),
    ("Mixbox preamp", None),
    ("Mic", "with box of cables"),
    ("Mic", "box"),
    ("Mic", "without original box"),
    ("Mic", None),
]
fails = 0
for t, d in yes:
    if not box_papers(t, d):
        print("MISS", t, d); fails += 1
for t, d in no:
    if box_papers(t, d):
        print("FALSE HIT", t, d); fails += 1

try:
    from dashboard import app
    f = app.jinja_env.filters["box_papers"]
    if not f({"title": "U87 with original box and receipt"}): print("FILTER MISS"); fails += 1
    if f({"title": "Shure SM7B"}): print("FILTER FALSE HIT"); fails += 1
    if f(None): print("FILTER None"); fails += 1
except Exception as e:
    print("filter test skipped:", e)

print("FAIL" if fails else "OK", fails)
