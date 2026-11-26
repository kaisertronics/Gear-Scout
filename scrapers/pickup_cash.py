"""Cash to bring if you pick up every starred local ad. Pure show-time math on stored data."""
import re


def _is_local(src) -> bool:
    s = str(src or "").lower()
    return "facebook" in s or "craigslist" in s or s.startswith("fb")


def _price(p):
    if p is None or isinstance(p, bool):
        return 0.0
    if isinstance(p, (int, float)):
        return float(p) if p > 0 else 0.0
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(p))
    if not m:
        return 0.0
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return 0.0


def cash_total(live_listings) -> int:
    """Whole dollars: sum of prices of local ads in the given (already live) list. 0 if none."""
    total = 0.0
    for l in live_listings or []:
        try:
            if _is_local(l.get("source") or l.get("source_name")):  # saved ads carry source_name
                total += _price(l.get("price"))
        except Exception:
            continue
    return int(round(total))


def line(live_listings) -> str:
    """The sentence to show, or '' when there is nothing to show."""
    t = cash_total(live_listings)
    return f"Cash to bring if you see them all: ${t:,}" if t > 0 else ""
