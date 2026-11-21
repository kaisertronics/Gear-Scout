"""Does the ad's own text say it is sold / pending? (tag + dim only, show-time).

Pure text check on the saved title and saved description: no network calls, no
database writes, nothing hidden or deleted. Phrases that only look like "sold"
("sold separately", "not sold", "sold as is", "pre-sold", "I sold my other",
"was sold new for", "sold by ...") are blanked out first so they never count.
"""
import re

DESC_CHARS = 400  # real sold notes sit at the top of the description

# Wording that mentions "sold" but does not mean this ad is gone.
_NEGATIVE = re.compile(
    r"\b(?:"
    r"pre[\s-]?sold|"
    r"not\s+(?:yet\s+)?(?:been\s+)?sold|never\s+sold|isn'?t\s+sold|aren'?t\s+sold|won'?t\s+be\s+sold|"
    r"(?:i|we|i'?ve|we'?ve|i\s+have|we\s+have|just|also|recently|previously)\s+sold\s+(?:my|our|the|a|an|several|many|other|one|two|three|some|lots?)\b|"
    r"(?:was|were|been|get|gets|is|are|being)\s+sold\s+(?:new|for|at|by|in|on|through|as|with|from|only|separately|individually|together|to\s+(?:the|a)\b)|"
    r"sold\s+(?:separately|individually|together|as|with|by|new|for|at|in|on|through|from|only|out|"
    r"without|alone|seperately|here|worldwide|over|under|via|before|since|many|several|lots?)\b"
    r")",
    re.I,
)

# Real sold wording that may appear anywhere in the title.
_TITLE_SOLD = re.compile(r"(?<![\w-])sold(?![\w-])", re.I)
_TITLE_PHRASES = re.compile(
    r"\b(?:sold\s+pending|sale\s+pending|pending\s+sale|pending\s+pick[\s-]?up|pick[\s-]?up\s+pending|"
    r"sale\s+is\s+pending|no\s+longer\s+available|item\s+sold)\b",
    re.I,
)

# Real sold wording in the top of a description.
_DESC_PHRASES = re.compile(
    r"(?:"
    r"^\W*sold\b|"
    r"\bsold\s+pending\b|\bsale\s+pending\b|\bpending\s+sale\b|"
    r"\bpending\s+pick[\s-]?up\b|\bpick[\s-]?up\s+pending\b|\bsale\s+is\s+pending\b|\bpayment\s+pending\b|"
    r"\bno\s+longer\s+available\b(?!\s+(?:new|from|in|at|for|since|anywhere|to\s+buy|as\s+new))|"
    r"\bno\s+longer\s+for\s+sale\b|"
    r"\bitem\s+(?:has\s+been\s+|is\s+|was\s+)?sold\b|"
    r"\b(?:this|it|unit|gear|listing|ad)\s+(?:has\s+|is\s+|was\s+)?(?:now\s+|already\s+|just\s+)?(?:been\s+)?sold\b|"
    r"\b(?:has\s+been|already|now|just|has)\s+sold\b|"
    r"\bsold\s*[!.]+(?:\s|$)"
    r")",
    re.I,
)


def _clean(text):
    return _NEGATIVE.sub(" ", str(text or "")).strip()


def text_says_sold(title, description=None):
    """True when the title or the top of the description really says sold/pending."""
    try:
        t = _clean(title)
        if t and (_TITLE_SOLD.search(t) or _TITLE_PHRASES.search(t)):
            return True
        d = _clean(str(description or "")[:DESC_CHARS])
        if d and _DESC_PHRASES.search(d):
            return True
    except Exception:
        return False
    return False
