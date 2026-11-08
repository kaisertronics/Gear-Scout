"""Spots ads where the seller says they'd consider a trade (pure text check; nothing stored)."""
import re

_YES = re.compile(
    r"\b(?:"
    r"will(?:ing)?\s+to\s+trade|will\s+trade|willing\s+to\s+trade|would\s+trade|"
    r"open\s+to\s+(?:a\s+)?trades?|trades?\s+considered|trades?\s+welcome(?:d)?|"
    r"interested\s+in\s+(?:a\s+)?trades?|or\s+trade|trade\s+for"
    r")\b",
    re.I,
)

# "no trades", "not trading", "no trade-ins", "won't trade", "not open to trades"...
_NO = re.compile(
    r"\b(?:no\s+(?:trades?|trading|swaps?)|not\s+(?:trading|interested\s+in\s+trad\w*|open\s+to\s+(?:a\s+)?trad\w*|"
    r"willing\s+to\s+trade|accepting\s+trad\w*)|"
    r"(?:won'?t|will\s+not|wont|can'?t|cannot|don'?t|do\s+not)\s+(?:do\s+)?(?:trade|trades|trading)|"
    r"trades?\s+not\s+(?:considered|welcome|accepted)|sorry,?\s+no\s+trad\w*)",
    re.I,
)


def is_trade_friendly(title, description=None) -> bool:
    text = " ".join(str(x) for x in (title, description) if x)
    if not text:
        return False
    text = text.replace("’", "'")
    if not _YES.search(text):
        return False
    # An explicit refusal anywhere in the ad wins over a stray "or trade".
    return not _NO.search(text)
