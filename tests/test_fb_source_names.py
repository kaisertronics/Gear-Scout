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


def test_scam_flag_for_fb_marketplace():
    from scrapers.deal_checks import scam_flags
    ad = {"title": "Neve 1073 preamp", "description": "", "source_name": "FB Marketplace — Texas"}
    assert any("local ad" in f for f in scam_flags(ad, 2000.0, 500.0))      # 75% under: flagged
    assert not any("local ad" in f for f in scam_flags(ad, 2000.0, 1200.0))  # 40% under: fine
    ad["source_name"] = "Reverb — All Used"
    assert not any("local ad" in f for f in scam_flags(ad, 2000.0, 500.0))   # not a local site


def test_safe_buy_plan_for_fb_marketplace():
    from scrapers.safe_buy_plan import plan
    assert plan(1200, "FB Marketplace — Southwest") and len(plan(1200, "FB Marketplace — Southwest")) == 5
    assert plan(1200, "FB — Pro Audio For Sale")
    assert plan(1200, "Craigslist — Modesto")
    assert plan(1200, "Reverb — All Used") is None
    assert plan(500, "FB Marketplace — Southwest") is None


if __name__ == "__main__":
    test_safe_buy_plan_for_fb_marketplace()
    test_scam_flag_for_fb_marketplace()
    test_fb_source_names()
    test_ship_status_for_fb_marketplace()
    test_far_tag_for_fb_marketplace()
    print("ok")
