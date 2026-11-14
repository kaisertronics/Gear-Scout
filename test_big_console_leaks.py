"""Full-size consoles (Mackie 32.4, Mackie TT-24) may show on Home only in the
"Preamps & consoles" strip. Run inside the dashboard container (cwd = project copy)."""
import re
import sys
sys.path.insert(0, ".")
from scrapers.home_new_filter import HOME_STRIPS, strip_filter

BIG = ["Mackie 32.4 32 channel mixing console", "Mackie TT-24 digital mixer 24 channel",
       "Mackie 32.4 Mixing Console with Case"]
KEEP = "API 512c 500 series mic preamp"


def mk(t, i):
    return {"title": t, "url": "https://example.com/" + str(i), "price": "$900"}


# 1) the shared filter: every strip except the consoles strip drops the big desks, keeps the preamp
fails = []
for strip in HOME_STRIPS:
    items = [mk(t, i) for i, t in enumerate(BIG + [KEEP])]
    out = [l["title"] for l in strip_filter(items, strip, is_accessory=lambda t: False,
                                            cable_wanted=lambda l: False, telex_names=None)]
    if strip == "preamp_lane":
        ok = all(t in out for t in BIG)
    else:
        ok = not any(t in out for t in BIG)
    if KEEP not in out and strip not in ("mods", "parts_radar"):
        ok = False
    if not ok:
        fails.append((strip, out))
# a Telex term naming the console keeps it
named = strip_filter([dict(mk(BIG[0], 9), wanted=["Mackie 32.4"])], "new", is_accessory=lambda t: False)
if not named:
    fails.append(("telex-named", named))

# 1b) SSL broadcast / desk titles, even when a bare-brand Telex term ("SSL") matched them
from scrapers.odd_gear import is_big_console, split_big_consoles
SSL_BIG = ["Just listed, Solid State Logic SSL C10HD Broadcast Console", "SSL XL Desk & Rack package",
           "Solid State Logic AWS 948 Desk"]
SSL_SMALL = ["SSL Fusion stereo processor", "SSL Six channel strip", "SSL SiX Desktop Mixer", "SSL G Series bus compressor",
             "Solid State Logic channel strip 500 series module", "SSL Nucleus 2 controller", "SSL Alpha VHD Pre"]
for t in SSL_BIG:
    if not is_big_console({"title": t}):
        fails.append(("not-detected", t))
    for wanted in (["ssl"], ["SSL", "Solid State Logic"], []):
        kept, moved = split_big_consoles([dict(mk(t, 1), wanted=wanted)], lambda l: bool(l.get("wanted")))
        if kept or not moved:
            fails.append(("ssl-leak", t, wanted))
    kept, _m = split_big_consoles([dict(mk(t, 2), wanted=["SSL XL"])], lambda l: True)  # model-naming term keeps it
    if SSL_BIG.index(t) == 1 and not kept:
        fails.append(("named-term-should-keep", t))
    kept, _m = split_big_consoles([dict(mk(t, 3), favorite=True)])
    if not kept:
        fails.append(("starred-should-keep", t))
for t in SSL_SMALL:
    if is_big_console({"title": t}):
        fails.append(("small-misflagged", t))
    kept, _m = split_big_consoles([dict(mk(t, 4), wanted=["ssl"])], lambda l: True)
    if not kept:
        fails.append(("small-moved", t))
for strip in ("new", "local", "hot"):
    out = strip_filter([dict(mk(t, i), wanted=["ssl"]) for i, t in enumerate(SSL_BIG)], strip,
                       is_accessory=lambda t: False, telex_names=lambda l: True)
    if out:
        fails.append(("strip-leak", strip, [l["title"] for l in out]))

# 2) the real Home page: titles only inside the consoles strip
try:
    import dashboard
    # "/" serves a saved snapshot, so build Home fresh (what the next snapshot will hold)
    with dashboard.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        from flask import session
        session["authenticated"] = True
        body = dashboard._home_page()
    class r:  # noqa: N801
        status_code = 200
    m = re.search(r'<section[^>]*id="preamp-lane".*?</section>', body, re.S)
    rest = body.replace(m.group(0), "") if m else body
    for rx in (r"Mackie[^<]{0,40}32\.4", r"Mackie[^<]{0,40}TT-?24"):
        for hit in re.finditer(rx, rest, re.I):
            fails.append(("home-leak", rest[max(0, hit.start() - 40):hit.end() + 20]))
    print("Home", len(body), "consoles strip found:", bool(m))
except ImportError:
    print("dashboard not importable here; Home render skipped")

print("FAIL" if fails else "PASS", fails)
sys.exit(1 if fails else 0)
