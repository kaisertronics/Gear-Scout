"""Insurance-ready gear list: a read-only view of gear still owned (flips tracker
entries with status 'bought'). Pure function, no network, no writes."""
import re
from typing import Optional

_SERIAL_KEYS = ("serial", "serial_number", "serial_no", "serial_num", "sn", "s_n")


def _num(v) -> Optional[float]:
    try:
        n = float(re.sub(r"[^\d.]", "", str(v if v is not None else "")) or 0)
    except ValueError:
        return None
    return n if n > 0 else None


def _serial(f: dict) -> str:
    for k, v in f.items():
        if "serial" in str(k).lower() or str(k).lower() in _SERIAL_KEYS:
            s = re.sub(r"\s+", " ", str(v or "")).strip()
            if s:
                return s[:60]
    return ""


def rows(items) -> dict:
    """{"rows": [...], "total": float} for entries still owned, oldest first.
    Each row: title, url, source, paid, date (YYYY-MM-DD or ''), serial ('' if none)."""
    out = []
    for f in items or []:
        if not isinstance(f, dict) or f.get("status") != "bought":
            continue
        out.append({"title": str(f.get("title") or f.get("url") or "Unnamed item"),
                    "url": str(f.get("url") or ""),
                    "source": str(f.get("source") or ""),
                    "paid": _num(f.get("paid")),
                    "date": str(f.get("at") or "")[:10],
                    "serial": _serial(f)})
    out.sort(key=lambda r: (r["date"] == "", r["date"]))
    return {"rows": out, "total": round(sum(r["paid"] or 0 for r in out), 2)}
