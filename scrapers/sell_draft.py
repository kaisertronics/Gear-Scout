"""Sell-my-gear ad drafts: a copy-ready title, short description and asking price.
Draft text only; nothing is posted or sent. Never invents defects or serials."""
import re


def _round5(v):
    return int(round(float(v) / 5.0)) * 5


def draft(name, used_value=None) -> dict:
    """{'title','body','price'} for an owned item. price is '' when unknown."""
    try:
        name = re.sub(r"\s+", " ", str(name or "")).strip()[:100] or "Studio gear"
        price = ""
        try:
            if used_value and float(used_value) > 0:
                price = str(max(5, _round5(used_value)))
        except (TypeError, ValueError):
            price = ""
        title = f"{name} - great condition, works perfectly"
        body = "\n".join([
            f"{name} in great condition, from my personal studio.",
            "Works fully, as it should. Smoke-free studio.",
            "Ships well packed and insured, or local pickup.",
            "Serial: [add serial if you like]. Offers welcome.",
        ])
        return {"title": title, "body": body, "price": price}
    except Exception:
        return {"title": "", "body": "", "price": ""}


def owned_drafts(items, value_fn) -> list:
    """Drafts for flips-tracker entries still owned (status 'bought')."""
    out = []
    for f in items or []:
        try:
            if f.get("status") != "bought" or not f.get("title"):
                continue
            try:
                uv = value_fn(f["title"])[0]
            except Exception:
                uv = None
            d = draft(f["title"], uv)
            d["name"] = f["title"]
            out.append(d)
        except Exception:
            continue
    return out
