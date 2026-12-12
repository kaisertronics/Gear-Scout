"""Item 612: consumer hi-fi (Bose 901 EQ) and headphone-only ads stay off Home strips (show-time only).
Run: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_local_hifi_headphone_612.py
"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.home_new_filter import strip_filter  # noqa: E402


def shown(title, **extra):
    row = {"title": title, "price": 100}
    row.update(extra)
    return bool(strip_filter([row], "local"))


# hidden
assert not shown("VINTAGE- BOSE MODEL 901 Active Working EQUALIZER OK")
assert not shown("Bose 901 speakers")
assert not shown("Sennheiser HD 620S Headphones")
assert not shown("Sennheiser HD 620S Headphones", mic={"pct": 10})  # a mic tag does not rescue headphones
# kept
assert shown("Neve 1073 mic preamp")
from scrapers.home_new_filter import is_consumer_hifi_or_headphones as rule  # noqa: E402
assert not rule("Sennheiser headphone amp")  # other filters may judge it; this rule must not
assert not rule("Neve 1073 mic preamp")
assert rule("Sennheiser HD 620S Headphones")
assert shown("AKG D120e 70's vintage dynamic mic")
assert shown("Vintage Pioneer CM-S2 Stereo Mic")
assert shown("Sennheiser HD 620S Headphones", favorite=True)
assert shown("VINTAGE- BOSE MODEL 901 Active Working EQUALIZER OK", favorite=True)
assert not strip_filter([{"title": "Sennheiser HD 620S Headphones", "price": 100}], "new")
print("ok")
