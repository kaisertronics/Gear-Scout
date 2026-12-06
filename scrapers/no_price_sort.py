"""Show-time only: ads with no real price (empty, $0, "call", "ask", "tbd") get a
"no price" tag on Home and move behind the priced ads of their strip. The order of
everything else is unchanged (stable sort). Nothing is removed, sent or stored."""
import re

_WORDS = re.compile(r"^(?:call|call\s*me|ask|tbd|tba|offer|obo|best\s*offer|contact|message\s*me|inquire|n/?a)?$", re.I)


def is_unpriced(price) -> bool:
    """True when the price is empty, zero, or text without a real number. Never raises."""
    try:
        if price is None or isinstance(price, bool):
            return True
        if isinstance(price, (int, float)):
            return price <= 0
        s = str(price).strip()
        if not s or _WORDS.match(s):
            return True
        m = re.search(r"\d[\d,]*(?:\.\d+)?", s)
        if not m:
            return True
        return float(m.group(0).replace(",", "")) <= 0
    except Exception:
        return False


def _card_unpriced(item) -> bool:
    # Folded stacks ("rows") and masked "ask" cards are left where they are.
    if not isinstance(item, dict) or "rows" in item or item.get("price_ask"):
        return False
    return is_unpriced(item.get("price"))


def unpriced_last(items):
    """Same ads, same order, but unpriced single cards after the priced ones."""
    try:
        items = list(items or [])
        return sorted(items, key=lambda x: 1 if _card_unpriced(x) else 0)  # sorted() is stable
    except Exception:
        return items
