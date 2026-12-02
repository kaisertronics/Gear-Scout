"""Offline test for scrapers/cl_barter_free.py (saved sample HTML, no network)."""
import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import cl_barter_free as c

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def li(title, price, hours_ago, loc="Ballard"):
    when = (NOW - timedelta(hours=hours_ago)).isoformat()
    return (f'<li class="cl-static-search-result"><a href="https://seattle.craigslist.org/bar/d/x/{abs(hash(title)) % 10**10}.html">'
            f'<div class="title">{title}</div><div class="details"><div class="price">{price}</div>'
            f'<div class="location">{loc}</div><time datetime="{when}"></time></div></a></li>')


PAGE = ("<html><head><title>craigslist</title></head><body><ol class='cl-static-search-results'>"
        + li("Neve 1073 preamp trade", "$900", 5)
        + li("Shure SM7B microphone", "$250", 30)
        + li("Old compressor 1176 clone", "$300", 24 * 40)
        + li("Couch free", "", 3)
        + "</ol></body></html>")
BLOCK = "<html><head><title>Access Denied</title></head><body>captcha</body></html>"


class R:
    def __init__(self, status, text):
        self.status_code, self.text = status, text


def run(responses):
    seen, sleeps = [], []

    def get(url, headers=None, timeout=None):
        seen.append(url)
        return responses[len(seen) - 1]
    out = c.fetch_barter_free("seattle", now=NOW, sleep=sleeps.append, get=get, use_cache=False)
    return out, seen, sleeps


def main():
    assert c.first_city_slug({"sources": [{"type": "craigslist_region",
        "url": "https://www.craigslist.org/search/area/seattle?cat=msa"}]}) == "seattle"
    rows = c.parse_rows(PAGE, "seattle", "barter", NOW)
    assert len(rows) == 4 and rows[0]["posted_at"] is not None
    out, seen, sleeps = run([R(200, PAGE), R(200, PAGE)])
    titles = {r["title"] for r in out}
    assert "Neve 1073 preamp trade" in titles, titles
    assert "Old compressor 1176 clone" not in titles, "stale ad must be dropped"
    assert not any("Couch" in t for t in titles), titles
    assert len(seen) == 2 and "/search/bar" in seen[0] and "/search/zip" in seen[1]
    assert sleeps and sleeps[0] >= 2
    out, seen, _ = run([R(403, "nope")])
    assert out == [] and len(seen) == 1
    out, seen, _ = run([R(200, PAGE), R(200, BLOCK)])
    assert out == [] and len(seen) == 2
    out, seen, _ = run([R(200, BLOCK)])
    assert out == [] and len(seen) == 1
    # --- posted-time enrichment from ad pages (fixtures, no network) ---
    def li_nt(title, n):
        return (f'<li class="cl-static-search-result"><a href="https://seattle.craigslist.org/bar/d/x/{n}.html">'
                f'<div class="title">{title}</div><div class="details"><div class="price">$100</div>'
                f'<div class="location">Ballard</div></div></a></li>')
    nt_titles = ["Neve 1073 preamp", "Shure SM7B microphone", "Neumann U87 microphone",
                 "API 512c preamp", "Distressor compressor", "Manley compressor", "Rode NT1 microphone"]
    page2 = "<html><body><ol>" + "".join(li_nt(t, 100 + i) for i, t in enumerate(nt_titles)) + "</ol></body></html>"
    fresh_ad = (NOW - timedelta(hours=6)).isoformat()
    old_ad = (NOW - timedelta(days=60)).isoformat()
    ads = {"100": f'<html><body><time class="date timeago" datetime="{fresh_ad}"></time></body></html>',
           "101": f'<html><body><time class="date timeago" datetime="{old_ad}"></time></body></html>',
           "102": '<html><body>no time here</body></html>',
           "103": f'<html><head><script type="application/ld+json">{{"datePosted": "{fresh_ad}"}}</script></head></html>'}
    assert c.parse_ad_posted_at(ads["100"]).isoformat() == fresh_ad
    assert c.parse_ad_posted_at(ads["103"]).isoformat() == fresh_ad
    assert c.parse_ad_posted_at(ads["102"]) is None
    seen2, sleeps2 = [], []

    def get2(url, headers=None, timeout=None):
        seen2.append(url)
        if "/search/" in url:
            return R(200, page2 if "/bar" in url else "<html><body></body></html>")
        return R(200, ads.get(url.rsplit("/", 1)[1].split(".")[0], "<html></html>"))
    out = c.fetch_barter_free("seattle", now=NOW, sleep=sleeps2.append, get=get2, use_cache=False)
    ad_calls = [u for u in seen2 if "/search/" not in u]
    assert len(ad_calls) <= 5, ad_calls
    assert all(s >= 2 for s in sleeps2)
    got = {r["title"] for r in out}
    assert got == {"Neve 1073 preamp", "Distressor compressor"} or "Neve 1073 preamp" in got, got
    assert "Shure SM7B microphone" not in got, "ad page says it is old"
    assert "Neumann U87 microphone" not in got, "no time anywhere: stays dropped"
    # cap and stop-on-block
    rows = c.parse_rows(page2, "seattle", "barter", NOW)
    seen3 = []

    def get3(url, headers=None, timeout=None):
        seen3.append(url)
        return R(200, ads["102"])
    c.enrich_posted_times(rows, sleep=lambda s: None, get=get3)
    assert len(seen3) == 5, seen3
    rows = c.parse_rows(page2, "seattle", "barter", NOW)
    seen4 = []

    def get4(url, headers=None, timeout=None):
        seen4.append(url)
        return R(403, "nope")
    c.enrich_posted_times(rows, sleep=lambda s: None, get=get4)
    assert len(seen4) == 1 and all(not r["posted_at"] for r in rows)
    print("OK cl_barter_free")


if __name__ == "__main__":
    main()
