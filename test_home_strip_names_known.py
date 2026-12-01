"""Every Home strip name dashboard.py hands to the shared junk filter (_sf(x, "name")) must be
in home_new_filter.HOME_STRIPS, or strip_filter raises KeyError and stops the rest of that block."""
import re
from pathlib import Path

from scrapers.home_new_filter import HOME_STRIPS, strip_filter

src = Path(__file__).with_name("dashboard.py").read_text()
names = set(re.findall(r"\b_sf\([^,()]+,\s*\"([a-z_]+)\"\)", src))
assert names, "no _sf calls found"
missing = sorted(n for n in names if n not in HOME_STRIPS)
assert not missing, f"strips missing from HOME_STRIPS: {missing}"
# the monitor strip keeps its speakers (the speaker fold-out step must not run for it)
kept = strip_filter([{"title": "Genelec 8030A studio monitor", "price": "$400"}], "monitor_strip")
assert len(kept) == 1, kept
print("ok")
