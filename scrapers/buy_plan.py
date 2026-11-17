"""Monthly buy plan (slice 1). Given the cheapest fresh ad for each buy-list item and the cash
available this month, pick the combination that buys the MOST items, and among those the one
with the highest total value (spends the most of the cash). Pure function, no I/O: nothing is
sent, posted or saved.

  best_mix(candidates, cash) -> {picked, total, left_over, skipped}
  candidates: [{"item": name, "price": number, "title": ..., "url": ...}, ...] (extra keys kept)."""
from itertools import combinations


def _price(c):
    try:
        p = float(c.get("price"))
    except (TypeError, ValueError, AttributeError):
        return None
    return p if p > 0 else None


def best_mix(candidates, cash):
    """Brute force over subsets (the buy list is small; capped at 18 items for safety).
    Ties on count and total keep the earlier items in the list order."""
    try:
        cash = float(cash)
    except (TypeError, ValueError):
        cash = 0.0
    cands = [c for c in (candidates or []) if isinstance(c, dict)]
    usable = [(i, c) for i, c in enumerate(cands) if _price(c) is not None and _price(c) <= cash][:18]
    best, best_key = (), (0, 0.0, ())
    for n in range(len(usable), 0, -1):
        for combo in combinations(usable, n):
            total = sum(_price(c) for _, c in combo)
            if total > cash + 1e-9:
                continue
            key = (n, round(total, 2), tuple(-i for i, _ in combo))
            if key > best_key:
                best, best_key = combo, key
        if best:
            break  # most items wins; larger n already checked first
    picked = [c for _, c in best]
    chosen = {id(c) for c in picked}
    total = round(sum(_price(c) for c in picked), 2)
    return {"picked": picked, "total": total, "left_over": round(cash - total, 2),
            "skipped": [c for c in cands if id(c) not in chosen]}
