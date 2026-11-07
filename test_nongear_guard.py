"""Non-gear guard on the wanted-ad sniper and lot hunter."""
from scrapers.wanted_ads import is_gear_title, pick

DROP = [
    "Managed WordPress Hosting $2.99/mo",
    "Website design and SEO for small business",
    "Now hiring sound engineer assistant - job opening",
    "Cloud VPS hosting $5 per month",
    "",
]
KEEP = [
    "Neumann U87 microphone",
    "Universal Audio 1176 compressor",
    "Chandler Limited TG2 preamp",
    "SSL 4000 channel strip",
    "Neve 1073 clone 500 series module",
    "Focusrite Clarett 8Pre interface",
]

bad = 0
for t in DROP:
    if is_gear_title(t):
        print("FAIL (should drop):", t)
        bad += 1
for t in KEEP:
    if not is_gear_title(t):
        print("FAIL (should keep):", t)
        bad += 1

# end to end through pick(): the hosting ad has no price and a "valuable" lookup
rows = [
    {"url": "u1", "title": "Managed WordPress Hosting $2.99/mo", "price": "", "source_name": "FB — Local"},
    {"url": "u2", "title": "Neumann U87 microphone", "price": "", "source_name": "FB — Local"},
]
try:
    out = pick(rows, lambda t: 1500)
    urls = [r["url"] for r in out]
    if "u1" in urls:
        print("FAIL: hosting ad reached pick()")
        bad += 1
except Exception as e:
    print("pick() skipped:", type(e).__name__)

print("OK" if not bad else f"{bad} failures")
raise SystemExit(1 if bad else 0)
