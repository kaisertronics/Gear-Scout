"""Read-only purchase ledger: every "Bought it" entry from flips.json, newest first.
Pure functions; nothing is written or sent."""
import csv
import io
from typing import Optional

HEADERS = ["Date bought", "Title", "Site", "Price paid", "Link"]  # bought entries carry no seller / shipping, so no columns for them


def _num(v) -> Optional[float]:
    try:
        n = float(v)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def rows(items) -> list[dict]:
    """One dict per bought entry, newest first."""
    out = []
    for f in items or []:
        if not isinstance(f, dict):
            continue
        at = str(f.get("at") or "")
        out.append({
            "at": at,
            "date": at[:10] or "—",
            "title": str(f.get("title") or "(untitled)"),
            "url": str(f.get("url") or ""),
            "site": str(f.get("source") or "—"),
            "seller": str(f.get("seller") or "—"),
            "paid": _num(f.get("paid")),
            "ship": f.get("ship_in") if f.get("ship_in") not in (None, "") else "—",
        })
    out.sort(key=lambda r: r["at"], reverse=True)
    return out


def total(rs) -> float:
    return sum(r["paid"] or 0 for r in rs)


def _safe(v) -> str:
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def to_csv(rs) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(HEADERS)
    for r in rs:
        w.writerow([_safe(x) for x in (
            r["date"], r["title"], r["site"],
            "" if r["paid"] is None else "%.2f" % r["paid"], r["url"])])
    w.writerow(["Total", "", "", "%.2f" % total(rs), ""])
    return buf.getvalue()
