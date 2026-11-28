from scrapers.far_pickup import far_tag

assert far_tag(2000, "Facebook Marketplace", "Neve 1073", "Pick up in town") == 2000
assert far_tag(2000, "Facebook Marketplace", "Neve 1073", "Happy to ship, will ship anywhere") is None
assert far_tag(1000, "Facebook Marketplace", "Neve 1073", "") is None
assert far_tag(2000, "eBay", "Neve 1073", "") is None
assert far_tag(None, "Facebook Marketplace", "Neve 1073", "") is None
print("PASS")
