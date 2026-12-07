"""The "Desks and modules" shelf on Home's Local area (item 367): fresh stored ads for whole
mixing consoles, tape machines and vintage console EQ / preamp modules (Ward Beck, SSL, Neve,
API, Studer, Otari...). Stored data only: no network, nothing sent, nothing changed.

- pick(rows, ...) is pure: it decides what each ad is, adds price per channel and a note against
  the owner's console budget line, and returns at most CAP cards, newest first.
- load(cfg) reads a small, limited set of stored ads, runs them through scrapers/freshness.py
  (never loosened here) and hands them to pick(). Home caches it for 30 minutes.
- The module/parts rule from odd_gear stays: parts of everyday desks (Yamaha PM, Mackie...),
  cases, knobs, cables, plug-ins and 500-series lunchbox modules are never shown.
"""
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

CONSOLE_LINE = 3200   # the owner's console budget; config key console_budget overrides
CAP = 8
WINDOW_DAYS = 14      # only ads first seen this recently are even looked at (freshness.py decides the rest)
MAX_ROWS = 400        # hard limit on the query

KIND_LABEL = {"desk": "Whole console", "tape": "Tape machine", "module": "Vintage module"}

_B = r"(?<![a-z0-9])(?:%s)(?![a-z0-9])"
_STUDIO_MAKER = (r"ward\s?beck|neve|ssl|solid\s+state\s+logic|api|helios|trident|studer|amek|harrison|neotek|"
                 r"calrec|raindirk|sphere|quad\s+eight|mci|tab|telefunken|emi|rca|siemens|rupert\s+neve")
_STUDIO_RX = re.compile(_B % _STUDIO_MAKER, re.I)
_DESK_MAKER = re.compile(_B % (r"ward\s?beck|neve|ssl|api|helios|trident|studer|amek|harrison|neotek|calrec|raindirk|"
                               r"sphere|quad\s+eight|mci|tab|focusrite|trad|tascam|soundcraft|midas|allen\s*(?:&|and)?\s*heath"), re.I)
_DESK_WORD = re.compile(_B % r"consoles?|desk|mixing\s+board|recording\s+board", re.I)
_TAPE = re.compile(_B % (r"reel[\s-]?to[\s-]?reel|tape\s+machine|studer\s+[aj]\s?-?\d{2,3}|ampex\s+\d{3}|otari\s+\w+|"
                         r"mci\s+jh\s?-?\d+|tascam\s+(?:85|80|90|38|58|48)\s?-?\d*\w*"), re.I)
_MODULE_WORD = re.compile(_B % r"modules?|channel\s+strips?|eq|equali[sz]er|pre-?amps?|mic\s+pre|fader|strip", re.I)
_NOT = re.compile(_B % (r"plug-?ins?|software|vst|aax|cases?|flight\s+case|stands?|covers?|manuals?|cables?|knobs?|"
                        r"poster|t-?shirt|toy|miniature|replica|clone|kit|diy|bags?|headphones?|amp(?:lifier)?|"
                        r"speakers?|guitar|bass|pedal|keyboard|synth|wanted|iso|desktop|portico|"
                        r"head\s?stacks?|heads?|preamplifier|parts?|repair|portable|usb|signature|"
                        r"lots?\s+of|tapes|recording\s+tape|camera|camcorder|cassette|8[\s-]?track\s+tape|"
                        r"style|type|inspired|designs?|5211"), re.I)  # "Neve STYLE" clones, Rupert Neve Designs (new gear)
_MULTI_CH_RACK = re.compile(r"(?<![a-z0-9])(?:\d+[\s-]?(?:channels?|ch)|racks?)(?![a-z0-9])", re.I)  # a whole rack of channels is not one module
MIN_PRICE = 300       # under this it is a toy, a tape reel or a stub, not studio gear
_HOBBY_BRAND = re.compile(_B % r"behringer|xenyx|mackie|yamaha|alto|peavey|phonic|samson|pyle|akai", re.I)
_LUNCHBOX = re.compile(r"500\s?-?\s?series|(?<![a-z0-9])500(?![a-z0-9])|lunch\s?box|(?<![a-z0-9])api\s?5\d\d\w?(?![a-z0-9])", re.I)
_REAL_STUDIO_PARTS_OK = re.compile(_B % r"ward\s?beck|neve|ssl|api|helios|trident|studer|amek|harrison|neotek|calrec", re.I)


def kind(l) -> Optional[str]:
    """'desk', 'tape', 'module' or None for one ad (dict with a title). Never raises."""
    try:
        from scrapers import odd_gear
        t = (l.get("title") or "")
        if not t or _NOT.search(t) or odd_gear.is_control_surface(l):
            return None
        p = _price(l.get("price"))
        if p is not None and p < MIN_PRICE:
            return None
        if _HOBBY_BRAND.search(t) and not _STUDIO_RX.search(t):
            return None
        m = _TAPE.search(t)
        if m:  # a bare "reel to reel" ad needs a studio maker's name too (home decks stay out)
            generic = re.match(r"reel|tape\s+machine", m.group(0), re.I)
            return "tape" if (not generic or _STUDIO_RX.search(t)) else None
        if _LUNCHBOX.search(t):
            return None
        parts = odd_gear.is_console_module(l)  # "Pair of Yamaha PM 1000 Modules" and friends
        if _MODULE_WORD.search(t) and _STUDIO_RX.search(t) and not _DESK_WORD.search(t):
            if (parts and not _REAL_STUDIO_PARTS_OK.search(t)) or _MULTI_CH_RACK.search(t):
                return None
            return "module"
        if parts:
            return None
        if odd_gear.is_big_console(l):
            return "desk"
        if _DESK_WORD.search(t) and _DESK_MAKER.search(t):
            return "desk"
    except Exception:
        return None
    return None


def _ts(v) -> Optional[datetime]:
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _price(v) -> Optional[float]:
    try:
        if isinstance(v, str):
            from scrapers.enrich import parse_price
            v = parse_price(v)
        v = float(v) if v else None
    except (TypeError, ValueError):
        return None
    return v if v and v > 0 else None


def _posted(r) -> Optional[datetime]:
    return _ts(r.get("posted_at")) or _ts(r.get("first_seen"))


_LIVE_SOUND = re.compile(_B % r"live|church|foh|stage|vi1|sd11|m32r?", re.I)


def is_live_sound_desk(title) -> bool:
    """True when a title uses live-sound words (live, church, FOH, stage, Vi1, SD11, M32, M32R). Never raises."""
    try:
        return bool(_LIVE_SOUND.search(title or ""))
    except Exception:
        return False


def pick(rows, line=CONSOLE_LINE, cap=CAP, now=None) -> list:
    """Pure. rows: ad dicts (title, url, price, posted_at/first_seen...) that already passed freshness.
    Returns up to `cap` copies, newest first, one per link, each with:
      desk_kind (label), desk_per_channel (text or None), desk_note (plain sentence or None), desk_age (days or None)."""
    from scrapers import price_per_channel
    from scrapers.store import same_ad_key  # one eBay ad found by two searches is one card
    now = now or datetime.now(timezone.utc)
    out, seen = [], set()
    for l in rows or []:
        if not hasattr(l, "get") or not l.get("url") or same_ad_key(l["url"]) in seen:
            continue
        k = kind(l)
        if not k:
            continue
        seen.add(same_ad_key(l["url"]))
        r = dict(l)
        p = _price(l.get("price"))
        pc = price_per_channel.per_channel(p, l.get("title")) if (k == "desk" and p) else None
        r["desk_kind"] = KIND_LABEL[k]
        r["desk_per_channel"] = pc["text"] if pc and pc.get("each") else None
        r["desk_note"] = None
        if k == "desk" and p:
            r["desk_note"] = (f"under your ${line:,.0f} console line" if p <= line
                              else f"${p - line:,.0f} over your ${line:,.0f} console line")
        d = _posted(l)
        r["desk_age"] = max((now - d).days, 0) if d else None
        r["desk_live"] = is_live_sound_desk(l.get("title"))
        r["_sort"] = d or datetime.min.replace(tzinfo=timezone.utc)
        out.append(r)
    out.sort(key=lambda r: r["_sort"], reverse=True)
    out.sort(key=lambda r: r["desk_live"])  # stable: live-sound desks drop below studio ones, nothing hidden
    for r in out:
        r.pop("_sort", None)
    return out[:cap]


_MAKERS = (("Ward Beck", r"ward\s?beck"), ("API", r"api"), ("Neve", r"neve"),
           ("SSL", r"ssl|solid\s+state\s+logic"), ("Helios", r"helios"), ("Trident", r"trident"),
           ("Studer", r"studer"), ("Amek", r"amek"), ("Harrison", r"harrison"),
           ("Neotek", r"neotek"), ("Calrec", r"calrec"))
_MAKER_RX = [(n, re.compile(_B % p, re.I)) for n, p in _MAKERS]


def _maker(title) -> Optional[str]:
    """Studio maker named in a title ('wardbeck' == 'ward beck'), or None."""
    for name, rx in _MAKER_RX:
        if rx.search(title or ""):
            return name
    return None


def module_sets(cards) -> list:
    """Pure. Groups 'Vintage module' cards by studio maker; only makers with 2+ priced module ads.
    Returns [{maker, count, total, unpriced, items:[{title,url,price}]}], most ads first. Never raises."""
    try:
        groups = {}
        for c in cards or []:
            if not hasattr(c, "get") or c.get("desk_kind") != KIND_LABEL["module"]:
                continue
            m = _maker(str(c.get("title") or ""))
            if not m:
                continue
            g = groups.setdefault(m, {"maker": m, "count": 0, "total": 0.0, "unpriced": 0, "items": []})
            g["count"] += 1
            p = _price(c.get("price"))
            if p is None:
                g["unpriced"] += 1
                continue
            g["total"] += p
            g["items"].append({"title": c.get("title"), "url": c.get("url"), "price": p})
        out = [g for g in groups.values() if len(g["items"]) >= 2]
        for g in out:
            g["total"] = round(g["total"], 2)
        out.sort(key=lambda g: g["count"], reverse=True)
        return out
    except Exception:
        return []


PART_MIN = 3          # need at least this many priced module sales for a maker
PART_MAX = 12         # newest this many sales per maker are added up
PART_DAYS = 365       # only module sales saved as sold within this long


def part_out_stats(sold_rows, now=None) -> dict:
    """Pure. sold_rows: (title, price, sold_at) for ads saved as sold.
    -> {maker: {"total": float, "count": int}} from single-module sales (newest PART_MAX per maker,
    one per title) for makers with PART_MIN+ priced sales. Never raises."""
    try:
        now = now or datetime.now(timezone.utc)
        cutoff = now - timedelta(days=PART_DAYS)
        found = {}
        for title, price, sold_at in sold_rows or []:
            d = _ts(sold_at)
            p = _price(price)
            if p is None or (d is not None and d < cutoff):
                continue
            t = str(title or "")
            if kind({"title": t, "price": p}) != "module":
                continue
            if re.search(r"(?<![a-z0-9])(?:pairs?|sets?|lots?|bundle|\d+\s?x|x\s?\d+|\d+\s+(?:modules|channels))(?![a-z0-9])", t, re.I):
                continue  # single modules only
            m = _maker(t)
            if m:
                found.setdefault(m, []).append((d or datetime.min.replace(tzinfo=timezone.utc), p, t.strip().lower()))
        out = {}
        for m, v in found.items():
            v.sort(key=lambda x: x[0], reverse=True)
            seen, picked = set(), []
            for _, p, t in v:
                if t in seen:
                    continue
                seen.add(t)
                picked.append(p)
                if len(picked) >= PART_MAX:
                    break
            if len(picked) >= PART_MIN:
                out[m] = {"total": round(sum(picked), 2), "count": len(picked)}
        return out
    except Exception:
        return {}


def part_out_text(card, stats) -> Optional[str]:
    """Pure. 'Parted out: ~$X from N module sales' for a whole-console card, else None."""
    try:
        if not stats or card.get("desk_kind") != KIND_LABEL["desk"]:
            return None
        s = stats.get(_maker(str(card.get("title") or "")))
        if not s:
            return None
        return "Parted out: ~${:,.0f} from {} module sales".format(s["total"], s["count"])
    except Exception:
        return None


def add_part_out(cards, stats) -> list:
    """Pure. Adds desk_part_out (text or None) to each card copy."""
    out = []
    for c in cards or []:
        c = dict(c)
        c["desk_part_out"] = part_out_text(c, stats)
        out.append(c)
    return out


def price_check_stats(sold_rows, now=None) -> dict:
    """Pure. sold_rows: (title, price, sold_at). -> {maker: {"low","median","high","count"}} from
    single-module sales (one per title, last PART_DAYS days, newest PART_MAX) for makers with
    PART_MIN+ priced sales. Never raises."""
    try:
        now = now or datetime.now(timezone.utc)
        cutoff = now - timedelta(days=PART_DAYS)
        found = {}
        for title, price, sold_at in sold_rows or []:
            d = _ts(sold_at)
            p = _price(price)
            if p is None or (d is not None and d < cutoff):
                continue
            t = str(title or "")
            if kind({"title": t, "price": p}) != "module":
                continue
            if re.search(r"(?<![a-z0-9])(?:pairs?|sets?|lots?|bundle|\d+\s?x|x\s?\d+|\d+\s+(?:modules|channels))(?![a-z0-9])", t, re.I):
                continue
            m = _maker(t)
            if m:
                found.setdefault(m, []).append((d or datetime.min.replace(tzinfo=timezone.utc), p, t.strip().lower()))
        out = {}
        for m, v in found.items():
            v.sort(key=lambda x: x[0], reverse=True)
            seen, picked = set(), []
            for _, p, t in v:
                if t in seen:
                    continue
                seen.add(t)
                picked.append(p)
                if len(picked) >= PART_MAX:
                    break
            if len(picked) >= PART_MIN:
                s = sorted(picked)
                n = len(s)
                med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
                out[m] = {"low": s[0], "median": round(med, 2), "high": s[-1], "count": n}
        return out
    except Exception:
        return {}


def price_check_text(card, stats) -> Optional[str]:
    """Pure. 'Singles sold $150-$600, typically ~$300 (5 sales)' for a Vintage module card, else None."""
    try:
        if not stats or card.get("desk_kind") != KIND_LABEL["module"]:
            return None
        s = stats.get(_maker(str(card.get("title") or "")))
        if not s:
            return None
        return "Singles sold ${:,.0f}–${:,.0f}, typically ~${:,.0f} ({} sales)".format(
            s["low"], s["high"], s["median"], s["count"])
    except Exception:
        return None


def add_price_check(cards, stats) -> list:
    """Pure. Adds desk_price_check (text or None) to each card copy."""
    out = []
    for c in cards or []:
        c = dict(c)
        c["desk_price_check"] = price_check_text(c, stats)
        out.append(c)
    return out


def _sold_rows() -> list:
    from scrapers.store import _conn
    conn = _conn()
    try:
        return [tuple(r) for r in conn.execute(
            "SELECT title, price, sold_at FROM seen WHERE sold = 1 AND sold_at IS NOT NULL "
            "AND price IS NOT NULL AND (title LIKE '%module%' OR title LIKE '%strip%' OR title LIKE '%eq%' "
            "OR title LIKE '%pre%' OR title LIKE '%fader%') ORDER BY sold_at DESC LIMIT 600").fetchall()]
    finally:
        conn.close()


# Cheap SQL pre-filter so the query only touches likely ads (the title rules above decide for real).
_LIKE = ("%console%", "%desk%", "%mixing board%", "%recording board%", "%reel to reel%", "%reel-to-reel%",
         "%tape machine%", "%studer%", "%otari%", "%ampex%", "%ward beck%", "%wardbeck%", "%neve%", "%ssl%",
         "%helios%", "%trident%", "%amek%", "%harrison%", "%neotek%", "%calrec%", "%api %")
_COLS = ("url", "title", "price", "image_url", "source_name", "location", "first_seen", "posted_at",
         "last_seen", "confirmed_live_at", "seller")


def load(cfg=None, now=None) -> list:
    """Reads stored ads (limited, newest first), keeps only those freshness.py allows, returns pick()'s cards."""
    from scrapers import freshness
    from scrapers.store import _conn
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=WINDOW_DAYS)).isoformat()
    where = " OR ".join("title LIKE ?" for _ in _LIKE)
    sql = (f"SELECT {', '.join(_COLS)} FROM seen WHERE first_seen >= ? AND COALESCE(hidden,0)=0 "
           f"AND COALESCE(sold,0)=0 AND COALESCE(pending,0)=0 AND COALESCE(duplicate,0)=0 "
           f"AND url IS NOT NULL AND ({where}) ORDER BY first_seen DESC LIMIT {MAX_ROWS}")
    with _conn() as conn:
        rows = [dict(zip(_COLS, rec)) for rec in conn.execute(sql, (since, *_LIKE))]
    cand = [r for r in rows if kind(r)]
    fresh = freshness.keep(cand)
    try:
        line = float((cfg or {}).get("console_budget") or CONSOLE_LINE)
    except (TypeError, ValueError):
        line = CONSOLE_LINE
    cards = pick(fresh, line=line, now=now)
    try:  # stored sold data only; one small read, and the whole shelf is cached by Home
        if any(c.get("desk_kind") in (KIND_LABEL["desk"], KIND_LABEL["module"]) for c in cards):
            sold = _sold_rows()
            cards = add_part_out(cards, part_out_stats(sold, now=now))
            cards = add_price_check(cards, price_check_stats(sold, now=now))
    except Exception:
        pass
    return cards
