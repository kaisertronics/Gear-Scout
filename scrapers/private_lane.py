"""Private-seller lane (show-time only): on Home, ads from private individuals go ahead of
known shops/dealers, but ONLY among ads posted/seen on the same day, and only inside a
run of neighbouring same-day cards. An older ad is never moved above a fresher one, nothing
is dropped, added or loosened, and nothing is sent. Uses saved fields only (no DB, no network).
Freshness filtering (scrapers/freshness.py) is not touched."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _day(card: dict) -> str:
    v = card.get("posted_at") or card.get("first_seen") or ""
    return str(v)[:10]


def is_shop_card(card: dict) -> bool:
    """Shop/dealer: Reverb Brand New / B-Stock, or a title that reads like a shop's sale ad."""
    try:
        from scrapers.midband_sellers import is_shop
        return bool(is_shop(card))
    except Exception:
        return False


def private_first(cards: list, shop_fn=is_shop_card) -> list:
    """Same cards, same count. Inside each run of consecutive same-day cards, private ads
    come first and shops after (each group keeps its original order). Cards with no date
    start a new run, so they never move at all."""
    try:
        out: list = []
        run: list = []
        run_day = None

        def flush():
            if run:
                priv = [c for c in run if not shop_fn(c)]
                shops = [c for c in run if shop_fn(c)]
                out.extend(priv + shops)
            run.clear()

        for c in cards:
            d = _day(c) if isinstance(c, dict) else ""
            if not d or not isinstance(c, dict):
                flush()
                out.append(c)
                run_day = None
                continue
            if d != run_day:
                flush()
                run_day = d
            run.append(c)
        flush()
        if len(out) != len(cards):
            return list(cards)
        return out
    except Exception:
        logger.exception("private_first failed")
        return list(cards)


def apply_to_home(ctx: dict, keys=("new", "local", "hot")) -> dict:
    """Reorder the named flat strips of a Home context; any failure leaves ctx as it was."""
    try:
        out = dict(ctx)
        for k in keys:
            v = ctx.get(k)
            if isinstance(v, list) and v:
                out[k] = private_first(v)
        return out
    except Exception:
        logger.exception("private lane failed")
        return ctx
