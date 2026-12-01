from scrapers import market_value as mv
from scrapers.home_new_filter import strip_filter, HOME_STRIPS

# Pin the comp so the test does not depend on live data: weak comp (thin), so the cheap-mixer rule applies.
mv.value = lambda title, *a, **k: (None, 0)
mv.value_support = lambda title, *a, **k: {"n": 0, "sold_n": 0, "thin": True, "dated": False}

cheap = {"title": "Yamaha 01V Digital Mixing Console", "price": "$100"}
starred = {"title": "Yamaha 01V Digital Mixing Console", "price": "$100", "favorite": True}
mic = {"title": "Shure SM57 Dynamic Microphone", "price": "$55", "mic": True}
mic_mixer = {"title": "Shure SCM262 Stereo Microphone Mixer", "price": "$55", "mic": True}
neve = {"title": "Neve 5116 Mixer", "price": "$100"}

for strip in HOME_STRIPS:
    out = [r["title"] for r in strip_filter([dict(cheap)], strip)]
    assert "Yamaha 01V Digital Mixing Console" not in out, strip
    assert len(strip_filter([dict(starred)], strip)) == 1, strip
    assert len(strip_filter([dict(mic)], strip)) == 1, strip
    assert len(strip_filter([dict(mic_mixer)], strip)) == 1, strip
    assert len(strip_filter([dict(neve)], strip)) == 1, strip
print("OK")
