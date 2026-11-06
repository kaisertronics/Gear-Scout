"""What changed on the owner's starred ads, from data already stored (no site visits)."""
from typing import Callable, Optional


def _num(v) -> Optional[float]:
    try:
        return float(str(v).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _money(v) -> str:
    n = _num(v)
    if n is None:
        return str(v or "").strip()
    return f"${n:,.0f}"


def changes(listings, relisted_chip: Callable) -> list:
    """One row per starred ad that was relisted cheaper, dropped in price, or sold/pending."""
    rows = []
    for l in listings or []:
        try:
            if l.get("sold"):
                note = "Sold / removed"
            elif l.get("pending"):
                note = "Sale pending"
            else:
                note = ""
                chip = relisted_chip(l.get("url"))
                if chip and chip.get("was"):
                    date = f" ({chip['date']})" if chip.get("date") else ""
                    note = f"Relisted cheaper: was {_money(chip['was'])}{date}"
                elif l.get("previous_price"):
                    old, new = _num(l.get("previous_price")), _num(l.get("price"))
                    if old is None or new is None or new < old:
                        note = f"Price dropped from {_money(l['previous_price'])}"
            if note:
                rows.append({"title": l.get("title") or "Untitled ad", "url": l.get("url"),
                             "price": l.get("price"), "note": note})
        except Exception:
            continue
    return rows
