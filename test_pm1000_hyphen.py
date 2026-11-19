"""PM-1000 (hyphenated) channel strips stay out of Home; real channel strips stay."""
from scrapers.odd_gear import is_console_module
from scrapers.home_new_filter import strip_filter

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


PM = {"title": "Yamaha PM-1000 Stereo Pair Preamp Equalizer Channel Strips Modded with Treble EQ"}
AV = {"title": "Avalon VT-737sp channel strip"}

check("PM-1000 preamp equalizer channel strips filtered", is_console_module(PM))
check("PM 1000 still filtered", is_console_module({"title": "Yamaha PM 1000 Preamps & EQ's"}))
check("PM1000 still filtered", is_console_module({"title": "Yamaha PM1000 Modules"}))
check("Avalon VT-737sp stays", not is_console_module(AV))
check("Yamaha PM-1000 console stays", not is_console_module({"title": "Yamaha PM-1000 mixing console"}))

for strip in ("new", "hot", "local", "outboard"):
    try:
        out = strip_filter([dict(PM), dict(AV)], strip)
        titles = [x["title"] for x in out]
        check("strip %s drops PM-1000, keeps Avalon" % strip, PM["title"] not in titles and AV["title"] in titles)
    except Exception as e:
        check("strip %s ran (%s)" % (strip, e), False)

print("FAILS:", fails)
raise SystemExit(1 if fails else 0)
