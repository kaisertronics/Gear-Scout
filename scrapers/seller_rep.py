"""Seller reputation badge text ("Seller 99.8% · 1,200 sales").

The scrapers save what the site already sends with each search result as a
small text value "<percent>|<count>" (either part may be empty) in the
`seller_rep` column. No extra calls to eBay or Reverb are made.
"""
from typing import Optional


def _num(v) -> Optional[float]:
    try:
        if v is None or v == "" or isinstance(v, bool):
            return None
        return float(str(v).strip().rstrip("%"))
    except (TypeError, ValueError):
        return None


def pack(percent=None, count=None) -> Optional[str]:
    """Value to store, or None when the site gave nothing usable."""
    p, c = _num(percent), _num(count)
    if p is not None and not (0 <= p <= 100):
        p = None
    if c is not None and c < 0:
        c = None
    if p is None and c is None:
        return None
    ps = "" if p is None else f"{p:g}"
    cs = "" if c is None else str(int(c))
    return f"{ps}|{cs}"


def from_ebay(item: dict) -> Optional[str]:
    s = (item or {}).get("seller") or {}
    return pack(s.get("feedbackPercentage"), s.get("feedbackScore"))


def from_reverb(item: dict) -> Optional[str]:
    """Only uses rating/sales numbers if Reverb's result already carries them."""
    shop = (item or {}).get("shop") or {}
    pct = shop.get("feedback_percentage")
    cnt = shop.get("sales_count") or shop.get("sales") or item.get("seller_sales_count")
    return pack(pct, cnt)


def low_flag(stored) -> Optional[str]:
    """Warning text when a seller is under 90% positive over 10+ sales, else None."""
    try:
        if not stored or not isinstance(stored, str) or "|" not in stored:
            return None
        ps, _, cs = stored.partition("|")
        p, c = _num(ps), _num(cs)
        if p is not None and p < 90 and c is not None and c >= 10:
            return "low seller rating - check before buying"
    except Exception:
        pass
    return None


def label(stored) -> Optional[str]:
    """Badge text for a stored value, or None (badge hides itself)."""
    if not stored or not isinstance(stored, str) or "|" not in stored:
        return None
    ps, _, cs = stored.partition("|")
    p, c = _num(ps), _num(cs)
    parts = []
    if p is not None:
        parts.append(f"Seller {p:g}%")
    if c is not None:
        n = int(c)
        parts.append(f"{n:,} sale{'' if n == 1 else 's'}" if p is not None else f"Seller {n:,} sale{'' if n == 1 else 's'}")
    return " · ".join(parts) if parts else None
