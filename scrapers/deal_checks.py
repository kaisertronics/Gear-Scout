"""
Checks on a deal before it's put in front of you (owner, Oct 31):

  scam_flags   — signs an ad is a scam or a mix-up
  photo_check  — the AI looks at the photo: is it the gear in the title?
  score        — one number to sort deals by (discount, freshness, drop, distance)
  offer        — a suggested offer and message for ads that dropped or sat
                 (a little lower when the seller says they're motivated)
"""
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

logger = logging.getLogger(__name__)

_LOCAL = re.compile(r"facebook|^fb\b|craigslist|offerup|kijiji|nextdoor", re.I)  # FB ads are stored as "FB Marketplace — ..."
_SCAM_TEXT = [
    (re.compile(r"\bbrand new\b.*\b(?:\d+|two|several|multiple) (?:available|units|in stock|left)\b|"
                r"\b(?:\d+|two|several) (?:available|in stock)\b", re.I), "a 'brand new, several available' ad"),
    (re.compile(r"\bship(?:ping)? only\b|\bonly ship\b|\bno local pick ?up\b", re.I), "shipping only"),
    (re.compile(r"\bzelle\b|\bcash ?app\b|\bwestern union\b|\bwire transfer\b|\bgift cards?\b|\bcrypto\b|\bbitcoin\b", re.I),
     "asks for Zelle / Cash App / wire"),
    (re.compile(r"[\w.+-]+@[\w-]+\.\w{2,}|\btext me\b|\bcontact me (?:at|on)\b|\bwhats ?app\b", re.I),
     "wants contact off the site"),
    (re.compile(r"\b(?:out of town|out of the country|overseas|deployed|moving (?:abroad|overseas))\b.{0,80}\b(?:agent|shipper|courier|movers?)\b|"
                r"\b(?:my|an?) (?:agent|shipper|courier) (?:will|to) (?:deliver|pick|come|handle|ship)", re.I),
     "seller is 'away' and sends an agent / shipper"),
    (re.compile(r"\bpay (?:first|upfront|up front) (?:then|and) (?:i|we)(?:'ll| will)? ship\b|"
                r"\bshipping (?:company|agent) (?:will )?(?:pick ?s? ?up|collect)\b|\bpayment first\b", re.I),
     "wants payment before shipping via a 'shipping company'"),
    (re.compile(r"\b(?:ebay|paypal) (?:buyer )?protection\b.{0,60}\b(?:sold|sale|sell|pay)|"
                r"\b(?:sold|sell|pay)\w*\b.{0,40}\b(?:ebay|paypal) (?:buyer )?protection\b|"
                r"\bpaypal\b.{0,30}\bfriends (?:and|&|n) family\b|\bfriends (?:and|&|n) family\b.{0,30}\bpaypal\b|"
                r"\bpaypal\s*(?:ff|f&f|f/f)\b", re.I),
     "wants PayPal Friends & Family / fake 'protection' (no buyer recourse)"),
    (re.compile(r"\b(?:verification|verify|security|confirmation) code\b|\bgoogle voice\b.{0,40}\bcode\b|"
                r"\bcode (?:sent|texted) to (?:you|your)\b", re.I),
     "asks for a verification / Google Voice code"),
    (re.compile(r"\b(?:deposit|down ?payment)\b.{0,20}\bto (?:hold|reserve|secure)\b|\bsend (?:a )?deposit\b", re.I),
     "wants a deposit just to hold it"),
    (re.compile(r"\b(?:over ?pay(?:ment)?|over ?paid|send(?:ing)? (?:extra|more))\b.{0,60}\b(?:refund|difference|back)\b|"
                r"\brefund (?:you )?the (?:difference|extra|balance)\b", re.I),
     "overpay-and-refund trick"),
]


def scam_flags(r: dict, used: Optional[float], unit: float) -> list[str]:
    """Plain-English reasons to distrust an ad (empty = none seen)."""
    text = f"{r.get('title') or ''} {r.get('description') or ''}"
    out = [why for rx, why in _SCAM_TEXT if rx.search(text)]
    local = bool(_LOCAL.search(r.get("source_name") or ""))
    if used and local and unit < used * 0.35:
        out.append(f"a local ad at {round((1 - unit / used) * 100)}% under")
    try:  # the ad text names a different model / calls it a clone (scrapers/spec_mismatch.py)
        from scrapers.spec_mismatch import check as _spec_check
        why = _spec_check(r.get("title"), r.get("description"))
        if why:
            out.append(why)
    except Exception:
        logger.exception("Spec mismatch check failed")
    return out


def photo_reuse(rows: list[dict]) -> dict:
    """{url: reason} for ads whose photo also appears on a different ad
    (another title or place) — stolen photos are a classic scam."""
    by_img: dict = {}
    for r in rows:
        img = (r.get("image_url") or "").split("?")[0]
        if img:
            by_img.setdefault(img, []).append(r)
    out = {}
    for img, rs in by_img.items():
        places = {((x.get("title") or "").lower()[:40], (x.get("location") or "").lower()) for x in rs}
        if len(rs) > 1 and len(places) > 1:
            for x in rs:
                out[x["url"]] = "the same photo is on another ad"
    return out


_PLACEHOLDER = re.compile(r"placeholder|no[-_]?image|noimage|default|blank|coming[-_]?soon|logo|spacer|avatar|\.gif", re.I)
_MAX_SELLERS = 5   # a photo on more ad-owners than this is a stock/catalogue shot


def _img_key(url: Optional[str]) -> str:
    return (url or "").split("?")[0]


def stolen_photos(conn, imgs: set) -> set:
    """Photo addresses (without ?query) from `imgs` that ALSO appear on an ad
    by a different seller (or, when no seller is known, a different source or
    place). Same seller reposting is fine; stock photos shared by many
    sellers and placeholder images are ignored. Uses stored rows only."""
    imgs = {i for i in imgs if i and not _PLACEHOLDER.search(i)}
    if not imgs:
        return set()
    owners: dict = {}
    for img, seller, src, loc in conn.execute(
            "SELECT substr(image_url, 1, CASE WHEN instr(image_url, '?') > 0 THEN instr(image_url, '?') - 1"
            " ELSE length(image_url) END), seller, source_name, location"
            " FROM seen WHERE image_url IS NOT NULL AND duplicate = 0"):
        if img in imgs:
            who = ("s", seller.strip().lower()) if seller and seller.strip() else \
                  ("p", (src or "").lower(), (loc or "").lower())
            owners.setdefault(img, set()).add(who)
    return {img for img, w in owners.items() if 1 < len(w) <= _MAX_SELLERS}


def score(r: dict, pct: int) -> int:
    """Discount first, then a bit for: posted this week (+12) or month (+6),
    a price drop (+8), local pickup within 150 miles (+5); scam signs −40."""
    s = pct
    when = r.get("posted_at") or r.get("first_seen") or ""
    try:
        d = datetime.fromisoformat(when)
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - d
        s += 12 if age < timedelta(days=7) else (6 if age < timedelta(days=30) else 0)
    except (TypeError, ValueError):
        pass
    if r.get("previous_price"):
        s += 8
    if r.get("miles") is not None and r["miles"] <= 150:
        s += 5
    if r.get("flags"):
        s -= 40
    return s


_HAGGLE = re.compile(
    r"\bobo\b|\bor\s+best\s+offer\b|\bbest\s+offer\b|\bmake\s+(?:me\s+)?an?\s+offer\b|\bmake\s+(?:me\s+)?offer\b"
    r"|\bmust\s+sell\b|\bneed\s+to\s+sell\b|\bwilling\s+to\s+negotiate\b|\b(?:price\s+)?negotiable\b"
    r"|\bopen\s+to\s+(?:reasonable\s+)?offers\b", re.I)
_NO_HAGGLE = re.compile(r"\bfirm\b|\bno\s+(?:\w+\s+)?offers?\b|\bno\s+trades?\s+or\s+offers?\b|\bno\s+lowball", re.I)


def haggle(r: dict) -> bool:
    """True when the ad invites offers (OBO, make offer, must sell...) and isn't firm."""
    text = f"{r.get('title') or ''} {r.get('description') or ''}"
    if _NO_HAGGLE.search(text):
        return False
    return bool(_HAGGLE.search(text))


_PROOF = re.compile(r"\btested\b|\bworks\b|\bworking\b|\bdemo\b|\bvideo\b|\bsound\s+clips?\b|\bsound\s*test\b", re.I)
_SERIAL = re.compile(r"\bserial\b|\bs/n\b|\bsn\s*#|\bsn\b\s*[:#]", re.I)


def offer(r: dict, unit: float, used: Optional[float]) -> Optional[dict]:
    """For an ad whose price dropped or that's sat 3+ weeks: a suggested
    offer (about 15% under the asking price) and a short message to copy."""
    when = r.get("posted_at") or r.get("first_seen") or ""
    try:
        d = datetime.fromisoformat(when)
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        weeks = (datetime.now(timezone.utc) - d).days // 7
    except (TypeError, ValueError):
        weeks = 0
    if not unit or unit <= 0:
        return None
    if r.get("previous_price") or weeks >= 3:
        amt = max(25, int(round(unit * 0.85 / 25.0)) * 25)  # ~15% under: a normal opening offer
        why = "the price was just cut" if r.get("previous_price") else f"it's been up {weeks} weeks"
    else:
        amt = max(25, int(round(unit * 0.90 / 25.0)) * 25)  # ~10% under
        why = "a fair opening offer"
    open_to = haggle(r)
    if open_to:
        low = max(25, int(round(unit * 0.80 / 25.0)) * 25)  # ~20% under: the ad invites offers
        if low <= amt:
            amt, why = low, "the ad says it's open to offers"
    try:  # a seller who says why they need it gone: ~5 points deeper, never under 70% of asking
        from scrapers.motivated import reason as motivated_reason
        why_m = motivated_reason(r)
    except Exception:
        why_m = None
    if why_m and not _NO_HAGGLE.search(f"{r.get('title') or ''} {r.get('description') or ''}"):
        deeper = max(25, int(round((amt - unit * 0.05) / 25.0)) * 25)
        floor = max(25, int(round(unit * 0.70 / 25.0)) * 25)
        if max(deeper, floor) < amt:
            amt, why = max(deeper, floor), f"the seller says: {why_m.lower()}"
    try:  # your own logged offers: if they worked deeper than this, open at that depth
        from scrapers.offer_log import tuned_pct
        pct = tuned_pct(r.get("source"))
        if pct:
            tuned = max(25, int(round(unit * (1 - pct / 100) / 25.0)) * 25)
            if tuned < amt and tuned >= unit * 0.70:
                amt, why = tuned, f"offers on {str(r.get('source') or '').split(' — ')[0]} that worked averaged {pct:g}% under asking"
    except Exception:
        pass
    walk = max(25, int(round(unit * 0.95 / 25.0)) * 25)
    if used and used > 0:
        cap = used * 0.6
        walk = min(walk, cap) if cap >= amt else unit
    walk = int(round(max(walk, amt) / 25.0)) * 25
    walk = max(walk, amt)
    title = re.sub(r"\s+", " ", r.get("title") or "it")[:70]
    ask_video = False
    if unit > 800:  # big-ticket: ask for proof it works and the serial number if the ad gives neither
        ad_text = f"{r.get('title') or ''} {r.get('description') or ''}"
        if not _PROOF.search(ad_text) and not _SERIAL.search(ad_text):
            ask_video = True
    extra = " Could you send a short video of it working, plus the serial number?" if ask_video else ""
    msg = (f"Hi! Is the {title} still available? I can pay ${amt:,} and pick up or pay for shipping "
           f"right away.{extra} Thanks!")
    out = {"amount": amt, "why": why, "msg": msg, "walk": walk}
    if ask_video:
        out["ask_video"] = True
    if open_to:
        out["haggle"] = True
    if why_m:
        out["motivated"] = why_m
    try:  # optional: what your own logged offers got accepted at (scrapers/offer_log.py)
        from scrapers.offer_log import hint
        if hint():
            out["hint"] = hint()
    except Exception:
        pass
    return out


def offers_note(r: dict, unit: float, used: Optional[float] = None) -> str:
    """For a push about a Reverb ad that accepts offers: "Offers OK · offer
    ~$850" (the usual opening offer from offer()); empty for anything else."""
    if not r.get("offers_ok"):
        return ""
    o = offer(r, unit, used)
    return "Offers OK" + (f" · offer ~${o['amount']:,}" if o else "")


# ---------------------------------------------------------------- photo check
PHOTO_PROMPT = """You're checking a used pro-audio listing photo for a buyer.
Listing title: {title}
Answer in JSON: {{"matches": "yes" | "no" | "unsure", "stock_photo": true | false, "note": "<12 words, plain English>", "other_gear": "<other studio gear visible besides the listed item, 8 words max, or none>", "condition": "<visible condition problem on the item itself, 10 words max, e.g. missing knob, burn marks, missing rack ears, cracked panel; or none>"}}
"matches" = does the photo show the item in the title (right brand and model, not a different or cheaper item, not a clone sold as the original)?
"stock_photo" = it's a catalogue / manufacturer image, not a photo of the actual unit."""


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS photo_checks (url TEXT PRIMARY KEY, matches TEXT, stock INTEGER, note TEXT, at TEXT)")
    if "extra" not in {row[1] for row in conn.execute("PRAGMA table_info(photo_checks)")}:
        conn.execute("ALTER TABLE photo_checks ADD COLUMN extra TEXT")
    if "cond" not in {row[1] for row in conn.execute("PRAGMA table_info(photo_checks)")}:
        conn.execute("ALTER TABLE photo_checks ADD COLUMN cond TEXT")


def cond_note(answer) -> str:
    """The AI's 'visible condition problem' answer (missing knob, burn marks...),
    or '' when it names none."""
    a = str(answer or "").strip().strip(".").strip()
    if a.lower() in ("", "none", "no", "n/a", "na", "nothing", "null", "no problems", "no issues",
                     "none visible", "not visible", "no visible problems", "no visible issues"):
        return ""
    return a[:80]


def extra_gear(answer) -> str:
    """The AI's 'other gear in the photo' answer, or '' when it names none
    (empty, none, no, n/a...)."""
    a = str(answer or "").strip().strip(".").strip()
    if a.lower() in ("", "none", "no", "n/a", "na", "nothing", "null", "no other gear", "none visible", "not visible"):
        return ""
    return a[:80]


def photo_results(urls: list[str]) -> dict:
    from scrapers.store import _conn
    if not urls:
        return {}
    with _conn() as conn:
        _ensure(conn)
        out = {}
        for i in range(0, len(urls), 500):
            chunk = urls[i:i + 500]
            for u, m, st, note, extra, cond in conn.execute(
                    f"SELECT url, matches, stock, note, extra, cond FROM photo_checks WHERE url IN ({','.join('?' * len(chunk))})", chunk):
                out[u] = {"matches": m, "stock": bool(st), "note": note, "extra": extra_gear(extra), "cond": cond_note(cond)}
    return out


def run_photo_checks(rows: list[dict], cfg: dict, limit: int = 12) -> int:
    """Has the AI look at the photos of deals not checked yet (a few per
    sweep; free Gemini tier). Returns how many were checked."""
    key = ((cfg.get("ai") or {}).get("gemini_api_key") or "").strip()
    if not key or not rows:
        return 0
    from scrapers.assistant import _generate, _photo
    from scrapers.store import _conn
    done = photo_results([r["url"] for r in rows])
    n = 0
    for r in rows:
        if n >= limit:
            break
        if r["url"] in done or not r.get("image_url"):
            continue
        photo = _photo(r.get("image_url"))
        if not photo:
            continue
        try:
            out = json.loads(_generate(key, PHOTO_PROMPT.format(title=r.get("title") or ""), json_mode=True, images=[photo]))
        except Exception as e:
            logger.info("Photo check failed for %s: %s", r["url"], e)
            break  # rate limit or outage: try the rest next sweep
        m = str(out.get("matches") or "unsure").lower()
        with _conn() as conn:
            _ensure(conn)
            conn.execute("INSERT OR REPLACE INTO photo_checks (url, matches, stock, note, at, extra, cond) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (r["url"], m if m in ("yes", "no", "unsure") else "unsure", 1 if out.get("stock_photo") else 0,
                          str(out.get("note") or "")[:120], datetime.now(timezone.utc).isoformat(),
                          extra_gear(out.get("other_gear")), cond_note(out.get("condition"))))
            conn.commit()
        n += 1
    return n
