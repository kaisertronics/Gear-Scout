"""Offline test for scrapers/cl_garage_sale.py (canned HTML, no network)."""
import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import cl_garage_sale as g

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def li(title, price, hours_ago, n, with_time=True):
    t = f'<time datetime="{(NOW - timedelta(hours=hours_ago)).isoformat()}"></time>' if with_time else ""
    return (f'<li class="cl-static-search-result"><a href="https://seattle.craigslist.org/gms/d/x/{n}.html">'
            f'<div class="title">{title}</div><div class="details"><div class="price">{price}</div>'
            f'<div class="location">Ballard</div>{t}</div></a></li>')


PAGE = ("<html><head><title>craigslist</title></head><body><ol>"
        + li("Neve 1073 preamp estate sale", "$900", 5, 1)
        + li("Old compressor 1176 clone", "$300", 24 * 40, 2)
        + li("Couch moving sale", "", 3, 3)
        + "</ol></body></html>")
NOTIME = ("<html><body><ol>" + li("Neumann U87 microphone", "$800", 1, 7, with_time=False)
          + li("Shure SM7B microphone", "$250", 1, 8, with_time=False) + "</ol></body></html>")
SHELL = "<html><head><title>craigslist</title></head><body><div id='app'></div><script>x</script></body></html>"
BLOCK = "<html><head><title>Access Denied</title></head><body>captcha</body></html>"


class R:
    def __init__(self, status, text, url=""):
        self.status_code, self.text, self.url = status, text, url


def run(responses, **kw):
    seen, sleeps = [], []

    def get(url, headers=None, timeout=None):
        seen.append(url)
        return responses[len(seen) - 1]
    out = g.fetch_garage_sale("seattle", now=NOW, sleep=sleeps.append, get=get, use_cache=False, **kw)
    return out, seen, sleeps


def main():
    out, seen, _ = run([R(200, PAGE)])
    titles = {r["title"] for r in out}
    assert titles == {"Neve 1073 preamp estate sale"}, titles
    assert len(seen) == 1 and "/search/gms" in seen[0]
    assert out[0]["section"] == "garage sale"
    # blocks, errors, login redirect, JS-only shell: [] after one request
    for resp in (R(403, "nope"), R(200, BLOCK), R(200, PAGE, "https://accounts.craigslist.org/login"),
                 R(200, SHELL)):
        out, seen, _ = run([resp])
        assert out == [] and len(seen) == 1, resp.text[:20]
    # ads with no posted time: capped ad-page reads, stop at block

    def run_ads(ad_resp):
        seen2 = []

        def get2(url, headers=None, timeout=None):
            seen2.append(url)
            return R(200, NOTIME) if "/search/" in url else ad_resp
        g.fetch_garage_sale("seattle", now=NOW, sleep=lambda s: None, get=get2, use_cache=False)
        return [u for u in seen2 if "/search/" not in u]
    fresh = (NOW - timedelta(hours=6)).isoformat()
    ok_ad = R(200, f'<html><body><time class="date timeago" datetime="{fresh}"></time></body></html>')
    assert len(run_ads(ok_ad)) <= g.MAX_AD_FETCHES
    assert len(run_ads(R(403, "nope"))) == 1
    print("OK cl_garage_sale")


if __name__ == "__main__":
    main()
