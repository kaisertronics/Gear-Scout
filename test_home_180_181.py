"""Items 180/181 (final): Home hides console parts (PM-1000 channel strips, even in the "Modded" strip)
and live-sound mixers; real studio gear stays. Renders the real Home route with the finders'
data replaced by test ads, and also checks the filter function directly.
Run inside the dashboard container (see CLAUDE.md testing notes)."""
from datetime import datetime, timezone

from scrapers.home_new_filter import strip_filter, HOME_STRIPS

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


PM = "Yamaha PM-1000 Stereo Pair Preamp Equalizer Channel Strips Modded with Treble EQ"
HIDE = [
    PM,
    "Soundcraft Spirit LX7 24 Channel Analog Mixing Console Live Studio Mixer",
    "Mackie SR24-4 4-Bus Mixing Console",
]
KEEP = [
    "Avalon VT-737sp Channel Strip",
    "Rupert Neve 5057 Orbit",
    "Mackie Onyx 12 mixer",
]
NOW = datetime.now(timezone.utc).isoformat()


def ad(i, title):
    return {"title": title, "url": "https://example.com/t180-%d" % i, "price": "$900", "price_num": 900,
            "source_name": "Craigslist", "first_seen": NOW, "age_days": 0, "posted_at": NOW,
            "description": "", "buy_sheet": {"cost": 900, "value": 1200, "pct": 25}}


# 1. The filter itself, on every Home strip.
for strip in HOME_STRIPS:
    if strip in ("parts_radar", "deals", "feed", "digest"):
        continue
    out = [l["title"] for l in strip_filter([ad(i, t) for i, t in enumerate(HIDE + KEEP)], strip)]
    check("strip %s hides PM-1000 modded strips" % strip, PM not in out)
    if strip != "mods":
        check("strip %s hides live mixers" % strip, not any(t in out for t in HIDE[1:]))
check("Avalon survives the filter (mods strip)",
      any("Avalon" in l["title"] for l in strip_filter([ad(1, KEEP[0])], "mods")))
check("Neve Orbit + small Onyx survive (new strip)",
      len(strip_filter([ad(2, KEEP[1]), ad(3, KEEP[2])], "new")) == 2)

# 2. The real Home route.
import dashboard

titles = HIDE + KEEP
real_cached = dashboard._cached_find
real_render = dashboard.render_template
seen = {}


def fake_find(name, fn, cfg, ttl=300):
    if name == "buy_sheet":
        return [{"item": "x", "listing": ad(50 + i, t)} for i, t in enumerate(titles)]
    return [ad(i, t) for i, t in enumerate(titles)]


def spy(name, *a, **ctx):
    if name == "home.html":
        for x in ctx.get("new") or []:
            if x.get("title") == PM:
                print("PM card keys:", {k: str(x.get(k))[:60] for k in ("favorite", "mic", "wanted", "hot", "tags")})
        for k, v in ctx.items():
            if isinstance(v, list):
                seen[k] = [x.get("title") for x in v if isinstance(x, dict)]
    return real_render(name, *a, **ctx)


dashboard._cached_find = fake_find
dashboard.render_template = spy
try:
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/?ships=1", headers={"X-GearScout-Test": "1"})
    check("Home renders (200)", r.status_code == 200)
    body = r.get_data(as_text=True)
    print("strips seen by the template:", {k: len(v) for k, v in seen.items() if v})
    print("PM-1000 found in:", [k for k, v in seen.items() if PM in v])
    for t in HIDE:  # parts_radar is a parts strip on purpose, so it is the one allowed place
        check("no studio strip holds: " + t[:50], not any(t in v for k, v in seen.items() if k != "parts_radar"))
        check("page html lacks: " + t[:50], t not in body)
    check("test ads reached the template (injection works)", any(KEEP[0] in v for v in seen.values()))
finally:
    dashboard._cached_find = real_cached
    dashboard.render_template = real_render

print("FAILS:", fails)
raise SystemExit(1 if fails else 0)
