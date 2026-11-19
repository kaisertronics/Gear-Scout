from scrapers.enrich import is_not_audio, is_accessory_only
from scrapers.home_new_filter import strip_filter

QR = "Vanguard QS-29 V2 Quick Release Plate"
JL = "Just listed, robert's reel to reel"
V1 = "Vanguard V1 Large Diaphragm Condenser Microphone"

assert is_not_audio(QR), QR
assert is_accessory_only(JL), JL
assert not is_not_audio(V1) and not is_accessory_only(V1)
assert not is_not_audio("Shure SM7B on boom tripod mic stand")
assert not is_accessory_only("Just listed Neumann U87")
assert not is_accessory_only("Just listed: Vanguard V1 mic")

kept = strip_filter([{"title": QR}, {"title": JL}, {"title": V1}], "new")
titles = [i["title"] for i in kept]
assert titles == [V1], titles
print("ok")
