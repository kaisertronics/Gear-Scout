"""Prints how many seconds until it's safe to restart the scraper around its
scheduled emails (5 minutes before to 10 minutes after each send), or 0.
Runs inside the gear-scout container (scripts/safe_deploy.sh)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import yaml

BEFORE, AFTER = timedelta(minutes=5), timedelta(minutes=10)


def send_times(cfg: dict, day: datetime) -> list:
    """Today's scheduled sends (main.py): 8:00 best deals + AI briefing, the Facebook
    roundup hour, the scheduled scrapes behind the digests, and on Sundays the 8:30
    weekly report and 9:00 AI weekly notes."""
    at = lambda h, m=0: day.replace(hour=h, minute=m, second=0, microsecond=0)
    try:
        from scrapers.fb_posts_background import settings
        hour = settings(cfg)["roundup_hour"]
    except Exception:
        hour = 15
    times = [at(8), at(hour)]
    # The scheduled scrapes that end in the digest email (schedule.cron, e.g. "0 7,12,17,21 * * *"):
    # the in-progress check in safe_deploy can miss one in its first seconds.
    try:
        minute, hours = str((cfg.get("schedule") or {}).get("cron") or "0 7,12,17,21 * * *").split()[:2]
        times += [at(int(h), int(minute)) for h in hours.split(",") if h.isdigit()]
    except ValueError:
        pass
    if day.weekday() == 6:
        times += [at(8, 30), at(9)]
    return times


def wait_seconds(cfg: dict, now: datetime) -> int:
    wait = 0
    for t in send_times(cfg, now):
        if t - BEFORE <= now < t + AFTER:
            wait = max(wait, int((t + AFTER - now).total_seconds()))
    return wait


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "/app")
    cfg = yaml.safe_load(open("/config/config.yaml")) or {}
    tz = ZoneInfo((cfg.get("schedule") or {}).get("timezone") or "America/Los_Angeles")
    print(wait_seconds(cfg, datetime.now(tz)))
