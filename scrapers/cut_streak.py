"""Price-cut streak: how many separate times a seller lowered an ad's price.

Show-time only. history = [(at, value), ...] oldest first, as returned by
scrapers.store.price_history_for.
"""


def count_cuts(history) -> int:
    vals = []
    for row in history or []:
        try:
            v = float(row[1])
        except (TypeError, ValueError, IndexError):
            continue
        if v > 0:
            vals.append(v)
    cuts = 0
    for prev, cur in zip(vals, vals[1:]):
        if cur < prev:
            cuts += 1
    return cuts


def sort_most_cuts_first(items, history_by_id) -> list:
    """Stable: ads with more price cuts first, ties keep their current order."""
    history_by_id = history_by_id or {}
    return sorted(items or [], key=lambda l: -count_cuts(
        history_by_id.get(l.get("global_id"))))


def label(history) -> str:
    n = count_cuts(history)
    if n < 2:
        return ""
    return "Cut twice" if n == 2 else f"Cut {n} times"
