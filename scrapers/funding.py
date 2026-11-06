"""Gear-funding step 1: turn the owner's buy list (docs/owner_purchases.md) into
plain items, each with what it currently costs used. Read-only; saves nothing."""
import os
import re

SECTIONS = ("phase 1", "phase 2", "still needed")
_PRICE = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)\s*(k?)", re.I)


def _split_top(text):
    """Split on commas that are not inside parentheses (so '($2,982)' stays whole)."""
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [p.strip() for p in out if p.strip()]


def _price(text):
    m = _PRICE.search(text or "")
    if not m:
        return None
    n = float(m.group(1).replace(",", ""))
    return int(round(n * 1000)) if m.group(2) else int(round(n))


def parse_item(raw):
    """'Fairchild 670 ($2,982)' -> {'name': 'Fairchild 670', 'stated_price': 2982, 'qty': 1}"""
    raw = raw.strip().rstrip(".")
    paren = " ".join(re.findall(r"\(([^)]*)\)", raw))
    name = re.sub(r"\([^)]*\)", "", raw).strip()
    qty = 1
    m = re.match(r"^(\d+)\s*x\s+(.*)$", name, re.I)
    if m:
        qty, name = int(m.group(1)), m.group(2)
    m = re.search(r"\s+x\s*(\d+)$", name, re.I)
    if m:
        qty, name = int(m.group(1)), name[:m.start()]
    # quantities written inside the parentheses, like (x8)
    m = re.search(r"\bx\s*(\d+)\b", paren, re.I)
    if m and qty == 1:
        qty = int(m.group(1))
    name = re.sub(r"\s+", " ", name).strip(" -")
    return {"name": name, "stated_price": _price(paren), "qty": qty}


def parse(path):
    """Read the buy list. Returns {'found': bool, 'groups': [{'title', 'items'}]}."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return {"found": False, "groups": []}
    groups = []
    for line in lines:
        label, sep, rest = line.partition(":")
        if not sep or not label.lower().strip().startswith(SECTIONS):
            continue
        title = re.sub(r"\s*\(.*?\)\s*", " ", label).strip()
        if title.lower() == "still needed":
            title = "Still needed"
        items = [parse_item(p) for p in _split_top(rest)]
        items = [i for i in items if i["name"]]
        if items:
            groups.append({"title": title, "items": items})
    return {"found": bool(groups), "groups": groups}


def with_values(path, value_fn):
    """Same as parse(), plus each item's current used value from value_fn(title)
    (returns (value, n_samples) or None). Never raises."""
    data = parse(path)
    for g in data["groups"]:
        for it in g["items"]:
            used, n = None, 0
            try:
                r = value_fn(it["name"])
                if r and r[0]:
                    used, n = r[0], r[1]
            except Exception:
                pass
            it["used_value"] = used
            it["samples"] = n
    return data


DEFAULT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "owner_purchases.md")
