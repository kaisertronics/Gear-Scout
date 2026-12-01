"""Cheap non-studio mixers (a $100 digital mixer, a $55 mic mixer) are not what the owner hunts.
Show-time filter for the Local and Gem lane strips. Sends nothing, writes nothing.

  is_cheap_mixer(title, price, comp_info) -> True when the ad is a mixer/console under $150
  with no strong used-value comp. comp_info is {"value": number|None, "thin": bool} or None.
  keep_rows(rows, cost_of) — drops those rows from a strip, using market_value for the comp."""
import re
from typing import Callable, Optional

MAX_PRICE = 150          # at or above this a mixer is never dropped
STRONG_VALUE = 150       # a trustworthy used value at least this much counts as a strong comp

_MIXER = re.compile(r"\b(?:mixers?|mixing\s+(?:board|console|desk)|consoles?|mixing\s+desk)\b", re.I)
# Studio gear that merely mentions a mixer, plus the high-end names: never dropped.
_KEEP = re.compile(r"\b(?:pre[\s-]?amps?|mic[\s-]?pres?|channel\s+strips?|compressors?|limiters?|equali[sz]ers?|"
                   r"interfaces?|summing|neve|api|ssl|chandler|manley|avalon|universal\s+audio|"
                   r"sound\s+devices|rupert|trident|studer|amek|focusrite\s+red)\b", re.I)


def _price(price) -> Optional[float]:
    try:
        return float(str(price).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _strong(comp_info) -> bool:
    if not comp_info:
        return False
    try:
        value = comp_info.get("value")
        return bool(value) and float(value) >= STRONG_VALUE and not comp_info.get("thin")
    except (AttributeError, TypeError, ValueError):
        return False


def is_cheap_mixer(title: Optional[str], price, comp_info=None) -> bool:
    t = title or ""
    if not _MIXER.search(t) or _KEEP.search(t):
        return False
    p = _price(price)
    if p is None or p >= MAX_PRICE:
        return False
    return not _strong(comp_info)


def keep_rows(rows: list, cost_of: Callable) -> list:
    """Rows without cheap non-studio mixers. Never raises: on any error the row is kept."""
    out = []
    for r in rows:
        try:
            title = r.get("title")
            drop = False
            if _MIXER.search(title or ""):
                from scrapers import market_value as mv
                try:
                    comp = {"value": mv.value(title)[0], "thin": mv.value_support(title)["thin"]}
                except Exception:
                    comp = None
                drop = is_cheap_mixer(title, cost_of(r), comp)
            if drop:
                continue
        except Exception:
            pass
        out.append(r)
    return out
