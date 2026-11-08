"""Same ad twice on one site folds into one card (same seller, price within 3%)."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.reposts import collapse_cross_site

T1 = "Golden Age Project R1 Active MkII Ribbon Microphone"
T2 = "Golden Age R1 Ribbon Mic"


def ad(title, price, url, seller="studiodeals"):
    return {"title": title, "price": price, "url": url, "seller": seller}


def main():
    ok = True

    out = collapse_cross_site([ad(T1, "$199", "https://reverb.com/item/1"),
                               ad(T2, "$195", "https://reverb.com/item/2")])
    good = len(out) == 1 and out[0]["url"].endswith("/2") and len(out[0].get("other_links") or []) == 1
    print("merge same seller within 3%:", "PASS" if good else "FAIL", out)
    ok &= good

    out = collapse_cross_site([ad(T1, "$199", "https://reverb.com/item/1"),
                               ad(T2, "$195", "https://reverb.com/item/2", seller="someoneelse")])
    good = len(out) == 2
    print("different seller stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad(T1, "$199", "https://reverb.com/item/1"),
                               ad(T2, "$150", "https://reverb.com/item/2")])
    good = len(out) == 2
    print("price >3% apart stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad(T1, "$199", "https://reverb.com/item/1", seller=""),
                               ad(T2, "$195", "https://reverb.com/item/2", seller="")])
    good = len(out) == 2
    print("no seller named stays 2:", "PASS" if good else "FAIL")
    ok &= good

    out = collapse_cross_site([ad(T1, "$199", "https://reverb.com/item/1"),
                               ad("Golden Age R2 Ribbon Mic", "$197", "https://reverb.com/item/3")])
    good = len(out) == 2
    print("different model number stays 2:", "PASS" if good else "FAIL")
    ok &= good

    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


main()
