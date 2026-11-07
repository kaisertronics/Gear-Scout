from scrapers.ship_tag import ship_status

FB = "Facebook Marketplace"
CL = "Craigslist"

CASES = [
    ("Neumann U87", "Will ship anywhere in the US", FB, "ships"),
    ("Neumann U87", "can ship, buyer pays", CL, "ships"),
    ("Pre 1073", "Shipping available", FB, "ships"),
    ("Pre 1073", "Free shipping!", FB, "ships"),
    ("Pre 1073", "$900 plus shipping", CL, "ships"),
    ("Pre 1073", "It ships fast", CL, "ships"),
    ("Pre 1073", "Item was shipped once, never used", FB, "ships"),
    ("Pre 1073", "ship anywhere", FB, "ships"),
    ("Mic", "Local pickup only", FB, "pickup"),
    ("Mic", "Pickup only", CL, "pickup"),
    ("Mic", "pick up only, cash", CL, "pickup"),
    ("Mic", "No shipping", FB, "pickup"),
    ("Mic", "Cash only local", CL, "pickup"),
    ("Mic", "I will not ship this", FB, "pickup"),
    ("Mic", "no ship", FB, "pickup"),
    ("Mic", "Sorry, won't ship", CL, "pickup"),
    # negation beats ship
    ("Mic", "Can ship? No shipping, sorry", FB, "pickup"),
    ("Mic", "Free shipping... just kidding, not shipping", CL, "pickup"),
    # substrings must not match
    ("Mic", "Great relationship with my studio", FB, None),
    ("Mic", "Airship audio, friendship, hardship", CL, None),
    ("Mic", "Selling my mic, great condition", FB, None),
    # other sources / empty
    ("Mic", "Will ship", "Reverb", None),
    ("Mic", "Will ship", "eBay", None),
    (None, None, FB, None),
    ("Mic", None, None, None),
    ("WILL SHIP", "", "craigslist - Boston", "ships"),
]

fails = 0
for title, desc, src, want in CASES:
    got = ship_status(title, desc, src)
    if got != want:
        fails += 1
        print("FAIL", title, desc, src, "want", want, "got", got)
print(f"{len(CASES) - fails}/{len(CASES)} passed")
raise SystemExit(1 if fails else 0)
