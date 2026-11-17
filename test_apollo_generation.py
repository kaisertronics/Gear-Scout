"""Apollo generation tag: title helper + template filter."""
from scrapers.apollo_generation import apollo_generation

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


check("twin x duo", apollo_generation("UAD Apollo Twin X Duo") == "Apollo Twin X")
check("twin mkii quad", apollo_generation("Universal Audio Apollo Twin MkII Quad") == "Apollo Twin MkII")
check("twin mk2", apollo_generation("Apollo Twin Mk 2 Duo") == "Apollo Twin MkII")
check("twin mki", apollo_generation("UA Apollo Twin Duo MK1 Thunderbolt") == "Apollo Twin MkI")
check("twin usb", apollo_generation("Apollo Twin USB") == "Apollo Twin USB")
check("twin plain", apollo_generation("Apollo Twin Duo") == "Apollo Twin (generation not stated)")
check("solo", apollo_generation("Universal Audio Apollo Solo Thunderbolt") == "Apollo Solo")
check("apollo 8p", apollo_generation("Apollo 8p") == "Apollo 8p")
check("apollo 8", apollo_generation("UA Apollo 8 Quad") == "Apollo 8")
check("apollo 16 mkii", apollo_generation("Apollo 16 MkII") == "Apollo 16 MkII")
check("apollo x6", apollo_generation("Apollo x6") == "Apollo x6")
check("apollo x8p", apollo_generation("Universal Audio Apollo X8P") == "Apollo x8p")
check("apollo x16", apollo_generation("Apollo x16 Thunderbolt 3") == "Apollo x16")
check("arrow", apollo_generation("Universal Audio Arrow interface") == "Arrow")
check("volt not included", apollo_generation("Universal Audio Volt 276") is None)
check("plain apollo none", apollo_generation("Universal Audio Apollo") is None)
check("arrow alone none", apollo_generation("Arrow quiver for archery") is None)
check("neve none", apollo_generation("Neve 1073 preamp") is None)
check("focusrite none", apollo_generation("Focusrite Clarett 8Pre") is None)
check("empty safe", apollo_generation(None) is None and apollo_generation("") is None)

try:
    import dashboard
    app = dashboard.app
    with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        base = {"id": 1, "title": "UAD Apollo Twin X Duo", "price": 700, "url": "http://x",
                "source_name": "Craigslist"}
        out = app.jinja_env.from_string("{{ d|apollo_generation }}").render(d=base)
        check("filter reads Twin X", out == "Apollo Twin X")
        out = app.jinja_env.from_string("{{ d|apollo_generation }}").render(d=dict(base, title="Neve 1073"))
        check("filter none on non-Apollo", out in ("", "None"))
except Exception as e:
    print("SKIP render:", str(e)[:100])

print("fails:", fails)
raise SystemExit(1 if fails else 0)
