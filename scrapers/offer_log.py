"""Offer log: the owner taps a listing card to record an offer they made and the
seller's reply (accepted / countered / declined / no reply). /offers shows which
discounts and sellers actually worked, and the average accepted discount is a
hint on the offer helper. Lives in /data/offers.json (never touches the DB or
config); OFFER_LOG_PATH overrides the file for tests."""
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

PATH = Path(os.environ.get("OFFER_LOG_PATH") or "/data/offers.json")
REPLIES = ("accepted", "countered", "declined", "no_reply")
LABELS = {"accepted": "Accepted", "countered": "Countered", "declined": "Declined", "no_reply": "No reply"}
MIN_FOR_HINT = 3  # accepted offers needed before the helper shows a hint

_cache: dict = {"mtime": None, "path": None, "items": []}


def _num(v) -> Optional[float]:
    try:
        n = float(re.sub(r"[^\d.]", "", str(v if v is not None else "")) or 0)
    except ValueError:
        return None
    return n if n > 0 else None


def load() -> list[dict]:
    try:
        items = json.loads(PATH.read_text())
    except (OSError, ValueError):
        return []
    return [o for o in items if isinstance(o, dict) and o.get("id")] if isinstance(items, list) else []


def _save(items: list[dict]) -> None:
    tmp = Path(str(PATH) + ".tmp")
    tmp.write_text(json.dumps(items, indent=1))
    os.replace(tmp, PATH)


def add(url, title, source, seller, asking, offered, reply, counter=None) -> Optional[dict]:
    """Records one offer. None if the numbers or reply are unusable."""
    asking, offered, counter = _num(asking), _num(offered), _num(counter)
    if reply not in REPLIES or not asking or not offered or offered > asking:
        return None
    if reply == "countered" and not counter:
        return None
    now = datetime.now(timezone.utc).isoformat()
    o = {"id": uuid.uuid4().hex[:8], "at": now,
         # when the reply was logged (additive; old entries lack it): feeds reply-speed chip
         "replied_at": None if reply == "no_reply" else now,
         "url": str(url or "")[:500], "title": re.sub(r"\s+", " ", str(title or "")).strip()[:120],
         "source": str(source or "").split(" — ")[0][:60], "seller": str(seller or "")[:60],
         "asking": asking, "offered": offered, "reply": reply,
         "counter": counter if reply == "countered" else None}
    items = load()
    items.append(o)
    _save(items)
    return o


def remove(oid: str) -> bool:
    items = load()
    kept = [o for o in items if o["id"] != oid]
    if len(kept) == len(items):
        return False
    _save(kept)
    return True


def mark_followed(oid: str) -> bool:
    """Notes that the follow-up for this offer is done (additive followed_at field)."""
    items = load()
    for o in items:
        if o["id"] == oid:
            o["followed_at"] = datetime.now(timezone.utc).isoformat()
            _save(items)
            return True
    return False


def followups(items: Optional[list[dict]] = None, now: Optional[datetime] = None) -> list[dict]:
    """Unanswered offers older than 48 hours with a drafted nudge (draft only, nothing is
    sent). The nudge offers a bit more: about a third of the way to the asking price."""
    items = load() if items is None else items
    now = now or datetime.now(timezone.utc)
    out = []
    for o in items:
        if o.get("reply") != "no_reply" or o.get("followed_at"):
            continue
        try:
            at = datetime.fromisoformat(o["at"])
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            asking, offered = float(o["asking"]), float(o["offered"])
        except (KeyError, ValueError, TypeError):
            continue
        if (now - at).total_seconds() < 48 * 3600:
            continue
        amount = int(round((offered + (asking - offered) / 3) / 5.0)) * 5
        if not offered < amount < asking:
            continue
        title = (o.get("title") or "listing").strip()
        short = title if len(title) <= 50 else title[:47].rstrip() + "..."
        msg = (f"Hi, just following up on the {short}. Still interested — "
               f"I could do ${amount:,} if it's still available. Thanks!")
        out.append({**o, "amount": amount, "message": msg})
    return sorted(out, key=lambda o: o["at"], reverse=True)


def counter_coach(items: Optional[list[dict]] = None, value_fn=None, limit: int = 8) -> list[dict]:
    """For each countered offer, says whether the seller's counter is still under today's
    used value and how much room is left (advice only; nothing is sent). value_fn(title)
    returns the used value or None; failures just skip the entry."""
    items = load() if items is None else items
    out = []
    for o in sorted(items, key=lambda o: o.get("at", ""), reverse=True):
        if o.get("reply") != "countered" or not o.get("counter") or o.get("followed_at"):
            continue
        try:
            used = value_fn(o.get("title") or "") if value_fn else None
            counter, offered = float(o["counter"]), float(o["offered"])
        except Exception:
            continue
        if not used or used <= 0:
            continue
        room = used - counter
        pct = round(room / used * 100)
        mid = int(round((offered + counter) / 2 / 5.0)) * 5
        if room >= 0.1 * used:
            advice = f"Their ${counter:,.0f} is about {pct}% under the ~${used:,.0f} used value. A good price: accept it."
        elif room > 0:
            advice = (f"Their ${counter:,.0f} is only {pct}% under the ~${used:,.0f} used value. "
                      f"Push once more, around ${mid:,}, then accept if they hold.")
        else:
            advice = (f"Their ${counter:,.0f} is at or above the ~${used:,.0f} used value. "
                      f"Pass unless it is in great shape, or try ${mid:,}.")
        out.append({**o, "used": used, "room": room, "advice": advice})
    return out[:limit]


def discount(o: dict) -> float:
    """Percent the offer was under the asking price."""
    return round((o["asking"] - o["offered"]) / o["asking"] * 100, 1)


def counter_discount(o: dict) -> Optional[float]:
    """Percent the seller's counter was under the asking price."""
    c = o.get("counter")
    return round((o["asking"] - c) / o["asking"] * 100, 1) if c else None


def _avg(xs: list) -> Optional[float]:
    return round(sum(xs) / len(xs), 1) if xs else None


def _group(items: list[dict], key: str) -> list[dict]:
    """Per source / seller: offers made, how many were accepted, avg accepted discount."""
    g: dict = {}
    for o in items:
        k = o.get(key) or ""
        if k:
            g.setdefault(k, []).append(o)
    out = [{"name": k, "n": len(v), "accepted": sum(1 for o in v if o["reply"] == "accepted"),
            "avg_accepted": _avg([discount(o) for o in v if o["reply"] == "accepted"])}
           for k, v in g.items()]
    return sorted(out, key=lambda x: (-x["accepted"], -x["n"], x["name"]))


def summary(items: Optional[list[dict]] = None) -> dict:
    items = load() if items is None else items
    acc = [o for o in items if o["reply"] == "accepted"]
    cnt = [o for o in items if o["reply"] == "countered"]
    # accepted/countered/declined by how deep the offer was
    bands = []
    for lo, hi in ((0, 10), (10, 15), (15, 20), (20, 100)):
        b = [o for o in items if lo <= discount(o) < hi]
        bands.append({"label": f"{lo}-{hi}%" if hi < 100 else f"{lo}%+", "n": len(b),
                      "accepted": sum(1 for o in b if o["reply"] == "accepted")})
    return {"n": len(items), "accepted": len(acc), "countered": len(cnt),
            "avg_accepted": _avg([discount(o) for o in acc]),
            "avg_counter": _avg([counter_discount(o) for o in cnt]),
            "bands": bands, "sources": _group(items, "source"), "sellers": _group(items, "seller"),
            "recent": sorted(items, key=lambda o: o["at"], reverse=True)}


def tuned_pct(source: Optional[str]) -> Optional[float]:
    """Average percent-under-asking of ACCEPTED offers for this source, once 5+ offers
    with outcomes exist (falls back to all sources). Clamped 5..30. Never raises."""
    try:
        m = PATH.stat().st_mtime
        if _cache["mtime"] != m or _cache["path"] != str(PATH):
            _cache.update(mtime=m, path=str(PATH), items=load())
        done = [o for o in _cache["items"] if o.get("reply") in ("accepted", "countered", "declined")]
        src = str(source or "").split(" — ")[0].strip()
        mine = [o for o in done if src and o.get("source") == src]
        pool = mine if len(mine) >= 5 else (done if len(done) >= 5 else [])
        acc = [o for o in pool if o["reply"] == "accepted"]
        if len(acc) < 2:
            return None
        avg = sum(discount(o) for o in acc) / len(acc)
        return round(min(30.0, max(5.0, avg)), 1)
    except Exception:
        return None


def hint() -> Optional[str]:
    """One line for the offer helper, once enough accepted offers exist. Never raises."""
    try:
        m = PATH.stat().st_mtime
        if _cache["mtime"] != m or _cache["path"] != str(PATH):
            _cache.update(mtime=m, path=str(PATH), items=load())
        acc = [o for o in _cache["items"] if o["reply"] == "accepted"]
        if len(acc) < MIN_FOR_HINT:
            return None
        return f"your {len(acc)} accepted offers averaged {_avg([discount(o) for o in acc]):g}% under asking"
    except Exception:
        return None


# --- "Did you send this offer?" prompt (item 456) -----------------------------------
# The one-tap offer page (/offer) notes that it was opened; when the owner is back on
# the site a few minutes later we ask once whether the offer was sent. Local only:
# nothing is ever sent anywhere. Lives in offer_opens.json next to offers.json.
OPENS_PATH = Path(os.environ.get("OFFER_OPENS_PATH") or str(PATH.parent / "offer_opens.json"))
ASK_AFTER_SECS = 5 * 60       # give the owner time to actually send it
ASK_WITHIN_SECS = 7 * 86400   # stop asking about opens older than a week


def _opens_load() -> dict:
    try:
        d = json.loads(OPENS_PATH.read_text())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _opens_save(d: dict) -> None:
    tmp = Path(str(OPENS_PATH) + ".tmp")
    tmp.write_text(json.dumps(d, indent=1))
    os.replace(tmp, OPENS_PATH)


def note_open(url, title, source, seller, asking, offered) -> bool:
    """Remembers the offer helper was opened for this ad (first open only)."""
    url = str(url or "").strip()[:500]
    if not url:
        return False
    d = _opens_load()
    if url in d:
        return False
    d[url] = {"at": datetime.now(timezone.utc).isoformat(), "title": re.sub(r"\s+", " ", str(title or "")).strip()[:120],
              "source": str(source or "")[:60], "seller": str(seller or "")[:60],
              "asking": _num(asking), "offered": _num(offered), "state": None}
    if len(d) > 300:  # keep the file small: drop the oldest
        for k in sorted(d, key=lambda k: d[k].get("at", ""))[:len(d) - 300]:
            del d[k]
    _opens_save(d)
    return True


def pending_prompt(now: Optional[datetime] = None) -> Optional[dict]:
    """The newest opened-but-never-answered offer helper ad, or None."""
    now = now or datetime.now(timezone.utc)
    best = None
    for url, o in _opens_load().items():
        if not isinstance(o, dict) or o.get("state"):
            continue
        try:
            at = datetime.fromisoformat(o["at"])
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
        except (KeyError, ValueError, TypeError):
            continue
        age = (now - at).total_seconds()
        if ASK_AFTER_SECS <= age <= ASK_WITHIN_SECS and (best is None or at > best[0]):
            best = (at, url, o)
    if not best:
        return None
    o = best[2]
    return {"url": best[1], "title": o.get("title") or "this ad", "offered": o.get("offered")}


def answer_prompt(url, sent: bool) -> bool:
    """Records the answer once. Yes adds an 'awaiting reply' entry to the offer log
    (only when the numbers are known); No just stops the question."""
    url = str(url or "").strip()[:500]
    d = _opens_load()
    o = d.get(url)
    if not isinstance(o, dict) or o.get("state"):
        return False
    o["state"] = "sent" if sent else "not_sent"
    o["answered_at"] = datetime.now(timezone.utc).isoformat()
    _opens_save(d)
    if sent and o.get("asking") and o.get("offered"):
        add(url, o.get("title"), o.get("source"), o.get("seller"), o["asking"], o["offered"], "no_reply")
    return True
