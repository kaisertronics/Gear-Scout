"""How long ago a wanted term last got a new ad (show-time label only)."""


def newest_age_label(items) -> str:
    """Label from the smallest known age_days among a term's items.
    0 -> 'last new ad today', 1 -> 'last new ad yesterday',
    n -> 'last new ad n days ago', nothing known -> ''."""
    ages = []
    for it in items or []:
        a = (it or {}).get("age_days")
        if isinstance(a, bool) or not isinstance(a, (int, float)):
            continue
        ages.append(max(0, int(a)))
    if not ages:
        return ""
    n = min(ages)
    if n == 0:
        return "last new ad today"
    if n == 1:
        return "last new ad yesterday"
    return f"last new ad {n} days ago"
