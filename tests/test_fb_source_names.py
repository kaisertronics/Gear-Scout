"""Facebook ads are stored as "FB Marketplace — <region>" / "FB — <group>", never "Facebook ...":
the Ships / Pickup tag and the far-away tag must still recognise them."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.ship_tag import is_facebook_source, ship_status
from scrapers.far_pickup import far_tag


def test_fb_source_names():
    assert is_facebook_source("FB Marketplace — Southwest")
    assert is_facebook_source("FB — Pro Audio For Sale")
    assert is_facebook_source("Facebook Marketplace")
    assert not is_facebook_source("Reverb — All Used")
    assert not is_facebook_source("Fbi auctions")
    assert not is_facebook_source(None)


def test_ship_status_for_fb_marketplace():
    assert ship_status("Neve 1073 will ship", "", "FB Marketplace — Southwest") == "ships"
    assert ship_status("Neve 1073 local pickup only", "", "FB Marketplace — Texas") == "pickup"
    assert ship_status("Neve 1073", "", "FB Marketplace — Texas") is None
    assert ship_status("Neve 1073 will ship", "", "Reverb — All Used") is None


def test_far_tag_for_fb_marketplace():
    assert far_tag(2100, "FB Marketplace — Southeast", "Neve 1073", "cash") == 2100
    assert far_tag(2100, "FB Marketplace — Southeast", "Neve 1073 will ship", "") is None
    assert far_tag(900, "FB Marketplace — Southeast", "Neve 1073", "") is None
    assert far_tag(2100, "Craigslist — Modesto", "Neve 1073", "") is None


if __name__ == "__main__":
    test_fb_source_names()
    test_ship_status_for_fb_marketplace()
    test_far_tag_for_fb_marketplace()
    print("ok")
