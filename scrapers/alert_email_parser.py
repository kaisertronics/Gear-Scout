"""Turns the body of a saved-search alert email (Guitar Center, Sweetwater, auction sites,
eBay-style "new listing" mails) into listing dicts shaped like the other scrapers' output.

Pure functions: no mailbox, no network, nothing sent. Standard library only.
  parse_alert_email(subject, body, sender) -> [dict]
  filter_listings(listings)               -> the dicts that pass the shared junk filter and
                                             the freshness rule (never loosened here).
Emails rarely say when an ad was posted, so posted_at is left empty; the freshness rule then
uses when Gear Scout first saw the link."""
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

_PRICE = re.compile(r"(?<![\w.])(?:US\s?)?\$\s?(\d[\d,]*(?:\.\d{1,2})?)")
_OLD_PRICE = re.compile(r"(?:was|list|retail|reg(?:ular)?|msrp|orig(?:inal)?|save|off|from)\W*$", re.I)
_LABEL = re.compile(r"^(?:current|starting|opening|winning|min(?:imum)?|sale|now|buy it now|our|your)?\W*"
                    r"(?:bid|price|offer|estimate|total)?\W*$", re.I)
_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
_CTA = re.compile(r"^(?:view|see|shop|buy|bid|watch|open|get|details?|click|more|learn|check|go)\b.{0,30}$", re.I)
_BAD_LINK = re.compile(r"unsubscribe|optout|opt-out|preferences|privacy|terms|mailto:|manage[-_]?(?:alerts|subscri)|"
                       r"facebook\.com|twitter\.com|instagram\.com|youtube\.com|/help\b|contact[-_]?us|"
                       r"\.(?:png|jpe?g|gif)(?:\?|$)", re.I)
_BAD_TEXT = re.compile(r"unsubscribe|privacy|terms of|view in browser|view (?:this )?email|manage|my account|"
                       r"sign in|log in|all rights reserved|copyright|help center|customer service", re.I)
_SITES = (  # (words in sender / subject / link host, name, is_auction)
    ("guitarcenter", "Guitar Center", False), ("guitar center", "Guitar Center", False),
    ("sweetwater", "Sweetwater", False), ("liveauctioneers", "LiveAuctioneers", True),
    ("proxibid", "Proxibid", True), ("hibid", "HiBid", True), ("municibid", "Municibid", True),
    ("shopgoodwill", "ShopGoodwill", True), ("ebay", "eBay", False), ("reverb", "Reverb", False),
    ("auction", "Auction", True),
)


class _Events(HTMLParser):
    """Flattens HTML into ('a', href, text) and ('t', text) events, in page order."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ev, self._href, self._buf, self._skip = [], None, [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self._skip += 1
        elif tag == "a":
            self._flush()
            self._href = dict(attrs).get("href") or ""
        elif tag in ("br", "p", "div", "tr", "td", "li", "h1", "h2", "h3", "h4", "table"):
            if self._href is None:
                self._flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self._skip = max(0, self._skip - 1)
        elif tag == "a" and self._href is not None:
            text = _clean("".join(self._buf))
            self.ev.append(("a", self._href, text))
            self._href, self._buf = None, []
        elif tag in ("p", "div", "tr", "td", "li", "h1", "h2", "h3", "h4", "table") and self._href is None:
            self._flush()

    def handle_data(self, data):
        if not self._skip:
            self._buf.append(data)

    def _flush(self):
        text = _clean("".join(self._buf))
        self._buf = []
        if text and self._href is None:
            self.ev.append(("t", text))

    def close(self):
        super().close()
        if self._href is None:
            self._flush()


def _clean(s):
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def _events(body):
    body = body or ""
    if re.search(r"<(?:a|p|div|table|br|td)\b", body, re.I):
        p = _Events()
        try:
            p.feed(body)
            p.close()
            return p.ev
        except Exception:
            pass
    ev = []  # plain text: lines, with bare links as anchors
    for line in body.splitlines():
        line = _clean(line)
        if not line:
            continue
        urls = _URL.findall(line)
        rest = _clean(_URL.sub(" ", line)).strip(" <>[]()-:")
        if rest:
            ev.append(("t", rest))
        for u in urls:
            ev.append(("a", u.rstrip(".,;"), u))
    return ev


def _price(text):
    for m in _PRICE.finditer(text or ""):
        if _OLD_PRICE.search(text[max(0, m.start() - 14):m.start()]):
            continue
        return "$" + m.group(1)
    return None


def _is_title(text):
    t = text or ""
    if len(t) < 6 or _URL.fullmatch(t) or _CTA.match(t) or _BAD_TEXT.search(t):
        return False
    return bool(re.search(r"[A-Za-z]{3}", t)) and not re.fullmatch(r"[\s$\d,.\-]+", t)


def _site(subject, sender, host=""):
    hay = f"{sender or ''} {host}".lower()
    for words, name, auc in _SITES:
        if words in hay:
            return name, auc
    for words, name, auc in _SITES:
        if words in (subject or "").lower():
            return name, auc
    m = re.search(r"@([\w.-]+)", sender or "")
    dom = (m.group(1) if m else host or "unknown").lower().split(".")
    return (dom[-2] if len(dom) >= 2 else dom[0]).title(), False


def parse_alert_email(subject, body_html_or_text, sender):
    """Listing dicts (source_name, title, url, price, description, ...) found in the email.
    Entries without a title, a price and an http(s) link are skipped; links are de-duplicated."""
    ev = _events(body_html_or_text)
    out, seen, buf = [], set(), []
    for i, e in enumerate(ev):
        if e[0] == "t":
            buf.append(e[1])
            continue
        _, href, text = e
        href = (href or "").strip()
        if not re.match(r"https?://", href, re.I) or _BAD_LINK.search(href):
            continue
        title, price = None, _price(text)
        if _is_title(text):
            title = text
            if not price:
                for f in ev[i + 1:i + 6]:  # price lines right after the title
                    if f[0] == "a" and _is_title(f[2]):
                        break
                    price = _price(f[1] if f[0] == "t" else f[2])
                    if price:
                        break
        else:
            strip = [re.sub(r"\s*[-,|:]?\s*(?:was\s+)?\$\s?\d[\d,.]*.*$", "", t).strip() for t in buf]
            cands = [t for t in strip if _is_title(t) and not _LABEL.match(t)]
            title = cands[-1] if cands else None
            price = price or next((p for p in map(_price, reversed(buf)) if p), None)
        buf = []
        url = href.split("#")[0]
        if not (title and price and url) or url in seen:
            continue
        seen.add(url)
        name, auction = _site(subject, sender, urlparse(url).netloc)
        out.append({
            "source_name": f"Alert email ({name})", "title": title[:200], "url": url, "price": price,
            "description": "Auction (from alert email)" if auction else "From an alert email",
            "image_url": None, "posted_at": None, "location": None, "seller": None, "shipping": None,
        })
    return out


def filter_listings(listings):
    """Run parsed dicts through the shared junk filter and the one freshness rule.
    Reuses scrapers.home_new_filter and scrapers.freshness; if either can't run, items are kept."""
    from types import SimpleNamespace
    items = list(listings or [])
    try:
        from scrapers.home_new_filter import filter_listings as junk
        objs = [SimpleNamespace(**d) for d in items]
        kept = {o.url for o in junk(objs, "digest")}
        items = [d for d in items if d["url"] in kept]
    except Exception:
        pass
    try:
        from scrapers import freshness
        items = freshness.keep(items)
    except Exception:
        pass
    return items
