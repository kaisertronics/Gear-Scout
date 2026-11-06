"""Seller price-drop memory: a seller put the same gear back up for less under
a new link, which the per-link price-drop tag can't see. Same seller + same
model, or for sites with no seller name, same title + same town. Dealers are
skipped, since their ads are separate units. The background warm-up builds the
list, so a page never waits for it. Read-only."""
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

DAYS = 180
MIN_DROP_PCT = 5
MIN_DROP_DOLLARS = 10
DEALER_ADS = 25         # a seller with more ads than this is a shop
SAME_TITLE = 0.6
_found: dict = {}


def _group(r: dict, model_of) -> Optional[tuple]:
    title = re.sub(r"[^a-z0-9]+", " ", (r.get("title") or "").lower()).strip()
    seller = (r.get("seller") or "").strip().lower()
    if seller:
        model = model_of(r.get("title"))
        return ("seller", r.get("source_name"), seller, model) if model else None
    town = (r.get("location") or "").split(" @")[0].strip().lower()
    return ("town", town, title) if town and len(title) >= 12 else None


def _similar(a: Optional[str], b: Optional[str]) -> bool:
    """Most words in common, so a parts seller's different boards don't match on one model number."""
    x, y = (set(re.findall(r"[a-z0-9]+", (t or "").lower())) for t in (a, b))
    return bool(x and y) and len(x & y) / len(x | y) >= SAME_TITLE


def scan(rows: list, model_of, price_of) -> dict:
    """Pure. rows oldest first. {url: {"was": dollars, "when": first_seen}} for the
    newest ad of each group that undercuts an earlier ad on another link."""
    per_seller, groups = {}, {}
    for r in rows:
        s = (r.get("seller") or "").strip().lower()
        if s:
            per_seller[s] = per_seller.get(s, 0) + 1
    for r in rows:
        if per_seller.get((r.get("seller") or "").strip().lower(), 0) > DEALER_ADS:
            continue
        price, key = price_of(r.get("price")), _group(r, model_of)
        if price and price > 0 and key and r.get("url"):
            groups.setdefault(key, []).append((r, price))
    out = {}
    for ads in groups.values():
        last, price = ads[-1]
        earlier = [(p, r) for r, p in ads[:-1] if r["url"] != last["url"] and _similar(r.get("title"), last.get("title"))]
        if not earlier:
            continue
        was, old = max(earlier, key=lambda x: x[0])
        if was - price >= MIN_DROP_DOLLARS and (was - price) / was * 100 >= MIN_DROP_PCT:
            out[last["url"]] = {"was": round(was), "when": old.get("first_seen")}
    return out


def refresh() -> int:
    """One read of the last DAYS days; called from the dashboard's background warm-up."""
    from scrapers.enrich import model_key, parse_price
    from scrapers.store import _conn
    since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT url, title, price, seller, source_name, location, first_seen FROM seen"
            " WHERE first_seen >= ? AND duplicate = 0 AND price IS NOT NULL AND price != ''"
            " AND ((seller IS NOT NULL AND seller != '') OR source_name LIKE 'FB %' OR source_name LIKE 'Facebook%'"
            " OR source_name LIKE 'Craigslist%' OR source_name LIKE 'OfferUp%' OR source_name LIKE 'seattle group%')"
            " ORDER BY first_seen", (since,)).fetchall()
    cols = ("url", "title", "price", "seller", "source_name", "location", "first_seen")
    found = scan([dict(zip(cols, r)) for r in rows], model_key, parse_price)
    _found.clear()
    _found.update(found)
    return len(found)


def chip(url: Optional[str]) -> Optional[dict]:
    """{"was": 500, "date": "Oct 3"} for a card, or None."""
    hit = _found.get(url)
    if not hit:
        return None
    try:
        date = datetime.fromisoformat(hit["when"]).strftime("%b %-d")
    except (TypeError, ValueError):
        date = ""
    return {"was": hit["was"], "date": date}
