"""Cheap-bin collapse (show-time only): split a strip into (main, cheap).

Cheap = a priced, non-mic, non-starred ad under CHEAP_LIMIT dollars. Nothing is
removed; the caller shows the cheap ads in one closed row. Mics, starred ads and
ads with no price / $0 / "ask" prices always stay in main. Order is kept.
"""
from typing import Callable, Optional

CHEAP_LIMIT = 250.0


def _price(l: dict) -> Optional[float]:
    from scrapers.enrich import parse_price
    from scrapers.zero_price import is_placeholder_price
    raw = l.get("price")
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        raw = str(raw)
    if not isinstance(raw, str) or is_placeholder_price(raw):
        return None
    p = parse_price(raw)
    return p if p and p > 0 else None


def split_cheap(rows, is_mic: Callable[[dict], bool], limit: float = CHEAP_LIMIT):
    main, cheap = [], []
    for l in rows or []:
        try:
            p = _price(l) if isinstance(l, dict) else None
            keep = (p is None or p >= limit or l.get("favorite") or l.get("starred")
                    or l.get("mic") or is_mic(l))
        except Exception:
            keep = True
        (main if keep else cheap).append(l)
    return main, cheap
