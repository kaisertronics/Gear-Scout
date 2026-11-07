"""Offline test: Craigslist posted_at parsing from search-page data."""
import sys
from datetime import datetime, timezone
from unittest import mock

from bs4 import BeautifulSoup

from scrapers import html_scraper as hs

HTML = """
<ol class="cl-static-search-results">
<li class="cl-static-search-result"><a href="https://x.craigslist.org/view/d/a/1111111111"><div class="title">Neumann U87 mic</div><div class="details"><div class="price">$900</div></div></a><time datetime="2026-11-05T14:30:00+00:00">yesterday</time></li>
<li class="cl-static-search-result"><a href="https://x.craigslist.org/view/d/b/2222222222"><div class="title">Neve 1073 preamp</div><div class="details"><div class="price">$1500</div></div></a></li>
<li class="cl-static-search-result"><a href="https://x.craigslist.org/view/d/c/3333333333"><div class="title">API 512c preamp</div><div class="details"><div class="price">$700</div><div class="meta">3h ago</div></div></a></li>
<li class="cl-static-search-result"><a href="https://x.craigslist.org/view/d/d/4444444444"><div class="title">SSL XLogic compressor</div><div class="details"><div class="price">$800</div></div></a></li>
<li class="cl-static-search-result"><a href="https://x.craigslist.org/view/d/e/5555555555"><div class="title">Bad date mic</div><div class="details"><div class="price">$100</div></div></a><time datetime="garbage">x</time></li>
</ol>
<script type="application/ld+json" id="ld_searchpage_results">{"itemListElement":[
{"item":{"name":"SSL XLogic compressor","datePosted":"2026-11-04T10:00:00-08:00"}},
{"item":{"name":"Neve 1073 preamp"}}]}</script>
"""

fails = []


def check(label, ok):
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails.append(label)


with mock.patch.object(hs, "_get_html", return_value=(HTML, None)):
    listings, err, kind = hs._scrape_craigslist_listings("CL", "https://x.craigslist.org/search/msa",
                                                          ["mic", "preamp", "compressor"])
by_id = {l.listing_id: l for l in listings}
check("5 rows parsed", len(listings) == 5)

u87 = by_id["1111111111"].posted_at
check("time[datetime] parsed, tz-aware", u87 == datetime(2026, 11, 5, 14, 30, tzinfo=timezone.utc))
check("no date on page stays empty", by_id["2222222222"].posted_at is None)
rel = by_id["3333333333"].posted_at
age = (datetime.now(timezone.utc) - rel).total_seconds() / 3600 if rel else None
check("'3h ago' text -> about 3 hours back", age is not None and 2.9 < age < 3.1)
check("JSON-LD datePosted used", by_id["4444444444"].posted_at == datetime.fromisoformat("2026-11-04T10:00:00-08:00"))
check("garbage datetime stays empty", by_id["5555555555"].posted_at is None)

row = BeautifulSoup('<li><div class="meta">2 days ago</div></li>', "html.parser").li
check("unsupported relative text stays empty", hs._cl_row_posted_at(row, "t", {}) is None)
check("naive timestamp not guessed", hs._cl_parse_dt("2026-11-05T10:00:00") is None)

sys.exit(1 if fails else 0)
