"""Lot strip over-comp filter (item 408). A lot card such as "4 Sennheiser 421
Microphones" at $1,500 was shown although 4 x the $342 used value is $1,368 -
the lot costs MORE than buying the pieces one by one. Show-time only: drops a
lot card unless its ask is at least 25% under (count x per-piece value).
Rows with no readable count or no value are kept; starred rows always kept;
never raises (on any error the row is kept). Nothing is deleted."""
import re

MIN_UNDER_PCT = 25
_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_NUM = r"(\d{1,2}|two|three|four|five|six|seven|eight|nine|ten)"
_PATTERNS = (
    re.compile(r"\b(?:lot|set|bundle|collection)\s+of\s+" + _NUM + r"\b", re.I),
    re.compile(r"\b" + _NUM + r"\s?[x×]\b(?!\s?\d)", re.I),
    re.compile(r"(?<![\w.])[x×]\s?(\d{1,2})\b", re.I),
    re.compile(r"\(\s*(\d{1,2})\s*\)"),
    re.compile(r"(?:^|[,:;|\-]|\blisted)\s*" + _NUM + r"\s+(?!channel\b|ch\b|way\b|band\b|space\b|series\b|pin\b|input|output|tube|rack\b|unit\b|u\b)[A-Za-z]", re.I),
)
_PAIR = re.compile(r"\b(?:pair|matched\s+pair)\b", re.I)


def _n(tok):
    t = str(tok).lower()
    return _WORDS.get(t) or (int(t) if t.isdigit() else None)


def count(title):
    """How many pieces the title says (2..12), or None."""
    try:
        t = title or ""
        for p in _PATTERNS:
            m = p.search(t)
            if m:
                n = _n(m.group(1))
                if n and 2 <= n <= 12:
                    return n
        if _PAIR.search(t):
            return 2
    except Exception:
        pass
    return None


def _keep_one(r):
    try:
        if r.get("favorite"):
            return True
        n = count(r.get("title"))
        if not n:
            return True
        from scrapers.finder_rows import total_cost
        ask = total_cost(r)
        if not ask:
            return True
        comp = None
        try:  # the per-piece value the card itself shows, when it has one
            comp = float(str((r.get("comp") or {}).get("ref") or "").replace("$", "").replace(",", ""))
        except Exception:
            comp = None
        if not comp:
            from scrapers import market_value as mv
            comp = mv.value(r.get("title") or "")[0]
        if not comp or comp <= 0:
            return True
        return ask <= n * comp * (1 - MIN_UNDER_PCT / 100.0)
    except Exception:
        return True


def keep_rows(rows):
    try:
        return [r for r in rows if _keep_one(r)]
    except Exception:
        return rows
