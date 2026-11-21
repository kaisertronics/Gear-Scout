from scrapers.sold_words import text_says_sold

POS = [
    ("SOLD - Neve 1073 preamp", ""),
    ("[SOLD] Neumann U87", None),
    ("Sold! Universal Audio 610", ""),
    ("Sold pending pickup - API 512c", ""),
    ("Shure SM7B (sale pending)", ""),
    ("Pending pickup Focusrite ISA One", ""),
    ("Pending sale: Telefunken ELA M 251", ""),
    ("Neve 1073 no longer available", ""),
    ("Item sold - Rupert Neve 5045", ""),
    ("Great mic", "SOLD, thanks everyone"),
    ("Great mic", "Sold pending pickup tomorrow"),
    ("Great mic", "Sale pending, will update."),
    ("Great mic", "Pending pickup Saturday. Still has cables."),
    ("Great mic", "This item is no longer available."),
    ("Great mic", "Sorry, no longer for sale"),
    ("Great mic", "Item sold. Thanks!"),
    ("Great mic", "UPDATE: this has sold"),
    ("Great mic", "It's already sold, sorry"),
    ("Great mic", "this unit was sold yesterday"),
    ("Great mic", "Mint condition. Sold!"),
]

NEG = [
    ("Neve 1073 pair, sold separately", ""),
    ("Neumann U87 (not sold)", ""),
    ("API 512c, sold as is", ""),
    ("Sold as-is Tascam 388", ""),
    ("Shure SM7B pre-sold", ""),
    ("Unsold stock Rode NT1", ""),
    ("Mic", "Comes sold out of box, never used"),
    ("Mic", "Cable sold separately."),
    ("Mic", "Shock mount not sold with it"),
    ("Mic", "Sold as is, no returns"),
    ("Mic", "Sold by Guitar Center originally"),
    ("Mic", "I sold my other one so this is my spare"),
    ("Mic", "I sold my other U87 last year, selling this one too"),
    ("Mic", "It was sold new for $3,200 in 2019"),
    ("Mic", "Was sold new for about $1,000"),
    ("Mic", "This brand sells for more on Reverb"),
    ("Mic", "Pre-sold models had a different capsule"),
    ("Mic", "Never sold anywhere else, one owner"),
    ("Mic", "Discontinued, no longer available new from the manufacturer"),
    ("Mic", "Sold with original box and case"),
    ("Mic", "Power supply sold separately by the maker"),
    ("Mic", "Pending patent tech inside"),
    ("Mic", "Sold individually or as a pair, your choice"),
    ("Mic", "Will be sold to the first person with cash"),
    ("Neve 1073 Sold Separately Pair Available", "Great shape"),
    ("Mic", "Do not message if you want it sold in a package"),
    ("", ""),
    (None, None),
    ("Shure SM58 mic", "Great condition, selling because I upgraded"),
]

bad = 0
for t, d in POS:
    if not text_says_sold(t, d):
        bad += 1
        print("MISSED (should be True):", repr(t), repr(d))
for t, d in NEG:
    if text_says_sold(t, d):
        bad += 1
        print("FALSE POSITIVE (should be False):", repr(t), repr(d))
print("positives", len(POS), "negatives", len(NEG), "failures", bad)
raise SystemExit(1 if bad else 0)
