"""Cables/accessories must never get the Lowest badge from _mark_picks."""
import dashboard


def mk(url, title, price):
    return {"url": url, "title": title, "price": price, "description": "",
            "wanted": ["headphone adapter cable"]}


cable = mk("http://x/cable", "TO4 1ft Black Dragon Headphone Adapter Cable", "$225")
cfg = {"telex_list": ["headphone adapter cable"]}
dashboard._mark_picks([cable], cfg)
assert not cable["lowest_for"] and not cable["model_lowest"] and not cable["model_lowest_label"], cable
assert dashboard._is_acc_lowest(cable["title"])
print("cable: no badge OK")

mic = mk("http://x/mic", "Neumann U87 Ai large diaphragm condenser microphone", "$1800")
mic["wanted"] = ["neumann u87"]
dashboard._mark_picks([mic], {"telex_list": ["neumann u87"]})
print("mic marks (informational):", mic["lowest_for"], mic["model_lowest"])
assert not dashboard._is_acc_lowest(mic["title"])
print("PASS")
