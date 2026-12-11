import os
import sys
sys.path.insert(0, "/tmp/gs" if os.path.isdir("/tmp/gs/scrapers") else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.brand_model_guard import wrong_brand_only

# (terms matched, title, starred)
hide = [
    (["Yamaha PM1000"], "Roland PM-1000 mixing console", False),
    (["Neve 1073"], "Warm Audio WA-73 1073 style mic preamp", False),
    (["Neumann U87"], "Behringer U87 style large diaphragm condenser microphone", False),
    (["Tascam 388"], "Sony 388 portable cassette player", False),
]
keep = [
    (["Yamaha PM1000"], "Yamaha PM-1000 Mixing Console", False),
    (["Neve 1073"], "Clone of Neve 1073 by Warm Audio, mic preamp", False),
    (["Yamaha PM1000"], "PM1000 mixing console", False),            # no other brand named
    (["Yamaha PM1000", "Roland PM1000"], "Roland PM-1000 unit", False),  # one term is a real match
    (["Yamaha PM1000"], "Mitsubishi PM-1000 Motor Controller Inverter", False),  # unknown maker: left to the junk filter
    (["Distressor"], "Empirical Labs Distressor EL8", False),        # brand-less/model-less term
    (["Yamaha"], "Roland PM-1000", False),                           # brand-only term has no model
    (["Yamaha PM1000"], "Roland PM-1000 mixing console", True),   # starred stays
]
for terms, title, star in hide:
    assert wrong_brand_only(terms, title, star), "should hide: " + title
for terms, title, star in keep:
    assert not wrong_brand_only(terms, title, star), "should keep: " + title
print("brand/model guard ok", len(hide), len(keep))
