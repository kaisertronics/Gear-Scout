"""Buy-sheet matcher (slice 1). One line per remaining item on the owner's buy sheet
(docs/owner_purchases.md): the CHEAPEST fresh, in-budget, for-sale ad for that item and how far
under its used value it is. Items with no qualifying ad come back with listing None.

Show-time only: reads saved listings (no network), sends and posts nothing.
Freshness is the shared rule (scrapers/freshness.py), never loosened here.

  find(cfg) -> [{item, listing or None, pct, alts}]   (alts = next-cheapest backups, so the
  page can fall back if the first is hidden or filtered after the cache was built)."""
import re
from typing import Callable, Optional

DAYS = 8            # window read from the table; freshness.keep applies the real limits
ALTS = 4

# key, display name, title pattern, extra "must not" pattern, min price (below = a part/accessory), max price
ITEMS = [
    {"key": "u87", "item": "Neumann U87",
     "match": r"\bu[\s-]?87(?:\s?ai|\s?a\b)?\b|\bneumann\b.{0,30}\b87\b",
     "min": 600, "max": 1500},
    {"key": "distressor", "item": "Empirical Labs Distressor",
     "match": r"\bdistressor\b|\bel[\s-]?8x?\b", "min": 600, "max": 2000},
    {"key": "la2a", "item": "Teletronix LA-2A",
     "match": r"\bteletronix\b|\bla[\s-]?2a\b", "min": 500, "max": 2000},
    {"key": "fairchild", "item": "Fairchild-style (670 / 660 and clones)",
     "match": r"\bfairchild\b|\b6[67]0\b.{0,40}\b(?:compressor|limiter)\b|\b(?:compressor|limiter)\b.{0,40}\b6[67]0\b",
     "min": 500, "max": 2000},
    {"key": "pultec", "item": "Pultec EQP-1A style",
     "match": r"\bpultec\b|\beqp[\s-]?1a\b|\beq[\s-]?p1a\b", "min": 300, "max": 2000},
]
for _i in ITEMS:
    _i["rx"] = re.compile(_i["match"], re.I)

_JUNK = re.compile(
    r"\b(?:cables?|cases?|bags?|stands?|mounts?|brackets?|covers?|shock\s?mounts?|spiders?|pop\s+filters?|"
    r"clips?|knobs?|power\s+supply|psu|adapters?|manual|boxes?\s+only|empty\s+box|accessor\w+|parts?|"
    r"for\s+parts|not\s+working|broken|repair|as[\s-]is|wanted|wtb|looking\s+for|iso|trade\s+only|"
    r"plug[\s-]?ins?|software|vst|waves|uad|universal\s+audio\s+plug|capsule|grille|body\s+only|"
    r"transformer|t4b|cell|tubes?\s+only|faceplate|panel\s+only|rack\s+ears|manual|schematic|"
    r"replica\s+knob|decal|sticker|poster|t-?shirt|book)\b", re.I)
_FAKE = re.compile(r"\b(?:style|type|inspired|clone|replica|knockoff|tlm\s?103|k87|bm[\s-]?800|"
                   r"matte|us\s+stock|fast\s+shipping)\b", re.I)


_EXTRAS = re.compile(r"\s(?:with|w/|incl\w*|plus|comes\s+with)\s|\s[&+,]\s", re.I)


def classify(title: Optional[str], price: Optional[float] = None) -> Optional[dict]:
    """Pure. The buy-sheet item a title is for, or None (accessory / part / wanted ad / price
    outside that item's sane range). The U87 line skips 'U87-style' knock-offs; the others
    keep clones, since the owner buys clones of those on purpose."""
    t = title or ""
    head = _EXTRAS.split(t, maxsplit=1)[0]  # "U87 with case and shockmount" is a mic, not a case
    if _JUNK.search(head):
        return None
    for it in ITEMS:
        if not it["rx"].search(t):
            continue
        if it["key"] == "u87" and _FAKE.search(t):
            return None
        if price is not None and not (it["min"] <= price <= it["max"]):
            return None
        return it
    return None


def _canadian(r: dict) -> bool:
    return (r.get("country") == "CA" or "C$" in (r.get("price") or "")
            or re.match(r"kijiji", r.get("source_name") or "", re.I) is not None)


def pick(rows: list, value_of: Callable, supported: Callable, cost_of: Callable) -> list:
    """Pure. rows -> one entry per ITEMS, in sheet order. listing = cheapest qualifying ad."""
    best = {it["key"]: [] for it in ITEMS}
    seen = set()
    for r in rows:
        url = r.get("url")
        if not url or url in seen or r.get("hidden") or r.get("sold") or r.get("pending") or _canadian(r):
            continue
        if (r.get("description") or "").startswith("Auction"):
            continue  # a bid price isn't an asking price
        cost = cost_of(r)
        if not cost:
            continue
        it = classify(r.get("title"), cost)
        if not it:
            continue
        seen.add(url)
        best[it["key"]].append((cost, r))
    out = []
    for it in ITEMS:
        cands = sorted(best[it["key"]], key=lambda x: x[0])
        cards = []
        for cost, r in cands[:ALTS + 1]:
            value, pct = None, None
            try:
                v = value_of(r.get("title"))
                if v and v >= 100 and supported(r.get("title")):
                    value, pct = round(v), round((1 - cost / v) * 100)
            except Exception:
                pass
            cards.append(dict(r, buy_sheet={"cost": round(cost), "value": value, "pct": pct}))
        out.append({"item": it["item"], "listing": cards[0] if cards else None,
                    "pct": cards[0]["buy_sheet"]["pct"] if cards else None, "alts": cards[1:]})
    return out


def find(cfg: dict, now=None) -> list:
    """Reads saved listings only, applies the shared freshness rule, returns one line per item."""
    from scrapers import finder_rows as FR, freshness, market_value as mv
    from scrapers.enrich import needs_repair
    terms = ["%u87%", "%u 87%", "%neumann%87%", "%distressor%", "%el8%", "%el-8%", "%teletronix%", "%la-2a%", "%la2a%",
             "%la 2a%", "%fairchild%", "%660%", "%670%", "%pultec%", "%eqp-1a%", "%eqp1a%", "%eqp 1a%"]
    rows = FR.clean(FR.recent_rows(DAYS, terms, now, limit=3000, priced=True), cfg)
    rows = [r for r in rows if not needs_repair(r["title"], r.get("description"))]
    rows = [r for r in rows if classify(r.get("title"))]
    rows = freshness.keep(rows)  # shared freshness rule (posted recently, seen live in 24h, not a relist)
    return pick(rows, lambda t: mv.value(t)[0], lambda t: not mv.value_support(t)["thin"], FR.total_cost)
