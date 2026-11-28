"""Keyword-stuffed titles: an ad that names 3+ different Neumann/AKG model numbers
("U47 U48 U67 U87") is padding its title to show up in searches. Show-time only; never raises."""
import re

LABEL = "several models in one title"
THRESHOLD = 3

# Neumann: U47/U48/U64/U67/U87/U89/U47fet, M49/M147/M149, TLM49/103/102/170, KM54/56/84/86/184/185, SM69, CMV3, etc.
_NEU = r"(?:U\s?(?:47|48|64|67|87|89|99)|M\s?(?:49|50|147|149|269)|TLM\s?(?:49|67|102|103|170)|KM\s?(?:54|56|84|86|88|100|183|184|185)|SM\s?69|CMV\s?3|CMV\s?563)"
# AKG: C12, C12A, C24, C28, C34, C37, C61, C451, C451B, C414, D12, D112, D19, C3000, C1000
_AKG = r"(?:C\s?(?:12|24|28|34|37|60|61|451|414|451B|12A|1000|3000|3000B)|D\s?(?:12|19|112|202|224))"
_MODEL = re.compile(r"(?<![A-Za-z0-9])(" + _NEU + "|" + _AKG + r")(?:\s?(?:A|B|EB|XLS|XLII|FET|VR))?(?![0-9])", re.I)


def models(title) -> set:
    """Distinct model numbers named in the title, normalised (e.g. 'U47', 'C414')."""
    try:
        if not isinstance(title, str):
            return set()
        return {re.sub(r"\s+", "", m.group(1)).upper() for m in _MODEL.finditer(title)}
    except Exception:
        return set()


def is_stuffed(title) -> bool:
    return len(models(title)) >= THRESHOLD


def tag(title):
    return LABEL if is_stuffed(title) else None
