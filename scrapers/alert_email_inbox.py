"""Read-only mailbox reader for saved-search alert emails (slice 2 of the alert-email reader).

OFF unless config.yaml has:
  alert_email_inbox: {enabled: true, host: imap.example.com, user: me@example.com,
                      password_env: ALERT_EMAIL_PASSWORD, folder: INBOX, days: 3, max_messages: 50}
The password itself is never in config: password_env names the environment variable that holds it.
Standard library only. It only reads: messages are opened with BODY.PEEK (nothing is marked
read) and nothing is deleted, moved, flagged or sent.
  fetch_alert_listings(config) -> [Listing]   [] when off, unconfigured, or on any error
  store_alert_listings(listings) -> int       saves them the way the other scrapers' results are saved
Emails are parsed by scrapers.alert_email_parser, which also applies the junk filter and the
one freshness rule (never loosened here)."""
import email
import imaplib
import logging
import os
from datetime import datetime, timedelta, timezone
from email import policy

from .base import Listing

log = logging.getLogger(__name__)

_DEFAULT_DAYS = 3
_DEFAULT_MAX = 50


def _settings(config):
    """The alert_email_inbox block if it's switched on and complete, else None."""
    cfg = (config or {}).get("alert_email_inbox") if isinstance(config, dict) else None
    if not isinstance(cfg, dict) or not cfg.get("enabled"):
        return None
    if not (cfg.get("host") and cfg.get("user") and cfg.get("password_env")):
        return None
    return cfg


def _body_of(msg):
    """The HTML part if there is one (it has the links and prices), else the plain text."""
    part = msg.get_body(preferencelist=("html", "plain"))
    if part is None:
        return ""
    try:
        return part.get_content() or ""
    except Exception:
        return ""


def _fetch_messages(cfg, password):
    """[(subject, body, sender)] for unseen mail plus anything from the last few days."""
    days = max(1, int(cfg.get("days") or _DEFAULT_DAYS))
    limit = max(1, int(cfg.get("max_messages") or _DEFAULT_MAX))
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%d-%b-%Y")
    out = []
    conn = imaplib.IMAP4_SSL(cfg["host"], int(cfg.get("port") or 993))
    try:
        conn.login(cfg["user"], password)
        conn.select(cfg.get("folder") or "INBOX", readonly=True)  # read-only: no flag changes
        ids = set()
        for crit in ("UNSEEN", f"SINCE {since}"):
            typ, data = conn.search(None, crit)
            if typ == "OK" and data and data[0]:
                ids.update(data[0].split())
        for mid in sorted(ids, key=int)[-limit:]:
            typ, data = conn.fetch(mid, "(BODY.PEEK[])")
            if typ != "OK" or not data or not isinstance(data[0], tuple):
                continue
            msg = email.message_from_bytes(data[0][1], policy=policy.default)
            out.append((str(msg.get("Subject") or ""), _body_of(msg), str(msg.get("From") or "")))
    finally:
        try:
            conn.logout()
        except Exception:
            pass
    return out


def fetch_alert_listings(config):
    """Listing objects found in recent alert emails. Never raises; [] means nothing to add."""
    cfg = _settings(config)
    if not cfg:
        return []
    password = os.environ.get(str(cfg["password_env"]))
    if not password:
        log.warning("Alert email inbox: password variable is not set; skipping")
        return []
    try:
        from scrapers.alert_email_parser import filter_listings, parse_alert_email
        found = []
        for subject, body, sender in _fetch_messages(cfg, password):
            found += parse_alert_email(subject, body, sender)
        found = filter_listings(found)  # junk filter + freshness rule
        return [Listing(source_name=d["source_name"], title=d["title"], url=d["url"], price=d["price"],
                        description=d.get("description")) for d in found]
    except Exception as e:
        log.warning("Alert email inbox: could not read mail (%s)", type(e).__name__)
        return []


def store_alert_listings(listings):
    """Saves listings with store.mark_seen (same as every scraper). Returns how many were new."""
    from scrapers import store
    new = 0
    for item in listings or []:
        try:
            if store.mark_seen(item) == "new":
                new += 1
        except Exception as e:
            log.warning("Alert email inbox: could not store a listing (%s)", type(e).__name__)
    return new
