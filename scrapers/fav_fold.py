"""Item 488: fold duplicate starred ads into one card (show-time only).

Pure function. Never touches stored favorites; the other copies stay starred.
"""
import re

_CITY_WORDS = {
    "nyc", "brooklyn", "queens", "bronx", "manhattan", "la", "sf", "chicago", "boston",
    "seattle", "portland", "austin", "dallas", "houston", "denver", "atlanta", "miami",
    "phoenix", "nashville", "detroit", "philly", "philadelphia", "orlando", "tampa",
    "sandiego", "vegas", "minneapolis", "pittsburgh", "cleveland", "baltimore", "sacramento",
}


def _price(v):
    try:
        if isinstance(v, (int, float)):
            return float(v) if v > 0 else None
        m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v or ""))
        n = float(m.group(0).replace(",", "")) if m else None
        return n if n and n > 0 else None
    except Exception:
        return None


def _key(title):
    words = re.sub(r"[^a-z0-9\s]", " ", str(title or "").lower()).split()
    return " ".join(w for w in words if w not in _CITY_WORDS)


def _same(a, b):
    ka, kb = a["_k"], b["_k"]
    if not ka or ka != kb:
        return False
    sa, sb = a["_s"], b["_s"]
    if sa and sa == sb and str(a["_t"]).strip().lower() == str(b["_t"]).strip().lower():
        return True
    pa, pb = a["_p"], b["_p"]
    if pa and pb:
        return abs(pa - pb) / max(pa, pb) <= 0.05
    return False


def fold(rows):
    """Return rows with duplicates folded into the first one.

    The kept row is a copy with `copies` (count, including itself) and
    `copy_urls` (links of the others). Rows with no duplicates are returned
    as-is. Order is preserved.
    """
    out = []  # list of [meta, kept_row, other_urls]
    for r in rows or []:
        meta = {
            "_k": _key(r.get("title")), "_p": _price(r.get("price")),
            "_s": str(r.get("seller") or r.get("seller_name") or "").strip().lower(),
            "_t": r.get("title") or "",
        }
        for grp in out:
            if _same(grp[0], meta):
                if r.get("url"):
                    grp[2].append(r["url"])
                grp[3] += 1
                break
        else:
            out.append([meta, r, [], 1])
    res = []
    for _meta, row, urls, n in out:
        if n > 1:
            row = dict(row)
            row["copies"] = n
            row["copy_urls"] = urls
        res.append(row)
    return res
