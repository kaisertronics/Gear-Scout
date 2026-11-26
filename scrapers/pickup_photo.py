"""Pickup-day photo check. The owner snaps one photo of a piece of gear at the
seller's place; the owner's free Gemini key names the make/model and any serial
number it can see. Beside that we show the used value (market_value) and, if the
owner pasted an ad link that is in the seen DB, what the ad claimed.
Read only: the photo is handled in memory, never saved; nothing is sent anywhere."""
import json
import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

MAX_BYTES = 8 * 1024 * 1024
ALLOWED = {"image/jpeg", "image/png", "image/webp"}

PROMPT = """You are helping someone buy used pro-audio gear. Look at this photo of one piece of gear.
Answer in JSON: {"make": "<brand or empty>", "model": "<model name or empty>",
"serial": "<serial number only if clearly readable, else empty>",
"confidence": "high" | "medium" | "low",
"notes": "<one short plain sentence about anything notable you can see, e.g. damage, missing knobs, or empty>"}
Only name what you can actually see. If unsure, leave fields empty and use "low"."""


def sniff_type(data: bytes) -> Optional[str]:
    """Real file type from the first bytes (not the name the phone claims)."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def check_upload(data: bytes) -> tuple[Optional[str], Optional[str]]:
    """(mime, None) when fine, else (None, plain-English problem)."""
    if not data:
        return None, "Pick a photo first."
    if len(data) > MAX_BYTES:
        return None, "That photo is too big (the limit is 8 MB). Try a smaller one."
    mime = sniff_type(data)
    if mime not in ALLOWED:
        return None, "That file isn't a photo I can read. Please use a JPEG, PNG or WebP picture."
    return mime, None


def _ask_gemini(key: str, mime: str, data: bytes) -> str:
    """The only place that talks to Gemini (tests replace this)."""
    from scrapers.assistant import _generate
    return _generate(key, PROMPT, json_mode=True, images=[(mime, data)])


def parse(text: str) -> dict:
    """Gemini's JSON answer to clean fields. Never raises."""
    try:
        out = json.loads(text)
        if isinstance(out, list) and out:
            out = out[0]
        if not isinstance(out, dict):
            out = {}
    except Exception:
        out = {}

    def s(k):
        return " ".join(str(out.get(k) or "").split())[:120]
    conf = str(out.get("confidence") or "low").lower()
    return {"make": s("make"), "model": s("model"),
            "serial": re.sub(r"[^A-Za-z0-9\-/ ]", "", s("serial")).strip(),
            "confidence": conf if conf in ("high", "medium", "low") else "low",
            "notes": s("notes")}


def market(ident: dict) -> dict:
    """Used value for what the photo named. Empty dict when unknown."""
    name = f"{ident.get('make', '')} {ident.get('model', '')}".strip()
    if not name:
        return {}
    try:
        from scrapers import market_value as mv
        used, n = mv.value(name)
        res = {"name": name, "used": used, "n": n}
        if used:
            fr = mv.fair_range(name)
            if fr:
                res["range"], res["range_n"] = fr
        return res
    except Exception:
        logger.info("Pickup market lookup skipped", exc_info=True)
        return {"name": name, "used": None, "n": 0}


def ad_claim(text: str) -> dict:
    """What the pasted ad says. A URL found in the seen DB gives its stored
    title/price/description; plain text is used as the title. {} when empty."""
    text = (text or "").strip()
    if not text:
        return {}
    if re.match(r"https?://", text, re.I):
        url = text.split()[0]
        try:
            from scrapers.store import _conn
            with _conn() as conn:
                row = conn.execute(
                    "SELECT title, price, description FROM seen WHERE url = ? OR url = ? LIMIT 1",
                    (url, url.rstrip("/"))).fetchone()
            if row:
                from scrapers.enrich import parse_price  # stored prices are text like "$1,313.03"
                return {"found": True, "title": row[0], "price": parse_price(row[1]),
                        "description": (row[2] or "")[:600]}
        except Exception:
            logger.info("Pickup ad lookup skipped", exc_info=True)
        return {"found": False, "url": url[:300]}
    return {"found": True, "title": text[:200], "price": None, "description": ""}


def analyze(key: str, data: bytes, ad_text: str = "") -> dict:
    """Whole check. Returns {'error': msg} or {'ident', 'market', 'ad'}."""
    mime, problem = check_upload(data)
    if problem:
        return {"error": problem}
    if not (key or "").strip():
        return {"error": "Add your free Gemini key in Settings, then AI, to use the photo check."}
    from scrapers import gemini_pause
    if gemini_pause.paused():
        return {"error": "Gemini is resting for a little while (its free limit). Try again later today."}
    try:
        ident = parse(_ask_gemini(key.strip(), mime, data))
    except Exception as e:
        logger.info("Pickup photo read failed: %s", type(e).__name__)
        if gemini_pause.busy(e):
            return {"error": "Gemini is busy right now. Wait a minute and try again."}
        return {"error": "I couldn't read that photo. Try a clearer, closer picture."}
    ad = ad_claim(ad_text)
    mk = market(ident)
    if not mk.get("used") and ad.get("found") and ad.get("title"):
        mk = market({"make": "", "model": ad["title"]}) or mk
    return {"ident": ident, "market": mk, "ad": ad}
