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
    print("OK cl_barter_free")


if __name__ == "__main__":
    main()
