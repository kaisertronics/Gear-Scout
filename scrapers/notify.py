"""
Phone push notifications via ntfy (https://ntfy.sh) — a free app for iOS and
Android with no account needed: the phone subscribes to a topic name, and
anything published to that topic shows up as a notification. Topic names are
effectively the password (anyone who knows one can read it), so Settings
generates a long random one.
"""
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_SERVER = "https://ntfy.sh"


def push_enabled(cfg: dict) -> bool:
    return bool((cfg.get("notifications") or {}).get("ntfy_topic", "").strip())


def send_push(cfg: dict, title: str, message: str, url: Optional[str] = None,
              tags: Optional[list[str]] = None, image: Optional[str] = None,
              actions: Optional[list] = None, bypass_hold: bool = False) -> bool:
    ncfg = cfg.get("notifications") or {}
    topic = (ncfg.get("ntfy_topic") or "").strip()
    if not topic:
        return False
    if not bypass_hold:
        try:  # overnight, low-priority pushes wait for the 7 AM summary
            from scrapers import push_hold
            if push_hold.in_hold_hours(cfg) and push_hold.is_holdable(title):
                if push_hold.hold(title, message, url):
                    return True
        except Exception:
            pass
    server = (ncfg.get("ntfy_server") or DEFAULT_SERVER).strip().rstrip("/")
    payload = {"topic": topic, "title": title[:250], "message": message[:3500]}
    row_id = None
    try:  # log the push; links into the dashboard get ?gspush=<id> so opens can be matched
        from scrapers import push_log
        dash = (cfg.get("email") or {}).get("dashboard_url")
        ext = bool(url and url.lower().startswith(("http://", "https://")) and not push_log.is_dashboard_url(url, dash))
        row_id = push_log.log_sent(title, url if ext else None)
        if url and row_id and push_log.is_dashboard_url(url, dash):
            url = push_log.tag_url(url, row_id)
        elif ext and row_id and dash and dash.lower().startswith(("http://", "https://")):
            url = dash.rstrip("/") + "/pl/%d" % row_id  # tap opens the ad via the dashboard so the open is seen
    except Exception:
        pass
    if url:
        payload["click"] = url
    if tags:
        payload["tags"] = tags
    if actions:
        payload["actions"] = actions  # tap-buttons, e.g. the one-tap offer page
    if image and image.startswith("http"):
        payload["attach"] = image  # the listing's photo, shown in the notification
    try:
        # JSON publishing (POST to the server root) keeps titles/messages
        # UTF-8 safe — header-based publishing can't carry "—" or emoji.
        resp = requests.post(server, json=payload, timeout=15)
        if resp.status_code >= 300:
            logger.warning("ntfy push failed (HTTP %s): %s", resp.status_code, resp.text[:200])
            _forget(row_id)
            return False
        return True
    except Exception as e:
        logger.warning("ntfy push failed: %s", e)
        _forget(row_id)
        return False


def _forget(row_id) -> None:
    try:  # the push never went out: drop its log row
        from scrapers import push_log
        push_log.forget(row_id)
    except Exception:
        pass
