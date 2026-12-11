"""Screenshot ad reader: Gemini is stubbed, nothing leaves the machine."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scrapers import assistant, screenshot_ad

calls = []


def fake_ok(key, prompt, json_mode=False, images=None):
    calls.append((key, images))
    return json.dumps({"title": "  Neve 1073   preamp ", "price": "$1,200", "description": "Works great.\nPickup only."})


cfg = {"ai": {"gemini_api_key": "test-key"}}
png = b"\x89PNG fake"

assistant._generate = fake_ok
r = screenshot_ad.read(png, "image/png", cfg)
assert r == {"title": "Neve 1073 preamp", "price": "1200", "description": "Works great.\nPickup only."}, r
assert calls and calls[0][1] == [("image/png", png)]

# no key: skipped quietly, Gemini never called
calls.clear()
assert screenshot_ad.read(png, "image/png", {}) is None
assert screenshot_ad.read(png, "image/png", {"ai": {"gemini_api_key": " "}}) is None
assert not calls

# not an image / empty / too big
assert screenshot_ad.read(png, "text/html", cfg) is None
assert screenshot_ad.read(b"", "image/png", cfg) is None
assert screenshot_ad.read(b"x" * (screenshot_ad.MAX_BYTES + 1), "image/png", cfg) is None
assert not calls


def fake_boom(key, prompt, json_mode=False, images=None):
    raise RuntimeError("Gemini is overloaded right now")


assistant._generate = fake_boom
assert screenshot_ad.read(png, "image/png", cfg) is None

assistant._generate = lambda *a, **k: "not json"
assert screenshot_ad.read(png, "image/png", cfg) is None

assistant._generate = lambda *a, **k: json.dumps({"title": "", "price": "", "description": ""})
assert screenshot_ad.read(png, "image/png", cfg) is None

print("test_screenshot_ad: all passed")
