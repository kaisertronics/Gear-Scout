"""
Overseas bargain finder (steps 1+2): where to look abroad, and what it really costs.

Pure; no network, no database. SITES lists overseas used-gear marketplaces that
ship to the US (official API, or a one-tap search link only). true_cost() turns
a foreign price into an honest US "landed" dollar total, worth_it() compares it
with the US used value, describe() makes a one-line plain-English summary.
"""
from __future__ import annotations

from urllib.parse import quote_plus

FX_FALLBACK = {"USD": 1.0, "GBP": 1.27, "EUR": 1.08}   # used when no live rate is given
COURIER_HANDLING = 15.0     # courier customs-handling fee estimate
COURIER_OVER_USD = 200      # handling fee applies above this item value
DEFAULT_SHIP_USD = 60.0     # heavy-gear shipping guess when the seller gives none

SITES = [
    {"key": "ebay_uk", "name": "eBay UK", "country": "UK", "currency": "GBP",
     "marketplace_id": "EBAY_GB", "how": "api",
     "search_url": lambda q: "https://www.ebay.co.uk/sch/i.html?_nkw=%s&LH_ItemCondition=3000&_sop=10" % quote_plus(q)},
    {"key": "ebay_de", "name": "eBay Germany", "country": "Germany", "currency": "EUR",
     "marketplace_id": "EBAY_DE", "how": "api",
     "search_url": lambda q: "https://www.ebay.de/sch/i.html?_nkw=%s&LH_ItemCondition=3000&_sop=10" % quote_plus(q)},
    {"key": "reverb_world", "name": "Reverb (sellers abroad)", "country": "Worldwide", "currency": "EUR",
     "marketplace_id": None, "how": "api",
     "search_url": lambda q: "https://reverb.com/marketplace?query=%s&ships_to=US&sort=published_at%%7Cdesc" % quote_plus(q)},
]


def _num(x, default=0.0) -> float:
    try:
        v = float(str(x).replace(",", "").replace("$", "").strip())
        return v if v == v and v != float("inf") else default
    except (TypeError, ValueError):
        return default


def true_cost(price, currency, ship_to_us=0.0, category="audio", rates=None,
              duty_rate=0.0, courier=True, default_ship_usd=DEFAULT_SHIP_USD) -> dict:
    """Landed US cost: item + shipping + duty + customs handling. Never raises."""
    fx = dict(FX_FALLBACK)
    fx.update(rates or {})
    cur = str(currency or "USD").upper()
    rate = _num(fx.get(cur), FX_FALLBACK.get(cur, 1.0)) or 1.0
    item = _num(price) * rate
    ship_local = _num(ship_to_us)
    ship = ship_local * rate if ship_local > 0 else float(default_ship_usd)
    duty = item * _num(duty_rate)
    fees = COURIER_HANDLING if (courier and item > COURIER_OVER_USD) else 0.0
    total = item + ship + duty + fees
    notes = []
    if cur != "USD":
        notes.append(f"Converted from {cur} at about {rate:.2f} dollars each; your card's rate may differ a little.")
    if ship_local <= 0:
        notes.append(f"No shipping price listed, so ${ship:,.0f} is a guess for heavy gear; ask the seller for a quote.")
    if duty > 0:
        notes.append(f"Import duty of {_num(duty_rate) * 100:.0f}% added.")
    else:
        notes.append(f"{category.capitalize()} gear from the UK/EU is normally duty-free into the US.")
    notes.append("The seller removes their VAT for export, so none is added.")
    if fees:
        notes.append(f"Added ${fees:,.0f} for the courier's customs handling fee.")
    return {"item_usd": round(item), "shipping_usd": round(ship), "duty_usd": round(duty),
            "vat_note": "Seller removes VAT on export; none added.",
            "fees_usd": round(fees), "total_usd": round(total), "notes": notes}


def worth_it(total_usd, us_used_value, min_under=0.30):
    """(True/False, percent under US used value). (False, None) if value unknown."""
    t, v = _num(total_usd, None), _num(us_used_value, None)
    if t is None or v is None or v <= 0:
        return False, None
    pct = (v - t) / v
    return pct >= min_under, round(pct * 100, 1)


def describe(tc: dict) -> str:
    """One plain-English line, e.g. '~$1,420 landed (item $1,180 + shipping $60 + customs $15)'."""
    parts = [f"item ${tc['item_usd']:,}", f"shipping ${tc['shipping_usd']:,}"]
    if tc.get("duty_usd"):
        parts.append(f"duty ${tc['duty_usd']:,}")
    if tc.get("fees_usd"):
        parts.append(f"customs ${tc['fees_usd']:,}")
    return f"~${tc['total_usd']:,} landed ({' + '.join(parts)})"
