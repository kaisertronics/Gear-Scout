"""Wanted-ad draft: writes a friendly "looking to buy" post for a few favorite
models, ready to copy into a Facebook group, forum or Craigslist. Pure text,
no network, nothing is posted or saved."""
from typing import Optional

# key -> (label, plain name used in the ad, lookup title for market_value, default budget, what to ask for)
MODELS = {
    "u87": ("Neumann U87", "Neumann U87 (U87 or U87 Ai)", "Neumann U87", 1600,
            "a photo of the mic with its shock mount and case, and the serial number"),
    "distressor": ("Empirical Labs Distressor", "Empirical Labs Distressor (EL8 or EL8-X)", "Empirical Labs Distressor", 1300,
                   "photos of the front and back, and the serial number"),
    "la2a": ("Teletronix LA-2A", "Teletronix LA-2A (original or a Universal Audio reissue)", "Teletronix LA-2A", 2500,
             "photos of the front and back, the serial number, and whether it has been serviced"),
}
DEFAULT_KEY = "u87"


def parse_budget(raw, fallback: int) -> int:
    """A budget from ?budget= text like '1,500' or '$1500'; fallback if unusable."""
    try:
        n = int(float("".join(c for c in str(raw or "") if c.isdigit() or c == ".") or 0))
    except ValueError:
        return fallback
    return n if 100 <= n <= 20000 else fallback


def default_budget(key: str, used_value: Optional[float] = None) -> int:
    """Used value (rounded to $50) if it looks sane, else the built-in default."""
    base = MODELS[key][3]
    try:
        v = float(used_value) if used_value else 0
    except (TypeError, ValueError):
        v = 0
    if base * 0.6 <= v <= base * 1.6:
        return int(round(v / 50.0) * 50)
    return base


def write_ad(key: str, budget: int, area: str = "") -> str:
    """The ad text for one model."""
    label, name, _, _, ask = MODELS.get(key) or MODELS[DEFAULT_KEY]
    where = f" in {area.strip()}" if area and area.strip() else ""
    return (
        f"WANTED: {label}\n\n"
        f"Hi! I'm a home-studio owner looking to buy a {name}{where}. "
        f"I have up to ${budget:,} ready for the right one, and I'm happy to pay "
        f"a fair price for a unit that's been looked after.\n\n"
        f"- Local pickup is great, or I can have it shipped. If shipped, I just ask "
        f"for tracking and insurance.\n"
        f"- Cash in person, or PayPal when it arrives.\n"
        f"- Please send {ask}, so I know exactly what I'm getting.\n"
        f"- Minor cosmetic wear is fine. Working order matters most.\n\n"
        f"Message me with your price and a bit about the unit. Thanks for looking!"
    )
