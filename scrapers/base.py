"""
Base scraper class and shared utilities.
"""
import hashlib
import logging
import re
from functools import lru_cache
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


_GENERIC_SELLERS = {
    "", "facebook", "facebook user", "unknown", "anonymous", "n/a", "na", "none", "null",
    "seller", "private seller", "owner", "member", "user", "guest", "admin", "author",
    "moderator", "top contributor", "rising contributor", "new member",
}


def seller_key(prefix: str, name: Optional[str]) -> Optional[str]:
    """A source-prefixed seller key ('fb:Jane Doe'), or None when the name is
    empty / generic / not plausibly a person or shop name."""
    n = re.sub(r"\s+", " ", (name or "")).strip()
    if not n or len(n) > 60 or n.lower() in _GENERIC_SELLERS or not re.search(r"[A-Za-z0-9]", n):
        return None
    return f"{prefix}:{n}"


def usable_seller(key: Optional[str]) -> bool:
    """True if a stored seller value should be counted (ignores generic names,
    with or without a source prefix)."""
    if not key:
        return False
    k = key.strip()
    bare = k.split(":", 1)[1] if re.match(r"^[a-z]{2,4}:", k) else k
    return bare.strip().lower() not in _GENERIC_SELLERS


@dataclass
class Listing:
    source_name: str
    title: str
    url: str
    price: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    posted_at: Optional[datetime] = None
    listing_id: Optional[str] = None  # unique ID within source
    location: Optional[str] = None  # "City, ST" or a town name, for local-pickup sources
    shipping: Optional[float] = None  # US shipping in USD (0 = free); None = not known / local pickup
    seller: Optional[str] = None      # seller / shop name where the site gives one (Reverb, eBay)
    country: Optional[str] = None     # where it's sold from ("US", "CA", "GB", "JPY"…); None = not known
    offers_ok: Optional[bool] = None  # the listing accepts offers (Reverb's offers_enabled); None = not known
    seller_rep: Optional[str] = None  # "99.8|1200" seller rating % | sales count (eBay, Reverb); None = not known
    cl_region: Optional[str] = None   # Craigslist region search that found it ("US West"...); None = not known

    def __post_init__(self):
        if not self.listing_id:
            # Fallback: hash the URL
            self.listing_id = hashlib.md5(self.url.encode()).hexdigest()[:16]

    @property
    def global_id(self) -> str:
        """Globally unique ID across all sources."""
        return f"{self.source_name}::{self.listing_id}"


@dataclass
class ScrapeResult:
    source_name: str
    source_url: str
    success: bool
    listings: list[Listing] = field(default_factory=list)
    error: Optional[str] = None
    fix_hint: Optional[str] = None  # human-readable fix instructions
    duration_seconds: float = 0.0
    # True only for the specific "site sits behind bot detection, use the
    # manual link instead" case (Guitar Center/Sweetwater/eBay) — this is
    # expected, permanent, and has a working manual link, so the UI shouldn't
    # scare people with red "FAILED" for it the way it does for an actual bug
    # (a real layout change breaking a selector, etc).
    blocked: bool = False


_keyword_pattern_cache: dict[str, re.Pattern] = {}


def _keyword_pattern(kw: str) -> Optional[re.Pattern]:
    kw_clean = kw.strip().lower()
    if not kw_clean:
        return None
    pattern = _keyword_pattern_cache.get(kw_clean)
    if pattern is None:
        # Allow an optional trailing "s" so plurals of the keyword's last word
        # still match (e.g. "studio monitor" -> "studio monitors").
        pattern = re.compile(r'\b' + re.escape(kw_clean) + r's?\b')
        _keyword_pattern_cache[kw_clean] = pattern
    return pattern


_combined_cache: dict[tuple, Optional[re.Pattern]] = {}


_last_combined: tuple = (None, -1, None)


def _combined_pattern(keywords: list[str]) -> Optional[re.Pattern]:
    # Callers pass the same list object for every listing in a run; building
    # the cache key from 1,000+ terms per call was the actual bottleneck.
    global _last_combined
    ref, length, pattern = _last_combined
    if keywords is ref and len(keywords) == length:
        return pattern
    key = tuple(str(k) for k in keywords)
    if key not in _combined_cache:
        parts = sorted({re.escape(k.strip().lower()) for k in key if k.strip()}, key=len, reverse=True)
        if len(_combined_cache) > 32:
            _combined_cache.clear()
        _combined_cache[key] = re.compile(r"\b(?:" + "|".join(parts) + r")s?\b") if parts else None
    _last_combined = (keywords, len(keywords), _combined_cache[key])
    return _combined_cache[key]


# Common misspellings of brand names in listing titles. Misspelled listings
# are a classic source of deals — few buyers' searches find them — so titles
# are matched as if spelled correctly. Only unambiguous misspellings; "sure"
# counts as Shure only right before a Shure model.
_BRAND_FIXES = [(re.compile(p), r) for p, r in (
    (r"\b(?:nueman+|neuman|nuemann|neumman|nuemen|newmann)\b", "neumann"),
    (r"\b(?:senheiser|sennhieser|senhiser|senheisser|sennheisser|sennhiser|sennheizer)\b", "sennheiser"),
    (r"\bsure(?=[\s-]*(?:sm\d|beta\b|ksm\d|55\b|520\b|pga\d))", "shure"),
    (r"\bshur(?=[\s-]*(?:sm\d|beta\b|ksm\d|55\b|520\b|pga\d))", "shure"),
    (r"\b(?:telefunkin|telafunken|telefunkon|telefonken)\b", "telefunken"),
    (r"\b(?:beyer dynamic|beyerdinamic|beyerdynamik|bayerdynamic|beyerdynamics)\b", "beyerdynamic"),
    (r"\b(?:electrovoice|electro voice|electrovoise)\b", "electro-voice"),
    (r"\b(?:schoepps|shoeps|schopes|schoeppes)\b", "schoeps"),
    (r"\b(?:pultech|pulltec|pulltech)\b", "pultec"),
    (r"\b(?:teletronics|teletronix|teletronic)\b", "teletronix"),
    (r"\b(?:behringher|beringer|behringner|bheringer)\b", "behringer"),
    (r"\b(?:focusright|focus rite)\b", "focusrite"),
    (r"\b(?:tascom|tasscam)\b", "tascam"),
    (r"\b(?:soundcraf|sound craft)\b", "soundcraft"),
    (r"\b(?:presounus|pre sonus|presonous)\b", "presonus"),
    (r"\b(?:gefel|gefelle|geffell)\b", "gefell"),
    (r"\b(?:royar|royer labs)\b", "royer"),
    (r"\b(?:universal audios|univeral audio|universial audio)\b", "universal audio"),
    (r"\b(?:empractical|emperical|empiracal|imperical) labs?\b", "empirical labs"),
    (r"\b(?:akg's|a\.k\.g\.?)(?=\s)", "akg"),
    (r"\bu\.r\.e\.i\.?", "urei"),
    (r"\b(?:vangaurd|vangard|vanguad|vangurd)\b", "vanguard"),
    (r"\b(?:pelluso|peluzo|peleuso|pelusso)\b", "peluso"),
    (r"\baudio scape\b", "audioscape"),
)]


def fix_brand_spelling(text_lower: str) -> str:
    # Titles repeat endlessly across lists and searches, so short ones are remembered.
    return _fix_spelling_cached(text_lower) if len(text_lower) < 300 else _fix_spelling(text_lower)


def _fix_spelling(text_lower: str) -> str:
    for pattern, right in _BRAND_FIXES:
        text_lower = pattern.sub(right, text_lower)
    return text_lower


_fix_spelling_cached = lru_cache(maxsize=250_000)(_fix_spelling)


# Your Wanted list's own matchers (set by learning.keywords_with_learned):
# a scrape keeps a listing when the keyword list OR the Wanted list matches,
# so model variants the plain phrase misses ("Lexicon 960L" for the term
# "lexicon 960", "Avalon VT-737sp" for "Avalon 737") are never thrown away.
# Only for the scrape keyword list itself (a ScrapeKeywords) — never for
# other word lists like exclude words.
WANTED_MATCHERS: list = []


class LooseTerm(list):
    """A one-term live search whose trailing generic word ("dachman
    microphone") is only for the site's search box: the title has to name the
    brand and model, but needn't say "microphone" ("Dachman DA87", "Neumann
    U87 Ai"). Used by Mic Focus."""


_GENERIC_TAIL = {"microphone", "microphones"}


class ScrapeKeywords(list):
    """The scrape keyword list (keywords_with_learned): keyword_match also
    accepts anything your Wanted list matches."""


def keyword_match(text: str, keywords: list[str]) -> bool:
    """Return True if any keyword is found in text as a whole word/phrase
    (case-insensitive). Word-boundary matching keeps short keywords like "mic"
    or "rme" from matching fragments inside unrelated words (e.g. "Samick",
    "Performer") the way plain substring matching would."""
    text_lower = fix_brand_spelling(text.lower())
    if len(keywords) > 1:
        # One combined pattern instead of a loop over every keyword — with
        # 1,000+ search terms the loop made pages like Settings take seconds.
        # Same rule per keyword (whole word/phrase, optional plural "s").
        combined = _combined_pattern(keywords)
        if combined and combined.search(text_lower):
            return True
        return isinstance(keywords, ScrapeKeywords) and any(m(text_lower) for m in WANTED_MATCHERS)
    for kw in keywords:
        pattern = _keyword_pattern(str(kw))
        if pattern and pattern.search(text_lower):
            return True

    # A single term means a live search, where the site's own search already
    # did the real matching and normalizes spacing/hyphens and model suffixes
    # ("KM 184", "KM-184" and "KM184NI" all count as "km184" on Reverb). Only
    # model-number-style terms (letters + digits) get this looser match —
    # plain words like "eq" or "mic" keep strict word matching.
    if len(keywords) == 1:
        # Multi-word searches ("sony c38") need every word, in any order —
        # like the sites' own search boxes — not the exact phrase, so
        # "Sony C-38B" and "C38B mic by Sony" both match.
        words = [w for w in re.split(r'\s+', keywords[0].strip()) if re.search(r'[a-z0-9]', w, re.I)]
        if (isinstance(keywords, LooseTerm) and len(words) > 1 and words[-1].lower() in _GENERIC_TAIL
                and any(re.fullmatch(r"[a-z]{4,}", w, re.I) for w in words[:-1])):
            words = words[:-1]  # only for a brand search; "47 microphone" / "c12 microphone" stay strict
        if words and all(_word_matches(w, text_lower) for w in words):
            return True
        from scrapers.cable_family import title_matches  # "Hosa DTP-802" also finds "HOSA 6 ft DB25 to 8 TRS cables"
        if title_matches(keywords[0], text):
            return True
    return False


def _word_matches(word: str, text_lower: str) -> bool:
    model = _model_pattern(word)
    if model:
        return bool(model.search(text_lower))
    digits = word.strip().lower()
    if digits.isdigit() and len(digits) >= 3:
        # Bare model numbers also take letter suffixes: 512 -> 512c,
        # 1176 -> 1176LN — but not a longer number (1073 != 10730).
        return bool(re.search(r'(?<![a-z0-9])' + digits + r'[a-z]*(?![a-z0-9])', text_lower))
    pattern = _keyword_pattern(word)
    return bool(pattern and pattern.search(text_lower))


_model_pattern_cache: dict[str, Optional[re.Pattern]] = {}


def _model_pattern(term: str) -> Optional[re.Pattern]:
    """For a model-number search (letters + digits, e.g. "c38", "u87",
    "la2a"): also match that model's lettered variants and spacing, so "c38"
    finds "C38A", "C38B", "C-38B" and "C 38 A" — but not a different model
    number like "C380". Returns None for anything that isn't model-style."""
    compact = re.sub(r'[^a-z0-9]', '', term.lower())
    if compact in _model_pattern_cache:
        return _model_pattern_cache[compact]
    pattern = None
    if re.search(r'[a-z]', compact) and re.search(r'\d', compact):
        runs = re.findall(r'[a-z]+|\d+', compact)
        body = r'[\s\-_./]?'.join(re.escape(r) for r in runs)
        pattern = re.compile(r'(?<![a-z0-9])' + body + r'[a-z]*(?![a-z0-9])')
    _model_pattern_cache[compact] = pattern
    return pattern


def clean_price(raw: str) -> Optional[str]:
    """Normalize price strings."""
    if not raw:
        return None
    raw = raw.strip()
    if not any(c.isdigit() for c in raw):
        return None
    return raw


def truncate(text: str, length: int = 200) -> str:
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:length] + "..." if len(text) > length else text
