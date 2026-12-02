import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, "/Users/blakekaiser/Documents/gear-scout")
from scrapers.home_new_filter import strip_filter, over_budget

def row(title, price, fav=False):
    return {"title": title, "price": price, "favorite": fav, "source_name": "Craigslist"}

big = row("Sony C-800G Tube Condenser Microphone", "$15,651")
ok = row("Neumann U87 Ai Condenser Microphone", "$1,200")
nop = row("Neve 1073 Preamp", None)
fav = row("Sony C-800G Tube Condenser Microphone Starred", "$15,651", fav=True)
items = [big, ok, nop, fav]

new = strip_filter(list(items), "new")
bt = strip_filter(list(items), "big_ticket")
fails = []
if big in new: fails.append("15651 kept in new")
if ok not in new: fails.append("1200 dropped from new")
if nop not in new: fails.append("no-price dropped from new")
if fav not in new: fails.append("favorite dropped from new")
if big not in bt: fails.append("15651 dropped from big_ticket")
if not over_budget(big) or over_budget(ok) or over_budget(nop) or over_budget(fav):
    fails.append("over_budget helper wrong")
print("FAIL: " + ", ".join(fails) if fails else "ALL OK")
print("new:", [l["price"] for l in new], "big_ticket:", [l["price"] for l in bt])
