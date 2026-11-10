"""Facebook/Craigslist ads with the same place, same price and a slightly tweaked title fold into one card."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.reposts import collapse_cross_site

FB = "https://www.facebook.com/marketplace/item/"


def ad(title, price, n, loc="Vashon, WA", seen="2026-11-10T04:00:00+00:00"):
    return {"title": title, "price": price, "url": FB + str(n) + "/", "location": loc,
            "seller": None, "first_seen": seen}


def main():
    ok = True

    out = collapse_cross_site([ad("SSL Big Six", "$3,300", 1, seen="2026-11-10T04:47:00+00:00"),
                               ad("SSL Big Six, A", "$3,300", 2, seen="2026-11-10T03:23:00+00:00")])
    good = len(out) == 1 and out[0]["url"].endswith("/2/") and len(out[0].get("other_links") or []) == 1
    print("Big Six + Big Six, A merge:", "PASS" if good else "FAIL", out)
    ok &= good

    out = collapse_cross_site([ad("SSL Big Six", "$3,300", 1), ad("SSL Big Six, A", "$3,000", 2)])
    good = len(out) == 2
    print("different price stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad("Golden Age R1", "$300", 1), ad("Golden Age R1 MKII", "$300", 2)])
    good = len(out) == 2
    print("R1 vs R1 MKII stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad("SSL Big Six", "$3,300", 1), ad("SSL Big Six, A", "$3,300", 2, loc="Tacoma, WA")])
    good = len(out) == 2
    print("different town stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad("Neve 1073", "$900", 1), ad("Neve 1073 2", "$900", 2)])
    good = len(out) == 2
    print("number tail stays 2:", "PASS" if good else "FAIL")
    ok &= good

    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


main()
