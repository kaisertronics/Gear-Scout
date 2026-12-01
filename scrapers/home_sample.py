"""Spot-check sample of Home: builds the Home page data (same filters as the page, stored data only,
nothing sent, nothing saved) and prints ~20 cards spread across the strips, one line each:
strip | title | price | comp value | % under | age | sold/pending status.
  docker exec gear-scout-dashboard python -m scrapers.home_sample [count]"""
import sys

from scrapers import freshness


def _cards(ctx: dict) -> dict:
    """{strip name: [card dicts]} from Home's page data (folds are flattened to their rows)."""
    out = {}
    for name, v in (ctx or {}).items():
        if not isinstance(v, list):
            continue
        rows = []
        for x in v:
            if isinstance(x, dict) and isinstance(x.get("rows"), list):
                rows += [y for y in x["rows"] if isinstance(y, dict)]
            elif isinstance(x, dict):
                rows.append(x)
        rows = [r for r in rows if r.get("url") and r.get("title")]
        if rows:
            out[name] = rows
    return out


def sample(cards: dict, n: int = 20) -> list:
    """Round-robin across strips so every strip is represented; returns [(strip, card)]."""
    picked, seen, i = [], set(), 0
    names = list(cards)
    while len(picked) < n and names:
        progressed = False
        for name in names:
            rows = cards[name]
            while i < len(rows) and rows[i]["url"] in seen:
                rows = rows[:i] + rows[i + 1:]
                cards[name] = rows
            if i < len(rows):
                seen.add(rows[i]["url"])
                picked.append((name, rows[i]))
                progressed = True
                if len(picked) >= n:
                    break
        if not progressed:
            break
        i += 1
    return picked


def _price(c: dict) -> str:
    p = c.get("price")
    if isinstance(p, str):
        from scrapers.price_num import parse_price
        p = parse_price(p)
    try:
        return f"${float(p):,.0f}"
    except (TypeError, ValueError):
        return str(c.get("price_ask") or "no price")


def line(strip: str, c: dict, days: dict, bad: dict) -> str:
    comp = c.get("comp") if isinstance(c.get("comp"), dict) else {}
    pc = c.get("price_ctx") if isinstance(c.get("price_ctx"), dict) else {}
    ref = comp.get("ref")
    ref = f"${ref:,.0f}" if isinstance(ref, (int, float)) else (str(ref) if ref else (str(pc["typical"]) if pc.get("typical") else "-"))
    p = comp.get("pct") if comp.get("pct") is not None else pc.get("pct_under")
    pct = f"{p}% under" if p is not None else "-"
    d = days.get(c["url"])
    age = "age unknown" if d is None else ("today" if d == 0 else f"{d}d old")
    why = bad.get(c["url"])
    status = "SOLD/PENDING" if why == "sold or pending" else (f"STALE ({why})" if why else "live")
    return f"{strip} | {str(c['title'])[:60]} | {_price(c)} | {ref} | {pct} | {age} | {status}"


def collect():
    import dashboard
    with dashboard.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        return dashboard._home_page(ctx_only=True)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20
    picked = sample(_cards(collect()), n)
    urls = [c["url"] for _, c in picked]
    days, bad = freshness.posted_days(urls), freshness.stale_urls(urls)
    for strip, c in picked:
        print(line(strip, c, days, bad))
    print(f"{len(picked)} cards sampled")


if __name__ == "__main__":
    main()
