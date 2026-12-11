"""Read an ad from a phone screenshot (shared to the ad checker).

Uses the owner's free Gemini key (Settings -> AI) to read the title, price and
text off the picture. The picture is held in memory only: nothing is saved,
nothing is fetched from the web, nothing is sent anywhere but to Gemini itself.
With no key (or if Gemini is busy) it returns None and the normal page shows.
"""
import json
import logging
import re

logger = logging.getLogger(__name__)

MAX_BYTES = 8 * 1024 * 1024

PROMPT = (
    "This is a phone screenshot of a used-gear classified ad (Facebook Marketplace, Craigslist, "
    "eBay, Reverb or similar). Read it and answer with JSON only: "
    '{"title": "the ad title", "price": "asking price as digits only, e.g. 1200, or empty", '
    '"description": "the seller\'s ad text, copied as written, without buttons or menus"}. '
    "Do not guess: leave a field empty if you cannot see it."
)


def read(image: bytes, mime: str, cfg: dict):
    """Returns {"title", "price", "description"} or None (no key, not an image, or Gemini failed)."""
    try:
        key = ((cfg.get("ai") or {}).get("gemini_api_key") or "").strip()
        if not key or not image or len(image) > MAX_BYTES or not (mime or "").startswith("image/"):
            return None
        from scrapers.assistant import _generate
        out = json.loads(_generate(key, PROMPT, json_mode=True, images=[(mime, image)]))
        if not isinstance(out, dict):
            return None
        title = " ".join(str(out.get("title") or "").split())[:200]
        price = re.sub(r"[^\d.]", "", str(out.get("price") or "").replace(",", ""))
        if price.count(".") > 1:
            price = ""
        desc = str(out.get("description") or "").strip()[:5000]
        if not (title or price or desc):
            return None
        return {"title": title, "price": price, "description": desc}
    except Exception as e:
        logger.info("Screenshot ad read skipped: %s", type(e).__name__)
        return None
