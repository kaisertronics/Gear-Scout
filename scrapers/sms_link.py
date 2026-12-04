"""Build a 'Text seller' sms: link from a phone number in an ad's text.

Pure helpers. Nothing is sent by Gear Scout; the link only opens the owner's
own Messages app with a short note filled in.
"""
import re
from typing import Optional
from urllib.parse import quote

# 10-digit US number, not part of a longer run of digits. Optional +1 / 1 prefix.
_PHONE = re.compile(
    r"(?<![\d$.,/-])(?:\+?1[\s.\-]?)?\(?([2-9]\d{2})\)?[\s.\-]?(\d{3})[\s.\-]?(\d{4})(?![\d]|[.,]\d)"
)


def extract_phone(text) -> Optional[str]:
    """First US phone number in text as 10 digits, or None."""
    if not text:
        return None
    s = str(text)
    for m in _PHONE.finditer(s):
        a, b, c = m.groups()
        if b[1:] == "11":  # N11 service codes are never a seller's line
            continue
        return a + b + c
    return None


def sms_href(phone: str, body: str) -> str:
    """sms:+1XXXXXXXXXX?&body=... (the '?&' form works on both iOS and Android)."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return "sms:+1" + digits + "?&body=" + quote(body or "", safe="")


def default_body(title, amount=None) -> str:
    t = " ".join(str(title or "").split())[:80] or "gear"
    if amount:
        return "Hi, is the %s still available? Would you take $%s?" % (t, "{:,}".format(int(amount)))
    return "Hi, is the %s still available?" % t
