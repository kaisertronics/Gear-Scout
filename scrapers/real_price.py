"""What you really pay: your 'I bought this' entries vs their used value.
Read-only, stored data only, no network."""
from scrapers import market_value

BANDS = ("$0-500", "$500-1,000", "$1,000-2,000", "$2,000+")


def band_of(paid) -> str:
    if paid < 500:
        return BANDS[0]
    if paid < 1000:
        return BANDS[1]
    if paid < 2000:
        return BANDS[2]
    return BANDS[3]


def summary(items, value_fn=None) -> dict:
    """{'n': purchases, 'n_comp': with a used value, 'avg_pct': average discount (None if no comps),
    'rows': [...per buy...], 'bands': [{'band','n','avg_pct'}...], 'sources': [{'source','n','avg_pct'}...]}"""
    value_fn = value_fn or (lambda t: market_value.value(t)[0])
    rows = []
    for f in items or []:
        try:
            paid = float(f.get("paid") or 0)
            if paid <= 0:
                continue
            title = f.get("title") or ""
            used = None
            try:
                used = value_fn(title) if title else None
            except Exception:
                used = None
            pct = round((1 - paid / used) * 100) if used and used > 0 else None
            rows.append({"title": title or "Untitled ad", "url": f.get("url"),
                         "source": (f.get("source") or "Unknown").strip() or "Unknown",
                         "paid": int(round(paid)), "used": int(round(used)) if pct is not None else None,
                         "pct": pct, "band": band_of(paid)})
        except Exception:
            continue

    def _avg(rs):
        ps = [r["pct"] for r in rs if r["pct"] is not None]
        return round(sum(ps) / len(ps)) if ps else None

    bands = []
    for b in BANDS:
        rs = [r for r in rows if r["band"] == b]
        if rs:
            bands.append({"band": b, "n": len(rs), "avg_pct": _avg(rs)})
    sources = []
    for s in sorted({r["source"] for r in rows}):
        rs = [r for r in rows if r["source"] == s]
        sources.append({"source": s, "n": len(rs), "avg_pct": _avg(rs)})
    sources.sort(key=lambda x: -x["n"])
    return {"n": len(rows), "n_comp": sum(1 for r in rows if r["pct"] is not None),
            "avg_pct": _avg(rows), "rows": rows, "bands": bands, "sources": sources}
