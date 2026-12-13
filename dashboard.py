#!/usr/bin/env python3
"""
Gear Scout dashboard — a small status page + source manager that runs
alongside the scraper. Shares the same /data volume (SQLite DB, last-run
status, Facebook session) and /config volume (config.yaml) as the scout
service, so it always reflects the real current state.

Run with: python3 dashboard.py  (inside the container — see docker-compose.yml)
"""
import json
from typing import Optional

from scrapers.comps import believable, best_comp, similar_index
import logging
import os
import re
from collections import OrderedDict
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
from concurrent.futures import Future, TimeoutError as FutureTimeout
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, copy_current_request_context, g, has_request_context, jsonify, redirect, render_template as _flask_render_template, request, send_from_directory, session, url_for
from flask_sock import Sock
from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).parent))
from scrapers import stall_watch
from scrapers.dispatch import dispatch_scrape
from scrapers.facebook_marketplace_regions import FACEBOOK_MARKETPLACE_REGIONS
from scrapers.store import (
    all_priced_rows,
    count_hidden,
    set_hidden,
    unhide_all,
    count_mismatched,
    favorite_listings,
    purge_all,
    purge_mismatched,
    recent_listings,
    search_listings,
    set_favorite,
    set_tags,
    stats as db_stats,
)

app = Flask(__name__)

# Pages that list ads. Every one of them is cleaned at show time by the shared browse rule
# (scrapers/freshness.py: no sold/pending ads, none their site stopped showing); add
# ?stale=1 to a link to see everything. Pages about your own purchases, offers and
# settings are left alone on purpose.
_AD_PAGES = frozenset((
    "home.html", "index.html", "feed.html", "feed_all.html", "deals.html", "outboard.html", "hunt.html", "telex.html",
    "mics.html", "meetup.html", "wanted.html", "sellers.html", "search.html", "starred_new.html",
    "second_chance.html", "favorites.html", "lowest.html", "fb_posts.html", "overseas.html",
    "sweetwater.html", "model.html", "_lazy_cards.html", "sources.html"))


_OWN_SORT_ROW = frozenset(("deals.html",))  # draws its own Sort row (same ?sort=lowest)


# The page data (not the HTML) from each ad page's last normal render, so ?sort=lowest can
# re-order a copy of it at show time instead of rebuilding the whole page cold.
_ctx_cache: "OrderedDict[tuple, tuple]" = OrderedDict()  # key -> (time, template name, data)
_CTX_TTL = 1200    # seconds a sorted page may reuse that data (the show-time freshness filter still runs)
_CTX_MAX = 60


def _ctx_key():
    try:
        return (request.path, tuple(sorted((k, v) for k, v in request.args.items(multi=True) if k != "sort")))
    except RuntimeError:
        return None


def _ctx_remember(name, ctx):
    key = _ctx_key()
    if key is None or request.method != "GET" or getattr(g, "_ctx_from_cache", False):
        return
    _ctx_cache[key] = (time.time(), name, ctx)
    _ctx_cache.move_to_end(key)
    while len(_ctx_cache) > _CTX_MAX:
        _ctx_cache.popitem(last=False)


# Pages whose ads get a live "still for sale?" check just before they are drawn
# (scrapers/live_check.py): Home, Browse all, Deals, Mics, Starred-new, Search, Favorites.
_LIVE_PAGES = frozenset(("home.html", "index.html", "deals.html", "mics.html", "starred_new.html",
                         "search.html", "favorites.html"))
LIVE_BUDGET = 4.0   # seconds a page view may wait for those checks
LIVE_CAP = 120      # ads checked per page view


def _bust_built_pages():
    """A check that finished after its page was drawn found a sold ad: forget the built
    copies so the next view is drawn without it (the data behind the pages is untouched)."""
    _html_ttl_cache.clear()
    _forget_meetup_bands()


def _forget_meetup_bands():
    """The Meet-up page keeps its unsorted bands 10 minutes; a hide / Gone / sold finding drops them."""
    try:
        from scrapers import meetup_bands
        meetup_bands.clear_cache()
    except Exception:
        pass


def _drop_sold_now(ctx):
    from scrapers import freshness, live_check
    gone = live_check.screen(freshness.context_urls(ctx), budget=LIVE_BUDGET, cap=LIVE_CAP,
                             on_late=_bust_built_pages)
    return freshness.filter_context(ctx, {u: "sold or ended" for u in gone}) if gone else ctx


def _post_time(l: dict) -> str:
    """When the ad went up as a sortable UTC string: the seller's post time if known, else first seen."""
    for field in ("posted_at", "first_seen"):
        try:
            d = datetime.fromisoformat(l.get(field) or "")
        except (TypeError, ValueError):
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).isoformat()
    return ""


def _newest_first(ctx, key):
    items = ctx.get(key)
    if not items or not isinstance(items, list):
        return ctx
    ctx = dict(ctx)
    ctx[key] = sorted(items, key=_post_time, reverse=True)
    return ctx


_fresh_cache = [0.0, ("", "")]


def _fresh_line() -> str:
    """"Newest ad found 2 min ago · 1,460 new in the last hour", from the database (counted at most every 30 s)."""
    from scrapers.store import _conn
    now = datetime.now(timezone.utc)
    if time.time() - _fresh_cache[0] < 30 and _fresh_cache[1][0]:
        newest, n = _fresh_cache[1][1]
        return _fresh_text(now, newest, n)
    cut = (now - timedelta(hours=1)).isoformat()
    with _conn() as conn:
        newest, n = conn.execute("SELECT MAX(first_seen), SUM(first_seen >= ?) FROM seen WHERE first_seen >= ?",
                                 (cut, (now - timedelta(hours=24)).isoformat())).fetchone()
    _fresh_cache[:] = [time.time(), ("x", (newest, n))]
    return _fresh_text(now, newest, n)


def _fresh_text(now, newest, n) -> str:
    if not newest:
        return "No new ads found in the last day"
    mins = max(0, int((now - datetime.fromisoformat(newest).astimezone(timezone.utc)).total_seconds() // 60))
    return f"Newest ad found {mins} min ago · {int(n or 0):,} new in the last hour"


def render_template(name, /, **ctx):  # positional-only: a page value called "name" must not clash
    """flask.render_template plus the shared show-time freshness filter for ad pages."""
    if name in _AD_PAGES and not name.startswith("_") and request:
        try:
            _ctx_remember(name, ctx)
        except Exception:
            logging.exception("Page data remember failed")
    if name in _AD_PAGES and not (request and request.args.get("stale") == "1"):
        try:
            from scrapers import freshness
            bad = freshness.browse_stale_urls(freshness.context_urls(ctx))
            if bad:
                ctx = freshness.filter_context(ctx, bad)
        except Exception:
            logging.exception("Browse freshness filter failed")
    if name in _LIVE_PAGES and request and request.args.get("stale") != "1":
        try:
            ctx = _drop_sold_now(ctx)
        except Exception:
            logging.exception("Show-time liveness check failed")
    if name in ("home.html", "index.html") and request:
        try:
            ctx = _newest_first(ctx, "new" if name == "home.html" else "new_items")
            ctx["fresh_line"] = _fresh_line()
        except Exception:
            logging.exception("Newest-first ordering failed")
    if name in _AD_PAGES and not name.startswith("_") and request:
        ctx.setdefault("sort_control", name not in _OWN_SORT_ROW and name != "sources.html")  # Sources lists sites, not ads
        if _sort_is_lowest():
            try:
                ctx = sort_lowest(ctx)
            except Exception:
                logging.exception("Lowest-price sort failed")
    return _flask_render_template(name, **ctx)

@app.before_request
def _note_push_open():
    """A phone push link carries ?gspush=<id>: remember that push was opened (once)."""
    try:
        pid = request.args.get("gspush")
        if pid and request.method == "GET" and not request.headers.get("X-GearScout-Test"):
            from scrapers import push_log
            push_log.mark_opened(pid)
    except Exception:
        pass
    return None


@app.before_request
def _sorted_from_saved_data():
    """?sort=lowest: if this page was just built the usual way, re-sort a copy of that data
    right now instead of rebuilding the page. Nothing cached is changed. No saved data
    (first visit, or older than _CTX_TTL): the page builds normally and saves its data."""
    if request.method != "GET" or not _sort_is_lowest() or request.args.get("nocache"):
        return None
    key = _ctx_key()
    ent = _ctx_cache.get(key) if key else None
    if not ent and key and key[0] == "/":  # the front page is the Mics page when Mic Focus is on (warm-up saves it as /mics)
        try:
            if (load_config_raw().get("mic_focus") or {}).get("enabled"):
                ent = _ctx_cache.get(("/mics", key[1]))
        except Exception:
            ent = None
    if not ent or time.time() - ent[0] > _CTX_TTL:
        return None
    g._ctx_from_cache = True
    return render_template(ent[1], **ent[2])


# A fresh secret each container start is fine — it just invalidates existing
# login sessions on restart, which simply means logging in again.
app.secret_key = os.environ.get("DASHBOARD_SECRET_KEY") or secrets.token_hex(32)


app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400  # static files cached a day (links carry a version)

# Gear Flip (its own tab at /gearflip): a self-contained module in gearflip/.
from gearflip.web import bp as _gearflip_bp  # noqa: E402
app.register_blueprint(_gearflip_bp)

# Listing cards for collapsed sections ("Show all", "No comp yet"…) aren't
# sent with the page; they're kept here briefly and fetched when opened.
_lazy_lists: "OrderedDict[str, list]" = OrderedDict()


LAZY_DIR = Path("/data/lazy")


def lazy_token(items: list) -> str:
    """A collapsed "Show more" list, fetched when you open it. The token is
    named after what's in the list, so re-rendering the same list (the
    background warm-up does it every few minutes) reuses it instead of
    pushing older ones out; lists are also saved to disk so they survive a
    restart. Kept 2 days."""
    import hashlib
    import pickle
    sig = "|".join(f"{l.get('global_id') or l.get('url')}:{(l.get('comp') or {}).get('pct')}" for l in items)
    token = hashlib.sha1(sig.encode()).hexdigest()[:20]
    if token in _lazy_lists:
        _lazy_lists.move_to_end(token)
        return token
    _lazy_lists[token] = items
    while len(_lazy_lists) > 3000:
        _lazy_lists.popitem(last=False)
    try:
        LAZY_DIR.mkdir(exist_ok=True)
        path = LAZY_DIR / f"{token}.pkl"
        if not path.exists():
            path.write_bytes(pickle.dumps(items))
            if secrets.randbelow(50) == 0:  # now and then, clear out old lists
                cutoff = time.time() - 2 * 86400
                for old in LAZY_DIR.glob("*.pkl"):
                    if old.stat().st_mtime < cutoff:
                        old.unlink(missing_ok=True)
    except Exception:
        logging.exception("Couldn't save a Show-more list")
    return token


@app.route("/lazy/<token>")
def lazy_cards(token):
    items = _lazy_lists.get(token)
    if items is None and re.fullmatch(r"[0-9a-f]{20}", token):
        import pickle
        try:
            items = pickle.loads((LAZY_DIR / f"{token}.pkl").read_bytes())
            _lazy_lists[token] = items
        except Exception:
            items = None
    if items is None:
        return '<p class="muted">This list has changed since the page loaded — reload the page to see the latest.</p>'
    return render_template("_lazy_cards.html", items=items)


def _last_searches() -> dict:
    """When each kind of scrape/search last finished and what it found —
    shown under every Scrape / Search button."""
    out = {}

    def read(path):
        try:
            return json.loads(path.read_text()), path.stat().st_mtime
        except Exception:
            return None, None
    st, at = read(MANUAL_SCRAPE_STATUS_PATH)
    if st and st.get("state") in ("done", "failed"):
        out["manual"] = {"ago": _ago(at), "new": st.get("new_count"), "failed": st.get("state") == "failed"}
    st, at = read(Path("/data/last_refresh.json"))
    if st:
        out["auto"] = {"ago": _ago(st.get("finished") or at), "new": st.get("new_count")}
    st, at = read(TELEX_STATUS_PATH)
    if st and st.get("state") in ("done", "failed"):
        out["telex"] = {"ago": _ago(at), "new": st.get("new"), "found": st.get("found"),
                        "all": st.get("fast_only"), "terms": st.get("total")}
    for kind, path, count in (("live", LIVE_SEARCH_STATUS_PATH, "matched_count"),
                              ("lowest", LOWEST_STATUS_PATH, "found"), ("fbposts", FBPOSTS_STATUS_PATH, "found")):
        st, at = read(path)
        if st and st.get("state") in ("done", "failed"):
            out[kind] = {"ago": _ago(at), "query": st.get("query"), "found": st.get(count),
                         "failed": st.get("state") == "failed"}
    return out


@app.context_processor
def _lazy_context():
    try:
        css_v = int(Path(app.static_folder, "style.css").stat().st_mtime)
    except OSError:
        css_v = 0
    try:
        ai_on = bool(((load_config_raw().get("ai") or {}).get("gemini_api_key") or "").strip())
    except Exception:
        ai_on = False
    from scrapers.telex import search_links
    return {"lazy_token": lazy_token, "css_version": css_v, "ai_enabled": ai_on, "search_links": search_links,
            "last_searches": _last_searches}


_last_use = {"at": 0.0}


# How long Home and Mics took the last time they were opened (memory only, never saved).
_render_times = {}


@app.before_request
def _start_render_timer():
    request._gs_t0 = time.perf_counter()
    if not request.path.startswith("/vnc"):  # the login viewer stays open on purpose
        stall_watch.begin(request.path)


@app.teardown_request
def _end_stall_watch(exc=None):
    stall_watch.end()


@app.after_request
def _record_render_time(resp):
    t0 = getattr(request, "_gs_t0", None)
    if t0 is not None and resp.status_code == 200 and request.path in ("/", "/mics"):
        _render_times[request.path] = (time.perf_counter() - t0, time.time())
    if t0 is not None and time.perf_counter() - t0 > 5 and not request.headers.get("X-Warm") \
            and not request.path.startswith("/vnc"):
        logging.warning("Slow page: %s took %.1f s", request.path, time.perf_counter() - t0)
    return resp


@app.after_request
def _note_owner_activity(resp):
    """Remembers when you last opened a page (not background checks or
    polling), so updates wait instead of restarting Gear Scout while you're
    using it (scripts/safe_deploy.sh reads /data/last_user_request)."""
    # The health check loads /login every 5 minutes with curl: that isn't you, and it
    # was refusing about half of all deploys. Only a real browser's page view counts.
    if (resp.mimetype == "text/html" and not request.headers.get("X-GearScout-Test")
            and not request.headers.get("X-Warm") and request.endpoint != "login"
            and "Mozilla" in (request.headers.get("User-Agent") or "") and time.time() - _last_use["at"] > 20):
        _last_use["at"] = time.time()
        try:
            Path("/data/last_user_request").touch()
        except OSError:
            pass
    return resp


@app.after_request
def _no_stale_pages(resp):
    """Pages always come fresh (phones, especially iPhones, otherwise
    show a saved copy and new changes seem missing). Static files and
    images keep their own caching."""
    if resp.mimetype == "text/html" and "Cache-Control" not in resp.headers:
        resp.headers["Cache-Control"] = "no-store, max-age=0"
    return resp


@app.after_request
def _compress(resp):
    """Gzip pages, JSON, CSS and JS — listing pages shrink about 10x, which
    is most of the load time over the internet / on a phone."""
    import gzip
    if (resp.status_code != 200 or resp.direct_passthrough or "gzip" not in request.headers.get("Accept-Encoding", "")
            or resp.headers.get("Content-Encoding")):
        return resp
    ctype = resp.headers.get("Content-Type", "")
    if not ctype.startswith(("text/", "application/json", "application/javascript", "image/svg")):
        return resp
    data = resp.get_data()
    if len(data) < 1024:
        return resp
    resp.set_data(gzip.compress(data, compresslevel=5))
    resp.headers["Content-Encoding"] = "gzip"
    resp.headers["Content-Length"] = str(len(resp.get_data()))
    resp.headers["Vary"] = "Accept-Encoding"
    return resp
sock = Sock(app)

NOVNC_STATIC_DIR = "/usr/share/novnc"
VNC_TCP_PORT = 5900  # the x11vnc server started by facebook_login_service.py

CONFIG_PATH = Path("/config/config.yaml")
RUN_STATUS_PATH = Path("/data/last_run.json")
FB_SESSION_PATH = Path("/data/fb_session.json")
FB_LOGIN_STATUS_PATH = Path("/data/fb_login_status.json")
FB_LOGIN_SIGNAL_PATH = Path("/data/.fb_login_signal")
LIVE_SEARCH_STATUS_PATH = Path("/data/live_search_status.json")
MANUAL_SCRAPE_STATUS_PATH = Path("/data/manual_scrape_status.json")

_fb_login_process = None  # the running facebook_login_service.py subprocess, if any
_live_search_thread = None  # the running live-search background thread, if any
_manual_scrape_thread = None  # the running manual-scrape background thread, if any

yaml_rt = YAML()
yaml_rt.preserve_quotes = True
yaml_rt.width = 100
yaml_rt.indent(mapping=2, sequence=4, offset=2)

SOURCE_TYPES = ["html", "rss", "craigslist", "craigslist_region", "facebook", "facebook_marketplace_region",
                "shopgoodwill", "hibid", "kijiji", "offerup", "shopify", "long_mcquade", "facebook_posts", "reddit"]


_config_cache: dict = {"stamp": None, "data": None}
_config_cache_lock = threading.Lock()


def load_config_raw():
    """Parsed config.yaml, shared and READ-ONLY. Parsing the (now 1,000+
    line) file takes up to ~0.7s and a page load needed it several times, so
    it's parsed once and reused until the file changes on disk. Copying it
    per caller isn't an option (deepcopy of these YAML objects took ~5s) —
    anything that edits and saves must use load_config_for_edit()."""
    st = os.stat(CONFIG_PATH)
    stamp = (st.st_mtime_ns, st.st_size)
    with _config_cache_lock:
        if _config_cache["stamp"] != stamp:
            with open(CONFIG_PATH) as f:
                data = yaml_rt.load(f)
            if not isinstance(data, dict) and _config_cache["data"] is not None:
                return _config_cache["data"]  # caught mid-save: keep the last good copy, re-read next time
            _config_cache["data"] = data
            _config_cache["stamp"] = stamp
        return _config_cache["data"]


def load_config_for_edit():
    """A fresh, private parse of config.yaml, safe to modify and save."""
    with open(CONFIG_PATH) as f:
        return yaml_rt.load(f)


def save_config_raw(data):
    # Written to a temporary file and swapped in at once: writing in place
    # left config.yaml empty or half-written for a moment, and a page or the
    # scraper reading it then got nothing (a Telex removal crashed the
    # deals-for-you box on Oct 22).
    tmp = f"{CONFIG_PATH}.saving"
    with open(tmp, "w") as f:
        yaml_rt.dump(data, f)
    try:
        shutil.copymode(CONFIG_PATH, tmp)
    except OSError:
        pass
    os.replace(tmp, CONFIG_PATH)


def load_run_status():
    if RUN_STATUS_PATH.exists():
        try:
            return json.loads(RUN_STATUS_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None


def next_run_time(cfg: dict) -> str | None:
    """Best-effort next scheduled run time, for display only."""
    try:
        from apscheduler.triggers.cron import CronTrigger
        import zoneinfo

        sched = cfg.get("schedule", {})
        minute, hour, day, month, dow = sched.get("cron", "0 7 * * *").split()
        tz_name = sched.get("timezone", "UTC")
        trigger = CronTrigger(
            minute=minute, hour=hour, day=day, month=month, day_of_week=dow,
            timezone=tz_name,
        )
        now = datetime.now(zoneinfo.ZoneInfo(tz_name))
        nxt = trigger.get_next_fire_time(None, now)
        return nxt.strftime("%a %b %d, %I:%M %p %Z") if nxt else None
    except Exception:
        return None


def fb_session_status() -> dict:
    if not FB_SESSION_PATH.exists():
        return {"present": False}
    try:
        mtime = datetime.fromtimestamp(FB_SESSION_PATH.stat().st_mtime, tz=timezone.utc)
        age_days = (datetime.now(timezone.utc) - mtime).days
        return {"present": True, "saved_at": mtime.isoformat(), "age_days": age_days}
    except OSError:
        return {"present": False}


LIVE_SEARCH_STALL = 20 * 60  # a "running" search that hasn't reported in this long is not running


def _load_live_search_status() -> dict:
    if LIVE_SEARCH_STATUS_PATH.exists():
        try:
            st = json.loads(LIVE_SEARCH_STATUS_PATH.read_text())
            if (st.get("state") == "running" and time.time() - LIVE_SEARCH_STATUS_PATH.stat().st_mtime > LIVE_SEARCH_STALL
                    and (_live_search_thread is None or not _live_search_thread.is_alive())):
                # Left over from before a restart or a crash: it would block deploys and the Search page forever.
                st = {"state": "failed", "query": st.get("query"), "reason": "The search was interrupted."}
                _write_live_search_status(st)
            return st
        except (json.JSONDecodeError, OSError):
            pass
    return {"state": "idle"}


def _write_live_search_status(status: dict):
    try:
        LIVE_SEARCH_STATUS_PATH.write_text(json.dumps(status))
    except OSError:
        pass


def _run_live_search_job(query: str):
    from scrapers.live_search import run_live_search
    started = time.time()

    def on_progress(done, total, current_source):
        _write_live_search_status({
            "state": "running", "started": started,
            "query": query,
            "done": done,
            "total": total,
            "current_source": current_source,
        })

    try:
        from scrapers.learning import record_search
        record_search(query)
    except Exception:
        logging.exception("Couldn't record search")
    try:
        cfg = load_config_raw()
        results = run_live_search(query, cfg, on_progress=on_progress)
        _write_live_search_status({
            "state": "done",
            "query": query,
            "matched_count": sum(len(r.listings) for r in results),
            "sources_ok": sum(1 for r in results if r.success),
            "sources_total": len(results),
        })
    except Exception as e:
        logging.exception("Live search failed")
        _write_live_search_status({"state": "failed", "query": query, "reason": str(e)})


def _load_manual_scrape_status() -> dict:
    if MANUAL_SCRAPE_STATUS_PATH.exists():
        try:
            return json.loads(MANUAL_SCRAPE_STATUS_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return {"state": "idle"}


def _write_manual_scrape_status(status: dict):
    try:
        MANUAL_SCRAPE_STATUS_PATH.write_text(json.dumps(status))
    except OSError:
        pass


def _run_manual_scrape_job():
    """"Scrape now" runs as its own lower-priority process (nice 10), not
    inside the web server: it uses several CPUs for minutes, and in the same
    process it starved the pages (the site hung). This thread just waits for
    it; the process writes the progress file itself."""
    import subprocess
    try:
        proc = subprocess.run(["nice", "-n", "10", sys.executable, "-m", "scrapers.manual_scrape"],
                              cwd=str(Path(__file__).parent), timeout=3600)
        if proc.returncode != 0 and _load_manual_scrape_status().get("state") == "running":
            _write_manual_scrape_status({"state": "failed", "reason": f"scrape process exited ({proc.returncode})"})
    except Exception as e:
        logging.exception("Manual scrape failed")
        _write_manual_scrape_status({"state": "failed", "reason": str(e)})


@app.before_request
def require_login():
    # Disabled at the user's explicit request (after being told this leaves
    # the dashboard's config editor and Facebook-login browser trigger open
    # to anyone with the URL, including the public ngrok tunnel). The /login
    # route and template are left intact — delete this early return to
    # re-enable the gate.
    return None
    if request.endpoint in ("login", "static", "push_link"):
        return None
    if not session.get("authenticated"):
        return redirect(url_for("login", next=request.full_path.rstrip("?")))
    return None


@app.route("/pl/<int:row_id>")
def push_link(row_id):
    """Phone push tap: note the push was opened, then go to the ad link kept server-side
    for that push (never a URL from the request). Unknown or non-http link: home page."""
    from scrapers import push_log
    link = push_log.link_for(row_id)
    if not link:
        return redirect("/")
    push_log.mark_opened(row_id)
    return redirect(link, 302)


def _ensure_login_password():
    """Gear Scout's sign-in used to share the email app password, so making
    a new app password for email changed your sign-in (and the sign-in page,
    reachable through the phone link, guarded your Gmail credential). Now
    the sign-in has its own password, kept only as a hash: the first time,
    it's set to the password you sign in with today, so nothing changes."""
    try:
        cfg = load_config_raw()
        if (cfg.get("login") or {}).get("password_hash"):
            return
        current = str((cfg.get("email") or {}).get("password") or "")
        if not current:
            return
        from werkzeug.security import generate_password_hash
        cfg["login"] = {"password_hash": generate_password_hash(current)}
        save_config_raw(cfg)
        logging.info("Gear Scout sign-in now has its own password (kept as a hash)")
    except Exception:
        logging.exception("Couldn't set up the separate sign-in password")


_ensure_login_password()


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        cfg = load_config_raw()
        email_cfg = cfg.get("email", {})
        real_email = str(email_cfg.get("from", ""))
        real_password = str(email_cfg.get("password", ""))
        given_email = request.form.get("email", "")
        given_password = request.form.get("password", "")
        email_ok = bool(real_email) and secrets.compare_digest(given_email.strip().lower(), real_email.strip().lower())
        login_hash = (cfg.get("login") or {}).get("password_hash")
        if login_hash:
            from werkzeug.security import check_password_hash
            password_ok = check_password_hash(login_hash, given_password)
        else:  # before Gear Scout had its own sign-in password
            password_ok = bool(real_password) and secrets.compare_digest(given_password, real_password)
        if email_ok and password_ok:
            session["authenticated"] = True
            return redirect(request.args.get("next") or url_for("feed"))
        error = "Wrong email or password."
    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/sw.js")
def service_worker():
    # Served from the site root (not /static) so its scope covers every page.
    js = "self.addEventListener('fetch', () => {});"
    return app.response_class(js, mimetype="application/javascript",
                              headers={"Cache-Control": "no-cache"})


@app.context_processor
def _inject_mic_focus():
    try:
        return {"mic_focus_on": bool((load_config_raw().get("mic_focus") or {}).get("enabled"))}
    except Exception:
        return {"mic_focus_on": False}


@app.context_processor
def _distance_filter_context():
    try:
        home_zip = str(load_config_raw().get("home_zip") or "")
    except Exception:
        home_zip = ""
    return {"home_zip_set": bool(home_zip), "within_value": request.args.get("within", ""),
            "deals_only": request.args.get("deals") == "1",
            "worth_only": request.args.get("worth") == "1"}


_price_index_cache: dict = {"at": 0.0, "index": None}


def _price_index() -> dict:
    """Typical prices from local history — rebuilt at most every 5 minutes
    (it reads every priced listing and takes a couple of seconds)."""
    from scrapers.comps import price_index
    forced = _price_index_cache["at"] == 0  # the cache warmer asks for a fresh one
    _price_index_cache["at"] = time.time()
    return price_index(force=forced)


def auction_countdown(description, now=None) -> Optional[dict]:
    """Countdown for an auction description ("... ends YYYY-MM-DD HH:MM", Pacific)."""
    m = re.search(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", description or "")
    if not m:
        return None
    try:
        from zoneinfo import ZoneInfo
        end = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/Los_Angeles"))
    except ValueError:
        return None
    ts = int(end.timestamp())
    secs = ts - int(now if now is not None else time.time())
    if secs <= 0:
        return {"label": "ended", "urgent": False, "ts": ts}
    mins = secs // 60
    if mins < 60:
        label = f"{max(mins, 1)} min left"
    elif mins < 24 * 60:
        label = f"{mins // 60}h {mins % 60:02d}m left"
    else:
        d = mins // 1440
        label = f"{d} day{'s' if d != 1 else ''} left"
    return {"label": label, "urgent": mins < 60, "ts": ts}


def _collision_ok(title, description=None) -> bool:
    """Display-time twin of the ingest check: hides records/non-gear that were
    stored before the guard existed. Never deletes rows; fails open."""
    try:
        from scrapers.collision_guard import collision_ok
        return collision_ok(title, description)
    except Exception:
        return True


def _wrong_brand_only(terms, title, favorite=False) -> bool:
    """Display-time check: the ad matched only through a model number but names another maker. Fails open."""
    try:
        from scrapers.brand_model_guard import wrong_brand_only
        return wrong_brand_only(terms, title, favorite)
    except Exception:
        return False


def _cable_wanted(l: dict) -> bool:
    """Matches a cable / connector term on the Telex List: a cable is what was asked for, not an accessory."""
    from scrapers.wanted import is_cable_term
    return any(is_cable_term(t) for t in l.get("wanted") or [])


def _telex_names(l: dict) -> bool:
    """True when any Telex List term matched this ad, so it is what the owner asked for."""
    if not l.get("wanted"):
        return False
    try:
        from scrapers.odd_gear import wanted_by_main_gear
        title = (l.get("title") or "").lower()
        literal = any(str(t).strip().lower() in title for t in l.get("wanted") or [] if str(t).strip())
        # A literal match that sits only inside a side phrase ("SSL Drivers") doesn't count.
        return wanted_by_main_gear(l) if literal else True
    except Exception:
        return True


_DECORATE_TTL = 300.0
_DECORATE_MAX = 30000
_decorate_cache: dict = {}
_sold_photo_started: list = []   # empty until the first (background) sold-photo scan after a restart
_decorate_cache_on = True  # tests switch it off to compare output


def _dcache(kind: str, key, compute, copy_dict: bool = False):
    """Briefly remembers a show-time result that depends only on the ad's own
    text/price (key holds every input, so a changed title/price misses).
    Dicts are handed out as fresh copies because callers edit them."""
    if not _decorate_cache_on:
        return compute()
    k = (kind, key)
    now = time.time()
    hit = _decorate_cache.get(k)
    if hit is not None and now - hit[0] < _DECORATE_TTL:
        val = hit[1]
    else:
        val = compute()
        if len(_decorate_cache) >= _DECORATE_MAX:
            _decorate_cache.clear()
        _decorate_cache[k] = (now, dict(val) if copy_dict and val is not None else val)
    return dict(val) if copy_dict and val is not None else val


_seller_counts_cache: dict = {"at": 0.0, "data": {}}
SELLER_COUNTS_TTL = 300  # item 329: Home calls _decorate ~19 times a render; the 90-day count query ran each time


def _seller_counts_compute(now) -> dict:
    counts = {}
    try:
        from scrapers.store import _conn
        _c = _conn()
        try:
            _cut = (now - timedelta(days=90)).isoformat()
            for _src, _sel, _n in _c.execute(
                    "SELECT source_name, seller, COUNT(*) FROM seen WHERE seller IS NOT NULL "
                    "AND hidden = 0 AND duplicate = 0 AND first_seen >= ? GROUP BY source_name, seller", (_cut,)):
                counts[(_src, _sel)] = _n
        finally:
            _c.close()
    except Exception:
        logging.exception("Couldn't load seller counts")
    return counts


def _seller_counts_cached(now) -> dict:
    """Ads per seller (per site, 90 days), remembered for 5 minutes (a display-only
    count, 'seller has N other ads'). Not remembered when the query failed."""
    c = _seller_counts_cache
    if c["data"] and time.time() - c["at"] < SELLER_COUNTS_TTL:
        return c["data"]
    # Item 467: never run the 90-day query on the page thread. Show the last counts (or
    # none on the very first render) while one background thread refreshes them.
    _seller_counts_refresh_start()
    return c["data"]


_seller_counts_busy = [False]
_seller_counts_lock = threading.Lock()


def _seller_counts_refresh_blocking():
    try:
        data = _seller_counts_compute(datetime.now(timezone.utc))
        if data:
            _seller_counts_cache["at"], _seller_counts_cache["data"] = time.time(), data
    finally:
        _seller_counts_busy[0] = False


def _seller_counts_refresh_start():
    with _seller_counts_lock:
        if _seller_counts_busy[0]:
            return
        _seller_counts_busy[0] = True
    threading.Thread(target=_seller_counts_refresh_blocking, name="seller-counts", daemon=True).start()


def _decorate(listings: list[dict]) -> list[dict]:
    """Drops listings matching the user's exclude words and adds display
    flags: needs_repair, typical price / deal, and 'was' price after a drop."""
    from scrapers.enrich import title_says_sold
    from scrapers.enrich import (build_price_index, exclude_match, is_accessory_only, is_not_audio,
                                 needs_repair, price_context)

    from scrapers.geo import distance_miles

    cfg = load_config_raw()
    exclude_words = cfg.get("exclude_words") or []
    hide_acc = cfg.get("hide_accessories", True)
    from scrapers.enrich import item_form, wants_pedals
    # Search shows what you asked for; everywhere else pedals are left out
    # unless one of your terms asks for them.
    hide_pedals = request.endpoint not in ("search",) and not wants_pedals(cfg)
    home_zip = str(cfg.get("home_zip") or "")
    try:
        within = int(request.args.get("within") or 0)
    except ValueError:
        within = 0
    deals_only = request.args.get("deals") == "1"
    worth_only = request.args.get("worth") == "1"
    index = _price_index()
    from scrapers.market import load_market
    market = load_market()
    try:
        from scrapers.learning import FAST_SALE_DAYS, sale_stats_nowait
        sales = sale_stats_nowait()  # {} on a cold start (built in the background), never waits
    except Exception:
        logging.exception("Couldn't load sale stats")
        sales, FAST_SALE_DAYS = {}, 0
    from scrapers.enrich import model_key, parse_price
    now = datetime.now(timezone.utc)
    from scrapers import price_band as _pb
    _band = _pb.band() if request.endpoint in ("index", "mics_page") else None  # Home and Mics only
    try:  # models hidden 3+ times and never starred (Home only; display only)
        from scrapers import model_hide_dim as _mhd
        _hide_keys = _mhd.keys() if request.endpoint == "index" else frozenset()
    except Exception:
        _mhd, _hide_keys = None, frozenset()
    try:  # item 540: Reverb/eBay lookalikes of hidden ads get dimmed (display only; cached 5 min)
        from scrapers import hide_lookalike as _hl
        _hl_data = _hl.sets() if request.endpoint in ("index", "mics_page", "deals") else ((), ())
    except Exception:
        _hl, _hl_data = None, ((), ())
    # How many ads each seller has (per site) in the last 90 days: one query.
    seller_counts = _seller_counts_cached(now)
    try:
        from scrapers import hidden_sellers as _hs
        hidden_sel = _hs.hidden_set()  # display filter only; empty (free) when none hidden
    except Exception:
        logging.exception("Couldn't load hidden sellers")
        _hs, hidden_sel = None, frozenset()
    # Price comparisons depend on the price index and market tables, so a
    # remembered one is dropped as soon as either is rebuilt.
    _ref = _decorate_cache.get(("ref", 0))
    if _ref is None or _ref[1][0] is not index or _ref[1][1] is not market:
        for _k in [k for k in list(_decorate_cache) if k[0] == "ctx"]:  # list(): other threads add entries meanwhile
            _decorate_cache.pop(_k, None)
        _decorate_cache[("ref", 0)] = (time.time(), (index, market))
    _ew = "\x00".join(str(w) for w in exclude_words)
    out = []
    from scrapers.store import same_ad_key as _same_ad_key
    _ad_seen = set()  # one eBay ad found by two search terms shows once
    for l in listings:
        if hidden_sel and not l.get("favorite") and _hs.is_hidden(l, hidden_sel):  # starred ads are never dropped (599)
            continue
        _ak = _same_ad_key(l.get("url")) if str(l.get("url") or "").lower().find("ebay.") >= 0 else None
        if _ak:
            if _ak in _ad_seen:
                continue
            _ad_seen.add(_ak)
        if (_dcache("excl", (l.get("title"), _ew), lambda: exclude_match(l.get("title"), exclude_words))
                or is_not_audio(l.get("title")) or title_says_sold(l.get("title"))
                or (hide_acc and is_accessory_only(l.get("title")) and not _cable_wanted(l))
                or (hide_pedals and item_form(l.get("title")) == "pedal")
                or not _collision_ok(l.get("title"), l.get("description"))):
            continue
        # Learned from listings that sold: how fast this model goes, and at what price.
        from scrapers.enrich import is_bundle as _bundle_title
        sale = None if _bundle_title(l.get("title")) else sales.get(model_key(l.get("title")) or "")
        l["sale"] = ({"fast": sale["days"] <= FAST_SALE_DAYS, "days": round(sale["days"], 1),
                      "price": f"${sale['price']:,.0f}", "n": sale["n"]} if sale else None)
        # Days on market: a listing that has sat for weeks usually has a
        # seller open to an offer.
        try:
            from scrapers.base import usable_seller
            l["seller_other"] = (max(0, seller_counts.get((l.get("source_name"), l.get("seller")), 0) - 1)
                                 if usable_seller(l.get("seller")) else 0)
        except Exception:
            l["seller_other"] = 0
        try:
            from scrapers.new_cheaper import load_table as _nc_table, new_cheaper as _new_cheaper
            l["new_cheaper"] = _new_cheaper(l.get("title"), parse_price(l.get("price")), _nc_table())
        except Exception:
            l["new_cheaper"] = None
        l["stale"] = None
        try:
            since = datetime.fromisoformat(l.get("posted_at") or l.get("first_seen"))
            if since.tzinfo is None:
                since = since.replace(tzinfo=timezone.utc)
            days = (now - since).days
            value = parse_price(l.get("price"))
            if days >= 21 and value and not l.get("sold"):
                l["stale"] = {"days": days, "offer": f"${max(5, round(value * 0.85 / 5) * 5):,}"}
        except (TypeError, ValueError):
            pass
        _tk = (l.get("title"), l.get("description"))  # motivated/closeout read only title + description
        try:
            from scrapers.motivated import reason as motivated_reason
            l["motivated"] = _dcache("mot", _tk, lambda: motivated_reason(l))
        except Exception:
            l["motivated"] = None
        try:
            from scrapers.closeout import label as closeout_label
            l["closeout"] = _dcache("clo", _tk, lambda: closeout_label(l))
        except Exception:
            l["closeout"] = None
        l["age_days"] = _age_days(l)
        l["age_known"] = bool(l.get("posted_at"))
        l["needs_repair"] = _dcache("rep", (l.get("title"), l.get("description")),
                                    lambda: needs_repair(l.get("title"), l.get("description")))
        l["price_ctx"] = _dcache("ctx", (l.get("title"), l.get("price"), l.get("description")),
                                 lambda: price_context(l.get("title"), l.get("price"), index, market,
                                                       description=l.get("description")), copy_dict=True)
        try:
            from scrapers.clone_tag import looks_like_clone
            if looks_like_clone(l.get("title")):
                l["price_ctx"] = None  # a clone/kit isn't worth the real brand's used value
        except Exception:
            pass
        # A current auction bid isn't a sale price, so it's never a "deal".
        l["is_auction"] = (l.get("description") or "").startswith("Auction")
        l["auction_left"] = auction_countdown(l.get("description")) if l["is_auction"] else None
        # Auction from a followed seller ending within a day: badge on the card.
        l["watched_auction"] = None
        _al = l["auction_left"]
        if _al and _al["label"] != "ended" and _al["ts"] - time.time() < 24 * 3600:
            try:
                if l.get("seller") and l.get("source_name") and _seller_watched(l["source_name"], l["seller"]):
                    l["watched_auction"] = _al
            except Exception:
                pass
        if (l.get("sold") or l.get("pending") or l["is_auction"]) and l["price_ctx"]:
            l["price_ctx"]["deal"] = False
            l["price_ctx"]["worth"] = False  # a current bid isn't a price
        l["bundle"] = None
        if not (l.get("sold") or l["is_auction"]):
            from scrapers.bundle_breakdown import breakdown
            l["bundle"] = breakdown(l.get("title"), l.get("description"), parse_price(l.get("price")))
        l["lot"] = None
        if not (l.get("sold") or l["is_auction"] or l["bundle"]):
            from scrapers.lot_splitter import lot_chip
            l["lot"] = lot_chip(l.get("title"), l.get("description"), parse_price(l.get("price")))
        l["resale"] = None
        if l["price_ctx"] and l["price_ctx"].get("deal"):
            from scrapers.resale_profit import estimate as resale_estimate
            l["resale"] = resale_estimate(l.get("title"), l.get("description"), parse_price(l.get("price")))
        l["ship_warn"] = None
        try:
            if not (l.get("sold") or l["is_auction"]):
                from scrapers.shipping_check import check as ship_check, label as ship_label
                _sp, _ss = parse_price(l.get("price")), l.get("shipping")
                if _sp and isinstance(_ss, (int, float)) and _ss > 0:
                    from scrapers import market_value as _mv
                    from scrapers.enrich import is_bundle as _is_bundle
                    _uv = None if _is_bundle(l.get("title")) else _mv.value(l.get("title"), l.get("description"))[0]
                    from scrapers.shipping_check import used_for_total
                    _uv = used_for_total(l.get("title"), l.get("description"), _sp, _uv)  # pair ad: compare pair with pair
                    l["ship_warn"] = ship_label(ship_check(_sp, _ss, _uv))
        except Exception:
            l["ship_warn"] = None
        l["no_acc"] = None
        if not l.get("sold"):
            from scrapers.accessory_check import check as accessory_check
            l["no_acc"] = accessory_check(l.get("title"), l.get("description"))
        try:
            from scrapers.mic_extras import check as mic_extras_check
            l["mic_case"] = None if l.get("sold") else mic_extras_check(l.get("title"), l.get("description"), l.get("category"))
        except Exception:
            l["mic_case"] = None
        l["mic_alone"] = None
        try:
            if not (l.get("sold") or l.get("pending") or l["is_auction"]):
                from scrapers.mic_kit_split import mic_alone as _mic_alone
                l["mic_alone"] = _mic_alone(l.get("title"), l.get("description"), parse_price(l.get("price")), l.get("category"))
        except Exception:
            l["mic_alone"] = None
        l["serial_note"] = None
        try:
            if not l.get("sold"):
                from scrapers.serial_check import check as serial_check
                l["serial_note"] = serial_check(l.get("title"), l.get("description"))
        except Exception:
            l["serial_note"] = None
        from scrapers.condition_grade import grade as condition_grade
        l["cond_grade"] = _dcache("grd", _tk, lambda: condition_grade(l.get("title"), l.get("description")))
        from scrapers.condition_grade import missing_parts as _missing_parts
        l["missing_parts"] = _missing_parts(l.get("title")) and l["cond_grade"] != "For parts / repair"
        try:
            from scrapers.stuffed_title import tag as _stuffed350
            l["stuffed_title"] = _stuffed350(l.get("title"))
        except Exception:
            l["stuffed_title"] = None
        try:
            from scrapers.service_record import service_record as _service_record
            l["serviced"] = None if l.get("sold") else _dcache(
                "svc", _tk, lambda: _service_record(l.get("title"), l.get("description")))
        except Exception:
            l["serviced"] = None
        l["distance"] = distance_miles(home_zip, l.get("location")) if home_zip else None
        # Listings with no known distance (shipped-item sites, older rows)
        # stay visible — the radius only filters what can be measured.
        if within and l["distance"] is not None and l["distance"] > within:
            continue
        l["is_deal"] = bool(l["price_ctx"] and l["price_ctx"].get("deal"))
        if deals_only and not l["is_deal"]:
            continue
        # Display only: dim (never hide) cards priced far outside what you star.
        # Starred ads, deals, Best deals (50%+ under used) and Telex deals stay bright.
        _m = l.get("mic") or {}
        l["price_dim"] = bool(
            _band and not l.get("favorite") and not l["is_deal"] and not l.get("deal")
            and not ((_m.get("pct") or 0) >= 50) and not ((l.get("comp") or {}).get("pct", 0) >= 50)
            and _pb.is_outside(parse_price(l.get("price")), _band))
        # Same look for a model hidden 3+ times and never starred (even from a liked maker).
        l["hide_dim"] = bool(_hide_keys and _mhd.is_dim(l, _hide_keys))
        if l["hide_dim"]:
            l["price_dim"] = True
        l["lookalike_dim"] = bool(_hl and _hl_data[0] and _hl.is_lookalike(l, _hl_data))
        # "Worth it only": 10%+ under B-stock value (or a solid used value for
        # vintage gear); listings without a comp yet are left out.
        if worth_only and not (l["price_ctx"] or {}).get("worth"):
            continue
        out.append(l)
    _attach_sparklines(out)
    try:  # "lowest ask we've seen for this model" (stored asks only, one lookup per card)
        from scrapers import ask_floor
        ask_floor.attach(out)
    except Exception:
        pass
    try:  # serial read from the photo (cache only; the scout reads in the background)
        from scrapers import serial_plate
        _sn = serial_plate.notes(out)
        for l in out:
            if not l.get("serial_note") and l.get("url") in _sn:
                l["serial_note"] = _sn[l["url"]]
    except Exception:
        pass
    try:  # same serial in a different seller's stored ad (stored data only)
        from scrapers import serial_repeat
        _sr = serial_repeat.notes(out)
        for l in out:
            l["serial_repeat"] = _sr.get(l.get("url"))
    except Exception:
        pass
    try:  # Reverb ad whose photo is an ad we saw SOLD (stored data only)
        from scrapers import sold_photo
        from scrapers.store import _conn as _sp_conn
        if not _sold_photo_started:
            # First use after a restart: the scan runs while the DB is busy with other start-up
            # scans, so run it in the background (no "sold before" mark on this one render).
            _sold_photo_started.append(1)
            _sp_rows = [dict(r) for r in out]

            def _sp_first():
                try:
                    with _sp_conn() as _spc2:
                        sold_photo.sold_photo_match(_spc2, _sp_rows)
                except Exception:
                    pass
            threading.Thread(target=_sp_first, name="sold-photo-first", daemon=True).start()
            _sp = {}
        else:
            with _sp_conn() as _spc:
                _sp = sold_photo.sold_photo_match(_spc, out)
        for l in out:
            l["sold_before"] = _sp.get(l.get("url"))
    except Exception:
        pass
    return out


def _attach_sparklines(listings: list[dict]) -> None:
    """Adds l["spark"] (tiny SVG price-history line) to listings with 2+
    recorded prices. One database query for the whole page."""
    try:
        from scrapers.store import price_history_for
        history = price_history_for([l.get("global_id") for l in listings])
    except Exception:
        logging.exception("Couldn't load price history")
        return
    w, h, pad = 80, 20, 3
    for l in listings:
        pts = history.get(l.get("global_id")) or []
        if len(pts) < 2:
            continue
        # Stubborn seller: price cut 2+ times (consecutive drops > $0.50).
        cuts = sum(1 for (_, a), (_, b) in zip(pts, pts[1:]) if a - b > 0.5)
        if cuts >= 2:
            l["cuts"] = cuts
        pts = pts[-12:]
        vals = [v for _, v in pts]
        lo, hi = min(vals), max(vals)
        span = (hi - lo) or 1
        step = (w - 2 * pad) / (len(vals) - 1)
        xy = [(pad + i * step, pad + (h - 2 * pad) * (1 - (v - lo) / span) if hi != lo else h / 2)
              for i, v in enumerate(vals)]
        l["spark"] = {
            "w": w, "h": h,
            "points": " ".join(f"{x:.1f},{y:.1f}" for x, y in xy),
            "cx": round(xy[-1][0], 1), "cy": round(xy[-1][1], 1),
            "color": "var(--green-text)" if vals[-1] < vals[0] else ("var(--red)" if vals[-1] > vals[0] else "var(--muted)"),
            "title": " → ".join(f"${v:,.0f}" for v in vals),
        }


_scraped_memo: dict = {"at": 0.0, "out": {}}


def _last_scraped_by_site() -> dict[str, str]:
    """{site section name: time of its most recent successful scrape}. Counted at most once a
    minute (it reads every past search run, about a second)."""
    if time.time() - _scraped_memo["at"] < 60:
        return dict(_scraped_memo["out"])
    from scrapers.store import _conn
    out: dict[str, str] = {}
    try:
        with _conn() as conn:
            rows = conn.execute("SELECT source_name, MAX(ran_at) FROM source_runs WHERE success = 1"
                                " AND kind != 'live' GROUP BY source_name").fetchall()
    except Exception:
        return out
    for name, ran_at in rows:
        family = (name or "").partition(" — ")[0]
        family = {"FB Marketplace": "Facebook Marketplace", "FB": "Facebook groups"}.get(family, family)
        if ran_at and ran_at > out.get(family, ""):
            out[family] = ran_at
    _scraped_memo.update(at=time.time(), out=dict(out))
    return out


def _apply_comp_rule(listings: list[dict]) -> tuple[list[dict], list[dict]]:
    """Splits decorated listings into ones at least 10% under their comp
    (B-stock value when the model has one, else the best comp from
    scrapers/comps.py) and ones with no comp yet. Listings above the threshold are
    dropped. Favorites always stay; auctions (a current bid isn't a price)
    go with the no-comp group."""
    from scrapers.enrich import parse_price
    from scrapers.market import load_market
    market, index, similar = load_market(), _price_index(), similar_index()
    worth, no_comp = [], []
    auctions = []  # local list: two pages building at once must not mix their auctions
    for l in listings:
        if l.get("favorite"):
            worth.append(l)
            continue
        ctx = l.get("price_ctx") or {}
        value = ctx.get("unit_value") or parse_price(l.get("price"))
        if l.get("is_auction") and value and not l.get("sold"):
            # Auctions go in their own section: worth watching while the
            # current bid is still 10%+ under the comp.
            comp = (parse_price(ctx["bstock"]), "B-stock", False) if ctx.get("bstock") and not ctx.get("rough") \
                else best_comp(l, market, index, similar, None, None)
            if comp and value <= comp[0] * 0.9:
                l["comp"] = {"pct": round((1 - value / comp[0]) * 100), "ref": f"${comp[0]:,.0f}",
                             "label": comp[1], "est": comp[2]}
                m = re.search(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", l.get("description") or "")
                l["auction_ends"] = m.group(1) if m else ""
                auctions.append(l)
            elif not comp:
                no_comp.append(l)
            continue
        if l.get("is_auction") or l.get("sold") or l.get("pending") or not value:
            no_comp.append(l)
            continue
        if ctx.get("bstock") and not ctx.get("rough"):
            ref, label, est = parse_price(ctx["bstock"]), "B-stock", False
        else:
            comp = best_comp(l, market, index, similar, None, None)
            if not comp:
                no_comp.append(l)
                continue
            ref, label, est = comp
        if ref * 0.2 <= value <= ref * 0.9 and believable(value, ref, est):
            l["comp"] = {"pct": round((1 - value / ref) * 100), "ref": f"${ref:,.0f}", "label": label, "est": est}
            worth.append(l)
    _apply_comp_rule.auctions = auctions
    return worth, no_comp


def _deals_from(grouped: list[tuple]) -> list[dict]:
    """Every deal across all sources, biggest discount first — shown in its
    own section above the per-source groups."""
    # Around your budget ($500–$2,000, with some room): no $25 interfaces.
    lo, hi = BUDGET[0] * 0.6, BUDGET[1] * 1.25
    deals = [l for _, items in grouped for l in items if l.get("is_deal")
             and lo <= ((l.get("price_ctx") or {}).get("unit_value") or 0) <= hi]
    return sorted(deals, key=lambda l: l["price_ctx"].get("pct_under", 0), reverse=True)


def _group_by_source(listings: list[dict], decorated: bool = False) -> list[tuple]:
    """Group already-newest-first listings by source, preserving recency
    order within each group, and order the groups themselves by whichever
    source has the single most recent listing."""
    groups: dict[str, list[dict]] = {}
    for listing in (listings if decorated else _decorate(listings)):
        # One section per site: every Craigslist town / Facebook region /
        # Vintage King list goes under its site, with the town or region
        # shown on the card instead.
        family, _, detail = (listing.get("source_name") or "").partition(" — ")
        family = {"FB Marketplace": "Facebook Marketplace", "FB": "Facebook groups"}.get(family, family)
        listing["source_detail"] = detail or None
        groups.setdefault(family, []).append(listing)
    # `listings` arrives newest-first, so the first listing seen for a given
    # source is already that source's most recent one.
    # Facebook Marketplace and Craigslist first (the owner's priority), then
    # the rest by whichever site has the most recent listing.
    order = sorted(groups.items(), key=lambda kv: kv[1][0]["first_seen"], reverse=True)
    lead = ("Facebook Marketplace", "Craigslist")
    return [kv for name in lead for kv in order if kv[0] == name] + [kv for kv in order if kv[0] not in lead]


_for_you_cache: dict = {"at": 0.0, "items": None, "ceiling": None}


def _favorite_price_ceiling() -> Optional[float]:
    """Your price range, learned from favorites: 1.2x the price that three
    quarters of your favorites are under (at least $150)."""
    from scrapers.enrich import parse_price
    from scrapers.store import _conn
    with _conn() as conn:
        prices = sorted(v for v in (parse_price(p) for (p,) in conn.execute(
            "SELECT price FROM seen WHERE favorite = 1")) if v)
    if len(prices) < 5:
        return None
    return max(150.0, prices[int(len(prices) * 0.75) - 1] * 1.2)


def _for_you(grouped: list[tuple], n: int = 12) -> list[dict]:
    """Really good deals on the kind of gear you favorite: like your
    favorites (learned taste), priced 20%+ under a solid market value (rough
    estimates are skipped), and within your price range.
    Ranked by discount, boosted by how well it matches your taste. Drawn
    from the last 7 days, not just the newest listings."""
    if _for_you_cache["items"] is not None and time.time() - _for_you_cache["at"] < 300:
        return _for_you_cache["items"]
    try:
        import sqlite3
        from scrapers.enrich import is_bundle, is_partial, is_relevant
        from scrapers.learning import keywords_with_learned, taste
        from scrapers.store import _conn
        t = taste()
        if not t.ready:
            return []
        # Your stated budget ($500–$2,000), with a little room either side.
        floor, ceiling = BUDGET[0] * 0.8, BUDGET[1] * 1.1
        cfg = load_config_raw()
        terms = tuple(keywords_with_learned(cfg))
        with _conn() as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute(
                """SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND hidden = 0 AND duplicate = 0
                   AND sold = 0 AND COALESCE(pending, 0) = 0 AND favorite = 0
                   AND first_seen >= ? ORDER BY first_seen DESC LIMIT 4000""",
                ((datetime.now(timezone.utc) - timedelta(days=7)).isoformat(),))]
        # Taste first (cheap), then full price context only for those.
        rows = [r for r in rows if t.score(r.get("title") or "") >= 1.0
                and is_relevant(r.get("title"), r.get("price"), terms)]
        scored, seen_urls = [], set()
        for l in _decorate(rows):
            ctx = l.get("price_ctx") or {}
            unit = ctx.get("unit_value")
            pct = ctx.get("pct_under")
            if (l.get("url") in seen_urls or l.get("is_auction") or not unit or pct is None
                    or not ctx.get("typical") or ctx.get("rough") or not (floor <= unit <= ceiling)
                    or (l.get("age_days") or 0) > FRESH_DAYS
                    or is_partial(l.get("title")) or is_bundle(l.get("title"))):
                continue
            # 20%+ under a solid comp; more than 75% under is almost always a
            # mismatch (a part, a card, a different version), not a steal.
            if pct < 20 or pct > 75:
                continue
            same_ad = (l.get("title") or "").lower(), l.get("price")
            if same_ad in seen_urls:  # the same ad cross-listed / re-posted
                continue
            seen_urls.add(l.get("url"))
            seen_urls.add(same_ad)
            match = min(t.score(l.get("title") or ""), 6.0)
            # Newer is better: a 2-day-old ad counts a bit less than today's.
            fresh = 1 - min(l.get("age_days") or 0, FRESH_DAYS) / (FRESH_DAYS * 2)
            local = 1.15 if (l.get("source_name") or "").startswith(_LOCAL_FIRST) else 1.0
            scored.append((pct * (1 + match / 3) * fresh * local, l))
        items = [l for _, l in sorted(scored, key=lambda x: -x[0])[:n]]
        _for_you_cache.update(at=time.time(), items=items, ceiling=ceiling)
        return items
    except Exception:
        logging.exception("Couldn't pick deals for you")
        return []


_SOURCE_TAGS = [
    ("FB Posts", "FB post", "fb"), ("FB Marketplace", "Facebook", "fb"), ("FB —", "FB group", "fb"),
    ("eBay", "eBay", "ebay"), ("Reverb", "Reverb", "reverb"), ("Craigslist", "Craigslist", "cl"),
    ("OfferUp", "OfferUp", "offerup"), ("Kijiji", "Kijiji", "kijiji"), ("ShopGoodwill", "ShopGoodwill", "sgw"),
    ("HiBid", "HiBid", "sgw"), ("Vintage King", "Vintage King", "store"), ("Long & McQuade", "L&M", "store"), ("Alto Music", "Alto", "store"),
    ("Rudy", "Rudy's", "store"), ("GroupDIY", "GroupDIY", "forum"), ("The Gear Page", "Gear Page", "forum"),
    ("AudioKarma", "AudioKarma", "forum"), ("Gearspace", "Gearspace", "forum"),
]


@app.route("/img/<name>")
def cached_image(name):
    """Locally saved copies of pictures whose links expire (Facebook)."""
    if not re.fullmatch(r"[0-9a-f]{20}\.jpg", name):
        return "", 404
    from scrapers.image_cache import IMAGE_DIR
    resp = send_from_directory(IMAGE_DIR, name, mimetype="image/jpeg", max_age=86400 * 30)
    return resp


@app.template_filter("delivered")
def _delivered(l) -> Optional[str]:
    """Price + listed US shipping for the whole ad ("$1,706"), or None when
    the site doesn't list shipping (or it's free / local pickup)."""
    from scrapers.enrich import parse_price
    ship = l.get("shipping") if hasattr(l, "get") else None
    value = parse_price(l.get("price")) if hasattr(l, "get") else None
    if not isinstance(ship, (int, float)) or ship <= 0 or not value:
        return None
    total = value + ship
    return f"${total:,.0f}" if total >= 100 else f"${total:,.2f}"


@app.template_filter("drop_note")
def _drop_note(l) -> Optional[str]:
    """'Price dropped $150 (12%)' for a card whose price was cut since we last
    saw it (any site, Reverb included), or None."""
    from scrapers.enrich import parse_price
    if not hasattr(l, "get"):
        return None
    old, new = parse_price(l.get("previous_price")), parse_price(l.get("price"))
    if not old or not new or new >= old:
        return None
    amt = old - new
    return f"Price dropped ${amt:,.0f} ({round(amt / old * 100)}%)"


@app.template_filter("per_channel")
def _per_channel(l):
    """'$X per channel' info for multi-channel gear, or None (see scrapers/price_per_channel.py)."""
    from scrapers import price_per_channel
    return price_per_channel.per_channel(l.get("price"), l.get("title")) if hasattr(l, "get") else None


@app.template_filter("includes_extras")
def _includes_extras(l):
    """'includes case + PSU' when the ad says the case/power supply/box comes with it, or None (see scrapers/includes_extras.py)."""
    from scrapers import includes_extras
    return includes_extras.extras(l.get("title"), l.get("description")) if hasattr(l, "get") else None


@app.template_filter("rack_units")
def _rack_units(l):
    """'2U' when the title states a rack height, or None (see scrapers/rack_units.py)."""
    from scrapers import rack_units
    return rack_units.units(l.get("title")) if hasattr(l, "get") else None


@app.template_filter("slot_line")
def _slot_line(l):
    """'$X per slot' / '$X per module' for 500-series chassis and module lots, or '' (see scrapers/slot_price.py)."""
    from scrapers import slot_price
    return slot_price.slot_line(l.get("title"), l.get("price")) if hasattr(l, "get") else ""


@app.template_filter("brand_fit")
def _brand_fit(l):
    """'Good fit' for brands you star more than you hide, or None (see scrapers/brand_fit.py)."""
    from scrapers import brand_fit
    return brand_fit.fit_label(l) if hasattr(l, "get") else None


@app.template_filter("brand_dim")
def _brand_dim(l):
    """True when an SSL / Shure / ATC card should look faded (not well under used value)."""
    from scrapers import brand_dim
    return brand_dim.is_dimmed(l) if hasattr(l, "get") else False


@app.template_filter("rare_find")
def _rare_find(l):
    """'Rare find' label for rare/vintage models, or None (see scrapers/rare_finds.py)."""
    from scrapers import rare_finds
    return rare_finds.rare_find(l.get("title"), l.get("brand")) if hasattr(l, "get") else None


def _thin_value(l) -> bool:
    """True when a card's "Used market" value rests on only a few asking ads
    and no sold price (market_value.value_support) — a rough value."""
    try:
        if not hasattr(l, "get") or (l.get("comp") or {}).get("label") != "Used market":
            return False
        from scrapers import market_value
        return bool(market_value.value_support(l.get("title"))["thin"])
    except Exception:
        return False


app.add_template_filter(_thin_value, "thin_value")


def _weak_comp_note(l) -> str:
    """Tooltip text when the comp behind a card's % under grades C (scrapers/comp_grade.py), else ''."""
    try:
        if not hasattr(l, "get") or not l.get("comp"):
            return ""
        from scrapers import comp_grade
        return comp_grade.weak_note(l.get("title"))
    except Exception:
        return ""


app.add_template_filter(_weak_comp_note, "weak_comp_note")


def _value_check(l):
    """(word, tooltip) chip for deal cards: solid / thin / guess, from the saved comp count. None if no data."""
    try:
        if not hasattr(l, "get") or not l.get("comp"):
            return None
        from scrapers import comp_grade
        return comp_grade.value_check(l.get("title"))
    except Exception:
        return None


app.add_template_filter(_value_check, "value_check")


def _too_good_check(l) -> bool:
    """True when a 70%+ under hit has no second sign it is real (scrapers/too_good.py). Show-time only."""
    try:
        from scrapers import too_good
        return too_good.needs_check(l)
    except Exception:
        return False


app.add_template_filter(_too_good_check, "too_good_check")


def _dated_value(l) -> bool:
    """True when a card's "Used market" value rests on confirmed sold prices
    whose newest sale is over 90 days old (market_value.value_support)."""
    try:
        if not hasattr(l, "get") or (l.get("comp") or {}).get("label") != "Used market":
            return False
        from scrapers import market_value
        return market_value.value_support(l.get("title")).get("dated") is True
    except Exception:
        return False


app.add_template_filter(_dated_value, "dated_value")


def _value_basis_note(l) -> str:
    """Tooltip sentence saying how many sold / asking prices a card's "Used
    market" value rests on. Empty when unknown. Show-time only."""
    try:
        if not hasattr(l, "get") or (l.get("comp") or {}).get("label") not in ("Used market", "Sold"):
            return ""
        from scrapers import market_value
        s = market_value.value_support(l.get("title"))
        sold_n = int(s.get("sold_n") or 0)
        if sold_n >= 1:
            return f"Based on {sold_n} sold price{'s' if sold_n != 1 else ''}"
        n = int(s.get("n") or 0)
        if n >= 1:
            return f"Based on {n} asking price{'s' if n != 1 else ''}"
        return ""
    except Exception:
        return ""


app.add_template_filter(_value_basis_note, "value_basis_note")


def _copies_common_note(l):
    """Item 603: 'Copies are common' warning for often-faked models (show-time only)."""
    try:
        from scrapers.known_fakes import copies_common_note
        t = l.get("title") if hasattr(l, "get") else getattr(l, "title", "")
        return copies_common_note(t)
    except Exception:
        return None


app.add_template_filter(_copies_common_note, "copies_common_note")


def _you_own(l) -> bool:
    """True when the ad's model matches gear marked bought in the flips tracker.
    Show-time only, read-only (see scrapers/own_match.py)."""
    try:
        from scrapers import flips, own_match
        return own_match.owns_cached(l.get("title"), flips.load)
    except Exception:
        return False


app.add_template_filter(_you_own, "you_own")


def _needs_converter(l) -> bool:
    """True when the ad's saved text says 220/230/240V, export or 100V Japan voltage.
    Show-time only, no network (see scrapers/voltage_warning.py)."""
    try:
        from scrapers.voltage_warning import needs_converter
        return needs_converter(l.get("title"), l.get("description"))
    except Exception:
        return False


app.add_template_filter(_needs_converter, "needs_converter")


@app.template_filter("fair_range")
def _fair_range(l):
    """('$X–$Y', comps) fair-price range for a listing's model, or None (see market_value.fair_range)."""
    try:
        from scrapers import market_value
        from scrapers.enrich import is_bundle
        if not hasattr(l, "get") or is_bundle(l.get("title")):
            return None  # a bundle has no single-item comp; don't show one model's range beside it
        return market_value.fair_range(l.get("title"))
    except Exception:
        return None


@app.template_filter("buyer_protection")
def _buyer_protection(l):
    """One short buyer-protection line from the listing's source; see scrapers/buyer_protection.py."""
    try:
        from scrapers.buyer_protection import buyer_protection
        return buyer_protection(l)
    except Exception:
        return ""


@app.template_filter("neighbour_compare")
def _neighbour_compare(listings):
    """Tags cards of one strip with '1 other at $X'; see scrapers/neighbour_compare.py."""
    try:
        from scrapers.neighbour_compare import annotate
        return annotate(listings)
    except Exception:
        return listings


@app.template_filter("service_hint")
def _service_hint(l):
    """Rough service-cost line for vintage/untested gear; see scrapers/service_cost.py."""
    try:
        from scrapers.service_cost import service_hint
        g = l.get if hasattr(l, "get") else (lambda k, d=None: l[k])
        return service_hint(g("title"), g("description") or "") or ""
    except Exception:
        return ""


@app.template_filter("drive_or_ship")
def _drive_or_ship(l):
    """'Drive ~$12 gas round trip · or shipped: $850 + $40 on Reverb'; see scrapers/drive_or_ship.py."""
    try:
        from scrapers.drive_or_ship import drive_or_ship
        return drive_or_ship(l)
    except Exception:
        return ""


@app.template_filter("price_trend")
def _price_trend(l):
    """'Used price up 22% in 60 days'; see scrapers/price_trend.py."""
    try:
        from scrapers.price_trend import price_trend
        return price_trend(l)
    except Exception:
        return ""


@app.template_filter("fair_range_wide")
def _fair_range_wide(l):
    """True when the model's fair range is very wide (top > 2.5x bottom); see market_value.fair_range_wide."""
    try:
        from scrapers import market_value
        return market_value.fair_range_wide(l.get("title")) if hasattr(l, "get") else False
    except Exception:
        return False


@app.template_filter("scarcity")
def _scarcity(l):
    """Rare-model chip data or None (see scarcity.scarcity)."""
    try:
        from scrapers import scarcity
        return scarcity.scarcity(l.get("title")) if hasattr(l, "get") else None
    except Exception:
        return None


@app.template_filter("back_in_stock")
def _back_in_stock(l):
    """'Back in stock 2h ago' label for a shop listing that restocked in the last 48h, or None.
    restock_watch.recent() is computed once per request (cached on flask.g)."""
    try:
        from flask import g
        from datetime import datetime, timezone
        if not hasattr(g, "_restock_recent"):
            try:
                from scrapers import restock_watch
                g._restock_recent = restock_watch.recent() or {}
            except Exception:
                g._restock_recent = {}
        at = g._restock_recent.get(l.get("url")) if hasattr(l, "get") else None
        if not at:
            return None
        dt = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        mins = max(0, int((datetime.now(timezone.utc) - dt).total_seconds() // 60))
        ago = f"{mins}m ago" if mins < 60 else (f"{mins // 60}h ago" if mins < 2880 else f"{mins // 1440}d ago")
        return {"label": f"Back in stock {ago}"}
    except Exception:
        return None


@app.template_filter("ribbon_note")
def _ribbon_note(l):
    """'Ribbon: no ribbon condition mentioned, ask' style note for a ribbon mic, or None (see scrapers/ribbon_note.py)."""
    try:
        from scrapers import ribbon_note
        return ribbon_note.ribbon_note(l.get("title"), l.get("description")) if hasattr(l, "get") else None
    except Exception:
        return None


@app.template_filter("unnamed_outboard")
def _unnamed_outboard(l):
    """'Might be ...' guesses for a generic-titled preamp/compressor/EQ, or None (see scrapers/unnamed_outboard.py)."""
    from scrapers import unnamed_outboard
    return unnamed_outboard.identify(l.get("title"), l.get("description")) if hasattr(l, "get") else None


@app.template_filter("unnamed_mic")
def _unnamed_mic(l):
    """'Might be ...' guesses for a generic-titled mic, or None (see scrapers/unnamed_mic.py)."""
    from scrapers import unnamed_mic
    return unnamed_mic.identify(l.get("title"), l.get("description")) if hasattr(l, "get") else None


@app.template_filter("offer_odds")
def _offer_odds(l):
    """How often ~15% under-ask offers got accepted, or None (see scrapers/offer_odds.py)."""
    from scrapers import offer_odds
    return offer_odds.odds_chip(l.get("source_name")) if hasattr(l, "get") else None


@app.template_filter("relisted_cheaper")
def _relisted_cheaper(l):
    """The seller's earlier, higher price on another link, or None (see scrapers/relisted_cheaper.py)."""
    from scrapers import relisted_cheaper
    return relisted_cheaper.chip(l.get("url")) if hasattr(l, "get") else None


@app.template_filter("seller_rep")
def _seller_rep_filter(l):
    """Badge text like 'Seller 99.8% · 1,200 sales' for eBay/Reverb ads, or None."""
    try:
        from scrapers import seller_rep
        return seller_rep.label(l.get("seller_rep")) if hasattr(l, "get") else None
    except Exception:
        return None


@app.template_filter("seller_trust")
def _seller_trust_filter(l):
    """{'score','tip','level'} seller trust chip for eBay/Reverb ads (saved data only), or None."""
    try:
        from scrapers import seller_trust, deal_checks
        if not hasattr(l, "get") or not seller_trust._is_ebay_reverb(l.get("source_name")):
            return None  # only eBay/Reverb get a chip: skip the scam-text scan for every other card
        flags = deal_checks.scam_flags(l, None, 0.0)
        return seller_trust.score(l.get("seller_rep"), l.get("source_name"), flags,
                                  l.get("serial_repeat"), l.get("stolen_photo_tag"))
    except Exception:
        return None


@app.template_filter("seller_low")
def _seller_low_filter(l):
    """Warning text for eBay/Reverb sellers under 90% positive with 10+ sales, or None."""
    try:
        from scrapers import seller_rep
        return seller_rep.low_flag(l.get("seller_rep")) if hasattr(l, "get") else None
    except Exception:
        return None


@app.template_filter("sold_low")
def _sold_low(l):
    """Lowest confirmed sold price for a starred model, or None (see scrapers/sold_low.py)."""
    try:
        from scrapers import sold_low
        return sold_low.for_title(l.get("title")) if hasattr(l, "get") else None
    except Exception:
        return None


@app.template_filter("far_pickup")
def _far_pickup(l):
    """Miles away when a Facebook ad is over 1,500 mi and doesn't say it ships, else None."""
    try:
        from scrapers.far_pickup import far_tag
        return far_tag(l.get("distance"), l.get("source_name"), l.get("title"), l.get("description"))
    except Exception:
        return None


@app.template_filter("sold_vs_listing")
def _sold_vs_listing(l):
    """Small 'vs sold ~$X: only N% under' tag when recent sold prices make the deal much
    smaller than the other-listings comp says (see sold_low.vs_sold). Show-time only."""
    try:
        from scrapers import sold_low
        from scrapers.enrich import parse_price
        comp = l.get("comp") if hasattr(l, "get") else None
        if not comp or comp.get("est") or not isinstance(comp.get("pct"), (int, float)):
            return None
        if (l.get("price_ctx") or {}).get("qty", 1) > 1:
            return None
        return sold_low.vs_sold(l.get("title"), parse_price(l.get("price")), comp["pct"])
    except Exception:
        return None


@app.template_filter("open_to_trades")
def _open_to_trades(l):
    """True when the ad text says the seller would consider a trade (computed on the fly)."""
    try:
        from scrapers.trade_friendly import is_trade_friendly
        return bool(hasattr(l, "get") and is_trade_friendly(l.get("title"), l.get("description")))
    except Exception:
        return False


@app.template_filter("summing_tag")
def _summing_tag(l):
    """Small tag text for Dangerous Music / Neve summing and monitor-controller ads, else ''."""
    from scrapers.odd_gear import summing_tag
    return summing_tag(l) if hasattr(l, "get") else ""


@app.template_filter("trade_swap")
def _trade_swap(l):
    """Up to 2 owned items (bought in flips) the owner could offer in a trade. Show-time only."""
    try:
        from scrapers import flips, market_value, trade_swap
        return trade_swap.suggestions(l, flips.load, market_value.value)
    except Exception:
        return []


@app.template_filter("seller_reply")
def _seller_reply(l):
    """How often this seller answered your offers, or None (see scrapers/seller_reply.py)."""
    from scrapers import seller_reply
    return seller_reply.reply_chip(l.get("source_name"), l.get("seller")) if hasattr(l, "get") else None


@app.template_filter("reply_speed")
def _reply_speed(o):
    """'usually replies within a day' for an offer-log row's seller, or None (see scrapers/seller_reply_speed.py)."""
    try:
        from scrapers import seller_reply, seller_reply_speed
        return seller_reply_speed.speed_tag(seller_reply._items(), o.get("seller"), o.get("source"))
    except Exception:
        return None


@app.template_filter("pickup_checks")
def _pickup_checks(l):
    """'Test in person' checklist for local-pickup or starred gear ads, or None (see scrapers/pickup_checks.py)."""
    try:
        if not hasattr(l, "get"):
            return None
        if not (l.get("favorite") or _is_local_pickup(l.get("source_name") or "")):
            return None
        from scrapers import pickup_checks
        return pickup_checks.checklist_for(l.get("title"))
    except Exception:
        return None


@app.template_filter("tube_question")
def _tube_question(l):
    """Copy-ready 'ask about tube age' question for tube mics/preamps, or None (see scrapers/tube_question.py). Sends nothing."""
    try:
        if not hasattr(l, "get"):
            return None
        from scrapers import tube_question
        return tube_question.tube_question(l.get("title"), l.get("description"))
    except Exception:
        return None


@app.template_filter("ua_licence")
def _ua_licence(l):
    """One-line 'UA plug-in licences usually stay with the seller' note, or None (see scrapers/ua_licence.py). Sends nothing."""
    try:
        if not hasattr(l, "get"):
            return None
        from scrapers import ua_licence
        return ua_licence.note(l)
    except Exception:
        return None


@app.template_filter("apollo_box_note")
def _apollo_box_note(l):
    """'Plug-ins usually don't transfer' note for Apollo/UAD titles, or None (see scrapers/ua_licence.py). Sends nothing."""
    try:
        if not hasattr(l, "get"):
            return None
        from scrapers import ua_licence
        return ua_licence.apollo_box_note(l)
    except Exception:
        return None


@app.template_filter("ship_insurance")
def _ship_insurance(l):
    """One-line 'ask about insured shipping' note for shipped ads $800+, or None (see scrapers/ship_insurance.py). Sends nothing."""
    try:
        if not hasattr(l, "get"):
            return None
        from scrapers import ship_insurance
        return ship_insurance.note(l)
    except Exception:
        return None


@app.template_filter("safe_buy_plan")
def _safe_buy_plan(l):
    """5 safe-buy steps for Facebook/Craigslist ads over $800, or None (see scrapers/safe_buy_plan.py). Show-time text only."""
    try:
        if not hasattr(l, "get"):
            return None
        from scrapers import safe_buy_plan
        return safe_buy_plan.plan(l.get("price"), l.get("source_name"))
    except Exception:
        return None


@app.template_filter("dealer_ask")
def _dealer_ask(l):
    """'Dealers ask ~$X' when 2+ shop ads of the same model exist, or None (see scrapers/dealer_ceiling.py)."""
    try:
        from flask import g
        if not hasattr(g, "_shop_names"):
            try:
                from scrapers import restock_watch
                g._shop_names = restock_watch.shop_names(load_config_raw())
            except Exception:
                g._shop_names = set()
        from scrapers import dealer_ceiling
        return dealer_ceiling.dealer_ask(l, g._shop_names)
    except Exception:
        return None


@app.template_filter("repeat_lister")
def _repeat_lister(l):
    """'Same seller, N ads of this model' when one seller has 3+ of them, or None (see scrapers/repeat_lister.py)."""
    try:
        from scrapers import repeat_lister
        return repeat_lister.repeat_note(l)
    except Exception:
        return None


@app.template_filter("seller_bundle")
def _seller_bundle(l):
    """'Seller has N more ads, ask for a bundle price' or None (see scrapers/seller_bundle.py)."""
    try:
        from scrapers import seller_bundle
        return seller_bundle.bundle_note(l)
    except Exception:
        return None


@app.template_filter("vague_title")
def _vague_title(l):
    """True when the title names a brand and gear but no model and no comp exists (chip only)."""
    try:
        from scrapers.vague_title import vague_title
        return vague_title(l["title"], bool(l.get("comp")))
    except Exception:
        return False


@app.template_filter("brand_streak")
def _brand_streak(l):
    """True when the ad's brand is one the owner has starred 3+ times (chip only)."""
    try:
        from scrapers.brand_streak import is_streak_brand
        return is_streak_brand(l["title"])
    except Exception:
        return False


@app.template_filter("last_sold")
def _last_sold(l):
    """{"price", "days"} of the newest Reverb sale of the same model, Reverb cards only (line only)."""
    try:
        from scrapers.enrich import is_bundle
        if is_bundle(l["title"]):  # bundles have no single-model last-sold
            return None
        src = str(l.get("source_name") or l.get("source") or "").lower()
        url = l.get("url") or ""
        if "reverb" not in src and "reverb.com" not in url:
            return None
        from scrapers.last_sold import last_sold
        return last_sold(l["title"], url)
    except Exception:
        return None


@app.template_filter("mixed_lot")
def _mixed_lot(l):
    """True for a mixed lot or a title with no model named (tag only, see scrapers/mixed_lot.py)."""
    try:
        from scrapers.mixed_lot import mixed_lot
        return mixed_lot(l["title"])
    except Exception:
        return False


@app.template_filter("lot_of_several")
def _lot_of_several(l):
    """True when the stored title names 2+ models joined by and / & / + (tag only, see scrapers/mixed_lot.py)."""
    try:
        from scrapers.mixed_lot import lot_of_several
        return lot_of_several(l["title"])
    except Exception:
        return False


def _price_number(v) -> float:
    """A card's price as a number: stored ads hold text like "$1,499" (a plain float() of that always
    failed, so the per-piece and freight notes never showed); numbers pass straight through. 0 if none."""
    if isinstance(v, bool) or v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    from scrapers.enrich import parse_price
    return float(parse_price(str(v)) or 0)


@app.template_filter("qty_each")
def _qty_each(l):
    """"about $450 each" for a quantity lot title with a stored price, else None (show-time only)."""
    try:
        from scrapers.mixed_lot import quantity_count
        n = quantity_count(l["title"])
        price = _price_number(l["price"])
        if not n or price <= 0:
            return None
        return "about ${:,} each".format(int(round(price / n)))
    except Exception:
        return None


@app.template_filter("pair_comp")
def _pair_comp(l):
    """{'pct','note'} when a pair ad's card should compare the whole price with 2 x the single value, else None."""
    try:
        from scrapers.pair_guard import pair_compare
        comp = l["comp"]
        if not comp:
            return None
        try:
            desc = l["description"] or ""
        except Exception:
            desc = ""
        return pair_compare(l["title"], desc, l["price"], comp["ref"])
    except Exception:
        return None


@app.template_filter("single_comp")
def _single_comp(l):
    """{'pct','half','note'} when a single-monitor ad should be compared with half the pair value, else None."""
    try:
        from scrapers.pair_guard import single_compare
        comp = l["comp"]
        if not comp:
            return None
        try:
            desc = l["description"] or ""
        except Exception:
            desc = ""
        return single_compare(l["title"], desc, l["price"], comp["ref"])
    except Exception:
        return None


@app.template_filter("pair_each")
def _pair_each(l):
    """"for all 2 · ~$400 each" for pair / set-of-2 ads (show-time only), else None."""
    try:
        from scrapers import enrich
        title = l["title"] or ""
        try:
            desc = l["description"] or ""
        except Exception:
            desc = ""
        price = _price_number(l["price"])
        if price <= 0:
            return None
        qty = enrich.quantity(title, desc)
        if qty < 2:
            return None
        if enrich._EACH_RE.search(title) or enrich._EACH_RE.search(desc):
            return None
        return "for all {} · ~{} each".format(qty, enrich.format_price(price / qty))
    except Exception:
        return None


@app.template_filter("addon_part")
def _addon_part(l):
    """True for an option/expansion card or lone connector part (tag only, see scrapers/addon_part.py)."""
    try:
        from scrapers.addon_part import addon_part
        return addon_part(l["title"])
    except Exception:
        return False


@app.template_filter("box_papers")
def _box_papers(l):
    """True when the seller mentions the original box, receipt or papers (tag only, see scrapers/box_papers.py)."""
    try:
        from scrapers.box_papers import box_papers
        return box_papers(l.get("title"), l.get("description"))
    except Exception:
        return False


@app.template_filter("reverb_hint")
def _reverb_hint(l):
    """'Reverb lowest now: $X' for Facebook/Craigslist cards (tag only, see scrapers/reverb_hint.py)."""
    try:
        from scrapers.reverb_hint import reverb_hint
        return reverb_hint(l)
    except Exception:
        return None


@app.template_filter("maybe_sold")
def _maybe_sold(l):
    """True when the ad probably vanished from its source (tag only, see scrapers/maybe_sold.py)."""
    try:
        from scrapers.maybe_sold import maybe_sold
        return maybe_sold(l)
    except Exception:
        return False


@app.template_filter("says_sold")
def _says_sold(l):
    """True when the ad's own saved title/description says sold or pending (tag + dim only, scrapers/sold_words.py)."""
    try:
        if l.get("sold") or l.get("pending"):
            return False
        from scrapers.sold_words import text_says_sold
        return text_says_sold(l.get("title"), l.get("description"))
    except Exception:
        return False


@app.template_filter("ad_edit")
def _ad_edit(l):
    """'Edited: was $X' / 'Edited: title changed' for starred ads (tag only, see scrapers/ad_edit.py)."""
    try:
        from scrapers.ad_edit import edit_note
        return edit_note(l)
    except Exception:
        return None


_CUT_CACHE: dict = {}
_CUT_TTL = 600
_CUT_MAX = 6000
_CUT_WARM = threading.Event()  # set once the first price-history read finished (item 467 slice 5)
_cut_boot_lock = threading.Lock()
_cut_boot_busy = [False]
_cut_pending: dict = {}  # global_id -> first_seen (or None)


def _cut_warm_blocking():
    """Price-history read for every ad asked about while nothing was ready (the first read can
    take ~1s cold). Runs off the page thread: cards show no 'Cut N times' tag until it is done."""
    try:
        from scrapers.cut_streak import label
        from scrapers.store import price_history_for
        while True:
            with _cut_boot_lock:
                gids = list(_cut_pending)[:600]
                fss = {g: _cut_pending.pop(g) for g in gids}
            if not gids:
                if not _CUT_WARM.is_set():
                    price_history_for(["_warm_"])
                break
            hist = price_history_for(gids)
            now = time.time()
            if len(_CUT_CACHE) + len(gids) >= _CUT_MAX:
                _CUT_CACHE.clear()
            for g in gids:
                _CUT_CACHE[g] = (now, label(hist.get(g, [])))
            if any(fss.values()):  # the "price unchanged" tag shares the same one query
                from scrapers.same_price import label as _same_label
                if len(_SAME_CACHE) + len(gids) >= _CUT_MAX:
                    _SAME_CACHE.clear()
                for g, fs in fss.items():
                    if fs:
                        _SAME_CACHE[g] = (now, _same_label(hist.get(g, []), fs))
            _CUT_WARM.set()
    except Exception:
        logging.exception("cut-streak warm-up failed")
    finally:
        _CUT_WARM.set()
        _cut_boot_busy[0] = False


def _cut_warm_start(gid=None, first_seen=None):
    with _cut_boot_lock:
        if gid:
            if first_seen or gid not in _cut_pending:
                _cut_pending[gid] = first_seen or _cut_pending.get(gid)
        if _cut_boot_busy[0]:
            return
        _cut_boot_busy[0] = True
    threading.Thread(target=_cut_warm_blocking, name="cut-streak-warm", daemon=True).start()


def _cut_prefetch(listings):
    """Fills the cut-streak memory for many ads with ONE price-history query, so a page of
    hundreds of cards doesn't run one query per card (same labels, same cache)."""
    try:
        now = time.time()
        gids = [g for g in dict.fromkeys(l.get("global_id") for l in listings)
                if g and not ((_CUT_CACHE.get(g) or (0, None))[0] and now - _CUT_CACHE[g][0] < _CUT_TTL)]
        if not gids:
            return
        from scrapers.cut_streak import label
        from scrapers.store import price_history_for
        hist = price_history_for(gids)
        if len(_CUT_CACHE) + len(gids) >= _CUT_MAX:
            _CUT_CACHE.clear()
        for g in gids:
            _CUT_CACHE[g] = (now, label(hist.get(g, [])))
    except Exception:
        logging.exception("cut-streak prefetch failed")


@app.template_filter("cut_streak")
def _cut_streak(l):
    """'Cut twice' / 'Cut N times' from saved price history (tag only, cached ~10 min)."""
    try:
        gid = l.get("global_id")
        if not gid:
            return None
        now = time.time()
        hit = _CUT_CACHE.get(gid)
        if hit and now - hit[0] < _CUT_TTL:
            return hit[1] or None
        # Never read the database on the page thread: ask the background worker (it batches all
        # the cards of this page into one query) and show the older tag, if any, meanwhile.
        _cut_warm_start(gid)
        return (hit[1] or None) if hit else None
    except Exception:
        return None


@app.template_filter("pricey_comeback")
def _pricey_comeback(l):
    """'You passed at $X, this one is $Y' (note only, remembered 5 min, nothing unhidden or sent)."""
    try:
        from scrapers.pricey_comeback import note_for
        return note_for(l)
    except Exception:
        return ""


@app.template_filter("sold_for_note")
def _sold_for_note(l):
    """'Last N sold ads of this model: $X-$Y' for starred models (saved data only, remembered 30 min)."""
    try:
        from scrapers.sold_for_note import note_for
        return note_for(l)
    except Exception:
        return ""


@app.template_filter("sold_nearby")
def _sold_nearby(l):
    """Muted 'similar one sold N days ago' on Local cards (saved data only, remembered 30 min)."""
    try:
        from scrapers.sold_nearby import note_for
        return note_for(l)
    except Exception:
        return ""


@app.template_filter("auction_just_started")
def _auction_just_started(l):
    """True for an eBay auction bid under 10% of the comp: not a price (show-time only)."""
    try:
        from scrapers.auction_note import just_started
        return just_started(l)
    except Exception:
        return False


@app.template_filter("odd_title")
def _odd_title(l):
    """Short 'check title/price' reason for a card, or '' (show-time only)."""
    try:
        from scrapers.odd_title import check
        return check(l) or ""
    except Exception:
        return ""


@app.template_filter("auction_note")
def _auction_note(l):
    """Grey 'bids usually climb toward the comp' line on eBay auction cards (show-time only)."""
    try:
        from scrapers.auction_note import note_for
        return note_for(l)
    except Exception:
        return ""


@app.template_filter("seen_cheaper")
def _seen_cheaper(l):
    """'Seen at $X before' for starred models (saved data only, remembered 30 min)."""
    try:
        from scrapers.seen_cheaper import note_for
        return note_for(l)
    except Exception:
        return ""


@app.template_filter("bundle_split")
def _bundle_split(l):
    """'Bundle: parts are worth about $X together (ask $Y)' or "" (saved values only)."""
    try:
        from scrapers.bundle_split import bundle_note
        return bundle_note(l) or ""
    except Exception:
        return ""


_SAME_CACHE: dict = {}


@app.template_filter("cl_expiry")
def _cl_expiry(l):
    """'likely expires in N days' for 3-7 day old Craigslist ads (tag only)."""
    try:
        from scrapers.cl_expiry import expiry_note
        return expiry_note(l)
    except Exception:
        return None


@app.template_filter("same_price")
def _same_price(l):
    """'Price unchanged 14+ days, room to offer' (tag only, cached ~10 min, skipped when a cut-streak tag shows)."""
    try:
        gid = l.get("global_id")
        fs = l.get("first_seen")
        if not gid or not fs:
            return None
        from scrapers.same_price import _days_since, MIN_DAYS
        d = _days_since(fs)
        if d is None or d < MIN_DAYS:
            return None
        if _cut_streak(l):
            return None
        now = time.time()
        hit = _SAME_CACHE.get(gid)
        if hit and now - hit[0] < _CUT_TTL:
            return hit[1] or None
        _cut_warm_start(gid, fs)  # never read the database on the page thread
        return (hit[1] or None) if hit else None
    except Exception:
        return None


@app.template_filter("clone_floor")
def _clone_floor(l):
    """Hover text when a Peluso/United/Warm Audio ad is under that maker's usual sold floor (tag only, see scrapers/clone_floor.py)."""
    try:
        from scrapers.clone_floor import clone_floor
        return clone_floor(l)
    except Exception:
        return None


@app.template_filter("mac_compat")
def _mac_compat(l):
    """Short grey 'which connection + Mac caveat' note for known interfaces, from the title only (see scrapers/mac_compat.py)."""
    try:
        from scrapers.mac_compat import note
        return note(l["title"]) or None
    except Exception:
        return None


@app.template_filter("heavy_ship")
def _heavy_ship(l):
    """Muted 'heavy, freight may add about $X' note on shipping ads for big gear (see scrapers/heavy_ship.py)."""
    try:
        from scrapers.heavy_ship import note
        return note(l) or None
    except Exception:
        return None


@app.template_filter("ship_estimate")
def _ship_estimate(l):
    """Muted 'Shipping about $X (typical for this size)' for light gear on shipping ads with no listed number (see scrapers/ship_estimate.py)."""
    try:
        from scrapers.ship_estimate import note
        return note(l) or None
    except Exception:
        return None


@app.template_filter("freight_quote")
def _freight_quote(l):
    """Muted 'delivered about $X (rough freight ~$Y)' line for far big consoles (see scrapers/freight_quote.py)."""
    try:
        from scrapers.odd_gear import is_big_console
        from scrapers.freight_quote import quote
        if not is_big_console(l):
            return None
        q = quote(l.get("title"), l.get("description"), _price_number(l.get("price")), l.get("distance"))
        return q["text"] if q else None
    except Exception:
        return None


@app.template_filter("freight_offer")
def _freight_offer(l):
    """The card's suggested offer with rough freight taken off for heavy shipping gear (show-time only)."""
    try:
        from scrapers.heavy_ship import adjust_offer
        return adjust_offer(l.get("offer"), l)
    except Exception:
        return l.get("offer")


@app.template_filter("apollo_generation")
def _apollo_generation(l):
    """Generation label for a UA interface title (tag only, see scrapers/apollo_generation.py)."""
    try:
        from scrapers.apollo_generation import apollo_generation
        return apollo_generation(l["title"])
    except Exception:
        return None


@app.template_filter("shop_ad")
def _shop_ad(l):
    """True when the title reads like a shop's sale ad (tag only, see scrapers/shop_ad_tag.py)."""
    try:
        from scrapers.shop_ad_tag import looks_like_shop_ad
        return looks_like_shop_ad(l["title"])
    except Exception:
        return False


@app.template_filter("far_ship_prompt")
def _far_ship_prompt(l):
    """Copy-ready 'Would you ship this?' line on ads over 500 mi that don't say ship (see scrapers/far_ship_prompt.py)."""
    try:
        from scrapers.far_ship_prompt import far_ship_prompt
        return far_ship_prompt(l.get("distance"), l.get("source_name"), l.get("title"),
                               l.get("description") or l.get("body") or l.get("text"))
    except Exception:
        return ""


@app.template_filter("tube_psu")
def _tube_psu(l):
    """'ask: power supply included?' chip on tube mic ads that don't mention a supply (see scrapers/tube_psu.py)."""
    try:
        from scrapers.tube_psu import tube_psu_note
        return tube_psu_note(l.get("title"), l.get("description") or l.get("body") or l.get("text"))
    except Exception:
        return ""


@app.template_filter("clone_kit")
def _clone_kit(l):
    """True when the title is a clone or DIY kit of a famous brand (tag only, see scrapers/clone_tag.py)."""
    try:
        from scrapers.clone_tag import looks_like_clone
        return looks_like_clone(l["title"])
    except Exception:
        return False


@app.template_test("local_pickup")
def _is_local_pickup(source_name: str) -> bool:
    """Sites where you pick the item up yourself (no shipping)."""
    return bool(re.match(r"(?:FB |Facebook|Craigslist|OfferUp|Kijiji|seattle group)", source_name or ""))


@app.template_filter("show_title")
def _show_title_filter(title):
    """Card title without Facebook's leading "Just listed," (display only)."""
    from scrapers.home_new_filter import show_title
    return show_title(title)


@app.template_filter("img")
def _img_filter(url):
    """The saved copy of a picture when there is one, else the original link."""
    from scrapers.image_cache import cache_name, cached_path
    if cached_path(url):
        return url_for("cached_image", name=cache_name(url))
    return url


@app.template_filter("source_tag")
def _source_tag_filter(source_name):
    """'Craigslist — Seattle' -> ('Craigslist', 'cl'): short site name + color group."""
    name = source_name or ""
    for prefix, label, css in _SOURCE_TAGS:
        if name.startswith(prefix):
            return (label, css)
    return (name.split(" — ")[0][:14] or "Other", "other")


@app.template_filter("usd")
def _usd_filter(price):
    from scrapers.enrich import display_price
    return display_price(price)[0]


@app.template_test("unpriced")
def _is_unpriced(price) -> bool:
    from scrapers.no_price_sort import is_unpriced
    return is_unpriced(price)


@app.template_test("zero_price")
def _is_zero_price(price) -> bool:
    from scrapers.zero_price import is_placeholder_price
    return is_placeholder_price(price)


@app.template_filter("over_budget")
def _over_budget_filter(price):
    """True when the asking price is well past the owner's usual budget (~$3,000)."""
    from scrapers.enrich import parse_price
    try:
        value = parse_price(price) if price else None
    except Exception:
        return False
    return bool(value and value > 3000)


@app.template_filter("seen_last_hour")
def _seen_last_hour_filter(first_seen):
    """True when Gear Scout first saw the ad within the last 60 minutes.
    Badge only (show-time check); changes no ordering or filtering."""
    try:
        d = datetime.fromisoformat(first_seen or "")
    except (TypeError, ValueError):
        return False
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    secs = (datetime.now(timezone.utc) - d).total_seconds()
    return -300 <= secs <= 3600


@app.template_filter("orig_price")
def _orig_price_filter(price):
    from scrapers.enrich import display_price
    return display_price(price)[1]


@app.template_filter("local")
def _local_filter(value):
    """ISO/UTC time -> '12-hour, your time zone' for templates."""
    from scrapers.timefmt import local_time
    return local_time(value, (load_config_raw().get("schedule") or {}).get("timezone"))


def _telex_terms(cfg) -> list[str]:
    return [str(t).strip() for t in (cfg.get("telex_list") or []) if str(t).strip()]


def _telex_matches(terms: list[str], per_term: int = 1000, strict: bool = False,
                   note: bool = True) -> list[tuple[str, list[dict]]]:
    """Every stored listing still for sale (from scrapes, live searches and
    Telex searches) matching each Telex term — every word, any order, like
    the live search. All of them, cheapest first."""
    import sqlite3
    from scrapers.store import _conn
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            """SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND hidden = 0 AND duplicate = 0
               AND COALESCE(sold, 0) = 0 ORDER BY first_seen DESC""").fetchall()]
    from scrapers.base import _keyword_pattern, _word_matches, fix_brand_spelling
    texts = [fix_brand_spelling((r["title"] or "").lower()) for r in rows]

    from scrapers.telex import model_matcher, term_matcher
    matcher = model_matcher if strict else term_matcher

    from scrapers.enrich import is_accessory_only, is_partial, item_form
    out = []
    for term in terms:
        hits, seen_urls, seen_ads = [], set(), set()
        match = matcher(term)
        # "LA-2A" means the studio unit: pedal and plugin versions only show
        # when the term asks for them ("LA-2A pedal").
        term_form = item_form(term)
        for r, text in zip(rows, texts):
            if r["url"] in seen_urls or not match(text):
                continue
            ad = ((r["title"] or "").lower().strip(), r["price"])
            if ad in seen_ads:  # the same ad stored twice (another link to it)
                continue
            form = item_form(r["title"])
            if form in ("pedal", "plugin") and form != term_form:
                continue
            # Parts and add-ons (knobs, lamps, rack ears, panels, manuals,
            # anything "for" the model) aren't the gear you're tracking.
            if is_partial(r["title"]) or is_accessory_only(r["title"]):
                continue
            # Same model number, different maker (a Mitsubishi PM-1000 for a
            # "Yamaha PM1000" term): hidden unless starred.
            if _wrong_brand_only([term], r["title"], r.get("favorite")):
                continue
            seen_urls.add(r["url"])
            seen_ads.add(ad)
            hits.append(r)
            if len(hits) >= 3000:
                break
        out.append((term, hits))
    # Price context etc. for every hit in one pass (a listing can sit under
    # several terms), then hand each group its decorated copies.
    unique = list({id(r): r for _, hits in out for r in hits}.values())
    kept = {id(r) for r in _decorate(unique)}  # adds display fields in place; drops excluded

    def too_cheap(r):
        # Under 15% of what the model really goes for: a pedal, plugin or
        # part with a vague title ("Universal Audio Teletronix LA-2A — $110").
        ctx = r.get("price_ctx") or {}
        typical = parse_price(ctx.get("typical")) if ctx.get("typical") and not ctx.get("rough") else None
        value = ctx.get("unit_value") or parse_price(r.get("price"))
        return bool(typical and value and value < typical * 0.15)
    from scrapers.enrich import parse_price
    by_id = {id(r): r for r in unique}
    kept = {k for k in kept if not too_cheap(by_id[k])}
    from scrapers.enrich import parse_price

    def price_order(r):
        # Cheapest first by the price shown (US dollars for Canadian ads).
        # No price, or a placeholder like "$1 — make an offer", goes last.
        value = parse_price(r.get("price"))
        placeholder = value is None or value < 5
        return (placeholder, value or 0)

    # Your rule: a listing shows only when it's 10%+ under its comp. Every
    # listing gets the most trustworthy comp available (see scrapers/comps.py);
    # only the few with nothing at all to go on are set aside.
    from scrapers.enrich import _ALIAS_TO_BRAND, canonical_brand, is_generic_term, model_key
    from scrapers.market import load_market
    market = load_market()
    index = _price_index()
    similar = similar_index()

    out_groups = []
    for term, hits in out:
        good, unpriced = [], []
        tkey = "telex:" + term.strip().lower()
        unreliable = market.rough | market.mixed | market.distrusted
        term_ref = market.get(tkey) if tkey in market and tkey not in unreliable else None
        # The term's own price only works as a yardstick when the term names
        # one specific product: a brand plus a model ("Avalon 737") or a
        # product line ("Distressor", "Apollo X8P") — not "LA-2A" (clones of
        # every price) or a bare brand ("audioscape").
        term_brand = canonical_brand(term)
        lowered = term.lower()
        names_line = any(alias in lowered and alias not in (term_brand or "").replace("-", " ")
                         for alias, canon in _ALIAS_TO_BRAND.items() if canon == term_brand and len(alias) > 3)
        brand_words = set((term_brand or "").replace("-", " ").split())
        distinctive = [w for w in re.findall(r"[a-z0-9-]+", lowered)
                       if len(w) >= 3 and w not in brand_words and not is_generic_term(w)
                       and w not in ("clone", "style", "copy", "replica", "type", "series")]
        if not (term_brand and (model_key(term) or names_line or distinctive)):
            term_ref = None
        term_comp = (term_ref, f"{market.sources.get(tkey) or 'Reverb'} “{term}”") if term_ref else None
        for r in sorted((r for r in hits if id(r) in kept), key=price_order):
            comp = best_comp(r, market, index, similar, term_comp, term_brand)
            value = (r.get("price_ctx") or {}).get("unit_value") or parse_price(r.get("price"))
            if comp and value:
                ref, label, est = comp
                if ref * 0.2 <= value <= ref * 0.9 and believable(value, ref, est):
                    r["comp"] = {"pct": round((1 - value / ref) * 100), "ref": f"${ref:,.0f}",
                                 "label": label, "est": est}
                    good.append(r)
            else:
                unpriced.append(r)
        # Cheapest first, but ads posted 30+ days ago go after the fresh ones.
        for r in good:
            r["is_old"] = (r.get("age_days") or 0) > FRESH_DAYS
        good.sort(key=lambda r: r["is_old"])  # stable: keeps cheapest-first within each
        out_groups.append((term, good[:per_term], unpriced[:per_term]))
    if not note:
        return out_groups
    try:
        Path("/data/shown_telex.txt").write_text(
            "\n".join(dict.fromkeys(r["url"] for _, good, _ in out_groups for r in good if r.get("url"))))
    except OSError:
        pass
    # Tell the hourly refresh which Telex listings still have no comp, so it
    # looks those up first (Reverb, and eBay when its daily allowance allows).
    try:
        Path("/data/nocomp_titles.txt").write_text(
            "\n".join(dict.fromkeys(r["title"] for _, _, un in out_groups for r in un if r.get("title"))))
    except OSError:
        pass
    return out_groups


_telex_cache: dict = {"key": None, "at": 0.0, "groups": None}
_telex_state = {"running": False}
_data_version = [0]  # bumped whenever you hide/favorite/change terms or a search finishes


def _data_changed():
    _data_version[0] += 1


_verify_state = {"running": False, "last": 0.0}


def _verify_top_listings():
    """Checks the top listings on the Dashboard and Telex right away (not
    just hourly): first 6 per Telex term, first 12 per Dashboard section,
    plus New and Auctions. Sold/ended ones are marked and taken off the
    cached pages. Facebook listings are opened in a browser (every 4 hours).
    Runs in the background; listings checked in the last hour are skipped."""
    if _verify_state["running"]:
        # One check at a time; come back for anything new once it's done.
        _verify_state["again"] = True
        return
    urls = []
    d = _index_cache.get("data") or {}
    for _, items in d.get("grouped") or []:
        urls += [l["url"] for l in items[:12]]
    urls += [l["url"] for l in (d.get("auctions") or [])[:24]]
    for _, good, _ in (_telex_cache.get("groups") or []):
        urls += [r["url"] for r in good[:6]]
    st = _deals_cache.get("data") or {}
    # Steals sell within hours: every one is checked, Facebook ones hourly;
    # so are this week's newest deals.
    steal_urls = ({l["url"] for l in (st.get("trusted") or []) if l["comp"]["pct"] >= 60}
                  | {l["url"] for l in (st.get("rough") or []) if l["comp"]["pct"] >= 60}
                  | {l["url"] for l in sorted((l for l in (st.get("trusted") or []) if l.get("age_days") is not None),
                                              key=lambda l: l["age_days"])[:40]})
    urls = list(steal_urls) + urls
    urls = [u for u in dict.fromkeys(urls) if u]
    if not urls:
        return

    def run():
        from concurrent.futures import ThreadPoolExecutor
        from scrapers.sold_check import _record, check_fb, check_url
        from scrapers.store import _conn
        _verify_state["running"] = True
        try:
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            with _conn() as conn:
                recent = {u for (u,) in conn.execute(
                    f"SELECT url FROM seen WHERE url IN ({','.join('?' * len(urls))}) AND sold_checked_at >= ?",
                    (*urls, cutoff))}
            todo = [u for u in urls if u not in recent and "facebook.com" not in u]
            # Facebook needs a (slower) browser: re-check those every 4 hours, up to 25 at a time.
            fb_cutoff = (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat()
            fb = [u for u in urls if "facebook.com/marketplace/item" in u]
            if fb:
                with _conn() as conn:
                    checked = dict(conn.execute(
                        f"SELECT url, MAX(sold_checked_at) FROM seen WHERE url IN ({','.join('?' * len(fb))}) GROUP BY url",
                        fb).fetchall())
                fb = [u for u in fb if (checked.get(u) or "") < (cutoff if u in steal_urls else fb_cutoff)][:40]

            def one(u):
                try:
                    gone = check_url(u)
                except Exception:
                    gone = None
                _record(u, gone)
                return u, gone
            with ThreadPoolExecutor(max_workers=4) as pool:
                gone = [u for u, g in pool.map(one, todo) if g]
            # Facebook ads need a real browser — heavy on this Mac — so they're
            # left to the scraper's hourly sold check (ads on your pages first).
            if gone:
                with _conn() as conn:
                    gids = [g for (g,) in conn.execute(
                        f"SELECT global_id FROM seen WHERE url IN ({','.join('?' * len(gone))})", gone)]
                for gid in gids:
                    _patch_cached(gid, hidden=True)
                logging.info("Took %d sold/ended listings off the Dashboard/Telex", len(gone))
        finally:
            _verify_state.update(running=False, last=time.time())
            if _verify_state.pop("again", False):
                _verify_top_listings()
    threading.Thread(target=run, name="verify-top", daemon=True).start()


def _patch_cached(global_id: str, favorite: Optional[bool] = None, hidden: bool = False):
    """Applies a star / hide to the cached Dashboard and Telex lists in
    place, so those pages stay instant instead of rebuilding."""
    def lists():
        if _feed_cache.get("data") is not None:
            yield _feed_cache["data"]
        d = _index_cache.get("data")
        if d:
            yield d["no_comp"]
            yield d.get("old", [])
            yield d.get("usually_hidden", [])
            for g in d.get("shop_folds", []):
                yield g["items"]
            yield d["for_you"]
            yield d["deals"]
            for _, items in d["grouped"]:
                yield items
        for _, good, unpriced in (_telex_cache.get("groups") or []):
            yield good
            yield unpriced
        for items in (_deals_cache.get("data") or {}).values():
            yield items
        for g in _group_cache.get("data") or []:
            yield g["good"]
            yield g["unpriced"]
    for items in lists():
        for i in range(len(items) - 1, -1, -1):
            if items[i].get("global_id") == global_id:
                if hidden:
                    del items[i]
                elif favorite is not None:
                    items[i]["favorite"] = 1 if favorite else 0


def _snapshot_save(name: str, data) -> None:
    """Keeps the last result of a slow page build on disk, so right after a
    restart (every update) the page shows it instantly instead of making you
    wait 30-80s while everything is recalculated."""
    import pickle
    try:
        tmp = Path(f"/data/.snap_{name}.{threading.get_ident()}.tmp")
        tmp.write_bytes(pickle.dumps(data))
        tmp.replace(Path(f"/data/.snap_{name}.pkl"))
    except Exception:
        logging.exception("Couldn't save the %s snapshot", name)


def _snapshot_load(name: str, max_age: float = 3 * 3600):
    import pickle
    p = Path(f"/data/.snap_{name}.pkl")
    try:
        if time.time() - p.stat().st_mtime < max_age:
            return pickle.loads(p.read_bytes())
    except Exception:
        pass
    return None


_deals_cache: dict = {"key": None, "at": 0.0, "data": None}
_deals_state = {"running": False}
STEAL_LEVELS = (50, 60, 70, 80)
DEAL_AGES = (("1", "Today"), ("3", "3 days"), ("7", "This week"), ("30", "This month"), ("all", "Any age"),
             ("old", "Older than a week"), ("dropped", "📉 Price just cut"))
DEAL_PRICES = (("500-2000", "$500–$2,000"), ("0-500", "Under $500"), ("2000-", "$2,000+"), ("any", "Any price"))
# The owner wants fresh ads (last few days): anything posted more than a
# week ago goes to a collapsed "older" section on every page.
FRESH_DAYS = 7
BUDGET = (500, 2000)  # what the owner usually spends
# Pages are recalculated when something changes (a scrape finishes, you hide /
# star / change terms) — otherwise at most every 15 minutes.
PAGE_REFRESH = 900
# Facebook Marketplace and Craigslist come first: local sellers price
# lowest, and many ship these days.
_LOCAL_FIRST = ("FB Marketplace", "Craigslist", "OfferUp", "Kijiji", "FB —", "seattle group")


def _dropped_recently(l: dict, days: int = 7) -> bool:
    """The seller cut the price in the last week (usually a motivated seller)."""
    when = l.get("price_dropped_at")
    if not when or not l.get("previous_price"):
        return False
    return when >= (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def _fresh_order(l: dict):
    """Strictly newest post first (the owner asked for this on Deals and
    Steals); Facebook / Craigslist only win a tie."""
    a = l.get("age_days")
    a = 999 if a is None else a
    local = (l.get("source_name") or "").startswith(_LOCAL_FIRST)
    return (round(a, 3), not local)


def _age_days(l: dict) -> Optional[float]:
    """How long the ad has been up: the seller's posting date when the site
    gives one, else when Gear Scout first saw it."""
    for field in ("posted_at", "first_seen"):
        try:
            d = datetime.fromisoformat(l.get(field) or "")
        except (TypeError, ValueError):
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - d).total_seconds() / 86400)
    return None


def _all_deals(background: bool = False) -> dict:
    """Every stored listing still for sale that's 10%+ under its comp,
    double-checked against what other listings of the same gear ask (see
    scrapers/steals.py) — shared by the Deals and Steals pages. Takes ~20s
    over everything stored, so it's reused for 10 minutes unless something
    changed, rebuilt in the background, and kept warm."""
    key = (_data_version[0], _last_change_marker())
    if _deals_cache["key"] == key and time.time() - _deals_cache["at"] < PAGE_REFRESH:
        return _deals_cache["data"]
    if _deals_cache["data"] is None and not background:
        snap = _snapshot_load("deals")
        if snap is not None:
            _deals_cache.update(key=None, at=0.0, data=snap)
    # Something changed (a scrape running, a hide): show what we have right
    # away and rebuild in the background, instead of a blank page.
    if _deals_cache["data"] is not None and not background:
        if not _deals_state["running"]:
            def rebuild():
                _deals_state["running"] = True
                try:
                    with app.test_request_context("/deals"):
                        _all_deals(background=True)
                except Exception:
                    logging.exception("Deals rebuild failed")
                finally:
                    _deals_state["running"] = False
            threading.Thread(target=rebuild, name="deals-rebuild", daemon=True).start()
        return _deals_cache["data"]
    from scrapers.steals import find
    found = find(load_config_raw(), min_pct=10)
    data = {}
    for name in ("trusted", "rough"):
        items = _sf(_decorate(found[name]), "deals")  # display fields; drops your exclude words; same junk filter as Home
        for l in items:
            st = l["steal"]
            under_peers = st.get("peer") and st["peer"] < st["comp"]
            l["comp"] = {"pct": st["pct"], "ref": f"${st['ref']:,.0f}", "est": st["est"],
                         "label": "other listings of this gear" if under_peers else st["label"]}
            l["age_days"] = _age_days(l)
        data[name] = items
    try:
        Path("/data/shown_steals.txt").write_text("\n".join(dict.fromkeys(
            [l["url"] for l in data["trusted"] if l["comp"]["pct"] >= 60]
            + [l["url"] for l in data["rough"] if l["comp"]["pct"] >= 60][:60]
            + [l["url"] for l in data["trusted"] if (l["age_days"] or 99) <= 7][:150])))
    except OSError:
        pass
    _deals_cache.update(key=key, at=time.time(), data=data)
    _snapshot_save("deals", data)
    return data


def _steals(min_pct: int, background: bool = False) -> dict:
    """Listings 50%+ (or the chosen level) under used prices."""
    d = _all_deals(background)
    return {name: [l for l in d[name] if l["comp"]["pct"] >= min_pct] for name in ("trusted", "rough")}


WA_TAX = 0.107  # same WA sales-tax estimate as the Shopping list
BEST_FRESH_DAYS = 3  # default sort: biggest $ savings among ads this fresh, then the rest newest first


def _delivered_unit(l: dict):
    """(price + listed shipping) per piece, and whether shipping is known.
    Unknown shipping is flagged, never counted as zero. Local pickup counts as known (no shipping)."""
    unit = (l.get("steal") or {}).get("unit")
    ctx = l.get("price_ctx") or {}
    qty = max(1, ctx.get("qty") or 1)
    if not unit:  # not a Deals row: use the ad's own price, per piece
        own = l.get("unit")
        unit = own if isinstance(own, (int, float)) and not isinstance(own, bool) and own > 0 else None
        unit = unit or ctx.get("unit_value")
        if not unit:
            from scrapers.enrich import parse_price
            raw = l.get("price")  # sites sometimes hand over a number instead of "$1,200"
            raw = f"${raw}" if isinstance(raw, (int, float)) and not isinstance(raw, bool) else raw
            unit = (parse_price(raw if isinstance(raw, str) else None) or 0) / qty
    if not unit or unit <= 0:
        return None, True
    ship = l.get("shipping")
    if isinstance(ship, (int, float)) and not isinstance(ship, bool):
        return float(unit) + ship / qty, True
    from scrapers.ship_tag import ship_status
    local = (l.get("source_name") or "").startswith(_LOCAL_FIRST)
    known = local or ship_status(l.get("title"), l.get("description"), l.get("source_name")) != "ships"
    return float(unit), known


def _lowest_total(l: dict) -> float:
    d, _ = _delivered_unit(l)
    return (d if d is not None else 1e12) * (1 + WA_TAX)


def _sort_arg() -> str:
    try:
        return request.args.get("sort") or ""
    except RuntimeError:  # no request (background render)
        return ""


def _sort_is_lowest() -> bool:
    try:
        return request.args.get("sort") == "lowest"
    except RuntimeError:  # no request (background render)
        return False


def _is_ad(x) -> bool:
    return isinstance(x, dict) and isinstance(x.get("url"), str) and bool(x.get("title"))


def _row_ad(x):
    """The ad inside a page row: the ad itself, or the first item of an (ad, why) pair."""
    if _is_ad(x):
        return x
    if isinstance(x, (list, tuple)) and x and _is_ad(x[0]):
        return x[0]
    return None


def sort_lowest(value, depth: int = 0):
    """The ONE lowest-price sort for every ad page. Returns a copy of a page's template data in
    which every list of ads (however deep: strips, folds, per-source sections, (ad, why) pairs)
    is ordered by delivered price (price + listed shipping, per piece), cheapest first; ads with
    no price go last, ties keep their order. Nothing is added or removed, and cached data is not
    touched."""
    if depth > 6:
        return value
    if isinstance(value, dict) and not _is_ad(value):
        return {k: sort_lowest(v, depth + 1) if isinstance(v, (dict, list, tuple)) else v
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        items = [sort_lowest(x, depth + 1) if isinstance(x, (dict, list, tuple)) and not _is_ad(x) else x
                 for x in value]
        if len(items) > 1 and all(_row_ad(x) for x in items):
            items = sorted(items, key=lambda x: _lowest_total(_row_ad(x)))
        return items if isinstance(value, list) else tuple(items)
    return value




def _with_lowest_chips(pools: list[list]) -> list[list]:
    """Show-time copies of the cards with l['lowest_chip'] set: 'Lowest listed' when no other live
    listing of the same model (scrapers.enrich.model_key, same 60% parts guard as neighbour_compare)
    has a lower delivered price, else 'Cheaper: $X at <site>' with that ad's link."""
    from scrapers.enrich import model_key
    from scrapers.neighbour_compare import MIN_RATIO
    out = [[dict(l) for l in pool] for pool in pools]
    groups: dict = {}
    for pool in out:
        for l in pool:
            try:
                key = (model_key(l.get("title")) or "").strip()
                dv, known = _delivered_unit(l)
            except Exception:
                continue
            if key and dv:
                groups.setdefault(key, []).append((dv, known, l))
    for rows in groups.values():
        if len({id(r[2]) for r in rows}) < 2:
            continue
        for dv, known, l in rows:
            cheaper = [r for r in rows if r[2] is not l and r[2].get("url") != l.get("url")
                       and r[0] < dv and r[0] >= MIN_RATIO * dv]
            if cheaper:
                c = min(cheaper, key=lambda r: r[0])
                l["lowest_chip"] = {"kind": "cheaper", "price": c[0], "site": c[2].get("source_name") or "another site",
                                    "url": c[2].get("url"), "ship_unknown": not c[1]}
            else:
                l["lowest_chip"] = {"kind": "lowest", "ship_unknown": not known}
    return out


def _only_ships(listings):
    """Show-time only: keep ads that say the seller ships (scrapers/ship_tag.py)."""
    from scrapers.ship_tag import ship_status
    return [l for l in listings
            if ship_status(l.get("title"), l.get("description"), l.get("source_name")) == "ships"]


DEALS_BUDGET_CEILING = 5000  # Deals: ads priced above this go to the "Above your budget" fold


DEALS_LOADING_HTML = (
    '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<meta http-equiv="refresh" content="8"><title>Deals - loading</title></head>'
    '<body style="font-family:-apple-system,system-ui,sans-serif;padding:2rem;max-width:32rem;margin:auto">'
    '<h2>Deals is still loading</h2><p>Gear Scout just restarted and is rebuilding the Deals list. '
    'This page reloads by itself every few seconds.</p><p><a href="/">Back to Home</a></p></body></html>')
_deals_boot = {"thread": None}


def _deals_boot_start():
    """Starts (once) the background build of the Deals data and saved page. Never raises."""
    t = _deals_boot["thread"]
    if t is not None and t.is_alive():
        return
    t = threading.Thread(target=_deals_boot_build, name="deals-boot", daemon=True)
    _deals_boot["thread"] = t
    t.start()


def _deals_boot_build():
    try:
        _deals_prewarm()
    except Exception:
        logging.exception("Deals start-up build failed")


@app.route("/deals")
def deals():
    """Right after a restart: the saved copy of the page (or a short 'still loading' page when
    there is none) while the list rebuilds in the background. Filtered views and the
    background warm-up render for real."""
    if (not request.args and not request.headers.get("X-Warm") and not _page_warm["deals"].is_set()
            and time.time() - _started_at < PAGE_SNAPSHOT_WINDOW):
        saved = _page_saved("deals")
        if saved:
            _deals_boot_start()
            return saved
        _deals_boot_start()
        return DEALS_LOADING_HTML
    return _deals_render()


def _deals_render():
    # Opens on every deal, newest post first (the filters narrow it down).
    # It used to open on "last 3 days, $500–$2,000", which was often empty.
    age = request.args.get("age") or "all"
    age = age if age in dict(DEAL_AGES) else "all"
    price = request.args.get("price") or "any"
    price = price if price in dict(DEAL_PRICES) else "any"
    sort = request.args.get("sort") or "best"
    sort = "lowest" if sort == "cheap" else sort  # old links
    try:
        min_pct = int(request.args.get("min") or 50)
    except ValueError:
        min_pct = 50
    min_pct = min_pct if min_pct in STEAL_LEVELS else 50
    d = _all_deals()
    try:  # "Lowest listed" / "Cheaper: $X at site" chips (show-time copies; shared cache untouched)
        d = dict(zip(("trusted", "rough"), _with_lowest_chips([d["trusted"], d["rough"]])))
    except Exception:
        logging.exception("Deals: lowest-listed chips failed")
    lo, _, hi = price.partition("-")
    lo = 0 if price == "any" else float(lo or 0)
    hi = float(hi) if hi and price != "any" else 1e12

    def in_price(l):
        v = l["steal"].get("unit") or 0
        return lo <= v <= hi

    def keep(l):
        a = l.get("age_days")
        a = 0 if a is None else a
        if age == "dropped":
            return in_price(l) and _dropped_recently(l)
        return in_price(l) and (a > FRESH_DAYS if age == "old" else (age == "all" or a <= float(age)))
    trusted = [l for l in d["trusted"] if keep(l)]
    rough = [l for l in d["rough"] if keep(l)]
    def _best(l):  # biggest $ saved among ads from the last few days first, then the rest newest first
        a = l.get("age_days")
        a = 999 if a is None else a
        return (0, -l["steal"]["saved"], 0) if a <= BEST_FRESH_DAYS else (1, *_fresh_order(l))
    order = {"new": _fresh_order, "best": _best,
             "discount": lambda l: -(l.get("comp") or {}).get("pct", 0),
             "savings": lambda l: -l["steal"]["saved"],
             # lowest delivered total: price + listed shipping (per piece) + WA tax estimate
             "lowest": _lowest_total}
    if sort == "cuts":  # most price cuts first; ties keep the "best" order (show-time only)
        try:
            from scrapers.cut_streak import count_cuts as _cc
            from scrapers.store import price_history_for as _phf_cuts
            _gids = [l.get("global_id") for l in d["trusted"] + d["rough"] if l.get("global_id")]
            _hist = _phf_cuts(_gids) or {}
            order["cuts"] = lambda l: (-_cc(_hist.get(l.get("global_id"), [])), *_best(l))
        except Exception:
            logging.exception("Deals: most-price-cuts sort failed, using best order")
            order["cuts"] = _best
    if sort == "offer":  # 'price unchanged 14+ days' ads first; ties keep the "best" order (show-time only)
        try:
            from scrapers import same_price as _sp
            from scrapers.store import price_history_for as _phf_offer
            _gids = [l.get("global_id") for l in d["trusted"] + d["rough"] if l.get("global_id")]
            _hist = _phf_offer(_gids) or {}
            order["offer"] = lambda l: (0 if _sp.label(_hist.get(l.get("global_id"), []), l.get("first_seen")) else 1, *_best(l))
        except Exception:
            logging.exception("Deals: room-to-offer sort failed, using best order")
            order["offer"] = _best
    sort = sort if sort in order else "best"
    trusted.sort(key=order[sort])
    rough.sort(key=order[sort])
    counts = {k: sum(1 for l in d["trusted"] if in_price(l) and (
        _dropped_recently(l) if k == "dropped" else
        (lambda a: a > FRESH_DAYS if k == "old" else (k == "all" or a <= float(k)))(l.get("age_days") or 0)))
        for k, _ in DEAL_AGES}
    _verify_top_listings()
    kept = _fresh_lists({"trusted": trusted, "rough": rough})
    trusted, rough = kept["trusted"], kept["rough"]
    try:  # same ad listed twice with different titles: one card (show-time only)
        from scrapers.reposts import collapse_cross_site
        trusted, rough = collapse_cross_site(trusted), collapse_cross_site(rough)
    except Exception:
        logging.exception("Deals: duplicate-card folding failed")
    try:  # pair ad: the 'real price' line compares the pair with the pair value (show-time only;
        # fixes lines from an older saved page copy too)
        from scrapers.shipping_check import check as _sc, label as _sl, used_for_total as _uft
        from scrapers import market_value as _mvd
        from scrapers.enrich import parse_price
        for _l in trusted + rough:
            if not _l.get("ship_warn") or (_l.get("price_ctx") or {}).get("qty", 1) < 2:
                continue
            _p = parse_price(_l.get("price"))
            try:  # same per-piece value the card's "% under" line uses, times the piece count
                _uv = float(str((_l.get("comp") or {}).get("ref") or "").replace("$", "").replace(",", "")) \
                    * (_l.get("price_ctx") or {}).get("qty", 2)
            except ValueError:
                _uv = _uft(_l.get("title"), _l.get("description"), _p,
                           _mvd.value(_l.get("title"), _l.get("description"))[0])
            _l["ship_warn"] = _sl(_sc(_p, _l.get("shipping"), _uv)) or _l["ship_warn"]
    except Exception:
        logging.exception("Deals: pair real-price line failed")
    try:  # "% under" badge and the 10%+ list use ask + listed shipping, like the 'real price' line (show-time only)
        from scrapers.shipping_check import apply_delivered as _apply_dlv390
        for _l in trusted + rough:
            _apply_dlv390(_l)
        trusted = [l for l in trusted if l.get("favorite") or l["comp"]["pct"] >= 10]
        rough = [l for l in rough if l.get("favorite") or l["comp"]["pct"] >= 10]
    except Exception:
        logging.exception("Deals: delivered-price percent failed")
    trusted_cables = []
    try:  # cables/connectors: 2 cards in the main list, the rest fold into one card (show-time only)
        from scrapers.enrich import is_accessory_only as _is_acc_d
        from scrapers.wanted import is_cable_term as _is_cable_term_d
        from scrapers.home_new_filter import cap_cables
        def _cheap_acc(l):  # used value under $150 and not asked for on the Telex List
            if l.get("wanted"):
                return False
            try:
                ref = float(str((l.get("comp") or {}).get("ref") or "").replace("$", "").replace(",", ""))
            except ValueError:
                return False
            return ref < 150
        _is_cab = lambda l: ((not l.get("mic")) and (not _cable_wanted(l))
                             and _is_acc_d(l.get("title")) and _is_cable_term_d(l.get("title") or ""))
        trusted, cheap_cables = cap_cables(trusted, lambda l: _is_cab(l) and _cheap_acc(l), cap=0)
        trusted, trusted_cables = cap_cables(trusted, _is_cab, cap=2)
        trusted_cables = sorted(cheap_cables + trusted_cables, key=order[sort])
    except Exception:
        logging.exception("Deals: cable folding failed")
        trusted_cables = []
    # Steals band: trusted ads 50%+ (or ?min=) under used value, posted this week, newest first.
    # They leave the main list so no ad shows twice; older steals get their own folded section.
    def _is_steal(l):
        return l["comp"]["pct"] >= min_pct
    steals_band = sorted((l for l in trusted if _is_steal(l) and (l.get("age_days") or 0) <= FRESH_DAYS), key=_fresh_order)
    steals_old = [l for l in trusted if _is_steal(l) and (l.get("age_days") or 0) > FRESH_DAYS and age != "old"]
    taken = {id(l) for l in steals_band + steals_old}
    trusted = [l for l in trusted if id(l) not in taken]
    try:  # cheap items on the Telex List: say why they sit beside pro gear (copies, show-time only)
        from scrapers.telex_tag import needs_tag
        tag = lambda ls: [{**l, "telex_why": True} if needs_tag(l) else l for l in ls]
        trusted, trusted_cables, rough = tag(trusted), tag(trusted_cables), tag(rough)
        steals_band, steals_old = tag(steals_band), tag(steals_old)
    except Exception:
        logging.exception("Deals: Telex List tag failed")
    try:  # item 508: pair/lot titles get a tag and no single-unit deal comparison (copies, show-time only)
        from scrapers.home_pair_lot_check import mark_local as _mark_pl508
        trusted, trusted_cables, rough = _mark_pl508(trusted), _mark_pl508(trusted_cables), _mark_pl508(rough)
        steals_band, steals_old = _mark_pl508(steals_band), _mark_pl508(steals_old)
    except Exception:
        logging.exception("Deals: pair/lot tag failed")
    try:  # item 184: one card per model across the Deals strips (cheapest stays; show-time only, nothing deleted)
        from scrapers.enrich import model_key as _mk184, parse_price as _pp184
        from scrapers.home_new_filter import one_card_per_model as _ocpm184
        _res184 = _ocpm184([("steals_band", steals_band, None), ("steals_old", steals_old, None),
                            ("trusted", trusted, None), ("rough", rough, None)],
                           _mk184, lambda l: _pp184(l.get("price")))
        steals_band, steals_old = _res184["steals_band"][0], _res184["steals_old"][0]
        trusted, rough = _res184["trusted"][0], _res184["rough"][0]
    except Exception:
        logging.exception("Deals: one-card-per-model failed")
    ships = request.args.get("ships") == "1"
    ships_total = len(steals_band) + len(steals_old) + len(trusted) + len(trusted_cables) + len(rough)
    if ships:
        try:
            trusted, trusted_cables, rough = _only_ships(trusted), _only_ships(trusted_cables), _only_ships(rough)
            steals_band, steals_old = _only_ships(steals_band), _only_ships(steals_old)
        except Exception:
            logging.exception("Deals: ships-only filter failed")
    over_budget = []
    try:  # item 192: ads over ~$5,000 sit in a collapsed "Above your budget" section (show-time only; nothing hidden)
        from scrapers.enrich import parse_price as _pp192
        def _over192(l):
            p = _pp192(l.get("price"))
            return bool(p) and p > DEALS_BUDGET_CEILING and not l.get("favorite")
        _all192 = steals_band + steals_old + trusted + trusted_cables + rough
        over_budget = sorted({id(l): l for l in _all192 if _over192(l)}.values(), key=order[sort])
        if over_budget:
            steals_band = [l for l in steals_band if not _over192(l)]
            steals_old = [l for l in steals_old if not _over192(l)]
            trusted = [l for l in trusted if not _over192(l)]
            trusted_cables = [l for l in trusted_cables if not _over192(l)]
            rough = [l for l in rough if not _over192(l)]
    except Exception:
        logging.exception("Deals: above-budget section failed")
    try:  # item 534: the pricier of two live same-model cards links to the cheaper one (copies, show-time only)
        from scrapers.spread_note import annotate_many as _spread534
        steals_band, steals_old, trusted, trusted_cables, rough, over_budget = _spread534(
            steals_band, steals_old, trusted, trusted_cables, rough, over_budget)
    except Exception:
        logging.exception("Deals: spread note failed")
    return render_template("deals.html", trusted=trusted, trusted_cables=trusted_cables, rough=rough, age=age, sort=sort, ages=DEAL_AGES,
                           price=price, prices=DEAL_PRICES, counts=counts, rebuilding=_deals_state["running"],
                           ships=ships, ships_total=ships_total, steals_band=steals_band, steals_old=steals_old,
                           min_pct=min_pct, levels=STEAL_LEVELS, over_budget=over_budget)


@app.route("/steals/status")
def steals_status():
    """Whether the Steals list is up to date (kicks off a rebuild if not)."""
    try:
        min_pct = int(request.args.get("pct") or 50)
    except ValueError:
        min_pct = 50
    if _deals_cache["data"] is not None:
        _all_deals()
    return {"rebuilding": _deals_state["running"]}


@app.route("/steals")
def steals():
    """Steals now live at the top of Deals; old links and bookmarks land there."""
    try:
        pct = int(request.args.get("pct") or request.args.get("min") or 50)
    except ValueError:
        pct = 50
    pct = pct if pct in STEAL_LEVELS else 50
    return redirect(url_for("deals", min=pct, ships=1 if request.args.get("ships") == "1" else None))


@app.route("/outboard")
def outboard_page():
    """Outboard: classic comps / pres / EQs from the owner's buy list asking under used value."""
    from scrapers import outboard
    rows = []
    try:
        from scrapers import mic_focus
        found = {r["url"]: r for r in mic_focus.still_showing(_cached_find("outboard", outboard.find, load_config_raw()))}
        for l in _decorate(list(found.values())):
            src = found.get(l.get("url")) or {}
            l["outboard"], l["deal"] = src.get("outboard"), src.get("deal")
            l["_when"] = src.get("_when", "")
            rows.append(l)
        rows.sort(key=lambda r: (str(r["_when"])[:10], (r.get("deal") or {}).get("pct") or 0), reverse=True)
    except Exception:
        app.logger.exception("outboard page")
    fresh = []
    try:  # every fresh ad for the buy list at any price, so nothing priced near market goes unseen
        deal_urls = {r["url"] for r in rows}
        from scrapers import mic_focus
        fresh = [l for l in _decorate(mic_focus.still_showing(
            _cached_find("outboard_fresh", outboard.fresh_all, load_config_raw())))
                 if l.get("url") not in deal_urls]
        for l in fresh:
            l["outboard"] = l.get("outboard") or ""
    except Exception:
        app.logger.exception("outboard fresh list")
    ladders = []
    try:  # clone-vs-original ladder from the same (already freshness-filtered) ads; stored data only
        from scrapers import market_value as _MV, outboard_ladder
        ladders = outboard_ladder.build(list(rows) + list(fresh), _MV.value, limit=300)
    except Exception:
        app.logger.exception("outboard ladder")
    return render_template("outboard.html", rows=rows, fresh=fresh, ladders=ladders,
                           min_pct=outboard.MIN_PCT, days=outboard.DAYS)


def _hunt_sections(picked, sections, decorate=None):
    """Build item 562: decorate every lane's ads in ONE pass (the per-card work and the page-wide
    lookups such as the sold-photo scan used to run once per lane, 12 times on a cold build), then
    hand each ad back to its own lane. Same ads, same order, same fields as decorating lane by lane.
    The serial-repeat note keeps its per-lane lookup cap, so it is recomputed per lane."""
    decorate = decorate or _decorate
    by_lane, flat = {}, []
    for k, lst in picked.items():
        by_url = {r["url"]: r for r in lst}
        by_lane[k] = by_url
        flat.extend(by_url.values())
    done = {}
    for l in decorate(flat):
        done.setdefault(l.get("url"), l)
    out = {k: [] for k in sections}
    for k, by_url in by_lane.items():
        lane = [done[u] for u in by_url if u in done]
        for l in lane:
            l["hunt"] = (by_url.get(l.get("url")) or {}).get("hunt")
        if decorate is _decorate:
            try:
                from scrapers import serial_repeat
                _sr = serial_repeat.notes(lane)
                for l in lane:
                    l["serial_repeat"] = _sr.get(l.get("url"))
            except Exception:
                pass
        lane.sort(key=lambda l: ((l.get("hunt") or {}).get("price") or 0, str(l.get("url"))))
        out.setdefault(k, []).extend(lane)
    return out


def _only_lanes(result: dict, picked: dict) -> dict:
    """Just the lanes in `picked` from a _hunt_sections() answer. That answer lists EVERY lane (empty ones
    too), so merging it whole into the page's lanes would wipe the ones filled earlier (the U87 /
    Distressor / ... lanes were all empty on Hunt after the maker lanes were added)."""
    return {k: v for k, v in result.items() if k in picked}


HUNT_PAGE_TTL = 300  # item 568: decorated Hunt lanes are reused for 5 minutes
_hunt_page_cache: dict = {}  # name -> (built_at, value)
_hunt_page_lock = threading.Lock()
_hunt_page_building: set = set()


def _swr_cached(name: str, build, ttl: float = HUNT_PAGE_TTL):
    """Item 568: the decorated Hunt lanes took ~44s to rebuild on every open (only the raw finder
    was cached). Reuse the finished result for `ttl` seconds; one build at a time (a second open
    waits for it instead of rebuilding); once a copy exists, a stale one is shown at once while a
    background thread refreshes it, so an open never waits again."""
    ent = _hunt_page_cache.get(name)
    if ent and time.time() - ent[0] < ttl:
        return ent[1]
    if ent:
        with _hunt_page_lock:
            if name not in _hunt_page_building:
                _hunt_page_building.add(name)

                def work():
                    try:
                        _hunt_page_cache[name] = (time.time(), build())
                    except Exception:
                        logging.exception("%s: background refresh failed", name)
                    finally:
                        _hunt_page_building.discard(name)
                threading.Thread(target=work, name=f"{name}-swr", daemon=True).start()
        return ent[1]
    with _hunt_page_lock:  # first build: concurrent opens queue here and reuse the one result
        ent = _hunt_page_cache.get(name)
        if ent and time.time() - ent[0] < ttl:
            return ent[1]
        val = build()
        _hunt_page_cache[name] = (time.time(), val)
        return val


def _hunt_build(cfg) -> dict:
    """The slow part of /hunt: find, pick, decorate every lane, price chips, empty-lane notes."""
    from scrapers import hunt_board, mic_focus
    sections = {"u87": [], "distressor": [], "la2a": [], "c1176": [], "eqp1a": [], "console": [], "api500": [], "sonyc": [], "n1073": [], "wiring": [], "apollo": [], "ua610": [], "wardbeck": [], "audioscape": [], "tape": [], "eq": [], "phase2": []}
    _t0 = time.perf_counter()
    _ran = []  # filled only when the finder actually runs here (a cold build)

    def _hunt_find(cfg):
        _ran.append(1)
        return hunt_board.fresh_rows(cfg)
    try:
        rows = mic_focus.still_showing(_cached_find("hunt_board", _hunt_find, cfg))
        sections.update(_hunt_sections(hunt_board.select(rows), sections))
    except Exception:
        app.logger.exception("hunt page")
    maker_meta = {}
    try:  # item 584: a lane for each maker starred 2+ times that has no lane yet (stored data only)
        from scrapers.taste_score import star_titles
        _mk = hunt_board.starred_makers(star_titles())
        if _mk:
            _pk = hunt_board.maker_select(hunt_board.maker_rows(set(_mk)), _mk)
            _pk = {"maker:" + m: v for m, v in _pk.items() if v}
            if _pk:
                sections.update(_only_lanes(_hunt_sections(_pk, sections), _pk))
                maker_meta = {"maker:" + m: (hunt_board.maker_label(m), n) for m, n in _mk.items() if "maker:" + m in _pk}
    except Exception:
        app.logger.exception("hunt maker lanes")
    value_table = []
    try:
        value_table = hunt_board.value_table()
    except Exception:
        app.logger.exception("hunt value table")
    try:
        for _lane in ("wardbeck", "api500", "n1073"):
            for l in sections.get(_lane) or []:
                l["typical"] = hunt_board.typical_chip(l.get("title"), l["hunt"]["price"], l["hunt"].get("pair"), value_table)
    except Exception:
        app.logger.exception("hunt typical chips")
    try:  # item 570: small "posted N days ago" badge; one stored-data lookup, show-time only
        from scrapers import freshness
        _cards = [l for v in sections.values() for l in (v or []) if l.get("url")]
        _ages = freshness.posted_days([l["url"] for l in _cards]) if _cards else {}
        for l in _cards:
            l["age_days"] = _ages.get(l["url"])
            l["age_label"] = hunt_board.age_label(l["age_days"])
        for _lst in sections.values():  # item 571: same price -> freshest ad first
            if _lst:
                hunt_board.age_tiebreak(_lst)
    except Exception:
        app.logger.exception("hunt age badges")
    empty_lines = {}
    try:
        empty = [k for k, v in sections.items() if not v]
        if empty:
            for k, d in hunt_board.last_seen_days(empty).items():
                empty_lines[k] = hunt_board.last_seen_line(d)
    except Exception:
        app.logger.exception("hunt last seen")
    past_lines = {}
    try:  # item 586: last 3 stored copies for each empty lane, labelled as past ads
        if empty_lines:
            for k, items in hunt_board.past_copies(list(empty_lines)).items():
                if items:
                    past_lines[k] = [hunt_board.past_line(i) for i in items]
    except Exception:
        app.logger.exception("hunt past ads")
    app.logger.info("hunt page built in %.2fs (%s)", time.perf_counter() - _t0, "cold" if _ran else "warm")
    return {"sections": sections, "value_table": value_table, "empty_lines": empty_lines, "maker_meta": maker_meta,
            "past_lines": past_lines}


@app.route("/hunt")
def hunt_page():
    """U87 and Distressor hunt board: cheapest fresh live ones against the owner's budget (show-time only)."""
    from scrapers import hunt_board, mic_focus
    data = _swr_cached("hunt_page", lambda: _hunt_build(load_config_raw()))
    value_table, empty_lines = data["value_table"], data["empty_lines"]
    sections = {k: list(v) for k, v in data["sections"].items()}
    try:  # hidden / sold since the build drop out as the page opens (one lookup for all lanes)
        keep = {id(r) for r in mic_focus.still_showing([r for v in sections.values() for r in v])}
        sections = {k: [r for r in v if id(r) in keep] for k, v in sections.items()}
    except Exception:
        app.logger.exception("hunt still showing")
    hunt_total = sum(len(v) for v in sections.values())
    hunt_lanes = sum(1 for v in sections.values() if v)
    maker_lanes = [("%s (you starred %d)" % (lab, n), sections[k], "", "maker") for k, (lab, n) in (data.get("maker_meta") or {}).items() if sections.get(k)]
    changes = {}
    try:  # item 585: "N new, N gone, N cut since you last opened" per lane (stored data, cached, 7 days)
        since = _browser_visit("hunt")
        changes = {k: hunt_board.changes_line(v) for k, v in hunt_board.lane_changes(since).items()}
        for k, (lab, n) in (data.get("maker_meta") or {}).items():  # maker lanes are matched by their heading
            if changes.get(k):
                changes["%s (you starred %d)" % (lab, n)] = changes[k]
    except Exception:
        app.logger.exception("hunt changes line")
    return render_template("hunt.html", changes=changes, empty_lines=empty_lines, past=data.get("past_lines", {}), maker_lanes=maker_lanes, value_table=value_table,
                           hunt_total=hunt_total, hunt_lanes=hunt_lanes, u87=sections["u87"], distressors=sections["distressor"],
                           u87_single=hunt_board.U87_SINGLE, dist_single=hunt_board.DIST_SINGLE,
                           dist_pair=hunt_board.DIST_PAIR, la2a=sections["la2a"],
                           la2a_single=hunt_board.LA2A_SINGLE, la2a_pair=hunt_board.LA2A_PAIR,
                           c1176=sections["c1176"], c1176_single=hunt_board.C1176_SINGLE,
                           c1176_pair=hunt_board.C1176_PAIR, eqp1a=sections["eqp1a"],
                           eqp_single=hunt_board.EQP_SINGLE, eqp_pair=hunt_board.EQP_PAIR,
                           console=sections["console"], console_line=hunt_board.CONSOLE_LINE,
                           api500=sections["api500"], api500_single=hunt_board.API500_SINGLE,
                           api500_pair=hunt_board.API500_PAIR, sonyc=sections["sonyc"], n1073=sections["n1073"],
                           wiring=sections["wiring"], apollo=sections["apollo"], ua610=sections["ua610"],
                           wardbeck=sections["wardbeck"], audioscape=sections["audioscape"], tape=sections["tape"], eq=sections["eq"], phase2=sections["phase2"])


def _fresh_unlisted(cfg) -> list:
    """Fresh, in-budget ads for your search words that the Dashboard drops because they aren't 10%+
    under their comp (about 300 in 3 days, Nov 23). Same freshness rule as everywhere; nothing hidden
    that was sold, hidden or a duplicate. Auctions and clearly overpriced ads (scrapers/overpriced.py)
    are left out. Newest first."""
    from scrapers import freshness, overpriced
    from scrapers.market import load_market
    from scrapers.enrich import is_relevant, parse_price
    from scrapers.learning import keywords_with_learned
    terms = tuple(keywords_with_learned(cfg))
    cut = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    rows = [l for l in recent_listings(limit=3000)
            if (l.get("first_seen") or "") >= cut and not l.get("hidden") and not l.get("sold")
            and not l.get("duplicate") and not l.get("pending") and not l.get("is_auction")
            and is_relevant(l.get("title"), l.get("price"), terms)]
    rows = freshness.keep(rows)
    dec = _decorate(rows)
    worth, no_comp = _apply_comp_rule(list(dec))
    shown = {id(x) for x in worth + no_comp}
    lost = [l for l in dec if id(l) not in shown and 300 <= (parse_price(l.get("price")) or 0) <= BUDGET[1] * 1.3
            and not str(l.get("price") or "").startswith("C$") and not l.get("is_auction")]
    try:
        market, index, similar = load_market(), _price_index(), similar_index()
        lost = [l for l in lost if not overpriced.check(l, best_comp(l, market, index, similar, None, None))]
    except Exception:
        logging.exception("Fresh: overpriced check failed")
    lost.sort(key=lambda l: l.get("first_seen") or "", reverse=True)
    return lost[:200]


FRESH_FIRST = 48  # cards sent with the page; the rest load when "Show all" is tapped


@app.route("/fresh")
def fresh_page():
    """Fresh, in-budget ads that aren't deals (or overpriced), so they aren't hidden from you."""
    items = []
    try:
        from scrapers import freshness, mic_focus
        items = freshness.keep(mic_focus.still_showing(  # re-checked as the page opens
            _cached_find("fresh_unlisted", _fresh_unlisted, load_config_raw(), ttl=600)))
    except Exception:
        app.logger.exception("fresh page")
    return render_template("fresh.html", items=items, first=FRESH_FIRST)


_group_cache: dict = {"key": None, "at": 0.0, "data": None, "running": False}


def _telex_group_lists(cfg) -> Optional[list]:
    """Imported model groups on the Telex List, each as one combined list
    (cheapest first, 10%+ under comp). Hundreds of models take ~30s to
    match, so this is rebuilt in the background every 15 minutes (or when
    the group changes) and the page shows the last result meanwhile.
    None = not ready yet."""
    from scrapers.telex import groups as telex_groups
    gs = telex_groups(cfg)
    key = tuple((n, tuple(ts)) for n, ts in gs)
    fresh = _group_cache["key"] == key and time.time() - _group_cache["at"] < 900
    if not fresh and not _group_cache["running"]:
        def build():
            _group_cache["running"] = True
            try:
                out = []
                with app.test_request_context("/telex"):
                    for name, ts in gs:
                        good, unpriced, seen_g, seen_u = [], [], set(), set()
                        for term, g, u in _telex_matches(ts, strict=True, note=False):
                            for r in g:
                                if r["url"] not in seen_g:
                                    seen_g.add(r["url"])
                                    r["telex_term"] = term
                                    good.append(r)
                            for r in u:
                                if r["url"] not in seen_u:
                                    seen_u.add(r["url"])
                                    unpriced.append(r)
                        from scrapers.enrich import parse_price
                        good.sort(key=lambda r: parse_price(r.get("price")) or 0)
                        hit_terms = {r["telex_term"] for r in good}
                        out.append({"name": name, "terms": ts, "good": good,
                                    "unpriced": [r for r in unpriced if r["url"] not in seen_g],
                                    "hit_terms": len(hit_terms)})
                _group_cache.update(key=key, at=time.time(), data=out)
                try:
                    Path("/data/shown_telex_groups.txt").write_text(
                        "\n".join(dict.fromkeys(r["url"] for g in out for r in g["good"][:60])))
                except OSError:
                    pass
            except Exception:
                logging.exception("Telex group matching failed")
            finally:
                _group_cache["running"] = False
        threading.Thread(target=build, name="telex-groups", daemon=True).start()
    if _group_cache["data"] is None:
        return None
    # Groups removed since the last build drop off right away.
    names = {n for n, _ in gs}
    return [g for g in _group_cache["data"] if g["name"] in names]


@app.route("/telex/group/remove", methods=["POST"])
def telex_group_remove():
    name = request.form.get("name", "")
    cfg = load_config_for_edit()
    cfg["telex_groups"] = [g for g in (cfg.get("telex_groups") or []) if g.get("name") != name]
    save_config_raw(cfg)
    _data_changed()
    return redirect(url_for("telex"))


# ---------------------------------------------------------------------------
# Sweetwater stepper: Sweetwater's used gear (Gear Exchange) blocks automated
# browsers with a "press & hold" human check, so Gear Scout can't search it
# itself. This page walks your Telex terms one at a time and opens each
# search in a Sweetwater tab in YOUR browser (on a timer or with Next), and
# remembers which terms you've checked and what you found.
# ---------------------------------------------------------------------------

SWEETWATER_FILE = Path("/data/sweetwater_stepper.json")
SWEETWATER_URL = "https://www.sweetwater.com/used/listings?query={q}"


def _sw_state() -> dict:
    try:
        return json.loads(SWEETWATER_FILE.read_text())
    except Exception:
        return {}


# Sweetwater allows 25 saved searches with email alerts. These 25 cover 57 of
# the Telex terms (one brand search catches several terms); "covers" is
# matched against your current Telex List so the page stays accurate.
SWEETWATER_SAVED = [
    ("Golden Age", ["Golden age", "Ga-47", "Golden age premier", "Golden Age Project R1", "Golden Age Project R1 ST", "golden age r1 tube"]),
    ("Neutrik", ["Neutrik NC3FXX", "Neutrik NC3MXX", "Neutrik NC3FD", "Neutrik NC3MD", "Neutrik NA3FDM", "Neutrik NP3X", "Neutrik NE8FDP", "Neutrik NYS-SPP-L1"]),
    ("Audioscape", ["audioscape", "Audioscape SSL", "audioscape opto", "audioscape as-2a"]),
    ("Hosa", ["Hosa DTP-805", "Hosa CSS-805", "Hosa STX-807F", "Hosa XLR-807"]),
    ("snake", ["DB25 snake", "TRS snake", "XLR snake", "XLR to TRS snake"]),
    ("United Studio Technologies", ["united audio mic", "United twin 48", "united fet 47"]),
    ("Stam", ["stam", "stam sa-47"]),
    ("Peluso", ["peluso", "peluso p24"]),
    ("CAPI", ["CAPI BT-50", "CAPI VM28"]),
    ("Voodoo VR2", ["se voodoo vr2", "Vr2 voodoo pair"]),
    ("WA-19", ["Wa-19", "warm wa-19"]),
    ("BeesNeez", ["beesneez", "beezneez"]),
    ("Flickinger", ["flickinger", "flick 500"]),
    ("ribbon microphone", ["Ribbon mic", "stereo ribbon mic"]),
    ("Distressor", ["Distressor"]),
    ("Avalon 737", ["Avalon 737"]),
    ("HEDD Type 20", ["HEDD 20 MKII"]),
    ("Neumann KH 310", ["KH 310 II"]),
    ("Telefunken TF17", ["telefunken tf17"]),
    ("Tonelux", ["tonelux jc37"]),
    ("AKG D12", ["d12 akg"]),
    ("Vanguard V13", ["Vanguard V13"]),
    ("Seventh Circle Audio", ["seventh circle audio"]),
    ("Sebatron", ["sebatron"]),
    ("Cloudlifter", ["Cloudlifter cl-4"]),
]


@app.route("/sweetwater/setup", methods=["POST"])
def sweetwater_setup():
    """Ticks a saved search off the one-time Sweetwater alert setup list."""
    data = request.get_json(silent=True) or {}
    name = str(data.get("search") or "")[:100]
    if name:
        st = _sw_state()
        done = st.setdefault("setup", {})
        if data.get("done"):
            done[name] = datetime.now(timezone.utc).isoformat()
        else:
            done.pop(name, None)
        try:
            SWEETWATER_FILE.write_text(json.dumps(st))
        except OSError:
            pass
    return jsonify(ok=True)


@app.route("/sweetwater")
def sweetwater():
    from urllib.parse import quote_plus
    from scrapers import wanted
    st = _sw_state()
    marks = st.get("terms") or {}
    rows = []
    for t in wanted.terms(load_config_raw()):
        m = marks.get(t) or {}
        rows.append({"term": t, "url": SWEETWATER_URL.format(q=quote_plus(t)), "checked": m.get("at"),
                     "ago": _ago(m.get("at")), "result": m.get("result"), "note": m.get("note", "")})
    # Least recently checked first, so each pass picks up where you left off.
    rows.sort(key=lambda r: r["checked"] or "")
    checked = sum(1 for r in rows if r["checked"])
    have = {t.lower(): t for t in (r["term"] for r in rows)}
    done = st.get("setup") or {}
    saved = [{"search": s, "url": SWEETWATER_URL.format(q=quote_plus(s)), "done": s in done,
              "covers": [have[c.lower()] for c in cov if c.lower() in have]} for s, cov in SWEETWATER_SAVED]
    covered = {c.lower() for s in saved for c in s["covers"]}
    uncovered = [r["term"] for r in rows if r["term"].lower() not in covered]
    return render_template("sweetwater.html", rows=rows, checked=checked,
                           found=sum(1 for r in rows if r["result"] == "found"),
                           saved=saved, n_covered=len(covered), uncovered=sorted(uncovered, key=str.lower),
                           n_setup=sum(1 for s in saved if s["done"]))


@app.route("/sweetwater/mark", methods=["POST"])
def sweetwater_mark():
    data = request.get_json(silent=True) or request.form
    term = str(data.get("term") or "").strip()[:200]
    result = data.get("result") if data.get("result") in ("found", "none", "opened") else "opened"
    if term:
        st = _sw_state()
        terms = st.setdefault("terms", {})
        prev = terms.get(term) or {}
        terms[term] = {"at": datetime.now(timezone.utc).isoformat(),
                       # Just opening it doesn't undo an earlier "found".
                       "result": prev.get("result") if result == "opened" and prev.get("result") == "found" else result,
                       "note": str(data.get("note") if data.get("note") is not None else prev.get("note", ""))[:300]}
        try:
            SWEETWATER_FILE.write_text(json.dumps(st))
        except OSError:
            pass
    return jsonify(ok=True)


@app.route("/telex")
def telex():
    """The Telex List page. Building it (hundreds of cards) takes ~40 s on the first open after a
    restart, so the plain page shows the last saved copy until a fresh one is ready (same as
    Meetup); the warm-up keeps a saved copy current. Sorted views (?sort=...) build directly."""
    if request.args or request.headers.get("X-Warm"):
        return _telex_render()
    return _page_fast("telex", _telex_render)


def _telex_render():
    """Your Telex List (= Wanted list) term by term. Built from the same
    listings as the Feed — every match at any price, newest post first (or
    cheapest first), deals marked — so the two pages always agree."""
    cfg = load_config_raw()
    terms = _telex_terms(cfg)  # entries as you typed them (a few hold several terms)
    from scrapers.enrich import parse_price
    sort = "cheap" if request.args.get("sort") == "cheap" else "new"
    age = lambda r: r.get("age_days") if r.get("age_days") is not None else 999
    unit = lambda r: (r.get("price_ctx") or {}).get("unit_value") or parse_price(r.get("price")) or 1e12
    from scrapers.fb_twins import hide_twins
    from scrapers.term_timer import newest_age_label
    items = hide_twins(_feed_items(cfg))  # Facebook ad-twins: newest only (display only)
    _mark_lowest(items)
    view, new_all, feed_counts = [], {}, {}
    for entry in terms:
        parts = {p.strip() for p in entry.split(",") if p.strip()}
        its = [l for l in items if parts & set(l["wanted"])]  # already newest first
        if sort == "cheap":
            its = sorted(its, key=unit)
        # The cheapest working one of each model (the overall cheapest pulses
        # gold) goes first, cheapest first, however old.
        lowest, rest = _pinned_first(its, parts)
        if sort == "cheap":
            # Cheapest first means every ad still for sale, however old.
            fresh, old = lowest + sorted(rest, key=lambda r: r.get("total") or r.get("unit") or 1e12), []
        else:
            fresh = lowest + [r for r in rest if age(r) <= FRESH_DAYS]
            old = [r for r in rest if age(r) > FRESH_DAYS]
        new = [r for r in fresh if age(r) <= 2]
        for r in new:
            new_all.setdefault(r["url"], (r, entry))
        feed_counts[entry] = len(its)
        view.append({"term": entry, "all_items": its, "fresh": fresh, "old": old, "unpriced": [],
                     "new_count": len(new), "newest_label": newest_age_label(its)})
    view.sort(key=lambda v: v["new_count"] == 0)  # stable: keeps your order otherwise
    new_items = sorted(new_all.values(), key=lambda x: age(x[0]))
    _cut_prefetch([r for v in view for r in v["fresh"] + v["old"]])  # one query, not one per card
    from scrapers.telex import state as telex_state
    from scrapers.telex import groups as telex_groups
    try:
        from scrapers.telex_suggest import suggest_terms
        sharper = suggest_terms(terms, [f.get("title") for f in favorite_listings(limit=300)],
                                term_for=_telex_term_for)
    except Exception:
        logging.exception("Sharper terms failed")
        sharper = []
    try:
        from scrapers.searched_suggest import suggest as searched_suggest
        searched = searched_suggest(terms)
    except Exception:
        logging.exception("Searched-model suggestions failed")
        searched = []
    from scrapers.lowest_seen import build as lowest_seen_build
    from scrapers.ad_life import build as ad_life_build
    return render_template("telex.html", sharper=sharper, searched=searched,feed_counts=feed_counts, terms=terms, view=view, new_items=new_items,
                           lowest_seen=lowest_seen_build(view), ad_life=ad_life_build(view),
                           sort=sort, total=sum(feed_counts.values()), sweep=telex_state(),
                           model_groups=_telex_group_lists(cfg), has_groups=bool(telex_groups(cfg)))


TELEX_STATUS_PATH = Path("/data/telex_status.json")
_telex_thread = None


def _run_telex_job(terms: list[str], fast_only: bool):
    from scrapers.telex import search_term
    started = time.time()
    cfg = load_config_raw()
    found = new = 0

    def write(state, **extra):
        TELEX_STATUS_PATH.write_text(json.dumps({"state": state, "started": started, "found": found,
                                                 "new": new, "fast_only": fast_only, **extra}))
    try:
        try:
            from scrapers.market import refresh_telex_term_values
            refresh_telex_term_values(terms)
        except Exception:
            logging.exception("Telex term price lookup failed")
        # Fast sites answer in a second or two, so several terms run at once;
        # a Facebook search (one term, "Search everywhere") runs on its own.
        from concurrent.futures import ThreadPoolExecutor, as_completed
        done = 0
        write("running", done=0, total=len(terms), current_source=terms[0])
        with ThreadPoolExecutor(max_workers=3 if fast_only else 1, thread_name_prefix="telex") as pool:
            futures = {pool.submit(search_term, term, cfg, None, fast_only): term for term in terms}
            for fut in as_completed(futures):
                res = fut.result()
                found += res["found"]
                new += res["new"]
                done += 1
                write("running", done=done, total=len(terms), current_source=futures[fut])
        write("done", done=len(terms), total=len(terms))
        _data_changed()
        _terms_changed(terms)  # their Price Board rows include what the search just found
    except Exception as e:
        logging.exception("Telex search failed")
        write("failed", reason=str(e))


@app.route("/telex/scrape", methods=["POST"])
def telex_scrape():
    """Search all Telex terms on the fast sites, or one term everywhere."""
    global _telex_thread
    from scrapers.telex import terms as telex_terms
    one = request.form.get("term", "").strip()
    terms = [one] if one else telex_terms(load_config_raw())
    if terms and (_telex_thread is None or not _telex_thread.is_alive()):
        TELEX_STATUS_PATH.write_text(json.dumps({"state": "running", "started": time.time(),
                                                 "done": 0, "total": len(terms)}))
        _telex_thread = threading.Thread(target=_run_telex_job, args=(terms, not one), daemon=True)
        _telex_thread.start()
    return redirect(url_for("telex"))


@app.route("/telex/status")
def telex_status():
    try:
        st = json.loads(TELEX_STATUS_PATH.read_text())
    except Exception:
        return {"state": "idle"}
    # "Running" with no search actually running here (the dashboard was
    # restarted mid-search): say so instead of spinning forever.
    if st.get("state") == "running" and (_telex_thread is None or not _telex_thread.is_alive()):
        st = {"state": "failed", "reason": "That search was interrupted (Gear Scout restarted) — run it again."}
        TELEX_STATUS_PATH.write_text(json.dumps(st))
    return st


def _terms_changed(added: list[str] | None = None) -> None:
    """After a Telex term is added or removed: update only what that term
    touches — its Price Board row (in the background, a few seconds) — instead
    of recalculating everything. The Feed, the Telex page and the deals
    (which follow the Wanted list) refresh on their next load."""
    _data_changed()
    # Several adds/removes in a row (one after the other) used to start one
    # minute-long Price Board rebuild EACH, all at once — the site hung.
    # Now: one rebuild, a little after the last change.
    with _board_lock:
        _board_state["due"] = time.time() + 20
        _board_state["terms"] |= set(added or [])
        if _board_state["running"]:
            return
        _board_state["running"] = True

    def run():
        try:
            while True:
                wait = _board_state["due"] - time.time()
                if wait > 0:
                    time.sleep(min(wait, 5))
                    continue
                with _board_lock:
                    terms = list(_board_state["terms"])
                    _board_state["terms"] = set()
                    due = _board_state["due"]
                try:
                    from scrapers import board
                    board.build(load_config_raw(), only=terms)
                except Exception:
                    logging.exception("Price Board update for changed terms failed")
                with _board_lock:
                    if _board_state["due"] == due and not _board_state["terms"]:
                        _board_state["running"] = False
                        return
        except Exception:
            _board_state["running"] = False
    threading.Thread(target=run, name="board-terms", daemon=True).start()


_board_lock = threading.Lock()
_board_state: dict = {"due": 0.0, "terms": set(), "running": False}


@app.route("/telex/add", methods=["POST"])
def telex_add():
    # No full recalculation: the Telex page works out only the new term(s);
    # Dashboard and Deals pick the term up on their regular refresh.
    new = [l.strip() for l in request.form.get("terms", "").splitlines() if l.strip()]
    if new:
        cfg = load_config_for_edit()
        terms = list(cfg.get("telex_list") or [])
        lower = {str(t).lower() for t in terms}
        for t in new:
            if t.lower() not in lower:
                terms.append(t)
                lower.add(t.lower())
        cfg["telex_list"] = terms
        save_config_raw(cfg)
        _terms_changed(new)
        # Search the new term(s) right away on the fast sites and eBay
        # (Facebook follows in the all-day rotation), so they show up on the
        # Feed within a minute instead of at the next 30-minute cycle.
        global _telex_thread
        if _telex_thread is None or not _telex_thread.is_alive():
            TELEX_STATUS_PATH.write_text(json.dumps({"state": "running", "started": time.time(),
                                                     "done": 0, "total": len(new)}))
            _telex_thread = threading.Thread(target=_run_telex_job, args=(new, True), daemon=True)
            _telex_thread.start()
    return redirect(url_for("telex"))


def _telex_term_for(title: str) -> Optional[str]:
    """The Telex term for a listing: brand + model ("neumann U87 ai"), or
    its first few meaningful words when there's no model number."""
    from scrapers.enrich import model_query, title_query
    q = model_query(title)
    if q:
        return q.strip()
    words = (title_query(title) or "").split()
    return " ".join(words[:4]) or None


@app.route("/telex/add-from-listing", methods=["POST"])
def telex_add_from_listing():
    """One-click "add to Telex" from any listing card."""
    global _telex_thread
    term = _telex_term_for(request.form.get("title", ""))
    if not term:
        return jsonify({"ok": False, "message": "Couldn't work out a search term for this one."}), 400
    cfg = load_config_for_edit()
    terms = list(cfg.get("telex_list") or [])
    already = term.lower() in (str(t).lower() for t in terms)
    if not already:
        cfg["telex_list"] = terms + [term]
        save_config_raw(cfg)
        _terms_changed([term])
        # Search it right away on the fast sites (the hourly rotation adds
        # Facebook later), if no other Telex search is running.
        if _telex_thread is None or not _telex_thread.is_alive():
            TELEX_STATUS_PATH.write_text(json.dumps({"state": "running", "started": time.time(),
                                                     "done": 0, "total": 1}))
            _telex_thread = threading.Thread(target=_run_telex_job, args=([term], True), daemon=True)
            _telex_thread.start()
    return jsonify({"ok": True, "term": term, "already": already,
                    "message": (f"“{term}” is already on your Telex List" if already
                                else f"Added “{term}” to your Telex List — searching now")})


@app.route("/telex/remove", methods=["POST"])
def telex_remove():
    term = request.form.get("term", "").strip()
    cfg = load_config_for_edit()
    cfg["telex_list"] = [t for t in (cfg.get("telex_list") or []) if str(t).strip() != term]
    save_config_raw(cfg)
    _terms_changed([])
    return redirect(url_for("telex"))


@app.route("/whats-new")
def whats_new():
    try:
        entries = json.loads((Path(app.static_folder) / "changelog.json").read_text())
    except Exception:
        entries = []
    return render_template("whats_new.html", entries=entries)


@app.route("/ask")
def ask_page():
    cfg = load_config_raw()
    from scrapers.assistant import list_alerts
    return render_template("ask.html", has_key=bool(((cfg.get("ai") or {}).get("gemini_api_key") or "").strip()),
                           alerts=list_alerts())


def _answer_html(text: str, n: int) -> str:
    """Gemini's answer as simple HTML: paragraphs, **bold**, bullet lines,
    and [#n] citations as links to the listing cards below."""
    from html import escape
    t = escape(text or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    turn = request.form.get("turn", "0")
    t = re.sub(r"\[#(\d+)\]", lambda m: f'<a href="#ask-{turn}-{m.group(1)}">[#{m.group(1)}]</a>'
               if 1 <= int(m.group(1)) <= n else m.group(0), t)
    lines, html, in_list = t.split("\n"), [], False
    for line in lines:
        bullet = re.match(r"\s*[-*•]\s+(.*)", line)
        if bullet:
            if not in_list:
                html.append("<ul>")
                in_list = True
            html.append(f"<li>{bullet.group(1)}</li>")
        else:
            if in_list:
                html.append("</ul>")
                in_list = False
            if line.strip():
                html.append(f"<p>{line}</p>")
    if in_list:
        html.append("</ul>")
    return "".join(html)


def _assistant_add_telex(term: str):
    cfg = load_config_for_edit()
    terms = list(cfg.get("telex_list") or [])
    if term.lower() not in (str(t).lower() for t in terms):
        cfg["telex_list"] = terms + [term]
        save_config_raw(cfg)
        _terms_changed([term])


def _assistant_live_search(term: str):
    global _live_search_thread
    if _live_search_thread is None or not _live_search_thread.is_alive():
        _write_live_search_status({"state": "running", "query": term, "done": 0, "total": 0, "current_source": None})
        _live_search_thread = threading.Thread(target=_run_live_search_job, args=(term,), daemon=True)
        _live_search_thread.start()


@app.route("/ai/verdict", methods=["POST"])
def ai_verdict():
    from scrapers.assistant import verdict
    try:
        return jsonify({"ok": True, **verdict(request.form.get("global_id", ""), load_config_raw())})
    except (PermissionError, RuntimeError) as e:
        return jsonify({"ok": False, "message": str(e)})
    except Exception:
        logging.exception("AI verdict failed")
        return jsonify({"ok": False, "message": "Something went wrong talking to Gemini — try again."})


@app.route("/pickup", methods=["GET", "POST"])
def pickup_page():
    """Pickup-day photo check: read only, the photo is never saved (scrapers/pickup_photo.py)."""
    from scrapers import pickup_photo
    key = ((load_config_raw().get("ai") or {}).get("gemini_api_key") or "").strip()
    ctx = {"has_key": bool(key), "error": None, "result": None, "ad_text": ""}
    if request.method == "POST":
        ad_text = (request.form.get("ad") or "")[:500]
        ctx["ad_text"] = ad_text
        f = request.files.get("photo")
        data = f.read(pickup_photo.MAX_BYTES + 1) if f else b""
        res = pickup_photo.analyze(key, data, ad_text)
        ctx["error"] = res.get("error")
        ctx["result"] = None if res.get("error") else res
    return render_template("pickup.html", **ctx)


@app.route("/ask/alerts/remove", methods=["POST"])
def ask_alert_remove():
    from scrapers.assistant import remove_alert
    remove_alert(request.form.get("term", ""))
    return redirect(url_for("ask_page"))


@app.route("/ask/query", methods=["POST"])
def ask_query():
    import scrapers.assistant as A
    A.add_telex_term, A.start_live_search = _assistant_add_telex, _assistant_live_search
    try:
        history = json.loads(request.form.get("history") or "[]")
        prev_ids = json.loads(request.form.get("prev_ids") or "[]")
    except ValueError:
        history, prev_ids = [], []
    try:
        res = A.ask(request.form.get("q", ""), load_config_raw(), history=history, previous_ids=prev_ids)
    except Exception as e:
        logging.exception("Ask AI failed")
        return render_template("_ask_answer.html", error=str(e) if isinstance(e, (PermissionError, RuntimeError))
                               else "Something went wrong talking to Gemini — try again.")
    _decorate(res["listings"])  # adds display fields in place
    return render_template("_ask_answer.html", answer_html=_answer_html(res["answer"], len(res["listings"])),
                           listings=res["listings"], plan=res.get("plan") or {}, error=None,
                           question=request.form.get("q", ""), answer_text=res["answer"],
                           ids=[l.get("global_id") for l in res["listings"]],
                           turn=request.form.get("turn", "0"))


@app.route("/settings/ai", methods=["POST"])
def settings_ai():
    key = request.form.get("gemini_api_key", "").strip()
    cfg = load_config_for_edit()
    ai = cfg.setdefault("ai", {})
    if request.form.get("remove") == "1":
        ai["gemini_api_key"] = ""
    elif key:
        ai["gemini_api_key"] = key
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="ai"))


@app.route("/learning")
def learning_page():
    # Rebuilding it recomputes the taste profile, source scoreboard and seller speeds from the
    # whole listings table (many seconds). A build is reused for HTML_TTL seconds (the warm-up
    # keeps one ready); any change you make is a POST, which clears it at once.
    return _ttl_html("learning", _learning_render)


def _learning_render():
    from scrapers import learning as L
    cfg = load_config_raw()
    t = L.taste(max_age_seconds=0)
    enabled = [s for s in cfg.get("sources", []) if s.get("enabled", True)]
    _, skipped = L.skip_on_light_runs(enabled)
    return render_template(
        "learning.html",
        taste=t, min_favs=L.MIN_FAVORITES_FOR_TASTE,
        likes=t.top(24, positive=True), dislikes=t.top(16, positive=False),
        terms=L.learned_terms(),
        groups=L.group_suggestions(cfg),
        excludes=L.exclude_suggestions(cfg),
        board=L.source_scoreboard(), skipped=set(skipped),
        fast=L.fast_sellers(), sales_known=len(L.sale_stats()),
        fb_terms=_fb_term_learning(),
    )


def _fb_term_learning() -> dict:
    from scrapers import fb_posts_background as fbbg
    from scrapers.store import _conn
    with _conn() as conn:
        stats = fbbg._term_stats(conn)
    productive = sorted(((t, s) for t, s in stats.items() if s["hits"]),
                        key=lambda x: -x[1]["hits"])[:15]
    quiet = sum(1 for s in stats.values() if fbbg.term_weight(s) < 1)
    return {"productive": productive, "quiet": quiet, "searched": len(stats)}


@app.route("/learning/term/remove", methods=["POST"])
def learning_term_remove():
    from scrapers.learning import block_term
    term = request.form.get("term", "").strip()
    if term:
        block_term(term)
    return redirect(url_for("learning_page"))


@app.route("/learning/group/add", methods=["POST"])
def learning_group_add():
    url = request.form.get("url", "").strip()
    if re.match(r"^https://www\.facebook\.com/groups/[^/?#]+$", url):
        cfg = load_config_for_edit()
        if not any((s.get("url") or "").rstrip("/") == url for s in cfg.get("sources", [])):
            cfg.setdefault("sources", []).append({
                "name": f"FB group — {url.rsplit('/', 1)[-1]}", "url": url, "type": "facebook", "enabled": True,
            })
            save_config_raw(cfg)
    return redirect(url_for("learning_page"))


@app.route("/learning/exclude/add", methods=["POST"])
def learning_exclude_add():
    word = request.form.get("word", "").strip()
    if word:
        cfg = load_config_for_edit()
        words = list(cfg.get("exclude_words") or [])
        if word.lower() not in (str(w).lower() for w in words):
            cfg["exclude_words"] = words + [word]
            save_config_raw(cfg)
    return redirect(url_for("learning_page"))


@app.route("/learning/dismiss", methods=["POST"])
def learning_dismiss():
    from scrapers.learning import dismiss
    kind, value = request.form.get("kind", ""), request.form.get("value", "").strip()
    if kind in ("group", "exclude") and value:
        dismiss(kind, value)
    return redirect(url_for("learning_page"))


# ---------------------------------------------------------------------------
# Feed — the home page: everything for sale that matches your Wanted list
# (Telex List), newest post first, with what's new since you last looked on
# top. One list, one set of rules (scrapers/wanted.py); deals and steals are
# badges and filters on it rather than separate pages.
# ---------------------------------------------------------------------------

FEED_VISIT_FILE = Path("/data/feed_visit.json")
FEED_RECENT_DAYS = 14   # posted within this → main list; older → collapsed section
FEED_STEAL_PCT = 50  # same as steal alerts (scrapers/steals.py MIN_PCT)
_feed_cache: dict = {"key": None, "at": 0.0, "data": None}


def _feed_visit() -> Optional[str]:
    return _browser_visit("feed")


def _browser_visit(name: str) -> Optional[str]:
    """Your previous visit, tracked per browser in a cookie (UTC ISO). A new
    visit starts when you come back after 30+ minutes; reloads in between keep
    the same "new" line. Background hits (warmers, health checks, tests) and
    other devices never move it. First time on a browser: the last 24 hours."""
    now = datetime.now(timezone.utc)
    if request.headers.get("X-GearScout-Test") or request.headers.get("X-Warm"):
        return (now - timedelta(hours=24)).isoformat()
    cur = request.cookies.get(f"gs_{name}_cur")
    prev = request.cookies.get(f"gs_{name}_prev")
    try:
        cur_d = datetime.fromisoformat(cur) if cur else None
    except ValueError:
        cur_d = None
    if cur_d is None or now - cur_d > timedelta(minutes=30):
        prev = cur if cur_d else None
        g._visit_set = getattr(g, "_visit_set", {})
        g._visit_set[f"gs_{name}_prev"] = prev or ""
    g._visit_set = getattr(g, "_visit_set", {})
    g._visit_set[f"gs_{name}_cur"] = now.isoformat()
    return prev or (now - timedelta(hours=24)).isoformat()


@app.after_request
def _set_visit_cookies(resp):
    for k, v in (getattr(g, "_visit_set", None) or {}).items():
        resp.set_cookie(k, v, max_age=60 * 60 * 24 * 400, samesite="Lax")
    return resp


def _ago(iso) -> Optional[str]:
    """"3m ago", "5h ago", "2d ago" from an ISO time string or a Unix timestamp (file time)."""
    try:
        d = datetime.fromtimestamp(iso, timezone.utc) if isinstance(iso, (int, float)) else datetime.fromisoformat(iso)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    mins = int((datetime.now(timezone.utc) - d).total_seconds() // 60)
    if mins < 60:
        return f"{max(mins, 1)}m ago"
    if mins < 48 * 60:
        return f"{mins // 60}h ago"
    return f"{mins // 1440}d ago"


def _mark_lowest(items: list[dict]) -> None:
    """(Kept for callers; the marks are set when the Feed is built.)"""
    return None


def _is_acc_lowest(title) -> bool:
    try:
        from scrapers.enrich import is_accessory_only
        return bool(is_accessory_only(title))
    except Exception:
        return False


def _mark_picks(items: list[dict], cfg) -> None:
    """For every term: the cheapest working one of each model among exactly
    these listings (scrapers/models.py) — the term's overall cheapest pulses
    gold, each model's cheapest gets a gold "Lowest <model>" tag. Worked out
    from the list itself, so a new cheaper ad is marked as soon as it's
    listed; the scraper re-checks the marked ones are still for sale."""
    from scrapers import models, wanted
    from scrapers.enrich import parse_price, quantity
    by_term: dict[str, list] = {}
    for l in items:
        l["lowest_for"], l["model_lowest"], l["model_lowest_label"] = None, None, None
        ctx = l.get("price_ctx") or {}
        l["unit"] = ctx.get("unit_value") or (
            (parse_price(l.get("price")) or 0) / max(1, quantity(l.get("title"), l.get("description"))))
        l["qty"] = ctx.get("qty") or 1
        l["total"] = models.landed(l)  # price + known shipping, per piece
        for t in l.get("wanted") or []:
            by_term.setdefault(t, []).append(l)
    by_url = {l["url"]: l for l in items}
    marked = set()
    exclude = cfg.get("exclude_words") or []
    for term in wanted.terms(cfg):
        ps = models.picks(term, by_term.get(term, []), exclude)
        first = True
        for p in ps:
            l = by_url.get(p["url"])
            if not l or _is_acc_lowest(l.get("title")):
                continue  # cables/accessories never get the Lowest badge
            marked.add(p["url"])
            if first:
                first = False
                l["lowest_for"] = (l["lowest_for"] or []) + [term]
            l["model_lowest"] = {**(l["model_lowest"] or {}), term: p["model"]}
    for l in items:
        names = list(dict.fromkeys((l.get("model_lowest") or {}).values()))
        l["model_lowest_label"] = ", ".join(names[:2]) if names else None
    try:
        Path("/data/lowest_picks.txt").write_text("\n".join(sorted(marked)))
    except OSError:
        pass


def _pinned_first(its: list[dict], parts: set) -> tuple[list, list]:
    """(the cheapest of each model for these terms — cheapest first — , the
    rest). The overall cheapest is simply the first of them."""
    unit = lambda r: r.get("total") or r.get("unit") or 1e12  # price + shipping per piece, as the picks use
    pinned = [r for r in its if parts & (set(r.get("lowest_for") or []) | set((r.get("model_lowest") or {}).keys()))]
    pinned.sort(key=unit)
    return pinned, [r for r in its if r not in pinned]


def _feed_items(cfg) -> list[dict]:
    """Every Wanted match still for sale, decorated for display, newest post
    first. Rebuilt when a scrape or sweep finishes, or every 3 minutes."""
    from scrapers import wanted
    from scrapers.enrich import parse_price
    marker = _last_change_marker()
    try:
        marker += str(int(Path("/data/last_sweep.json").stat().st_mtime))
    except OSError:
        pass
    key = (_data_version[0], marker, tuple(wanted.terms(cfg)))
    c = _feed_cache
    if c["data"] is None:
        snap = _snapshot_load("feed")  # right after a restart: the saved copy, instantly
        if snap is not None:
            c.update(key=None, at=0.0, data=snap)
    if c["data"] is not None and c["key"] == key and time.time() - c["at"] < 180:
        return c["data"]
    if c["data"] is not None and not _feed_state.get("rebuilding"):
        # Something changed: show the current list right away and rebuild in
        # the background — rebuilding inside the request made the page hang
        # for a minute while a scrape was using the CPU.
        same_terms = c["key"] is None or (len(c["key"]) > 2 and c["key"][2] == key[2])
        if same_terms:
            def rebuild():
                _feed_state["rebuilding"] = True
                try:
                    _build_feed(cfg, key)
                except Exception:
                    logging.exception("Feed rebuild failed")
                finally:
                    _feed_state["rebuilding"] = False
            threading.Thread(target=rebuild, name="feed-rebuild", daemon=True).start()
            return c["data"]
    elif c["data"] is not None and _feed_state.get("rebuilding") and c["key"] is not None \
            and len(c["key"]) > 2 and c["key"][2] == key[2]:
        return c["data"]
    if c["data"] is not None:
        # Your terms changed (added / removed): show the current list right
        # away — minus removed terms — and rebuild in the background, instead
        # of making the page wait (several deletes in a row stalled it).
        current = set(key[2])
        stale = [l for l in c["data"] if set(l.get("wanted") or []) & current]
        if not _feed_state.get("rebuilding"):
            def rebuild_terms():
                _feed_state["rebuilding"] = True
                try:
                    _build_feed(load_config_raw(), (_data_version[0], key[1], tuple(wanted.terms(load_config_raw()))))
                except Exception:
                    logging.exception("Feed rebuild failed")
                finally:
                    _feed_state["rebuilding"] = False
            threading.Thread(target=rebuild_terms, name="feed-rebuild-terms", daemon=True).start()
        return stale
    return _build_feed(cfg, key)


_feed_state: dict = {"rebuilding": False}


def _build_feed(cfg, key) -> list[dict]:
    from scrapers import wanted
    from scrapers.enrich import parse_price
    c = _feed_cache
    ms = wanted.matchers(cfg)
    items, seen_ads = [], set()
    for r in wanted.recent_rows():
        found = wanted.match(r.get("title"), r.get("price"), ms, r.get("source_name"))
        if not found:
            continue
        if _wrong_brand_only(found, r.get("title"), r.get("favorite")):
            continue  # same model number, different maker; starred ads stay
        ad = ((r.get("title") or "").lower().strip(), r.get("price"))
        if ad in seen_ads:  # the same ad stored twice (another link to it)
            continue
        seen_ads.add(ad)
        r["wanted"] = found
        items.append(r)
    # Display fields and the shared junk filters, independent of this
    # request's own filters (those are applied afterwards).
    with app.test_request_context("/", headers={"X-Warm": "1"}):
        items = _sf(_decorate(items), "feed")  # same shared junk filter as Home, Deals, Steals
    # Deals and steals: the same calculation the Deals and Steals pages, the
    # digest and the steal alerts use (scrapers/steals.py: 10%+ under the most
    # trustworthy comp, double-checked against other listings of the same
    # gear) — so a listing shows the same "% under" everywhere.
    with app.test_request_context("/deals"):
        deals = _all_deals() or {}
    comp_by_url = {d["url"]: d["comp"] for d in deals.get("trusted") or []}
    # Steals with only one price source: shown marked "double-check".
    check_by_url = {d["url"]: d["comp"] for d in deals.get("rough") or []
                    if FEED_STEAL_PCT <= d["comp"]["pct"] <= 90}  # 80–90% "too good": shown, to double-check
    out = []
    for l in items:
        ctx = l.get("price_ctx") or {}
        typical = parse_price(ctx.get("typical")) if ctx.get("typical") and not ctx.get("rough") else None
        value = ctx.get("unit_value") or parse_price(l.get("price"))
        if typical and value and value < typical * 0.15:
            continue  # a part or plugin with a vague title
        comp = comp_by_url.get(l["url"])
        l["comp"] = comp
        l["is_deal"] = bool(comp)
        l["deal_pct"] = comp["pct"] if comp else None
        l["is_steal"] = bool(comp and comp["pct"] >= FEED_STEAL_PCT and not comp["est"])
        check = None if comp else check_by_url.get(l["url"])
        if check:
            l["comp"], l["is_steal"], l["steal_check"] = check, True, True
            l["deal_pct"] = check["pct"]
        if ctx:
            ctx["deal"] = False  # the card's "% under" comes from l.comp, as everywhere else
        l["checked_label"] = _ago(l.get("confirmed_live_at"))
        out.append(l)
    _mark_picks(out, cfg)
    # Newest post first; ties (same posting time, or no posting time) go to
    # the one Gear Scout found most recently.
    out.sort(key=lambda l: l.get("first_seen") or "", reverse=True)
    out.sort(key=lambda l: l["age_days"] if l.get("age_days") is not None else 999)
    try:
        Path("/data/shown_feed.txt").write_text("\n".join(l["url"] for l in out[:400] if l.get("url")))
        # Tell the hourly refresh which of your listings still have no usual
        # price, so it looks those up first (Reverb, eBay when allowed).
        Path("/data/nocomp_titles.txt").write_text("\n".join(dict.fromkeys(
            l["title"] for l in out if l.get("title") and not (l.get("price_ctx") or {}).get("typical")
            and not l.get("comp"))))
    except OSError:
        pass
    c.update(key=key, at=time.time(), data=out)
    _snapshot_save("feed", out)
    return out


INBOX_DONE_FILE = Path("/data/inbox_done.json")
INBOX_DROP_DAYS = 3      # a price drop stays in the inbox this long
INBOX_DROP_PCT = 10      # ...and only cuts this big count
INBOX_AUCTION_HOURS = 48  # auctions ending within this show up


def _inbox_done() -> dict:
    try:
        return json.loads(INBOX_DONE_FILE.read_text())
    except Exception:
        return {}


@app.route("/inbox/done", methods=["POST"])
def inbox_done():
    """✓ Done on a front-page card (or a whole section): it leaves the inbox
    for good. The listing itself stays everywhere else."""
    keys = request.form.getlist("key") or (request.get_json(silent=True) or {}).get("keys") or []
    done = _inbox_done()
    now = datetime.now(timezone.utc)
    for k in keys:
        if k:
            done[str(k)[:600]] = now.isoformat()
    # Forget entries older than 120 days so the file stays small.
    cutoff = (now - timedelta(days=120)).isoformat()
    done = {k: v for k, v in done.items() if v >= cutoff}
    try:
        INBOX_DONE_FILE.write_text(json.dumps(done))
    except OSError:
        pass
    if request.is_json or request.headers.get("X-Requested-With"):
        return jsonify(ok=True)
    return redirect(url_for("feed"))


def _inbox(items: list[dict], since: Optional[str]) -> list[dict]:
    """The front page: only what needs your attention, most urgent first.
    Each listing shows in one section; ✓ Done removes it from the inbox."""
    done = _inbox_done()
    now = datetime.now(timezone.utc)
    age = lambda l: l["age_days"] if l.get("age_days") is not None else 999
    used, sections = set(), []
    # Listings marked done in any section ("steal:<url>", "drop:<url>:<price>",
    # "fav:<url>:<price>:<pending>"): they don't come back as a steal or as
    # new — only a fresh event (an auction ending, another price cut) does.
    done_urls = set()
    for k in done:
        kind, _, rest = k.partition(":")
        extra = {"drop": 1, "fav": 2}.get(kind)
        done_urls.add(rest.rsplit(":", extra)[0] if extra else rest)

    def add(key, title, note, rows, keyf, once=False):
        out = []
        for l in rows:
            k = keyf(l)
            if l.get("url") in used or k in done or l.get("sold") or l.get("hidden") \
                    or (once and l.get("url") in done_urls):
                continue
            used.add(l.get("url"))
            out.append((l, k))
        sections.append({"id": key, "title": title, "note": note, "rows": out})

    def ends(l):
        m = re.search(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", l.get("description") or "")
        if not m:
            return None
        try:  # auction end times are written in Pacific time
            from zoneinfo import ZoneInfo
            return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/Los_Angeles"))
        except ValueError:
            return None

    soon = sorted((l for l in items if l.get("is_auction") and ends(l)
                   and now < ends(l) <= now + timedelta(hours=INBOX_AUCTION_HOURS)), key=ends)
    for l in soon:
        l["inbox_note"] = "ends " + ends(l).strftime("%a %-I:%M %p").replace(":00 ", " ") + " PT"
    add("auctions", "⏰ Auctions ending soon", f"Ending in the next {INBOX_AUCTION_HOURS} hours.", soon,
        lambda l: f"auction:{l['url']}")
    steals = sorted((l for l in items if l.get("is_steal")), key=lambda l: -(l.get("deal_pct") or 0))
    add("steals", "💥 Steals", f"{FEED_STEAL_PCT}%+ under what this gear usually sells for.", steals,
        lambda l: f"steal:{l['url']}", once=True)
    drop_cut = (now - timedelta(days=INBOX_DROP_DAYS)).isoformat()
    def cut(l):
        from scrapers.enrich import parse_price
        a, b = parse_price(l.get("previous_price")), parse_price(l.get("price"))
        return round(100 * (a - b) / a) if a and b and b < a else 0

    drops = sorted((l for l in items if l.get("previous_price") and (l.get("price_dropped_at") or "") >= drop_cut
                    and cut(l) >= INBOX_DROP_PCT), key=lambda l: l.get("price_dropped_at") or "", reverse=True)
    for l in drops:
        l["inbox_note"] = f"{cut(l)}% cut · was {l['previous_price']}"
    add("drops", "📉 Price drops", f"Cut {INBOX_DROP_PCT}%+ in the last {INBOX_DROP_DAYS} days.", drops,
        lambda l: f"drop:{l['url']}:{l.get('price')}")  # a further cut shows again
    favs = [l for l in items if l.get("favorite") and (l.get("pending")
            or (l.get("previous_price") and (l.get("price_dropped_at") or "") >= drop_cut))]
    for l in favs:
        l["inbox_note"] = "sale pending" if l.get("pending") else f"price cut, was {l['previous_price']}"
    add("favorites", "★ Your favorites", "Something changed on gear you starred.", favs,
        lambda l: f"fav:{l['url']}:{l.get('price')}:{bool(l.get('pending'))}")
    new = [l for l in items if since and (l.get("first_seen") or "") > since and age(l) <= FEED_RECENT_DAYS]
    add("new", "🆕 New since you last looked", "Newest post first.", new, lambda l: f"new:{l['url']}", once=True)
    return sections


@app.route("/mics")
def mics_page():
    return _mics_render() if request.args else _page_fast("mics", lambda: _ttl_html("mics", _mics_render))


def _mics_render():
    """Mic Focus: the mics being hunted right now, best discount first."""
    from scrapers import market_pulse, price_targets
    ctx = _mics_ctx()
    ctx["pulse"] = market_pulse.pulse(load_config_raw())  # weekly trend per mic (read-only, cached 30 min)
    from scrapers import price_history
    ctx["history"] = price_history.history(load_config_raw())  # asking-price history per model (cached 30 min)
    from scrapers import wait_signal
    ctx["waits"] = wait_signal.signals(ctx["history"])  # buy-now / wait / steady badge per model, from that same history
    from scrapers import price_cut_timing
    ctx["cut_timing"] = {k: price_cut_timing.line(v) for k, v in price_cut_timing.timings().items()}  # "usually cut in ~N days", cached 1 h
    from scrapers import best_month
    ctx["best_months"] = best_month.best_months(load_config_raw())  # cheapest calendar month per model; empty until the data is thick enough
    try:
        ctx["price_targets"] = price_targets.status(load_config_raw())
    except Exception:
        app.logger.exception("price targets panel")
        ctx["price_targets"] = []
    try:
        from scrapers import star_sold_tracker
        ctx["star_tracker"] = star_sold_tracker.tracker()  # cached 5 min, read-only
    except Exception:
        app.logger.exception("starred sold tracker panel")
        ctx["star_tracker"] = None
    try:
        from scrapers import deal_vanish
        ctx["deal_vanish"] = deal_vanish.stats()  # cached 5 min, read-only; no sites = card hidden
    except Exception:
        app.logger.exception("deal vanish panel")
        ctx["deal_vanish"] = None
    try:
        from scrapers import hold_tracker
        ctx["hold_models"] = hold_tracker.stats()  # cached 30 min, read-only; empty = card hidden
    except Exception:
        app.logger.exception("hold-value panel")
        ctx["hold_models"] = None
    try:
        ctx["ua_pulse"] = _ua_reverb_pulse()
    except Exception:
        app.logger.exception("UA Reverb pulse panel")
        ctx["ua_pulse"] = []
    final = _drop_monitor_strips(_fresh_lists(ctx))
    try:
        final["deals_same_count"] = _deals_same_count(final.get("deals"))
    except Exception:
        app.logger.exception("deals same-price count")
        final["deals_same_count"] = 0
    try:
        final["deals_cut_count"] = _deals_cut_count(final.get("deals"))
    except Exception:
        app.logger.exception("deals cut count")
        final["deals_cut_count"] = 0
    try:
        final["deals_budget_count"] = _budget_count(final.get("deals"))
    except Exception:
        app.logger.exception("deals budget count")
        final["deals_budget_count"] = 0
    return render_template("mics.html", **final)


def _new_24h_count(bands, now=None) -> int:
    """Item 538: how many ads in the Local bands were posted in the last 24 hours.
    Counts only rows already on the page, using the same posted-time (else first seen) that
    scrapers/freshness.py reads. Ads with no usable time are not counted. Show-time only."""
    from datetime import datetime, timedelta, timezone
    from scrapers.freshness import _ts
    now = now or datetime.now(timezone.utc)
    n = 0
    for b in bands or []:
        for r in (b.get("items") or []) if isinstance(b, dict) else []:
            if not isinstance(r, dict):
                continue
            t = _ts(r.get("posted_at")) if r.get("posted_at") else None
            t = t or (_ts(r.get("first_seen")) if r.get("first_seen") else None)
            if t and timedelta(0) <= now - t <= timedelta(hours=24):
                n += 1
    return n


def _budget_count(deals) -> int:
    """Read-only: how many Best deals ads are priced $500-$2,000 (inclusive)."""
    n = 0
    for l in (deals or []):
        if not isinstance(l, dict):
            continue
        p = l.get("price")
        if isinstance(p, bool):
            continue
        if isinstance(p, str):
            try:
                p = float(p.replace("$", "").replace(",", "").strip())
            except ValueError:
                continue
        if isinstance(p, (int, float)) and 500 <= p <= 2000:
            n += 1
    return n


def _deals_cut_count(deals) -> int:
    """Show-time, read-only: how many of the Best deals ads were price-cut twice or more."""
    from scrapers import cut_streak
    from scrapers.store import price_history_for
    rows = [l for l in (deals or []) if isinstance(l, dict)]
    gids = [l.get("global_id") for l in rows if l.get("global_id")]
    if not gids:
        return 0
    hist = price_history_for(gids)
    return sum(1 for l in rows
               if cut_streak.count_cuts(hist.get(l.get("global_id"), [])) >= 2)


def _deals_same_count(deals) -> int:
    """Show-time, read-only: how many of the Best deals ads have not moved in 14+ days."""
    from scrapers import same_price
    from scrapers.store import price_history_for
    rows = [l for l in (deals or []) if isinstance(l, dict)]
    gids = [l.get("global_id") for l in rows if l.get("global_id")]
    if not gids:
        return 0
    hist = price_history_for(gids)
    return sum(1 for l in rows
               if same_price.label(hist.get(l.get("global_id"), []), l.get("first_seen")))


def _meetup_rows(cfg) -> list:
    """Fresh local pickup ads (stored data only): posted in the last 3 days, seen for sale in the last day."""
    from scrapers import finder_rows, freshness, local_deals
    rows = finder_rows.clean(finder_rows.recent_rows(local_deals.DAYS, [], local_only=True, limit=8000), cfg)
    rows = freshness.keep(rows)
    try:  # item 460: hide sub-$30 ads that aren't recognizable studio gear
        from scrapers import cheap_floor
        rows = cheap_floor.apply(rows)
    except Exception:
        pass
    return [l for l in rows if local_deals.confirmed(l)]


@app.route("/meetup")
def meetup_page():
    """Meet-up bands: fresh local ads grouped by distance from home (read-only, no new site visits)."""
    if _sort_is_lowest() or request.args.get("sort") in ("delivered", "cuts", "offer"):  # bands cached in _meetup_render
        return _meetup_render()
    return _page_fast("meetup", _meetup_render)


def _meetup_render():
    from scrapers import local_deals, meetup_bands
    from scrapers.reposts import collapse_reposts
    cfg = load_config_raw()
    zip_code = local_deals.area(cfg)["zip"]
    def _build_bands():
        rows = _finder_cards("meetup", _meetup_rows, cfg, 120)
        rows = collapse_reposts(_sf(rows, "local"))
        return meetup_bands.group(rows, zip_code)
    # unsorted bands are kept 10 minutes so the cuts / delivered sorts only re-order (show-time only)
    bands = meetup_bands.cached_bands(("meetup", zip_code, _sort_is_lowest()), _build_bands, ttl=600)
    try:  # item 534: pricier same-model card links to the cheaper one (copies, show-time only)
        from scrapers.spread_note import annotate_many as _spread534
        _new534 = _spread534(*[b["items"] for b in bands])
        bands = [dict(b, items=its) for b, its in zip(bands, _new534)]
    except Exception:
        app.logger.exception("meetup spread note")
    sort_delivered = _sort_arg() == "delivered"
    if sort_delivered:  # show-time reorder only: cheapest price + listed shipping first inside each band
        try:
            bands = meetup_bands.sort_cheapest_delivered(bands, lambda l: _delivered_unit(l)[0])
        except Exception:
            app.logger.exception("meetup cheapest delivered")
    sort_cuts = _sort_arg() == "cuts"
    if sort_cuts:  # show-time reorder only: most price cuts first inside each band
        try:
            from scrapers.cut_streak import count_cuts as _cc
            from scrapers.store import price_history_for as _phf_m
            _h = _phf_m([l.get("global_id") for b in bands for l in b["items"]])
            bands = meetup_bands.sort_most_cuts(bands, lambda l: _cc(_h.get(l.get("global_id"))))
        except Exception:
            app.logger.exception("meetup most cuts")
    sort_offer = _sort_arg() == "offer"
    if sort_offer:  # show-time reorder only: ads with an unchanged price for 14+ days first inside each band
        try:
            from scrapers import same_price as _sp
            from scrapers.store import price_history_for as _phf_o
            _ho = _phf_o([l.get("global_id") for b in bands for l in b["items"]])
            bands = meetup_bands.sort_room_to_offer(
                bands, lambda l: _sp.label(_ho.get(l.get("global_id"), []), l.get("first_seen")))
        except Exception:
            app.logger.exception("meetup room to offer")
    from scrapers import travel_mode
    try:
        new_24h = _new_24h_count(bands)
    except Exception:
        app.logger.exception("meetup new 24h")
        new_24h = 0
    return render_template("meetup.html", bands=bands, zip=zip_code, new_24h=new_24h, trip=travel_mode.get(),
                           travel_msg=request.args.get("travel"), home_zip=str(cfg.get("local_zip") or local_deals.DEFAULT_ZIP), sort_delivered=sort_delivered, sort_cuts=sort_cuts, sort_offer=sort_offer, total=sum(len(b["items"]) for b in bands))


def _trip_rows(limit: int = 12) -> list:
    """Printable trip sheet: the best fresh local ads (same rows as /meetup, read-only).
    Biggest % under used value first; ads with no known value go last, cheapest first."""
    from urllib.parse import quote
    from scrapers import local_deals, market_value, meetup_bands
    from scrapers.reposts import collapse_reposts
    cfg = load_config_raw()
    zip_code = local_deals.area(cfg)["zip"]
    def _build_bands():
        rows = _finder_cards("meetup", _meetup_rows, cfg, 120)
        rows = collapse_reposts(_sf(rows, "local"))
        return meetup_bands.group(rows, zip_code)
    bands = meetup_bands.cached_bands(("meetup", zip_code, _sort_is_lowest()), _build_bands, ttl=600)
    out = []
    for b in bands or []:
        for l in b.get("items") or []:
            try:  # ads store the price as text ("$1,499"), so a plain float() always failed
                from scrapers.enrich import parse_price as _pp_trip
                price = _pp_trip(l.get("price")) if l.get("price") else None
            except (TypeError, ValueError):
                price = None
            pct = None
            used = None
            try:
                comp = l.get("comp")
                if isinstance(comp, dict) and comp.get("ref") and comp.get("pct") is not None:
                    pct = float(comp["pct"])
                    used = comp.get("ref")
                    # same pair / single-monitor correction the cards show (a lone monitor must not be
                    # judged against the pair value, or a pair against one unit)
                    _pc = _pair_comp(l) or _single_comp(l)
                    if _pc and _pc.get("pct") is not None:
                        pct = float(_pc["pct"])
                elif price:
                    v = market_value.value(l.get("title") or "")[0]
                    if v and v > 0:
                        used = v
                        pct = round((v - price) / v * 100)
            except Exception:
                pct = None
            # A $1-$5 "message me" price or a drop of 85%+ is almost always a placeholder or a wrong
            # comparison, not a real saving: no % (so it can't top the sheet), the price still shows.
            if pct is not None and (pct > 85 or (price is not None and price <= 5)):
                pct = None
            loc = str(l.get("location") or "").split(" @")[0].strip()
            place = loc
            age = l.get("age_days")
            out.append({
                "title": l.get("title") or "", "price": price, "pct": pct, "band": b.get("label"),
                "place": loc, "url": l.get("url") or "", "miles": l.get("meetup_miles"),
                "age": (None if age is None else ("today" if age < 1 else f"{int(age)}d")),
                "map": ("https://www.google.com/maps/search/?api=1&query=" + quote(_trip_map_query(place, zip_code))) if place else "",
            })
    out.sort(key=lambda r: (r["pct"] is None, -(r["pct"] or 0), r["price"] if r["price"] is not None else 1e9))
    return out[:limit]


def _trip_map_query(place: str, home_zip: str) -> str:
    """Map search text: the town, nudged toward the owner's area unless it already has a zip."""
    import re
    place = (place or "").strip()
    if not place or re.search(r"\b\d{5}\b", place) or not home_zip:
        return place
    return f"{place} near {home_zip}"


_TRIP_CACHE: dict = {}


def _trip_rows_cached(ttl: int = 600) -> list:
    """/trip took ~13 s cold: keep the finished rows for 10 minutes (read-only data)."""
    import time as _t
    hit = _TRIP_CACHE.get("v")
    if hit and _t.time() - hit[0] < ttl:
        return hit[1]
    rows = _trip_rows()
    _TRIP_CACHE["v"] = (_t.time(), rows)
    return rows


@app.route("/trip")
def trip_page():
    """One-page printable list of the best fresh local ads (read-only, sends nothing)."""
    try:
        rows = _trip_rows_cached()
    except Exception:
        app.logger.exception("trip sheet")
        rows = []
    route = None
    try:
        from scrapers import trip_route
        route = trip_route.plan(rows)
    except Exception:
        app.logger.exception("trip route")
    return render_template("trip.html", rows=rows, route=route)


def _ua_reverb_pulse() -> list:
    """Cheapest fresh Universal Audio ads from Reverb (stored data only, cached 10 min)."""
    import time as _t
    hit = _UA_PULSE_CACHE.get("v")
    if hit and _t.time() - hit[0] < 600:
        return hit[1]
    from scrapers import freshness, market_value, ua_reverb_pulse
    from scrapers.store import recent_listings
    rows = ua_reverb_pulse.pulse(recent_listings(limit=4000), freshness.keep, market_value.value)
    _UA_PULSE_CACHE["v"] = (_t.time(), rows)
    return rows


_UA_PULSE_CACHE: dict = {}


def _older_ads() -> list:
    """Reverb ads up 30+ days, in budget, at or under used value (cached 30 min). Old on
    purpose, so they live on the Offers page, not Home, and need only be still for sale."""
    try:
        from scrapers import freshness, mic_focus as _MF, reverb_ladder as _RL
        rows = freshness.keep(_MF.still_showing(_cached_find("reverb_ladder", lambda _c: _RL.ladder(), load_config_raw(),
                                                             ttl=1800)), live_only=True)
    except Exception:
        logging.exception("Older ads failed")
        return []
    try:  # their own sold-check list (not counted as Home)
        Path("/data/shown_older.txt").write_text("\n".join(r["url"] for r in rows if r.get("url")))
    except OSError:
        pass
    return rows


@app.route("/offers")
def offers_page():
    """Offer log: what you offered, what sellers said, which discounts worked."""
    from scrapers import offer_log
    from scrapers import bg_cache
    coach = []
    try:  # heavy price lookups run in the background; empty until ready
        from scrapers import market_value
        coach = bg_cache.get("offers-coach", lambda: offer_log.counter_coach(
            value_fn=lambda t: market_value.value(t)[0]), 300, [])
    except Exception:
        app.logger.exception("counter-offer coach")
    older = bg_cache.get("offers-older", _older_ads, 300, [])
    try:  # other fresh ads of the same model after a declined / unanswered offer
        from scrapers import try_instead
        tryi = try_instead.cached()
    except Exception:
        app.logger.exception("offers try instead")
        tryi = {}
    best_time = None
    try:  # stored offers only; shows nothing until 8+ replies have timing
        from scrapers import best_reply_time
        best_time = best_reply_time.best_reply_time(offer_log.load())
    except Exception:
        app.logger.exception("best reply time")
    return render_template("offers.html", s=offer_log.summary(), labels=offer_log.LABELS,
                           followups=offer_log.followups(), coach=coach, older=older, tryi=tryi,
                           best_time=best_time)


@app.route("/funding")
def funding_page():
    """Your studio buy list with each item's current used price (read-only)."""
    from scrapers import funding
    try:
        from scrapers import market_value
        data = funding.with_values(funding.DEFAULT_PATH, market_value.value)
    except Exception:
        app.logger.exception("funding page")
        data = {"found": False, "groups": []}
    plans = []
    try:
        if data.get("found"):
            plans = funding.starred_plans(favorite_listings(limit=100), data)
    except Exception:
        app.logger.exception("funding starred plans")
    trade_sellers = []
    try:
        from scrapers import freshness
        from scrapers.store import recent_listings
        from scrapers.trade_friendly import is_trade_friendly
        tagged = [r for r in recent_listings(limit=2000)
                  if is_trade_friendly(r.get("title"), r.get("description"))]
        trade_sellers = freshness.keep(tagged)[:15]
    except Exception:
        app.logger.exception("funding trade sellers")
        trade_sellers = []
    spend = {"month": 0, "year": 0, "month_n": 0, "year_n": 0, "month_name": ""}
    try:
        from scrapers import flips
        spend = flips.spend_totals(flips.load())
    except Exception:
        app.logger.exception("funding spend totals")
    real_price = None
    try:
        from scrapers import flips, real_price as _rp
        real_price = _rp.summary(flips.load())
    except Exception:
        app.logger.exception("funding real price")
    return_clocks = []
    try:
        from scrapers import flips, return_window
        return_clocks = return_window.open_clocks(flips.load())
    except Exception:
        app.logger.exception("funding return clocks")
    buy_plan = None
    try:  # this month's best mix of the cheapest fresh ad per buy-list item (saved data only, cached)
        from scrapers import buy_sheet as _BS, buy_plan as _BP, mic_focus
        from scrapers.finder_rows import total_cost
        try:
            cash = float(request.args.get("cash", ""))
            if not 0 < cash < 1000000:
                raise ValueError
        except ValueError:
            cash = 2000.0
        cfg = load_config_raw()
        cands = []
        for row in _cached_find("buy_sheet", _BS.find, cfg, ttl=600):
            pick_one = None
            for cand in [row["listing"]] + list(row.get("alts") or []) if row.get("listing") else []:
                ok = _sf(_decorate(mic_focus.still_showing([cand])), "buy_sheet")
                if ok:
                    pick_one = ok[0]
                    break
            if pick_one and total_cost(pick_one):
                cands.append({"item": row["item"], "price": total_cost(pick_one),
                              "title": pick_one.get("title"), "url": pick_one.get("url")})
        buy_plan = _BP.best_mix(cands, cash)
        buy_plan["cash"] = cash
    except Exception:
        app.logger.exception("funding buy plan")
        buy_plan = None
    sell_drafts = []
    try:
        from scrapers import flips, market_value as _mv, sell_draft
        sell_drafts = sell_draft.owned_drafts(flips.load(), _mv.value)
    except Exception:
        app.logger.exception("funding sell drafts")
        sell_drafts = []
    return render_template("funding.html", data=data, plans=plans, trade_sellers=trade_sellers,
                           spend=spend, real_price=real_price, return_clocks=return_clocks,
                           buy_plan=buy_plan, sell_drafts=sell_drafts)


@app.route("/overseas")
def overseas_page():
    """Starred boutique mics / outboard found far cheaper abroad (saved results only;
    a background job refreshes them, this page never calls eBay)."""
    from scrapers import overseas_search
    try:
        results = overseas_search.cached_results()
        checked = overseas_search.last_run()
    except Exception:
        app.logger.exception("overseas page")
        results, checked = [], None
    return render_template("overseas.html", results=results, checked=checked)


@app.route("/wanted")
def wanted_page():
    """A ready-to-copy 'looking to buy' ad (draft only; nothing is posted or saved)."""
    from scrapers import wanted_ad
    key = request.args.get("model", wanted_ad.DEFAULT_KEY)
    if key not in wanted_ad.MODELS:
        key = wanted_ad.DEFAULT_KEY
    used = None
    try:
        from scrapers import market_value
        used = market_value.value(wanted_ad.MODELS[key][2])[0]
    except Exception:
        app.logger.exception("wanted ad used value")
    budget = wanted_ad.parse_budget(request.args.get("budget"), wanted_ad.default_budget(key, used))
    area = (request.args.get("area") or "")[:60]
    return render_template("wanted.html", models=wanted_ad.MODELS, key=key, budget=budget, area=area,
                           ad=wanted_ad.write_ad(key, budget, area))


@app.route("/offers/add", methods=["POST"])
def offers_add():
    """Records one offer + reply (only writes /data/offers.json)."""
    from scrapers import offer_log
    f = request.form
    o = offer_log.add(f.get("url"), f.get("title"), f.get("source"), f.get("seller"),
                      f.get("asking"), f.get("offered"), f.get("reply"), f.get("counter"))
    return jsonify(ok=bool(o), discount=offer_log.discount(o) if o else None), (200 if o else 400)


@app.route("/offer")
def offer_page():
    """One-tap instant offer: the page every deal push/email links to."""
    from scrapers import instant_offer as io
    url = (request.args.get("url") or "").strip()
    l = io.lookup(url) if url else None
    if not l:
        return render_template("offer.html", l=None, url=url), 404
    ask = l.get("ask")
    ch = io.channel(url, l.get("offers_ok"), _inject_ebay_connected().get("ebay_connected"))
    amount = io.suggest(ask)
    if amount and not request.headers.get("X-GearScout-Test"):
        try:
            from scrapers import offer_log
            offer_log.note_open(url, l.get("title"), l.get("source_name"), l.get("seller"), l.get("price"), amount)
        except Exception:
            pass  # tracking is a nicety; never break the offer page
    return render_template("offer.html", l=l, url=url, ask=ask, amount=amount, channel=ch,
                           floor=io.min_offer(ask) if ask else None,
                           msg=io.message(l.get("title"), amount) if amount else "", ship_note=io.SHIP_NOTE)


@app.route("/reverb/offer", methods=["POST"])
def reverb_offer():
    """Sends a real, binding Make-an-Offer on Reverb. Only when the form says
    confirm=1 (the card's second tap); dry_run=1 builds everything but sends
    nothing. (Same open access as the other POST routes; the login gate is off.)"""
    from scrapers import reverb_offer as ro
    f = request.form
    if f.get("confirm") != "1":
        return jsonify(ok=False, message="Confirmation required"), 400
    res = ro.send_offer(f.get("url"), f.get("amount"), dry_run=f.get("dry_run") == "1",
                        title=f.get("title") or "", source="Reverb", seller=f.get("seller") or "",
                        asking=f.get("asking"))
    return jsonify(res)


@app.route("/ebay/offer", methods=["POST"])
def ebay_offer():
    """Sends a real, binding Best Offer on an eBay Buy It Now listing. Same
    rules as /reverb/offer: confirm=1 required, dry_run=1 sends nothing."""
    from scrapers import ebay_offer as eo
    f = request.form
    if f.get("confirm") != "1":
        return jsonify(ok=False, message="Confirmation required"), 400
    res = eo.send_offer(f.get("url"), f.get("amount"), dry_run=f.get("dry_run") == "1",
                        title=f.get("title") or "", source="eBay", seller=f.get("seller") or "",
                        asking=f.get("asking"))
    return jsonify(res)


EBAY_STATE_PATH = "/data/ebay_oauth_state.txt"


def _ebay_save_user_token(refresh_token):
    """Targeted write of ebay_api.user_refresh_token only (None/"" clears it).
    Backs config.yaml up once, next to it, before the first write."""
    bak = CONFIG_PATH + ".bak-ebay"
    try:
        if not os.path.exists(bak):
            shutil.copy2(CONFIG_PATH, bak)
    except OSError:
        app.logger.warning("ebay: could not make a config backup (continuing)")
    cfg = load_config_for_edit()
    ebay_cfg = cfg.setdefault("ebay_api", {})
    ebay_cfg["user_refresh_token"] = refresh_token or ""
    save_config_raw(cfg)


@app.route("/ebay/connect")
def ebay_connect():
    from scrapers import ebay_offer as eo
    try:
        state = secrets.token_urlsafe(24)
        url = eo.consent_url(state)
    except Exception:
        url = None
    if not url:
        return redirect(url_for("settings", saved="ebay-needs-runame"))
    try:
        with open(EBAY_STATE_PATH, "w") as f:
            f.write("%s %d" % (state, int(time.time())))
    except OSError:
        return redirect(url_for("settings", saved="ebay-error"))
    return redirect(url)


@app.route("/ebay/callback")
def ebay_callback():
    from scrapers import ebay_offer as eo
    code = request.args.get("code")
    state = request.args.get("state") or ""
    try:
        with open(EBAY_STATE_PATH) as f:
            saved_state, ts = f.read().split()
        os.remove(EBAY_STATE_PATH)
    except (OSError, ValueError):
        saved_state, ts = "", "0"
    if (not code or not saved_state or not secrets.compare_digest(saved_state, state)
            or time.time() - int(ts) > 900):
        app.logger.warning("ebay callback: missing code or bad/expired state")
        return redirect(url_for("settings", saved="ebay-error"))
    try:
        tok = eo.exchange_code(code)
        _ebay_save_user_token(tok["refresh_token"])
    except Exception as e:
        app.logger.warning("ebay callback failed: %s", type(e).__name__ + ": " + str(e)[:200])
        return redirect(url_for("settings", saved="ebay-error"))
    return redirect(url_for("settings", saved="ebay-connected"))


@app.route("/ebay/disconnect", methods=["POST"])
def ebay_disconnect():
    from scrapers import ebay_offer as eo
    _ebay_save_user_token("")
    eo.clear_cache()
    return redirect(url_for("settings", saved="ebay"))


@app.route("/settings/ebay-runame", methods=["POST"])
def settings_ebay_runame():
    cfg = load_config_for_edit()
    cfg.setdefault("ebay_api", {})["runame"] = request.form.get("runame", "").strip()
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="ebay"))


@app.context_processor
def _inject_ebay_connected():
    try:
        e = load_config_raw().get("ebay_api") or {}
        return {"ebay_connected": bool(str(e.get("user_refresh_token") or "").strip()
                                       and str(e.get("client_id") or "").strip()
                                       and str(e.get("client_secret") or "").strip())}
    except Exception:
        return {"ebay_connected": False}


@app.route("/offers/remove", methods=["POST"])
def offers_remove():
    from scrapers import offer_log
    offer_log.remove(request.form.get("id") or "")
    return redirect(url_for("offers_page"))


@app.route("/offers/prompt")
def offers_prompt():
    """The one ad (if any) to ask 'Did you send this offer?' about. Read-only."""
    from scrapers import offer_log
    return jsonify(prompt=offer_log.pending_prompt())


@app.route("/offers/prompt/answer", methods=["POST"])
def offers_prompt_answer():
    """Records Yes/No locally (only writes /data/offer_opens.json and offers.json); nothing is sent."""
    from scrapers import offer_log
    ok = offer_log.answer_prompt(request.form.get("url"), request.form.get("sent") == "1")
    return jsonify(ok=ok)


@app.route("/offers/followed", methods=["POST"])
def offers_followed():
    """Marks a follow-up draft as handled (only writes /data/offers.json; nothing is sent)."""
    from scrapers import offer_log
    offer_log.mark_followed(request.form.get("id") or "")
    return redirect(url_for("offers_page"))


@app.route("/flips")
def flips_page():
    """Flip engine: suggestions only (buy cheap, resell for profit) plus the
    tracker of what you bought and sold. Nothing here posts or contacts anyone."""
    from scrapers import flips
    try:
        from scrapers import bg_cache as _bgc
        # the suggestion search is slow (minutes on the full database), so it runs in the background;
        # the first open shows an empty list, later opens show the last answer at once
        items = [dict(r) for r in (_bgc.get("flip_suggestions", lambda: flips.find(load_config_raw()), 1800, []) or [])]
    except Exception:
        app.logger.exception("flip suggestions")
        items = []
    try:  # empty because the first background search has not finished yet (not because nothing was found)
        from scrapers import bg_cache as _bgc2
        loading = (not items) and not _bgc2.filled("flip_suggestions")
    except Exception:
        loading = False
    owned = flips.bought_urls()
    for r in items:
        r["draft"] = flips.draft(r)
        r["owned"] = r.get("url") in owned
    try:  # ads you opened that are now sold/gone: one-tap "I bought it" (stored data only)
        from scrapers import bg_cache, did_you_buy
        dyb_rows = bg_cache.get("did_you_buy", lambda: did_you_buy.did_you_buy(bought_urls=flips.bought_urls()), 600, [])
    except Exception:
        dyb_rows = []
    from scrapers import arrival_checklist
    return render_template("flips.html", items=items, loading=loading, dyb_rows=dyb_rows, t=flips.summary(), min_profit=flips.MIN_PROFIT,
                           min_pct=flips.MIN_PROFIT_PCT, min_comps=flips.MIN_COMPS,
                           arrival_lines=arrival_checklist.checklist(), arrival_text=arrival_checklist.checklist_text)


@app.route("/techs")
def techs_page():
    """Owner's own list of repair shops (typed in by hand). Stored data only; nothing is looked up or sent."""
    from scrapers import bench_tech
    try:
        shops = bench_tech.list_shops()
    except Exception:
        app.logger.exception("bench techs")
        shops = []
    return render_template("techs.html", shops=shops)


@app.route("/techs/add", methods=["POST"])
def techs_add():
    from scrapers import bench_tech
    f = request.form
    bench_tech.add_shop(f.get("name"), f.get("city"), f.get("phone"), f.get("email"), f.get("notes"))
    for k in [k for k in list(_html_ttl_cache) if str(k).startswith("favorites?")]:
        _html_ttl_cache.pop(k, None)
    return redirect(url_for("techs_page"))


@app.route("/techs/delete", methods=["POST"])
def techs_delete():
    from scrapers import bench_tech
    bench_tech.delete_shop(request.form.get("id"))
    for k in [k for k in list(_html_ttl_cache) if str(k).startswith("favorites?")]:
        _html_ttl_cache.pop(k, None)
    return redirect(url_for("techs_page"))


@app.route("/insurance")
def insurance_page():
    """Printable, read-only list of gear still owned (for insurance). Sends nothing."""
    from scrapers import flips, insurance_list
    data = insurance_list.rows(flips.load())
    try:  # sell-timing hint under each item; stored data only, never breaks the page
        from scrapers import sell_timing
        for r in data["rows"]:
            r["timing"] = sell_timing.hint_for(r["title"])
    except Exception:
        pass
    return render_template("insurance.html", data=data)


@app.route("/ledger")
def ledger_page():
    """Read-only list of everything bought (from flips.json). Sends nothing."""
    from scrapers import flips, ledger
    rs = ledger.rows(flips.load())
    return render_template("ledger.html", rows=rs, total=ledger.total(rs))


@app.route("/ledger.csv")
def ledger_csv():
    """Same ledger as a spreadsheet download."""
    from scrapers import flips, ledger
    body = ledger.to_csv(ledger.rows(flips.load()))
    return app.response_class(body, mimetype="text/csv",
                              headers={"Content-Disposition": "attachment; filename=gear-scout-ledger.csv"})


@app.route("/flips/bought", methods=["POST"])
def flips_bought():
    """"I bought this" (only writes /data/flips.json)."""
    from scrapers import flips
    f = request.form
    rec = flips.bought(f.get("url"), f.get("title"), f.get("source"), f.get("paid"), f.get("expected"))
    if request.headers.get("X-Requested-With") == "fetch":  # the card's "Bought it" button
        return jsonify(ok=bool(rec), message=("Added to your Gear Flip list" if rec
                                              else "Could not add it (no price on the ad)"))
    if f.get("next") == "favorites":  # fixed word only, never a free-form address
        return redirect(url_for("favorites"))
    return redirect(url_for("flips_page") + "#tracker")


@app.route("/flips/sold", methods=["POST"])
def flips_sold():
    """Sold price + shipping for a flip you bought (only writes /data/flips.json)."""
    from scrapers import flips
    flips.sold(request.form.get("id") or "", request.form.get("price"), request.form.get("ship"))
    return redirect(url_for("flips_page") + "#tracker")


@app.route("/flips/remove", methods=["POST"])
def flips_remove():
    from scrapers import flips
    flips.remove(request.form.get("id") or "")
    return redirect(url_for("flips_page") + "#tracker")


def _seller_watched(source, seller) -> bool:
    from scrapers import seller_watch
    return seller_watch.is_watched(source, seller)


app.jinja_env.globals["seller_watched"] = _seller_watched  # a global so the card macro sees it


def _card_ship(l):
    """'ships' | 'pickup' | 'unknown' for the card's data-ship attribute (Home "Ships" chip hides the rest in the browser)."""
    try:
        s = l.get("ship_status")
        if not s:
            from scrapers.ship_tag import ship_status
            s = ship_status(l.get("title"), l.get("description"), l.get("source_name"))
        return s or "unknown"
    except Exception:
        return "unknown"


app.jinja_env.globals["card_ship"] = _card_ship


def _card_sms(l):
    """sms: link for local ads whose text has a phone number, else ''. Only opens the owner's Messages app."""
    try:
        if not _is_local_pickup(l.get("source_name") or ""):
            return ""
        from scrapers import sms_link
        phone = sms_link.extract_phone((l.get("title") or "") + " " + (l.get("description") or ""))
        if not phone:
            return ""
        o = l.get("offer") or {}
        body = o.get("msg") if isinstance(o, dict) and o.get("msg") else sms_link.default_body(
            l.get("title"), o.get("amount") if isinstance(o, dict) else None)
        return sms_link.sms_href(phone, body)
    except Exception:
        return ""


app.jinja_env.globals["card_sms"] = _card_sms


@app.route("/sellers")
def sellers_page():
    """Watched sellers and their latest listings (read from the database only)."""
    from scrapers import seller_watch
    rows = []
    for w in seller_watch.load():
        try:
            items = seller_watch.latest(w)
        except Exception:
            app.logger.exception("watched seller listings")
            items = []
        rows.append({**w, "items": items})
    try:
        from scrapers import midband_sellers
        midband = midband_sellers.cached_report("/data/seen_listings.db")
    except Exception:
        app.logger.exception("mid-band sellers")
        midband = []
    return render_template("sellers.html", rows=rows, midband=midband)


@app.route("/sellers/watch", methods=["POST"])
def sellers_watch():
    """Follows or unfollows a seller (only writes /data/watched_sellers.json)."""
    from scrapers import seller_watch
    f = request.form
    if f.get("unwatch") == "1":
        ok = seller_watch.remove(f.get("source"), f.get("seller"))
    else:
        ok = bool(seller_watch.add(f.get("source"), f.get("seller")))
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=ok), (200 if ok else 400)
    return redirect(url_for("sellers_page"))


@app.route("/sellers/hide", methods=["POST"])
def sellers_hide():
    """Hides (or unhides) every ad from one seller. Display only; writes
    /data/hidden_sellers.json and deletes nothing."""
    from scrapers import hidden_sellers
    f = request.form
    if f.get("unhide") == "1":
        ok = hidden_sellers.remove(f.get("source"), f.get("seller"))
    else:
        ok = bool(hidden_sellers.add(f.get("source"), f.get("seller")))
    if ok:
        _data_changed()
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=ok), (200 if ok else 400)
    return redirect(request.form.get("next") or url_for("settings"))


@app.route("/price-targets/add", methods=["POST"])
def price_targets_add():
    """Saves a model + the most you'd pay (only writes /data/price_targets.json)."""
    from scrapers import price_targets
    price_targets.add(request.form.get("text"), request.form.get("max_price"))
    return redirect(url_for("mics_page") + "#price-targets")


@app.route("/price-targets/remove", methods=["POST"])
def price_targets_remove():
    from scrapers import price_targets
    price_targets.remove(request.form.get("id") or "")
    return redirect(url_for("mics_page") + "#price-targets")


def _mics_ctx() -> dict:
    """Everything the Mics page and Home show about mics (and outboard
    targets such as the Distressor, which are not mics)."""
    from scrapers import mic_focus
    cfg = load_config_raw()
    st = mic_focus.settings(cfg)
    data = mic_focus.load()
    # Hidden (✕), sold or pending since the list was built: gone right away.
    from scrapers.reposts import collapse_reposts
    rows = collapse_reposts(_decorate(mic_focus.still_showing(data.get("rows") or [])))
    # Studio monitors (speakers) are not mics: fold them out, but keep starred ones.
    try:
        from scrapers.enrich import is_monitor_only
        rows = [l for l in rows if l.get("favorite") or not is_monitor_only(l.get("title"))]
    except Exception:
        pass
    for l in rows:
        l["age_days"] = _age_days(l)
        m = l["mic"]
        if m.get("unsure") and not m.get("used"):
            l["price_ctx"] = dict(l.get("price_ctx") or {}, note=(
                f"No solid used value yet (only {m.get('n') or 0} other listing{'' if m.get('n') == 1 else 's'} of this model)"))
            continue
        if m["pct"] is not None and m["pct"] > 0:
            label = "New" if m["ref_kind"] == "new" else "Used market"
            l["comp"] = {"pct": m["pct"], "ref": f"${m['ref']:,}", "est": False, "label": label}
        elif m["ref"]:
            l["price_ctx"] = dict(l.get("price_ctx") or {}, note=(
                f"{'New' if m['ref_kind'] == 'new' else 'Used market'} ~${m['ref']:,}: "
                + ("about the same" if m["pct"] is not None and m["pct"] > -5 else f"{-m['pct']}% over")))
    try:  # show-time chip when the ad's condition wording clashes with its price (item 576)
        from scrapers.enrich import condition_chip as _condchip576m
        for l in rows:
            _mp = (l.get("mic") or {}).get("pct")
            l["cond_chip"] = _condchip576m(l.get("title"), l.get("description"), _mp if _mp is not None else (l.get("comp") or {}).get("pct"))
    except Exception:
        app.logger.exception("mics: condition chip")
    # % brands only list their deals; one with no solid used value waits in
    # "Check these" at the end. United, Dachman and the Distressor list everything.
    check = sorted((l for l in rows if l["mic"].get("unsure")), key=lambda l: (l["mic"]["name"], l["mic"]["delivered"]))
    rows = [l for l in rows if not l["mic"].get("unsure")]
    pct_keys = {t["key"] for t in st["targets"] if mic_focus.pct_mode(t)}
    by = {t["key"]: [] for t in st["targets"]}
    for l in rows:
        if l["mic"]["target"] in pct_keys and not l["mic"]["hit"]:
            continue
        by.setdefault(l["mic"]["target"], []).append(l)
    # Each section in the order of the price the card shows (listing +
    # listed shipping) — sorting by per-piece price put a $1,299 pair first.
    from scrapers.enrich import model_key, parse_price
    from scrapers.models import is_multi_unit

    def shown(l):
        v = parse_price(l.get("price")) or 0
        return v + (l["shipping"] if isinstance(l.get("shipping"), (int, float)) else 0)
    models = {}
    for k, ls in by.items():
        ls.sort(key=shown)
        # Lowest price per model: the cheapest listing of each model, cheapest first.
        groups = {}
        for l in ls:
            q = l["mic"].get("model")
            if q:
                label = q
            else:
                mk = (model_key(l.get("title")) or "").split("|")[0]
                label = mk.split(":")[-1].upper() if mk else "Other"
            # "TLM 103", "TLM-103" and "TLM103" are one model
            g = groups.setdefault(re.sub(r"[\s-]", "", label.lower()), {"label": label, "n": 0, "best": l})
            g["n"] += 1
            # Pairs, bundles and lots never stand for a model's lowest price:
            # prefer the cheapest single-unit ad (ls is already cheapest first).
            if (is_multi_unit(g["best"].get("title"), g["best"].get("description"))
                    and not is_multi_unit(l.get("title"), l.get("description"))):
                g["best"] = l
        models[k] = sorted(groups.values(), key=lambda g: shown(g["best"]))
        for g in models[k]:
            g["price"] = shown(g["best"])
            # Highlight the cheapest ad of each model on its card (the "💲 Lowest"
            # tag and border the Price Board uses) — here and in "In your price range".
            if (g["n"] > 1 and not _is_acc_lowest(g["best"].get("title"))
                    and not is_multi_unit(g["best"].get("title"), g["best"].get("description"))):
                g["best"]["model_lowest"] = True
                g["best"]["model_lowest_label"] = g["label"]
    # In your price range, newest first (cheapest-first buried new ones
    # mid-list, so the top never seemed to change); categories stay cheapest first.
    # "Newest" = when the seller posted it, when known: a dealer's 2017 ad that
    # a newly added brand only just turned up goes below this week's ads (Oct 28).
    def listed(l):
        found = l.get("first_seen") or ""
        try:
            p = datetime.fromisoformat(l.get("posted_at") or "")
            p = p if p.tzinfo else p.replace(tzinfo=timezone.utc)
            return min(found, p.astimezone(timezone.utc).isoformat()) if found else p.isoformat()
        except (TypeError, ValueError):
            return found
    outboard_keys = {t["key"] for t in st["targets"] if t.get("outboard")}
    all_hits = sorted((l for l in rows if l["mic"]["hit"]), key=listed, reverse=True)
    hits = [l for l in all_hits if l["mic"]["target"] not in outboard_keys]  # the Distressor etc. aren't mics
    sweep = None
    try:
        info = json.loads(Path("/data/last_sweep.json").read_text())
        sweep = {"ago": _ago(info["finished"]), "new": info.get("new", 0)}
    except Exception:
        pass
    auctions = _decorate(mic_focus.still_showing(data.get("auctions") or []))
    for l in auctions:
        m = l["mic"]
        mins = m.get("mins_left") or 0
        try:  # minutes left as of now, not as of the last sweep
            mins = int((datetime.fromisoformat(m["ends"]) - datetime.now(timezone.utc)).total_seconds() // 60)
        except Exception:
            pass
        l["auction_ends"] = (f"{mins} min" if mins < 90 else f"{mins // 60} h" if mins < 48 * 60 else f"{mins // 1440} days")
        ship = l["shipping"] if isinstance(l.get("shipping"), (int, float)) else 0
        top = max(0, int(m["max_price"] - ship))
        l["price_ctx"] = dict(l.get("price_ctx") or {}, note=(
            f"Bid + shipping ${m['delivered']:,.0f} · max bid ${top:,} to stay "
            + ("50% under used" if m["target"] in pct_keys else "within your limit")))
    auctions = [l for l in auctions if not l["auction_ends"].startswith("-")]
    # Landing: the best deals on everything you hunt (last 150 days), and
    # what's new since your last visit across all of it.
    deals = collapse_reposts(_decorate(mic_focus.still_showing(data.get("deals") or [])))
    for l in deals:
        d = l["deal"]
        l["age_days"] = _age_days(l)
        l["comp"] = {"pct": d["pct"], "ref": f"${d['used']:,}", "est": False,
                     "label": "Sold" if "sales" in (d.get("basis") or "") else "Used market"}
    deals_warn = [l for l in deals if l.get("warn")]
    deals = [l for l in deals if not l.get("warn") and not _thin_value(l)]  # rough values stay out of Best deals
    try:  # a live auction's current bid is not a final price (item 535)
        from scrapers.auction_note import still_bidding
        deals = [l for l in deals if not still_bidding(l)]
    except Exception:
        logging.exception("live auction filter failed")
    try:  # a pair priced near market in total is not a 50%-off deal (pair comps compared per piece)
        from scrapers.pair_guard import drop_near_market
        deals = drop_near_market(deals)
    except Exception:
        logging.exception("pair guard failed")
    # New = the last 24 hours at least (longer if you were away longer), so every
    # visit has fresh ads at the top; the page is a shared saved copy, so this
    # can't depend on who asked.
    since = min(_visit_marker() or "9", (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat())
    new = []
    if since:
        seen_new = set()
        for l in deals + all_hits + [l for t in ("united", "dachman") for l in by.get(t, []) if l["mic"]["hit"]]:
            if (l.get("first_seen") or "") > since and l["url"] not in seen_new:
                seen_new.add(l["url"])
                new.append(l)
        new.sort(key=listed, reverse=True)
    new_cables = []
    try:  # cables and connectors fold into one "+N cables and connectors" card (a mic that merely comes with a cable stays)
        from scrapers.wanted import is_cable_term as _ict, is_gear_with_cable as _igwc
        from scrapers.home_new_filter import cap_cables
        new, new_cables = cap_cables(new, lambda l: bool(_ict(l.get("title") or "")) and not _igwc(l.get("title") or ""), cap=0)
    except Exception:
        logging.exception("Mics page: cable fold failed")
    from urllib.parse import quote
    mercari = [(q, f"https://www.mercari.com/search/?keyword={quote(q)}&sortBy=2") for q in mic_focus.fb_terms(cfg)]
    return dict(st=st, hits=hits, all_hits=all_hits, by=by, models=models, built=_ago(data.get("built")), built_iso=data.get("built"),
                auctions=auctions, mercari=mercari, deals=deals, deals_warn=deals_warn, new=new, new_cables=new_cables, proposals=_proposals_view(),
                since=_ago(since) if since else None, since_iso=since, check=check, pct_keys=pct_keys, outboard_keys=outboard_keys,
                listed=listed, shown=shown, sweep=sweep, terms=mic_focus.sweep_terms(cfg), saved=request.args.get("saved"))


OUTBOARD_MAX_AGE_DAYS = 45
OUTBOARD_PICKUP_MAX_MILES = 500


def _outboard_fresh_near(l: dict) -> bool:
    """Outboard section: ads up to 45 days old; local-pickup ads only within 500 miles of home."""
    age = l.get("age_days")
    if age is None:
        age = _age_days(l)
    if age is None or age > OUTBOARD_MAX_AGE_DAYS:
        return False
    if _is_local_pickup(l.get("source_name") or ""):
        d = l.get("distance")
        if d is not None and d > OUTBOARD_PICKUP_MAX_MILES:
            return False
    return True


_finder_cache: dict = {}
_finder_lock = threading.Lock()  # one list is built at a time, so rebuilds can't pile up on each other
_finder_refreshing: set = set()


def _refresh_find_behind(name: str, fn, cfg, ttl: float) -> None:
    if name in _finder_refreshing:
        return
    _finder_refreshing.add(name)
    path = request.path

    def work():
        try:
            with app.test_request_context(path, headers={"X-Warm": "1"}):
                _cached_find(name, fn, cfg, ttl)
        except Exception:
            logging.exception("%s: background refresh failed", name)
        finally:
            _finder_refreshing.discard(name)
    threading.Thread(target=work, name=f"{name}-find", daemon=True).start()


def _cached_find(name: str, fn, cfg, ttl: float = 300):
    """Home's finders each scan the whole listings table; share one result
    for `ttl` seconds (one build at a time, stale copy served meanwhile) so
    page loads and retries can't pile up."""
    ent = _finder_cache.get(name)
    now = time.time()
    if ent and now - ent[0] < ttl:
        return list(ent[1])
    lock = _finder_lock
    if ent:
        # A click never waits for a refresh: a recent copy shows now and the new one builds behind it
        # (pages still drop anything sold, stale or hidden as they open).
        if now - ent[0] < ttl * 3 and has_request_context() and not request.headers.get("X-Warm"):
            _refresh_find_behind(name, fn, cfg, ttl)
            return list(ent[1])
        if not lock.acquire(blocking=False):
            return list(ent[1])
    else:
        lock.acquire()
    try:
        ent = _finder_cache.get(name)
        if ent and time.time() - ent[0] < ttl:
            return list(ent[1])
        res = fn(cfg)
        _finder_cache[name] = (time.time(), res)
        return list(res)
    finally:
        lock.release()


def _finder_cards(name: str, fn, cfg, ttl: float = 300) -> list:
    """A cached Home finder's ads, minus what you hid / what sold since, decorated for cards."""
    from scrapers import mic_focus
    return _decorate(mic_focus.still_showing(_cached_find(name, fn, cfg, ttl)))


# Home and /mics need every finder rebuilt after a restart, which took minutes on this
# Mac, and a rebuild during the warm-up can stall them later on too. So they never wait
# long: they show the last saved copy until a fresh render is ready.
PAGE_SNAPSHOT_WINDOW = 900  # seconds after a start; a warm-up that fails can't leave it stuck
PAGE_SAVED_MAX_AGE = 20 * 60  # a saved copy older than this isn't shown
PAGE_STANDIN_MAX_AGE = 3 * 3600  # Home / Mics only, only right after a restart while the new page builds (item 503)
PAGE_WAIT = 2.0             # seconds to wait for a fresh render before showing the saved copy
_started_at = time.time()
_page_warm = {"home": threading.Event(), "mics": threading.Event(), "meetup": threading.Event(), "deals": threading.Event(),
              "telex": threading.Event()}
_page_jobs: dict = {}
_page_jobs_lock = threading.Lock()


def _page_file(name: str) -> Path:
    return Path(f"/data/{name}_snapshot.html")


def _page_write(name: str, html: str) -> None:
    tmp = _page_file(name).with_suffix(f".{threading.get_ident()}.tmp")  # two builds can save at once
    tmp.write_text(html)
    tmp.replace(_page_file(name))


def _page_save(name: str, path: str, render) -> None:
    """Renders a page in the background (X-Warm: not a visit) and saves it."""
    with app.test_request_context(path, headers={"X-Warm": "1"}):
        html = render()
        _page_write(name, html)
    if name in ("mics", "home"):  # the front page: the next visit reuses this build instead of waiting ~2 s for its own
        _html_ttl_cache[name] = (time.time(), html, WARM_HTML_TTL)
        _page_note_built(html)
    _page_warm[name].set()


_HREF_RE = re.compile(r'href="(https?://[^"]+)"')
_gone_check: dict = {}  # page key -> (when checked, answer): each page is checked at most every 10 s
_gone_baseline: dict = {}  # page key -> ads on it that were already sold/pending/hidden when it was built


def _page_key(html: str):
    return (len(html), hash(html[:2000]), hash(html[-2000:]))


def _page_gone_urls(html: str) -> frozenset:
    """Ads linked from this page that are now marked sold, pending or hidden. One indexed
    lookup (seen.url) on a read-only connection; any trouble means none. Never changes data."""
    import html as _h
    import sqlite3
    from scrapers.store import DB_PATH
    urls = list(dict.fromkeys(_h.unescape(u) for u in _HREF_RE.findall(html)))[:400]
    out = set()
    if urls:
        try:
            conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=1)
            try:
                for i in range(0, len(urls), 200):
                    chunk = urls[i:i + 200]
                    q = ",".join("?" * len(chunk))
                    out.update(r[0] for r in conn.execute(
                        f"SELECT url FROM seen WHERE url IN ({q}) AND (sold = 1 OR pending = 1 OR hidden = 1)", chunk))
            finally:
                conn.close()
        except Exception:
            return frozenset()
    return frozenset(out)


def _page_note_built(html: str) -> None:
    """Remember which ads were already gone when this page was built (so only ads that go
    after that trigger a rebuild)."""
    if len(_gone_baseline) > 50:
        _gone_baseline.clear()
        _gone_check.clear()
    _gone_baseline[_page_key(html)] = _page_gone_urls(html)


def _page_has_gone_ads(html: str) -> bool:
    """True if an ad on this page went sold/pending/hidden after the page was built."""
    key = _page_key(html)
    hit = _gone_check.get(key)
    if hit and time.time() - hit[0] < 10:
        return hit[1]
    gone = bool(_page_gone_urls(html) - _gone_baseline.get(key, frozenset()))
    _gone_check[key] = (time.time(), gone)
    return gone


def _page_saved(name: str, max_age: float = None) -> Optional[str]:
    """The saved page with a note on top, or None if there isn't one. max_age overrides
    PAGE_SAVED_MAX_AGE (only the start-up stand-in for Home / Mics uses a longer one)."""
    try:
        html = _page_file(name).read_text()
        mtime = _page_file(name).stat().st_mtime
        saved = datetime.fromtimestamp(mtime, timezone.utc).isoformat()
    except OSError:
        return None
    if time.time() - mtime > (PAGE_SAVED_MAX_AGE if max_age is None else max_age):
        return None  # too old: ads on it may have sold or gone stale since, so wait for a fresh page
    if _page_has_gone_ads(html):
        return None  # an ad on it sold/went pending/was hidden since it was saved: build a fresh one instead
    note = f'<p class="muted">Updating: showing this page as saved {_ago(saved)} while the new one builds. Reload in a minute for the latest.</p>\n'
    return html.replace('<section class="panel"', note + '<section class="panel"', 1)


_html_ttl_cache: dict = {}
_ttl_build_locks: dict = {}
HTML_TTL = 90  # seconds a built Home/Mic Focus page is reused (show-time only)
WARM_HTML_TTL = 330  # a page the background warm-up just built (it rebuilds every ~5 minutes) stays ready that long


@app.after_request
def _forget_built_pages(resp):
    """Anything you change (hide, star, settings...) is a POST/PUT/DELETE: the next
    page view is built fresh instead of reusing the last 90 seconds' copy."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        _html_ttl_cache.clear()
        _forget_meetup_bands()
        if request.path.startswith("/telex"):  # a Telex List edit: don't answer the next /telex with the older saved copy
            try:
                _page_file("telex").unlink(missing_ok=True)
            except OSError:
                pass
    return resp


def _ttl_html(name: str, render, ttl: float = HTML_TTL) -> str:
    """The page as built in the last `ttl` seconds, else build it. The mic-page build
    (about 1 s of per-ad checks) is the same for everyone within that window; the ad
    filters themselves are untouched, they just run once per window."""
    def ready():
        ent = _html_ttl_cache.get(name)
        if ent and time.time() - ent[0] < (ent[2] if len(ent) > 2 else ttl):
            if not (name in ("mics", "home") and _page_has_gone_ads(ent[1])):  # an ad on it sold since: rebuild now
                return ent[1]
            _html_ttl_cache.pop(name, None)
        return None
    html = ready()
    if html is not None:
        return html
    # Taps arriving while this page is being built wait for that one build instead of each starting another.
    with _ttl_build_locks.setdefault(name, threading.Lock()):
        html = ready()
        if html is not None:
            return html
        html = render()
        _html_ttl_cache[name] = (time.time(), html)
    if name in ("mics", "home"):  # a just-built page is current: don't re-check (and rebuild) it for the same ads
        _page_note_built(html)
    return html


def _page_fast(name: str, render) -> str:
    """The page within PAGE_WAIT seconds: fresh if it's ready, otherwise the saved copy
    while one render (never two) finishes in the background and updates that copy."""
    if not _page_warm[name].is_set() and time.time() - _started_at < PAGE_SNAPSHOT_WINDOW:
        saved = _page_saved(name, PAGE_STANDIN_MAX_AGE if name in ("home", "mics") else None)
        if saved:
            return saved
    with _page_jobs_lock:
        job = _page_jobs.get(name)
        if job is None or job.done():
            job = _page_jobs[name] = Future()

            @copy_current_request_context
            def work(done=job):
                try:
                    html = render()
                    _page_write(name, html)
                    done.set_result(html)
                except Exception as e:
                    logging.exception("%s render failed", name)
                    done.set_exception(e)
            threading.Thread(target=work, name=f"{name}-render", daemon=True).start()
    try:
        return job.result(timeout=PAGE_WAIT)
    except FutureTimeout:
        return _page_saved(name) or job.result()


HOT_MIN_PRICE = 100  # Home's Smokin' hot deals


def _drop_monitor_strips(ctx: dict) -> dict:
    """Show-time only: studio monitors/speakers that are not mics leave every strip on
    Home and Mic Focus (New, Best deals, local...). Starred ads always stay."""
    try:
        from scrapers.enrich import is_monitor_only

        def _bad(y):
            return (isinstance(y, dict) and y.get("title") and not y.get("favorite")
                    and is_monitor_only(y.get("title")))
        out = dict(ctx)
        for k, v in ctx.items():
            if isinstance(v, list):
                nv = []
                for x in v:
                    if _bad(x):
                        continue
                    if isinstance(x, dict) and isinstance(x.get("rows"), list):
                        x = dict(x, rows=[y for y in x["rows"] if not _bad(y)])
                    nv.append(x)
                out[k] = nv
            elif isinstance(v, dict) and any(isinstance(vv, list) for vv in v.values()):
                out[k] = {kk: ([y for y in vv if not _bad(y)] if isinstance(vv, list) else vv)
                          for kk, vv in v.items()}
        return out
    except Exception:
        logging.exception("Monitor strip filter failed")
        return ctx


_stale_cache: dict = {}
STALE_CACHE_SECS = 240  # item 289: reuse the freshness verdict for 4 minutes (same ads, same order)


_sold_marker_memo = [0.0, (0, "")]


def _sold_marker():
    """(count, newest time) of ads marked sold. The scout container writes sold flags to the
    shared database without touching this process's data version, so the freshness cache
    watches this too and never lags a sold flag. Re-read at most every 5 seconds."""
    now = time.time()
    if now - _sold_marker_memo[0] < 5:
        return _sold_marker_memo[1]
    try:
        import sqlite3
        from scrapers.store import DB_PATH
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=1)
        try:
            row = conn.execute("SELECT COUNT(*), MAX(sold_at) FROM seen WHERE sold = 1").fetchone()
        finally:
            conn.close()
        _sold_marker_memo[1] = (row[0], row[1] or "")
    except Exception:
        pass
    _sold_marker_memo[0] = now
    return _sold_marker_memo[1]


def _stale_urls_cached(urls: list):
    """Show-time cache around freshness.stale_urls (the filter itself is untouched): the
    Telex List matching inside it was the slowest step of /deals. Keyed by the exact ad
    list and the data version, so a hide/scrape change is picked up at once."""
    from scrapers import freshness
    key = (tuple(urls), _data_version[0], _sold_marker())
    hit = _stale_cache.get("v")
    now = time.time()
    if hit and hit[0] == key and now - hit[1] < STALE_CACHE_SECS:
        return hit[2]
    bad = freshness.stale_urls(urls)
    _stale_cache["v"] = (key, now, bad)
    return bad


def _fresh_lists(ctx: dict) -> dict:
    """Every list of ads in a page's context, minus ads that fail the shared freshness
    rule (scrapers/freshness.py): old, relisted, sold or not seen live in 24 hours.
    Lists of groups (an outboard target's rows) are filtered inside."""
    from scrapers import freshness
    urls = []
    for v in ctx.values():
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    if x.get("url") and x.get("title"):
                        urls.append(x["url"])
                    for y in x.get("rows") or [] if isinstance(x.get("rows"), list) else []:
                        if isinstance(y, dict) and y.get("url"):
                            urls.append(y["url"])
        elif isinstance(v, dict):
            for vv in v.values():
                if isinstance(vv, list):
                    urls += [y.get("url") for y in vv if isinstance(y, dict) and y.get("url") and y.get("title")]
    try:
        bad = _stale_urls_cached(urls)
    except Exception:
        logging.exception("Freshness filter failed")
        return ctx
    if not bad:
        return ctx
    out = dict(ctx)
    for k, v in ctx.items():
        if isinstance(v, list):
            nv = []
            for x in v:
                if isinstance(x, dict) and x.get("url") in bad and x.get("title"):
                    continue
                if isinstance(x, dict) and isinstance(x.get("rows"), list):
                    x = dict(x, rows=[y for y in x["rows"] if not (isinstance(y, dict) and y.get("url") in bad)])
                nv.append(x)
            out[k] = nv
        elif isinstance(v, dict) and any(isinstance(vv, list) for vv in v.values()):
            out[k] = {kk: ([y for y in vv if not (isinstance(y, dict) and y.get("url") in bad and y.get("title"))]
                           if isinstance(vv, list) else vv) for kk, vv in v.items()}
    return out


def _sf(items, strip):
    """Shared show-time junk filter for one Home strip (scrapers/home_new_filter.strip_filter)."""
    from scrapers.home_new_filter import strip_filter
    before = len(items) if hasattr(items, "__len__") else None
    out = strip_filter(items, strip, cable_wanted=_cable_wanted, telex_names=_telex_names,
                       hide_accessories=load_config_raw().get("hide_accessories", True))
    try:  # item 478: remember how many the junk filter hid (Home page fills this; show-time only)
        rec = getattr(_hidden_tl, "rec", None)
        if rec is not None and before is not None:
            rec[strip] = rec.get(strip, 0) + max(0, before - len(out))
    except Exception:
        pass
    return out


_hidden_tl = threading.local()


def _home_page(ctx_only=False):
    """Home: new results, smokin' hot deals, outboard (Distressor), a compact
    Mics section, what's coming next, and the "Check these" list last.
    ctx_only=True returns the finished page data (same filters) without rendering or saving anything."""
    _hidden_tl.rec = {}  # item 478: per-strip count of ads the junk filter hid
    ctx = _mics_ctx()
    cfg = load_config_raw()
    st, by, listed = ctx["st"], ctx["by"], ctx["listed"]
    outboard_keys = ctx["outboard_keys"]
    since = ctx["since_iso"]
    # Smokin' hot: the Telex List's 50%+ deals and the mic deals, best score first.
    from scrapers.reposts import collapse_reposts
    # Cheap Telex List parts (connectors, cables) stay on the Telex List and Shopping list, not here.
    from scrapers.enrich import parse_price
    from scrapers import placeholder_price as _placeholder_price
    hot, seen_urls = [], set()
    for l in collapse_reposts(sorted(ctx["deals"] + ctx["hits"], key=lambda l: -(l.get("score") or 0))):
        if l.get("url") not in seen_urls:
            seen_urls.add(l.get("url"))
            if (parse_price(l.get("price")) or HOT_MIN_PRICE) >= HOT_MIN_PRICE and not _thin_value(l) \
                    and not _placeholder_price.is_placeholder(l.get("title"), l.get("price")):
                hot.append(l)
    # Outboard targets (the Distressor; others can be added to mic_focus.TARGETS with outboard=True).
    outboard = []
    for t in st["targets"]:
        if not t.get("outboard"):
            continue
        ls = [l for l in ctx["all_hits"] if l["mic"]["target"] == t["key"] and l.get("url") not in seen_urls
              and _outboard_fresh_near(l)]
        outboard.append({"key": t["key"], "name": t["name"].replace("Empirical Labs ", ""), "note": t.get("note"),
                         "on": t["on"], "rows": ls})
    mic_keys = [t["key"] for t in st["targets"] if t["key"] not in outboard_keys]
    mic_targets = [t for t in st["targets"] if t["key"] in mic_keys]
    mic_count = sum(len(by.get(k) or []) for k in mic_keys)
    # New since you last looked: all gear (Telex List and mics, outboard too).
    new = list(ctx["new"])
    big_moved = []  # full-size consoles pulled out of New / Local, shown in the preamp strip instead
    if since:
        have = {l.get("url") for l in new}
        try:
            for l in _feed_items(cfg):
                age = l["age_days"] if l.get("age_days") is not None else 999
                if (l.get("first_seen") or "") > since and age <= FEED_RECENT_DAYS and l.get("url") not in have \
                        and not l.get("sold") and not l.get("hidden"):
                    have.add(l.get("url"))
                    new.append(l)
        except Exception:
            logging.exception("Home: Telex List new results failed")
        for k in mic_keys + list(outboard_keys):
            for l in by.get(k) or []:
                if (l.get("first_seen") or "") > since and l.get("url") not in have:
                    have.add(l.get("url"))
                    new.append(l)
        try:  # full-size consoles move to the "Preamps & consoles" strip (show-time only)
            from scrapers.odd_gear import split_big_consoles
            new, _moved = split_big_consoles(new, _telex_names)
            big_moved += _moved
        except Exception:
            logging.exception("Home: big-console split (new) failed")
        new = _sf(new, "new")  # shared junk filter: cables, store-new, synth/CV boxes, off-topic
        try:  # multi-item lots are not single-item cards in the New strip
            from scrapers.mixed_lot import multi_item_lot
            new = [l for l in new if l.get("favorite") or not multi_item_lot(l.get("title"))]
        except Exception:
            logging.exception("Home: new lot filter failed")
        try:  # $2,000+ ads far above their used value are not "new finds" (show-time only)
            from scrapers.new_overpriced import drop_far_over_comp
            new = drop_far_over_comp(new)
        except Exception:
            logging.exception("Home: new overpriced filter failed")
        new.sort(key=listed, reverse=True)
        new = collapse_reposts(new)
        try:
            from scrapers.reposts import collapse_cross_site
            new = collapse_cross_site(new)
        except Exception:
            pass
        try:
            from scrapers.taste_score import taste_first
            new = taste_first(new, listed)  # stable: lookalikes of your stars first inside each day
        except Exception:
            logging.exception("Home: taste ordering failed")
        try:
            from scrapers.taste_score import tag_taste_badges
            new = tag_taste_badges(new)  # show-time chip only; copies the dicts
        except Exception:
            logging.exception("Home: taste badge failed")
        try:
            from scrapers.taste_score import tag_starred_model
            new = tag_starred_model(new)  # show-time chip only; copies the dicts
        except Exception:
            logging.exception("Home: starred-model chip failed")
        try:
            from scrapers.gold_maker import tag_gold_maker
            new = tag_gold_maker(new)  # show-time gold badge only; copies the dicts
        except Exception:
            logging.exception("Home: gold maker badge failed")
        try:
            from scrapers.sweet_spot import sweet_first
            new = sweet_first(new, listed)
        except Exception:
            logging.exception("Home: sweet-spot ordering failed")
        try:
            from scrapers.brand_fit import best_fit_first
            new = best_fit_first(new)  # stable: brands you star more than you hide go first
        except Exception:
            logging.exception("Home: brand-fit ordering failed")
        try:  # stable: ads matching only a brand-only Telex term (e.g. "ssl") sink below model matches, same day
            from scrapers.home_new_filter import sink_broad_matches
            from scrapers.telex_suggest import brand_only_terms
            new = sink_broad_matches(new, brand_only_terms(_telex_terms(cfg)))
        except Exception:
            logging.exception("Home: broad-term sink failed")
    # Vague-title ads the AI named from the photo and that are 50%+ under used.
    mislabeled = []
    try:
        from scrapers import mic_focus, mislabeled as ML
        from scrapers.enrich import parse_price
        mislabeled = _decorate(mic_focus.still_showing(_cached_find("mislabeled", ML.find, cfg)))
        for l in mislabeled:
            l["comp"] = {"pct": round((1 - (parse_price(l.get("price")) or 0) / l["used_value"]) * 100),
                         "ref": f"${l['used_value']:,}", "est": False, "label": f"AI guess: {l['guess']}"}
    except Exception:
        logging.exception("Home: mislabeled finder failed")
    quiet = []
    try:
        from scrapers import mic_focus, quiet_auctions
        quiet = _decorate(mic_focus.still_showing(_cached_find("quiet", quiet_auctions.find, cfg)))
        for l in quiet:
            q = l["quiet"]
            l["comp"] = {"pct": q["pct"], "ref": f"${q['used']:,}", "est": False, "label": "Used market"}
        quiet.sort(key=lambda l: l["quiet"]["ends"])
    except Exception:
        logging.exception("Home: quiet auctions failed")
    motivated = []
    try:
        from scrapers import mic_focus, motivated as MOT
        motivated = _decorate(mic_focus.still_showing(_cached_find("motivated", MOT.find, cfg)))
        for l in motivated:
            m = l["motivated_ad"]
            l["comp"] = {"pct": m["pct"], "ref": f"${m['used']:,}", "est": False, "label": "Used market"}
        motivated = collapse_reposts(sorted(motivated, key=lambda l: -l["motivated_ad"]["pct"]))
    except Exception:
        logging.exception("Home: motivated sellers failed")
    clones, posting = [], {}
    try:  # the clone makers' newest ads, every source (cached + pre-warmed like the other finders)
        from scrapers import clone_makers, mic_focus, posting_times
        clones = _decorate(mic_focus.still_showing(_cached_find("clones", clone_makers.find, cfg)))
        clones = _sf(clones, "clones")
        posting = posting_times.summary()  # reads one small saved file
    except Exception:
        logging.exception("Home: clone-maker feed failed")
    maker_auctions = []
    try:  # starred clone makers' auctions ending in the next 24 hours (saved data only)
        from scrapers import maker_auctions as _MA
        maker_auctions = _finder_cards("maker_auctions", _MA.find, cfg)
        maker_auctions.sort(key=lambda l: l["auction_end"]["ends"])
    except Exception:
        logging.exception("Home: maker auctions failed")
    your_makers = []
    try:  # fresh ads from the makers you starred 2+ times (saved data only, cached like its neighbours)
        from scrapers import your_makers as _YM
        your_makers = _finder_cards("your_makers", _YM.find, cfg)
    except Exception:
        logging.exception("Home: your makers failed")
    quiet_makers = []
    try:  # starred makers with no new ads for ~2 weeks (saved data only, cached)
        from scrapers import quiet_makers as _QM
        quiet_makers = _QM.find()
    except Exception:
        logging.exception("Home: quiet makers failed")
    swap_meets = []
    try:  # swap meets / studio sales from the owner's small list (saved data only)
        from scrapers import swap_meets as _SM
        swap_meets = _SM.upcoming(cfg)
    except Exception:
        logging.exception("Home: swap meets failed")
    local, local_area = [], {}
    try:  # fresh, in-budget ads close to home, newest post first
        from scrapers import local_deals
        local_area = local_deals.area(cfg)
        local = [l for l in _finder_cards("local", local_deals.find, cfg) if local_deals.confirmed(l)]
        try:
            from scrapers.odd_gear import split_big_consoles
            local, _moved = split_big_consoles(local, _telex_names)
            big_moved += _moved
        except Exception:
            logging.exception("Home: big-console split (local) failed")
        try:  # multi-item lots ("Huge Lot Of 27 ...") are not single-item cards; they stay in the Lots strip
            from scrapers.mixed_lot import multi_item_lot
            local = [l for l in local if l.get("favorite") or not multi_item_lot(l.get("title"))]
        except Exception:
            logging.exception("Home: local lot filter failed")
        local = collapse_reposts(_sf(local, "local"))
        from scrapers.reposts import collapse_same_title_seller
        local = collapse_same_title_seller(local)
        from scrapers.ship_tag import ship_status
        local = [dict(l, ship_status=ship_status(l.get("title"), l.get("description"), l.get("source_name"))) for l in local]
        try:  # pair/lot titles: tag them and skip the single-unit deal comparison
            from scrapers.home_pair_lot_check import mark_local
            local = mark_local(local)
        except Exception:
            logging.exception("Home: pair/lot tag (local) failed")
        try:  # item 534: pricier same-model card links to the cheaper one (copies, show-time only)
            from scrapers.spread_note import annotate
            local = annotate(local)
        except Exception:
            logging.exception("Home: spread note (local) failed")
        if request.args.get("ships") == "1":  # applied after the cached list is built
            local = [l for l in local if l["ship_status"] == "ships"]
    except Exception:
        logging.exception("Home: local section failed")
    desk_shelf = None  # None = still building (shows nothing); [] = none fresh right now
    try:  # whole consoles, tape machines, vintage console modules (saved data only, built behind the page)
        from scrapers import bg_cache as _bgc, desk_shelf as _DS
        desk_shelf = _bgc.get("home-desk-shelf", lambda: _DS.load(cfg), 1800, None)
    except Exception:
        logging.exception("Home: desks shelf failed")
    try:  # matching vintage modules from one maker, added up (stored data only)
        desk_sets = _DS.module_sets(desk_shelf) if desk_shelf else []
    except Exception:
        desk_sets = []
    lots = []
    try:  # multi-item ads priced under the sum of their parts
        from scrapers import lot_hunter
        lots = _finder_cards("lots", lot_hunter.find, cfg)
    except Exception:
        logging.exception("Home: lot hunter failed")
    wanted_ads = []
    try:  # no-price / "must go" local ads for buy-list gear
        from scrapers import wanted_ads as WA
        wanted_ads = [l for l in _finder_cards("wanted_ads", WA.find, cfg) if _outboard_fresh_near(l)][:WA.LIMIT]
    except Exception:
        logging.exception("Home: wanted-ad sniper failed")
    fixers = []
    try:  # for-parts / needs-tubes ads on valuable gear, with profit-if-fixed
        from scrapers import fixer_upper
        fixers = _finder_cards("fixers", fixer_upper.find, cfg)
    except Exception:
        logging.exception("Home: fixer-upper finder failed")
    mods = []
    try:  # capsule / transformer upgrades priced like a stock mic
        from scrapers import mod_finder
        mods = _finder_cards("mods", mod_finder.find, cfg)
    except Exception:
        logging.exception("Home: mod finder failed")
    preamp_lane = []
    try:  # fresh preamps / interfaces / strips / consoles priced under their used value
        from scrapers import preamp_lane as _PL
        preamp_lane = [l for l in _finder_cards("preamp_lane", _PL.find, cfg)
                       if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_PL.LIMIT]
    except Exception:
        logging.exception("Home: preamp lane failed")
    try:  # big consoles pulled out of New / Local: only fresh ones, and only if not already there
        have_pl = {l.get("url") for l in preamp_lane}
        for l in big_moved:
            age_d = l.get("age_days") if l.get("age_days") is not None else 999
            if age_d <= FEED_RECENT_DAYS and l.get("url") not in have_pl and not l.get("sold") and not l.get("hidden"):
                have_pl.add(l.get("url"))
                preamp_lane.append(l)
    except Exception:
        logging.exception("Home: routing big consoles to the preamp lane failed")
    mastering_chain = []
    try:  # fresh summing mixers / bus comps / mastering EQs / tube pres, $1,000-$2,000, under used value
        from scrapers import mastering_chain as _MC
        mastering_chain = [l for l in _finder_cards("mastering_chain", _MC.find, cfg)
                           if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_MC.LIMIT]
    except Exception:
        logging.exception("Home: mastering chain strip failed")
    big_ticket = []
    try:  # fresh $2,000-$8,000 pro studio gear 25%+ under a used value backed by 3+ sales (item 397)
        from scrapers import big_ticket as _BT
        big_ticket = [l for l in _finder_cards("big_ticket", _BT.find, cfg, ttl=900)
                      if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_BT.LIMIT]
    except Exception:
        logging.exception("Home: big-ticket lane failed")
    interface_stepup = []
    try:  # fresh bigger interfaces (Apollo x8p/x16, UFX, Symphony...) 20%+ under a used value (item 398)
        from scrapers import interface_stepup as _IS
        interface_stepup = [l for l in _finder_cards("interface_stepup", _IS.find, cfg, ttl=900)
                            if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_IS.LIMIT]
    except Exception:
        logging.exception("Home: interface step-up strip failed")
    gem_lane = []
    try:  # fresh mics / preamps under $500 and 30%+ under their used value
        from scrapers import gem_lane as _GL
        gem_lane = [l for l in _finder_cards("gem_lane", _GL.find, cfg)
                    if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_GL.LIMIT]
    except Exception:
        logging.exception("Home: gem lane failed")
    monitor_strip = []
    try:  # item 409: fresh studio monitors 25%+ under their pair-aware used value (show-time only, sends nothing)
        from scrapers import monitor_strip as _MS
        monitor_strip = [l for l in _finder_cards("monitor_strip", _MS.find, cfg)
                         if (l.get("age_days") if l.get("age_days") is not None else 999) <= FEED_RECENT_DAYS][:_MS.LIMIT]
    except Exception:
        logging.exception("Home: monitor strip failed")
    parts_radar = []
    try:  # transformers / T4B cells / NOS tubes well under their usual price
        from scrapers import parts_radar as _PR
        parts_radar = _finder_cards("parts_radar", _PR.find, cfg)
    except Exception:
        logging.exception("Home: parts radar failed")
    windows = []
    try:  # models whose asking prices are falling across several sellers (30-min cache: it reads ~75 days of ads)
        from scrapers import price_windows as _PW
        windows = _finder_cards("windows", _PW.find, cfg, ttl=1800)
    except Exception:
        logging.exception("Home: price windows failed")
    try:  # the same shared junk filter on every other strip (see scrapers/home_new_filter.HOME_STRIPS)
        hot = _sf(hot, "hot")
        for o in outboard:
            o["rows"] = _sf(o["rows"], "outboard")
        mislabeled = _sf(mislabeled, "mislabeled")
        quiet = _sf(quiet, "quiet")
        motivated = _sf(motivated, "motivated")
        maker_auctions = _sf(maker_auctions, "maker_auctions")
        your_makers = _sf(your_makers, "your_makers")
        lots = _sf(lots, "lots")
        try:  # lots that cost more than buying the pieces one by one stay off Home (item 408)
            from scrapers.lot_overcomp import keep_rows as _lot_overcomp_keep
            lots = _lot_overcomp_keep(lots)
        except Exception as _e408:
            app.logger.warning("lot_overcomp skipped: %s", _e408)
        wanted_ads = _sf(wanted_ads, "wanted_ads")
        fixers = _sf(fixers, "fixers")
        mods = _sf(mods, "mods")
        preamp_lane = _sf(preamp_lane, "preamp_lane")
        mastering_chain = _sf(mastering_chain, "mastering_chain")
        gem_lane = _sf(gem_lane, "gem_lane")
        monitor_strip = _sf(monitor_strip, "monitor_strip")
        big_ticket = _sf(big_ticket, "big_ticket")
        interface_stepup = _sf(interface_stepup, "interface_stepup")
        parts_radar = _sf(parts_radar, "parts_radar")
        windows = _sf(windows, "windows")
    except Exception:
        logging.exception("Home: shared strip filter failed")
    try:  # show-time recheck: no comp shown, or ask at/above the comp shown, means it isn't a deal here
        from scrapers.strip_recheck import filter_strip as _recheck_strip
        hot = _recheck_strip(hot)
        from scrapers.hot_sanity import filter_strip as _hot_sanity  # item 421
        hot = _hot_sanity(hot)
        preamp_lane = _recheck_strip(preamp_lane)
        from scrapers.zero_gap import filter_strip as _zero_gap  # item 426
        windows = _zero_gap(windows)
        preamp_lane = _zero_gap(preamp_lane)  # item 428
        monitor_strip = _zero_gap(monitor_strip)
    except Exception:
        logging.exception("Home: strip recheck failed")
    buy_sheet = []
    try:  # buy-sheet matcher: cheapest fresh in-budget ad per remaining item (saved data only, cached)
        from scrapers import buy_sheet as _BS, mic_focus
        for row in _cached_find("buy_sheet", _BS.find, cfg, ttl=600):
            pick_one = None
            for cand in [row["listing"]] + list(row.get("alts") or []) if row.get("listing") else []:
                ok = _sf(_decorate(mic_focus.still_showing([cand])), "buy_sheet")
                if ok:
                    pick_one = ok[0]
                    break
            buy_sheet.append({"item": row["item"], "listing": pick_one,
                              "pct": (pick_one or {}).get("buy_sheet", {}).get("pct")})
    except Exception:
        logging.exception("Home: buy sheet failed")
    try:  # one card per ad: New first, then strips skip ads already shown above them
        from scrapers.reposts import one_card_per_ad
        from scrapers.enrich import dup_key
        new = one_card_per_ad(new)
        from scrapers.badge_vs_comp import fix_strip as _badge_vs_comp  # item 431
        new = _badge_vs_comp(new)
        shown_ads = {dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url")) for l in new[:24]}
        clones = one_card_per_ad(clones, shown_ads)
        preamp_lane = one_card_per_ad(preamp_lane, shown_ads)
        mastering_chain = one_card_per_ad(mastering_chain, shown_ads | {dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url")) for l in preamp_lane})
        gem_lane = one_card_per_ad(gem_lane, shown_ads | {dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url")) for l in preamp_lane})
        monitor_strip = one_card_per_ad(monitor_strip, shown_ads)
        windows = one_card_per_ad(windows, shown_ads)
        motivated = one_card_per_ad(motivated, shown_ads)
        shown_ads |= {dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url")) for l in local[:12]}
        hot = one_card_per_ad(hot, shown_ads)
    except Exception:
        logging.exception("Home: one-card-per-ad failed")
    new_cables = []
    try:  # every cable/connector card in New folds into one "+N cables and connectors" card at the end
        from scrapers.enrich import is_accessory_only as _is_acc3
        from scrapers.wanted import is_cable_term as _is_cable_term
        from scrapers.home_new_filter import cap_cables
        new, new_cables = cap_cables(
            new, lambda l: not l.get("mic") and (_cable_wanted(l) or (_is_acc3(l.get("title")) and _is_cable_term(l.get("title") or ""))), cap=0)
    except Exception:
        logging.exception("Home: cable cap failed")
    new_stacks = []
    try:  # 3+ ads of one model on one day: keep the 2 cheapest, fold the rest into "+N more <model>"
        from scrapers.enrich import model_key as _mk91, parse_price as _pp91
        from scrapers.home_new_filter import fold_model_stacks
        new, new_stacks = fold_model_stacks(new, _mk91, lambda l: _pp91(l.get("price")))
        for _s in new_stacks:
            _s["label"] = _s["model"].split("|")[0].replace(":", " ")
            _s["rows"] = _s.pop("items")  # "rows" lists get the same freshness / placeholder-price / sold-check treatment as strips
    except Exception:
        logging.exception("Home: model stack fold failed")
        new_stacks = []
    local_stacks, hot_stacks = [], []
    try:  # same show-time fold for the Local and Smokin' hot strips
        from scrapers.enrich import model_key as _mk92, parse_price as _pp92
        from scrapers.home_new_filter import fold_model_stacks as _fold92
        local, local_stacks = _fold92(local, _mk92, lambda l: _pp92(l.get("price")))
        hot, hot_stacks = _fold92(hot, _mk92, lambda l: _pp92(l.get("price")))
        for _s in local_stacks + hot_stacks:
            _s["label"] = _s["model"].split("|")[0].replace(":", " ")
            _s["rows"] = _s.pop("items")
    except Exception:
        logging.exception("Home: local/hot model stack fold failed")
        local_stacks, hot_stacks = [], []
    try:  # the same model in New and Smokin' hot / Local shows once; repeats fold into the earlier strip's "+N more"
        from scrapers.enrich import model_key as _mk137
        from scrapers.home_new_filter import fold_across_strips
        (new, new_stacks), (hot, hot_stacks), (local, local_stacks) = fold_across_strips(
            [(new, new_stacks), (hot, hot_stacks), (local, local_stacks)], _mk137, rows_key="rows")
        for _s in new_stacks + hot_stacks + local_stacks:
            if not _s.get("label"):
                _s["label"] = _s["model"].split("|")[0].replace(":", " ")
    except Exception:
        logging.exception("Home: cross-strip model fold failed")
    try:  # item 183: one card per model across every strip (cheapest stays, the rest go to "+N more" or are hidden)
        from scrapers.enrich import model_key as _mk183, parse_price as _pp183
        from scrapers.home_new_filter import one_card_per_model
        _res183 = one_card_per_model(
            [("new", new, new_stacks), ("hot", hot, hot_stacks), ("local", local, local_stacks),
             ("motivated", motivated, None), ("clones", clones, None), ("preamp_lane", preamp_lane, None),
             ("mastering_chain", mastering_chain, None), ("gem_lane", gem_lane, None), ("monitor_strip", monitor_strip, None), ("windows", windows, None), ("mislabeled", mislabeled, None)],
            _mk183, lambda l: _pp183(l.get("price")))
        new, new_stacks = _res183["new"]
        hot, hot_stacks = _res183["hot"]
        local, local_stacks = _res183["local"]
        motivated, clones, preamp_lane = _res183["motivated"][0], _res183["clones"][0], _res183["preamp_lane"][0]
        mastering_chain = _res183["mastering_chain"][0]
        gem_lane, windows, mislabeled = _res183["gem_lane"][0], _res183["windows"][0], _res183["mislabeled"][0]
        monitor_strip = _res183["monitor_strip"][0]
    except Exception:
        logging.exception("Home: one-card-per-model failed")
    ctx.update(local_stacks=local_stacks, hot_stacks=hot_stacks)
    ctx.update(new_stacks=new_stacks, new_cables=new_cables,new=new, hot=hot, outboard=outboard, mic_targets=mic_targets, mic_count=mic_count, mislabeled=mislabeled,
               quiet=quiet, motivated=motivated, clones=clones, maker_auctions=maker_auctions, your_makers=your_makers, quiet_makers=quiet_makers, posting=posting, local=local, local_area=local_area, swap_meets=swap_meets, desk_shelf=desk_shelf, desk_sets=desk_sets, lots=lots, wanted_ads=wanted_ads, fixers=fixers,
               mods=mods, preamp_lane=preamp_lane, mastering_chain=mastering_chain, big_ticket=big_ticket, interface_stepup=interface_stepup, gem_lane=gem_lane, monitor_strip=monitor_strip, parts_radar=parts_radar, windows=windows, buy_sheet=buy_sheet)
    try:  # show-time tag on Smokin' hot cards whose stored photo is empty (no filtering)
        from scrapers.no_photo_tag import tag as _nophoto282, ask_draft as _nophotoask283
        from scrapers.untested_tag import tag as _untested287, offer_hint as _untested_offer292
        from scrapers.stolen_photo import tag as _stolen514
        from scrapers.no_photo_tag import photos_first as _photos_first519
        _hs519 = [y for s in ctx.get("hot_stacks") or [] if isinstance(s, dict) for y in s.get("rows") or []]
        _ls519 = [y for s in ctx.get("local_stacks") or [] if isinstance(s, dict) for y in s.get("rows") or []]
        for _l in list(ctx.get("hot") or []) + _hs519 + list(ctx.get("local") or []) + _ls519:
            if isinstance(_l, dict):
                _l["stolen_photo_tag"] = _stolen514(_l)
                _l["no_photo_tag"] = _nophoto282(_l)
                _l["no_photo_ask"] = _nophotoask283(_l)
                _l["untested_tag"] = _untested287(_l)
                try:
                    _l["untested_offer"] = _untested_offer292(_l)
                except Exception:
                    _l["untested_offer"] = None
        from scrapers.enrich import headphones_chip as _hpchip574
        for _l in list(ctx.get("local") or []) + _ls519:
            if isinstance(_l, dict):
                _l["kind_chip"] = _hpchip574(_l.get("title"))
        from scrapers.enrich import pair_chip as _pairchip575
        _ns575 = [y for s in ctx.get("new_stacks") or [] if isinstance(s, dict) for y in s.get("rows") or []]
        for _l in list(ctx.get("new") or []) + _ns575 + list(ctx.get("hot") or []) + _hs519 + list(ctx.get("local") or []) + _ls519:
            if isinstance(_l, dict):
                _l["pair_chip"] = _pairchip575(_l.get("title"))
        from scrapers.enrich import condition_chip as _condchip576
        for _l in list(ctx.get("new") or []) + _ns575 + list(ctx.get("hot") or []) + _hs519 + list(ctx.get("local") or []) + _ls519:  # (mic_targets are search settings, not ads: no chip)
            if isinstance(_l, dict):
                _l["cond_chip"] = _condchip576(_l.get("title"), _l.get("description"),
                                               (_l.get("mic") or {}).get("pct") if isinstance(_l.get("mic"), dict) and (_l.get("mic") or {}).get("pct") is not None
                                               else (_l.get("comp") or {}).get("pct"))
        if isinstance(ctx.get("local"), list):
            ctx["local"] = _photos_first519(ctx["local"])
    except Exception:
        logging.exception("Home: no-photo tag failed")
    _ms409 = ctx.pop("monitor_strip", None) or []  # the monitor strip is the one place monitors belong
    def _strip_count(c, k):  # ads in a strip: loose list plus rows inside its stacks
        return len(c.get(k) or []) + sum(len((s or {}).get("rows") or []) for s in (c.get(k + "_stacks") or []) if isinstance(s, dict))
    _before_fresh = {}
    try:
        _before_fresh = {k: _strip_count(ctx, k) for k in ("new", "local", "hot")}
    except Exception:
        logging.exception("Home: emptied-by-freshness count (before) failed")
    ctx = _drop_monitor_strips(_fresh_lists(ctx))
    try:  # display only: note strips that are empty ONLY because the freshness filter removed every ad
        ctx["emptied"] = {k: n for k, n in _before_fresh.items() if n > 0 and _strip_count(ctx, k) == 0}
    except Exception:
        logging.exception("Home: emptied-by-freshness count (after) failed")
        ctx["emptied"] = {}
    ctx["monitor_strip"] = _fresh_lists({"monitor_strip": _ms409}).get("monitor_strip", [])  # same freshness rule, no monitor fold
    try:  # badges on shipped ads count ask + listed shipping, matching the 'real price' line (display only)
        from scrapers.shipping_check import apply_delivered as _apply_dlv390
        for _v in list(ctx.values()):
            if isinstance(_v, list):
                for _l in _v:
                    if isinstance(_l, dict):
                        _apply_dlv390(_l)
                        for _r in _l.get("rows") or []:
                            _apply_dlv390(_r)
    except Exception:
        logging.exception("Home: delivered-price percent failed")
    for _k in ("new_stacks", "local_stacks", "hot_stacks"):
        ctx[_k] = [s for s in ctx.get(_k) or [] if s.get("rows")]  # a fold whose ads all went stale disappears
    try:  # last look: cable cap + freshness shift ads into New's first 24, so strips must skip those too
        from scrapers.reposts import drop_already_shown, collapse_cross_site
        top_new = (ctx.get("new") or [])[:24]
        for name in ("clones", "preamp_lane", "big_ticket", "interface_stepup", "mastering_chain", "gem_lane", "windows", "motivated", "hot", "your_makers"):
            ctx[name] = drop_already_shown(ctx.get(name) or [], top_new)
        try:  # cap at 8 and skip ads the Clone makers / Preamps strips above already show
            _above = list(ctx.get("clones") or []) + list(ctx.get("preamp_lane") or [])
            from scrapers.far_last import far_last
            ctx["your_makers"] = far_last(drop_already_shown(ctx.get("your_makers") or [], _above))[:8]
        except Exception:
            logging.exception("Home: your makers dedupe failed")
        ctx["gem_lane"] = drop_already_shown(ctx.get("gem_lane") or [], ctx.get("preamp_lane") or [])
        try:
            from scrapers.far_last import far_last
            ctx["gem_lane"] = far_last(ctx["gem_lane"])
        except Exception:
            logging.exception("Home: gem lane far-last failed")
        ctx["clones"] = collapse_cross_site(ctx["clones"])  # same mic on eBay + Reverb = one card
    except Exception:
        logging.exception("Home: final strip dedupe failed")
    try:  # one ad = one card on Home: keep it in the first strip it qualifies for (show-time only)
        from scrapers.reposts import drop_across_strips
        ctx.update(drop_across_strips(ctx))
    except Exception:
        logging.exception("Home: across-strips dedupe failed")
    try:  # last pass: also covers "+N more" stack rows and the Your makers / Monitors / Check these strips
        from scrapers.reposts import drop_dupes_final
        ctx = drop_dupes_final(ctx)
    except Exception:
        logging.exception("Home: final dedupe failed")
    try:  # private sellers ahead of shops among same-day ads only (scrapers/private_lane.py, show-time only)
        from scrapers import private_lane
        ctx = private_lane.apply_to_home(ctx)
    except Exception:
        logging.exception("Home: private-seller lane failed")
    try:  # "Check these": no $5,000+ asks or ads 20%+ over their used value (show-time only)
        from scrapers.check_strip_cap import drop_pricey as _drop_pricey_check
        ctx["check"] = _drop_pricey_check(list(ctx.get("check") or []))
    except Exception:
        logging.exception("Home: check strip cap failed")
    try:  # $1-$5 stand-in prices on $200+ models show "price not listed, ask" (scrapers/placeholder_price.py)
        for k, v in list(ctx.items()):
            if isinstance(v, list):
                ctx[k] = [_placeholder_price.mask(x) if isinstance(x, dict) and "rows" not in x else
                          ({**x, "rows": [_placeholder_price.mask(y) for y in x["rows"]]}
                           if isinstance(x, dict) and isinstance(x.get("rows"), list) else x) for x in v]
    except Exception:
        logging.exception("Home: placeholder price mask failed")
    try:  # item 510: ads with no real price go after the priced ads of their strip (stable, show-time only)
        from scrapers.no_price_sort import unpriced_last
        for _k in ("new", "local", "hot", "clones", "preamp_lane", "big_ticket", "interface_stepup",
                   "mastering_chain", "gem_lane", "windows", "motivated", "check", "monitor_strip"):
            if isinstance(ctx.get(_k), list):
                ctx[_k] = unpriced_last(ctx[_k])
    except Exception:
        logging.exception("Home: unpriced-last sort failed")
    try:  # item 476: non-mic ads under $250 in New fold into one closed "Cheap bin" row (show-time only, nothing removed)
        from scrapers.cheap_bin import split_cheap
        _mic_word = re.compile(r"\bmic(?:s|rophones?)?\b", re.I)
        ctx["new"], ctx["new_cheap"] = split_cheap(
            ctx.get("new") or [], lambda l: bool(l.get("mic")) or bool(_mic_word.search(l.get("title") or "")))
    except Exception:
        logging.exception("Home: cheap bin failed")
        ctx["new_cheap"] = []
    ctx["hidden_counts"] = dict(getattr(_hidden_tl, "rec", None) or {})
    _hidden_tl.rec = None
    _now_hot["t"], _now_hot["hot"] = time.time(), list(ctx.get("hot") or [])[:3]  # /now reuses this
    try:  # strip change watch (once per 30 min at most; stored data only)
        if time.time() - _strip_watch_last["t"] > 1800:
            _strip_watch_last["t"] = time.time()
            from scrapers import strip_watch as _sw
            _sw.snapshot(ctx)
    except Exception:
        pass
    if ctx_only:
        return ctx
    try:  # what Home shows gets its sold check first (scrapers/sold_check.SHOWN_FILES)
        shown = [x["url"] for v in ctx.values() if isinstance(v, list) for x in v
                 if isinstance(x, dict) and x.get("url") and x.get("title")]
        shown += [y["url"] for _k in ("new_stacks", "local_stacks", "hot_stacks") for s in ctx.get(_k) or [] for y in s.get("rows") or [] if y.get("url")]
        Path("/data/shown_home.txt").write_text("\n".join(dict.fromkeys(shown)))
    except OSError:
        pass
    try:  # item 607: remember which ad (url) sits in which strip, for the shown-ads log
        m = {}
        for _k, v in ctx.items():
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, dict) and x.get("url") and x.get("title"):
                        m.setdefault(x["url"], _k)
                    for y in (x.get("rows") or []) if isinstance(x, dict) and isinstance(x.get("rows"), list) else []:
                        if isinstance(y, dict) and y.get("url"):
                            m.setdefault(y["url"], _k)
        _home_shown_last["map"] = m
    except Exception:
        pass
    try:  # item 615: "in your usual range" chip, Home only, show-time flag (no reorder/filter)
        from scrapers import sweet_spot as _SS615
        _bm615 = _SS615.cached_bands()
        if _bm615:
            for _v in ctx.values():
                if isinstance(_v, list):
                    _SS615.tag_usual_range(_v, _bm615)
                    for _x in _v:
                        if isinstance(_x, dict) and isinstance(_x.get("rows"), list):
                            _SS615.tag_usual_range(_x["rows"], _bm615)
    except Exception:
        logging.exception("Home: usual range chip failed")
    try:  # item 623: "2 sellers, same price" chip, Home only, show-time flag
        from scrapers.same_price_pair import tag_same_price_pairs as _tp623
        _c623, _u623 = [], set()
        for _v in ctx.values():
            if isinstance(_v, list):
                for _x in _v:
                    for _y in ([_x] + (_x.get("rows") or [] if isinstance(_x, dict) and isinstance(_x.get("rows"), list) else [])):
                        if isinstance(_y, dict) and _y.get("url") and _y.get("title") and _y["url"] not in _u623:
                            _u623.add(_y["url"])
                            _c623.append(_y)
        _tp623(_c623)
    except Exception:
        logging.exception("Home: same price pair chip failed")
    return render_template("home.html", **ctx)


_home_shown_last: dict = {"map": {}}


def _log_home_shown():
    """Item 607: log the ad ids Home just served (ids + time + strip only; best effort, in the
    background, never for test requests). The same ad is not logged twice within an hour."""
    try:
        if request.headers.get("X-GearScout-Test"):
            return
        m = dict(_home_shown_last.get("map") or {})
        if not m:
            return

        def work():
            try:
                import sqlite3
                from scrapers import shown_ads
                from scrapers.store import DB_PATH
                conn = sqlite3.connect(str(DB_PATH), timeout=3)
                try:
                    shown_ads.record_shown(conn, m)
                finally:
                    conn.close()
            except Exception:
                pass
        threading.Thread(target=work, name="home-shown-log", daemon=True).start()
    except Exception:
        pass


_now_hot: dict = {"t": 0.0, "hot": []}
_strip_watch_last: dict = {"t": 0.0}


def _strip_drops():
    try:
        from scrapers import strip_watch as _sw
        return _sw.drops()
    except Exception:
        return []


def _live_sound_leftovers():
    try:
        from scrapers import live_sound_check as _ls
        return _ls.leftovers()
    except Exception:
        return []


@app.route("/now")
def now_page():
    """The 3 best fresh Smokin' hot deals in big type for a phone. Same hot list and
    fresh/junk filters as Home (it reuses the list Home's last build made, which the
    background warm-up refreshes every few minutes); if it is empty, say so (never older ads)."""
    def render():
        if time.time() - _now_hot["t"] > 600:
            _home_page(ctx_only=True)  # nothing recent: build it once
        ctx = {"hot": list(_now_hot["hot"])}
        try:  # the same show-time checks Home gets when it is drawn (not seen lately / found sold)
            from scrapers import freshness
            bad = freshness.browse_stale_urls(freshness.context_urls(ctx))
            if bad:
                ctx = freshness.filter_context(ctx, bad)
            ctx = _drop_sold_now(ctx)
        except Exception:
            logging.exception("Now page: show-time filter failed")
            ctx = {"hot": []}  # never show an unchecked ad
        return render_template("now.html", **ctx)
    return _ttl_html("now", render, 60)


def _proposals_view() -> dict:
    from scrapers import proposals
    items = proposals.load()
    return {"open": [p for p in items if p["status"] == "proposed"],
            "approved": [p for p in items if p["status"] == "approved"],
            "built": sorted((p for p in items if p["status"] == "built"), key=lambda p: p.get("built_at") or "", reverse=True)[:5]}


@app.route("/proposals/<pid>", methods=["POST"])
def proposal_decide(pid):
    """Build / Skip on a proposal (the nightly update builds approved ones)."""
    from scrapers import proposals
    action = request.form.get("action")
    if action in ("approved", "skipped"):
        proposals.set_status(pid, action)
    return redirect(url_for("mics_page") + "#proposals")


@app.route("/builder")
def builder_status_page():
    """Live status of the background builder (written to /data/builder_status.json by scripts/status_push.sh on the host)."""
    import html as _h
    try:
        s = json.load(open("/data/builder_status.json"))
        age = int(time.time() - os.path.getmtime("/data/builder_status.json"))
    except Exception:
        return "<p style='font-family:sans-serif'>Builder status is not available yet.</p>"
    mark = {"done": "&#10003;", "running": "&#9654;", "waiting": "&middot;"}
    pct = int(100 * s["done"] / max(s["total"], 1))
    rows = "".join(f'<li class="{p["state"]}"><b>{mark[p["state"]]}</b> {_h.escape(p["label"])}</li>' for p in s["plan"])
    commits = "".join(f"<li>{_h.escape(c[:110])}</li>" for c in s["commits"][:8])
    lim = ", ".join(f"{a} until {t}" for a, t in s["limited"].items())
    stale = f" &middot; <b>host not reporting for {age // 60} min</b>" if age > 180 else ""
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><meta http-equiv=refresh content=15>
<title>Gear Scout builder</title><style>
:root{{--bg:#fff;--fg:#1a1a1a;--dim:#777;--bar:#2b7a4b;--track:#e6e6e6}}@media(prefers-color-scheme:dark){{:root{{--bg:#161616;--fg:#eee;--dim:#999;--track:#333;--bar:#4cc38a}}}}
body{{background:var(--bg);color:var(--fg);font:15px -apple-system,system-ui,sans-serif;margin:0;padding:16px;max-width:640px}}
.track{{background:var(--track);border-radius:8px;height:14px}}.fill{{background:var(--bar);height:14px;border-radius:8px;width:{pct}%}}
ul{{list-style:none;padding:0}}li{{padding:5px 0}}.waiting,.done{{color:var(--dim)}}.running{{font-weight:600}}h3{{margin:20px 0 4px}}small{{color:var(--dim)}}</style>
<h2>Gear Scout builder</h2><div class=track><div class=fill></div></div>
<p><b>{s['done']}/{s['total']}</b> batches done &middot; App {'healthy' if s['healthy'] else '<b>DOWN</b>'} &middot; {s['counts'].get('proposed',0)} ideas waiting &middot; {s['counts'].get('built',0)} built{(' &middot; limited: '+lim) if lim else ''}{stale}</p>
<ul>{rows}</ul><h3>Latest commits</h3><ul>{commits}</ul><small>Updated {s['at']}, refreshes itself</small>"""


@app.route("/mics/built")
def mics_built():
    """When the Mics list was last rebuilt — the open page polls this and
    reloads itself after each sweep instead of going stale."""
    from scrapers import mic_focus
    return {"built": mic_focus.load().get("built")}


@app.template_filter("model_link")
def _model_link(l):
    """Link to the Model page for a card's model, or '' (show-time only, never raises)."""
    try:
        from urllib.parse import quote
        from scrapers.enrich import model_key
        k = (model_key(l.get("title")) or "").split("|")[0] if hasattr(l, "get") else ""
        return "/model?key=" + quote(k, safe=":") if k else ""
    except Exception:
        return ""


def _model_dossier_ctx(key: str) -> dict:
    """Everything already stored about one model, for /model. Read-only; every
    section is independent so one failure only empties that section."""
    from scrapers.enrich import model_key, parse_price
    base = (key or "").split("|")[0].strip()
    ctx = {"key": key, "base": base, "label": "", "value": None, "support": None, "sold": None, "range": None,
           "history": None, "dealer": None, "checks": None, "ads": [], "ads_total": 0, "private_floor": None}
    if not base:
        return ctx
    ctx["label"] = base.split(":")[-1].upper()
    brand = base.split(":")[0] if ":" in base else ""
    if brand:
        ctx["label"] = (brand.title() + " " + ctx["label"]).strip()
    # Current ads (same freshness rule as the other pages)
    try:
        from scrapers import freshness
        from scrapers.store import _conn
        cut = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
        with _conn() as conn:
            conn.row_factory = __import__("sqlite3").Row
            rows = conn.execute(
                "SELECT title, price, url, source_name, first_seen, posted_at, location, image_url, seller, description FROM seen"
                " WHERE COALESCE(hidden,0)=0 AND COALESCE(duplicate,0)=0 AND COALESCE(sold,0)=0 AND url IS NOT NULL"
                " AND COALESCE(NULLIF(posted_at,''), first_seen) >= ?", (cut,)).fetchall()
        ads = []
        for r in rows:
            r = dict(r)
            if ((model_key(r["title"]) or "").split("|")[0]) == base:
                v = parse_price(r.get("price"))
                r["amount"] = v
                ads.append(r)
        ads = freshness.keep(ads)
        ads.sort(key=lambda a: (a["amount"] is None, a["amount"] or 0))
        ctx["ads_total"] = len(ads)
        try:
            from scrapers import private_floor
            ctx["private_floor"] = private_floor.floor(ads)
        except Exception:
            app.logger.exception("model dossier private floor")
        ctx["ads"] = ads[:12]
    except Exception:
        app.logger.exception("model dossier ads")
    try:
        from scrapers import offer_window
        ctx["offer_window"] = offer_window.hint(base)
    except Exception:
        app.logger.exception("model dossier offer window")
    try:
        from scrapers import market_value as mv
        idx = mv.index()
        v, n = idx.get(base, (None, 0))
        ctx["value"] = {"value": v, "n": n} if v and n >= mv.MIN_N else None
        ctx["support"] = mv.support_for_key(base)
        sv = (mv._cache.get("sold") or {}).get(base)
        ctx["sold"] = {"median": sv[0], "n": sv[1]} if sv else None
        samples = (mv._cache.get("samples") or {})
        for src in ("sold", "asks"):
            vs = (samples.get(src) or {}).get(base) or []
            if len(vs) >= 3:
                import statistics
                q = statistics.quantiles(vs, n=4, method="inclusive")
                ctx["range"] = {"lo": round(q[0]), "hi": round(q[2]), "n": len(vs), "src": "confirmed sales" if src == "sold" else "asking prices"}
                break
    except Exception:
        app.logger.exception("model dossier value")
    try:
        from scrapers import lineage_ladder, market_value as mv2
        idx2 = mv2.index()

        def _fam_val(k):
            v, n = idx2.get(k, (None, 0))
            return v if v and n >= mv2.MIN_N else None
        ctx["ladder"] = lineage_ladder.ladder(base, _fam_val)
    except Exception:
        app.logger.exception("model dossier ladder")
    try:
        from scrapers import price_history
        hist = price_history.history(load_config_raw()) or {}
        h = hist.get(key) or next((x for k2, x in hist.items() if k2.split("|")[0] == base), None)
        ctx["history"] = h
    except Exception:
        app.logger.exception("model dossier history")
    try:
        from scrapers import dealer_ceiling, restock_watch
        names = restock_watch.shop_names(load_config_raw())
        if names:
            dl = dealer_ceiling._build(sorted(names))
            ctx["dealer"] = dl.get(key) or dl.get(base)
    except Exception:
        app.logger.exception("model dossier dealers")
    try:
        from scrapers import pickup_checks
        for t in [a["title"] for a in ctx["ads"][:3]] + [ctx["label"]]:
            c = pickup_checks.checklist_for(t)
            if c:
                ctx["checks"] = c
                break
    except Exception:
        app.logger.exception("model dossier checks")
    return ctx


@app.route("/model")
def model_dossier():
    """One page per model: used value, price history, sold prices, dealer ceiling,
    test-in-person list and the fresh ads for sale now. Reads stored data only."""
    key = (request.args.get("key") or "").strip()[:80]
    try:
        ctx = _model_dossier_ctx(key)
    except Exception:
        app.logger.exception("model dossier")
        ctx = {"key": key, "base": "", "label": "", "value": None, "support": None, "sold": None, "range": None,
               "history": None, "dealer": None, "checks": None, "ads": [], "ads_total": 0}
    return render_template("model.html", **ctx)


@app.route("/shopping")
def shopping():
    """Studio shopping list: cheapest live listings per item, running total."""
    from scrapers import shopping_list
    from scrapers import build_planner
    from scrapers import bundle_shipping
    ship_groups = bundle_shipping.find_groups(shopping_list.build()["items"], shopping_list.load_state()["bought"])
    return render_template("shopping.html", s=shopping_list.summary(), plan=build_planner.plan(load_config_raw()),
                           ship_groups=ship_groups)


@app.route("/shopping/state", methods=["POST"])
def shopping_state():
    """Saves a 'bought' count for one item, or the budget."""
    from scrapers import shopping_list
    d = request.get_json(silent=True) or {}
    st = shopping_list.load_state()
    if "budget" in d:
        try:
            st["budget"] = max(0, float(re.sub(r"[^\d.]", "", str(d["budget"])))) if str(d["budget"]).strip() else None
        except ValueError:
            return {"ok": False, "error": "Type the budget as a number, like 1500."}, 400
    if "key" in d:
        items = {i["key"]: i for i in shopping_list.build()["items"]}
        if d["key"] not in items:
            return {"ok": False, "error": "Unknown item."}, 400
        try:
            n = int(d.get("bought", 0))
        except (TypeError, ValueError):
            return {"ok": False, "error": "Type how many as a whole number."}, 400
        st["bought"][d["key"]] = min(max(n, 0), items[d["key"]]["qty"])
    shopping_list.save_state(st)
    return {"ok": True}


@app.route("/mics/settings", methods=["POST"])
def mics_settings():
    data = load_config_for_edit()
    mf = data.get("mic_focus") or {}
    if "enabled" in request.form:
        mf["enabled"] = request.form.get("enabled") == "1"
    targets = dict(mf.get("targets") or {})
    from scrapers.mic_focus import TARGETS
    for t in TARGETS:
        k = t["key"]
        if f"price_{k}" not in request.form:
            if f"on_{k}" in request.form or "min_price" in request.form:  # a 50%-rule brand: just its on/off tick
                targets[k] = dict(targets.get(k) or {}, on=request.form.get(f"on_{k}") == "1")
            continue
        try:
            price = max(0, int(float(re.sub(r"[^\d.]", "", request.form.get(f"price_{k}") or "") or 0)))
        except ValueError:
            continue
        targets[k] = dict(targets.get(k) or {}, max_price=price, on=request.form.get(f"on_{k}") == "1")
    mf["targets"] = targets
    if "min_price" in request.form:
        try:
            mf["min_price"] = max(0, int(float(re.sub(r"[^\d.]", "", request.form.get("min_price") or "") or 0)))
        except ValueError:
            pass
    data["mic_focus"] = mf
    save_config_raw(data)
    _data_changed()  # Deals / Steals follow Mic Focus (on/off, limits): rebuild them
    return redirect(url_for("mics_page", saved=1))


@app.route("/")
def feed():
    from scrapers import wanted
    cfg = load_config_raw()
    if request.args and set(request.args) <= {"ships", "sort"} and request.args.get("sort") in (None, "lowest"):
        if request.args.get("sort") and (cfg.get("mic_focus") or {}).get("enabled"):
            return _mics_render()  # the front page is Mic Focus: same page, sorted
        return _home_page()  # Home with the Local section's Ships-only filter, or sorted by lowest price (not saved as the snapshot)
    if not request.args:
        if (cfg.get("mic_focus") or {}).get("enabled"):
            return mics_page()  # Mic Focus: the mics are the front page (the inbox is at /?inbox=1)
        _html = _page_fast("home", lambda: _ttl_html("home", _home_page))
        _log_home_shown()
        return _html  # new results + smokin' hot deals; the old inbox is at /?inbox=1
    terms = wanted.terms(cfg)
    items = _feed_items(cfg)
    if not (request.args.get("term") or request.args.get("show") or request.args.get("sort") or request.args.get("all")):
        # The front page: an inbox of what needs your attention. Every
        # listing for a term lives on the Telex List (and ?all=1).
        since = _feed_visit()
        from scrapers.fb_twins import hide_twins
        sections = _inbox(hide_twins(items), since)
        sweep = None
        try:
            info = json.loads(Path("/data/last_sweep.json").read_text())
            sweep = {"ago": _ago(info["finished"]), "new": info.get("new", 0)}
        except Exception:
            pass
        _verify_feed([l["url"] for s in sections for l, _ in s["rows"]][:80])
        from scrapers import analytics
        stats = analytics.load(cfg)
        return render_template("feed.html", sections=sections, total=len(items), terms=terms,
                               since_label=_ago(since), first_visit=since is None, sweep=sweep,
                               waiting=sum(len(s["rows"]) for s in sections),
                               stats=stats, stats_ago=_ago(stats["built"]) if stats else None)
    since = _feed_visit()
    show = request.args.get("show") or "all"
    term = request.args.get("term") or ""
    sort = "cheap" if request.args.get("sort") == "cheap" else "new"
    try:
        within = int(request.args.get("within") or 0)
    except ValueError:
        within = 0
    counts = {t: 0 for t in terms}
    for l in items:
        for t in l["wanted"]:
            if t in counts:
                counts[t] += 1
    view = items
    _mark_lowest(items)
    pinned = []
    if term:
        parts = {p.strip() for p in term.split(",") if p.strip()}
        view = [l for l in view if parts & set(l["wanted"])]
        # Filtering by a term: the cheapest working one of each model on top.
        pinned, _ = _pinned_first(view, parts)
    if show == "deals":
        view = [l for l in view if l.get("deal_pct")]
    elif show == "steals":
        view = [l for l in view if l.get("is_steal")]
    if within:
        view = [l for l in view if l.get("distance") is None or l["distance"] <= within]
    # The pinned cheapest still have to pass the Deals / Steals / distance filters.
    in_view = {id(l) for l in view}
    pinned = [l for l in pinned if id(l) in in_view]
    for l in view:
        l["is_new"] = bool(since and (l.get("first_seen") or "") > since)
    # "New" = new to you AND recently posted; an old ad Gear Scout only just
    # dug up goes with the older ads (still tagged NEW there).
    age = lambda l: l["age_days"] if l.get("age_days") is not None else 999
    new = [l for l in view if l["is_new"] and age(l) <= FEED_RECENT_DAYS]
    recent = [l for l in view if not l["is_new"] and age(l) <= FEED_RECENT_DAYS]
    older = [l for l in view if age(l) > FEED_RECENT_DAYS]
    if pinned:
        new = [l for l in new if l not in pinned]
        older = [l for l in older if l not in pinned]
        recent = pinned + [l for l in recent if l not in pinned]
    if show in ("deals", "steals") and sort != "cheap":
        # Deals / steals: all of them in view, whatever their age (a steal
        # posted three weeks ago is still a steal) — newest first.
        new, recent, older = new, recent + older, []
    if sort == "cheap":
        # One list, every ad still for sale whatever its age, cheapest first
        # (each model's cheapest on top when a term is picked).
        rest = sorted((l for l in view if l not in pinned), key=lambda l: l.get("total") or l.get("unit") or 1e12)
        new, recent, older = [], pinned + rest, []
    sweep = None
    try:
        info = json.loads(Path("/data/last_sweep.json").read_text())
        sweep = {"ago": _ago(info["finished"]), "new": info.get("new", 0)}
    except Exception:
        pass
    _verify_feed([l["url"] for l in (new + recent)[:80]])
    return render_template("feed_all.html", new=new, recent=recent, older=older, total=len(items),
                           terms=terms, counts=counts, term=term, show=show, since_label=_ago(since),
                           sweep=sweep, recent_days=FEED_RECENT_DAYS, steal_pct=FEED_STEAL_PCT, sort=sort,
                           first_visit=since is None)


_feed_verify = {"running": False}


def _verify_feed(urls: list[str]):
    """Sold check for the top of the Feed right away (websites hourly;
    Facebook ads are left to the scraper's sold check, Feed first)."""
    if _feed_verify["running"] or not urls:
        return

    def run():
        from concurrent.futures import ThreadPoolExecutor
        from scrapers.sold_check import _record, check_url
        from scrapers.store import _conn
        _feed_verify["running"] = True
        try:
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            web = [u for u in urls if "facebook.com" not in u]
            with _conn() as conn:
                recent = {u for (u,) in conn.execute(
                    f"SELECT url FROM seen WHERE url IN ({','.join('?' * len(web))}) AND sold_checked_at >= ?",
                    (*web, cutoff))} if web else set()
            todo = [u for u in web if u not in recent]

            def one(u):
                try:
                    gone = check_url(u)
                except Exception:
                    gone = None
                _record(u, gone)
                return u, gone
            with ThreadPoolExecutor(max_workers=4) as pool:
                gone = [u for u, g in pool.map(one, todo) if g]
            if gone:
                _data_changed()
                logging.info("Feed: %d sold/ended listings taken off", len(gone))
        finally:
            _feed_verify["running"] = False
    threading.Thread(target=run, name="verify-feed", daemon=True).start()


def _page_speed_line():
    home, mics = _render_times.get("/"), _render_times.get("/mics")
    if not home and not mics:
        return "not measured yet"
    h = "Home took %.1f s" % home[0] if home else "Home not measured yet"
    m = "Mics took %.1f s" % mics[0] if mics else "Mics not measured yet"
    return "%s, %s (last time opened)" % (h, m)


_health_cache: dict = {}
_health_cache_lock = threading.Lock()
HEALTH_CACHE_SECONDS = 600


def _health_cached(key, fn, default=None, ttl=HEALTH_CACHE_SECONDS):
    """Slow /health sections (build_next 465, 506): the page only ever shows the last saved copy
    (kept by scrapers/bg_cache.py, rebuilt in a background thread every `ttl` seconds), so it never
    computes anything on the page's own time. Before the first copy exists it returns `default`;
    health() then shows a small 'updating' note. A failed rebuild keeps the previous copy."""
    from scrapers import bg_cache
    return bg_cache.get("health-sec-" + key, fn, ttl, default)


_HEALTH_SLOW_KEYS = ("gone", "push_rows", "habits_line", "open_rate_rows", "silent")


def _health_updating():
    """Names of the slow /health sections that have no saved copy yet (first open after a restart)."""
    from scrapers import bg_cache
    return [k for k in _HEALTH_SLOW_KEYS if not bg_cache.filled("health-sec-" + k)]


def _check_paste(title, price_text, desc):
    """Paste-an-ad checker: used value, scam signs and an offer for ad text typed in.
    Reads nothing from the web and saves nothing. Returns a dict for templates/check.html."""
    from scrapers import deal_checks, heavy_ship, market_value
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(price_text or ""))
    try:
        price = float(m.group(0).replace(",", "")) if m else 0.0
    except ValueError:
        price = 0.0
    title = (title or "").strip()[:200]
    desc = (desc or "").strip()[:5000]
    r = {"title": title, "price": price, "description": desc, "source": "paste",
         "source_name": "paste", "url": "", "first_seen": datetime.now(timezone.utc).isoformat()}
    try:
        used = market_value.value(title, desc)[0] if title else None
    except Exception:
        logging.exception("Paste check: value failed")
        used = None
    try:
        flags = deal_checks.scam_flags(r, used, price)
    except Exception:
        logging.exception("Paste check: scam flags failed")
        flags = []
    off = None
    if price > 0:
        try:
            off = heavy_ship.adjust_offer(deal_checks.offer(r, price, used), r)
        except Exception:
            logging.exception("Paste check: offer failed")
    pct = round((1 - price / used) * 100) if used and price > 0 else None
    try:
        similar = _check_similar(title)
    except Exception:
        logging.exception("Paste check: similar ads failed")
        similar = []
    return {"title": title, "price": price, "desc": desc, "used": used, "pct": pct,
            "flags": flags, "offer": off, "similar": similar}


def _check_similar(title, limit=3):
    """The cheapest fresh, still-for-sale ads already stored for the same model as `title`.
    Read-only; same fresh rule as the other pages (scrapers/freshness.keep)."""
    import sqlite3
    from scrapers import freshness
    from scrapers.enrich import is_accessory_only, model_key, parse_price
    from scrapers.store import _conn
    base = (model_key(title) or "").split("|")[0].strip()
    if not base:
        return []
    cut = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT title, price, url, source_name, first_seen, posted_at, location FROM seen"
            " WHERE COALESCE(hidden,0)=0 AND COALESCE(duplicate,0)=0 AND COALESCE(sold,0)=0"
            " AND COALESCE(pending,0)=0 AND url IS NOT NULL AND price IS NOT NULL"
            " AND COALESCE(NULLIF(posted_at,''), first_seen) >= ?", (cut,)).fetchall()
    ads = []
    for r in rows:
        r = dict(r)
        if (model_key(r["title"]) or "").split("|")[0] != base:
            continue
        amt = parse_price(r.get("price"))
        if not amt or amt <= 0 or is_accessory_only(r["title"]):
            continue
        if "kijiji" in (r.get("source_name") or "").lower():
            continue  # owner rule: no Canadian listings
        r["amount"] = amt
        ads.append(r)
    if not ads:
        return []
    # skip parts/junk-priced ones: under 60% of the middle price for this model
    amts = sorted(a["amount"] for a in ads)
    med = amts[len(amts) // 2]
    ads = [a for a in ads if a["amount"] >= 0.6 * med]
    ads = freshness.keep(ads)
    ads.sort(key=lambda a: a["amount"])
    return [{"title": a["title"], "amount": a["amount"], "url": a["url"],
             "site": a.get("source_name") or "", "where": a.get("location") or ""} for a in ads[:limit]]


@app.route("/check", methods=["GET", "POST"])
def check_paste():
    """Paste an ad's title, price and text; see its used value, scam signs and a suggested offer."""
    result = None
    src = request.args
    if request.method == "POST":
        shot = request.files.get("screenshot")
        if shot and shot.filename:
            # Phone "Share" of a screenshot: read it with the free Gemini key, fill the boxes and
            # run the normal check. The picture stays in memory only; nothing is saved or fetched.
            from scrapers import screenshot_ad
            got = screenshot_ad.read(shot.read(screenshot_ad.MAX_BYTES + 1), shot.mimetype or "",
                                     load_config_raw())
            if got:
                result = _check_paste(got["title"], got["price"], got["description"])
                return render_template("check.html", result=result, form=got,
                                       note="Filled in from your screenshot. Check the boxes match the ad.")
            return render_template("check.html", result=None, form={},
                                   note="Could not read that screenshot (the free Gemini key is not set, "
                                        "or it is busy). Paste the ad's title, price and text below instead.")
        if "description" in request.form or "price" in request.form:
            result = _check_paste(request.form.get("title"), request.form.get("price"),
                                  request.form.get("description"))
            return render_template("check.html", result=result, form=request.form)
        src = request.form  # shared text / link from the phone's Share button
    # Phone "Share" button: the installed app sends the shared title / text / link here.
    # Only pre-fills the boxes; nothing is fetched from the web or saved.
    shared = {}
    s_title = (src.get("title") or "").strip()
    s_text = (src.get("text") or "").strip()
    s_url = (src.get("url") or "").strip()
    if s_title or s_text or s_url:
        body = "\n".join(p for p in (s_text, s_url) if p and p != s_title)[:5000]
        m = re.search(r"\$\s?(\d[\d,]*(?:\.\d+)?)", " ".join((s_title, s_text)))
        shared = {"title": (s_title or s_text.split("\n")[0])[:200], "description": body,
                  "price": m.group(1).replace(",", "") if m else ""}
        # A Reverb / eBay link we already have stored: fill title, price and text from it
        # (database only; no live call). Not stored = boxes stay as shared.
        try:
            from scrapers import link_autofill
            got = link_autofill.lookup_by_url(link_autofill.find_url(s_url, s_text, s_title))
        except Exception:
            logging.exception("Link auto-fill failed")
            got = None
        if got:
            return render_template("check.html", result=None,
                                   form={"title": got["title"], "price": got["price"],
                                         "description": got["description"]},
                                   note="Filled in from the ad Gear Scout already has saved. "
                                        "Check the boxes match the ad.")
    return render_template("check.html", result=None, form=shared)


@app.route("/health")
def health():
    """Is everything being searched? Per site: last search, how many it
    found and how many were new; per Wanted term: when each site group last
    searched it; and how fresh the Feed is."""
    from scrapers import wanted
    from scrapers.store import _conn
    from scrapers.telex import EBAY_EVERY_MIN, FAST_EVERY_MIN, _cable_part_number, sweep_state
    cfg = load_config_raw()
    try:
        run = json.loads(Path("/data/last_run.json").read_text())
    except Exception:
        run = {}
    from scrapers import bg_cache

    def _source_stats():  # two full-table GROUP BYs over the 300 MB ads table: never on the page's own time
        with _conn() as conn:
            lf = dict(conn.execute("SELECT source_name, MAX(first_seen) FROM seen GROUP BY source_name").fetchall())
            n24 = dict(conn.execute(
                "SELECT source_name, COUNT(*) FROM seen WHERE first_seen >= ? GROUP BY source_name",
                ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),)).fetchall())
        return lf, n24
    last_found, new_24h = bg_cache.get("health-source-stats", _source_stats, 300, ({}, {}))
    sites = []
    for s in run.get("sources") or []:
        name = s.get("name")
        sites.append({"name": name, "ok": s.get("success"), "blocked": s.get("blocked"), "count": s.get("count"),
                      "error": s.get("error"), "last_new": _ago(last_found.get(name)),
                      "new_24h": new_24h.get(name, 0)})
    # Facebook Marketplace regions and Craigslist cities are many small sources: one row each group.
    st = bg_cache.get("health-sweep-state", sweep_state, 60, {})
    term_rows = []
    for t in wanted.terms(cfg):
        row = {"term": t}
        for site in ("fast", "ebay", "fb"):
            s = st.get((t, site)) or {}
            if site == "fast":  # Craigslist and OfferUp now run on their own, quicker timer
                s = max(s, st.get((t, "local")) or {}, key=lambda x: x.get("searched_at") or "")
            row[site] = _ago(s.get("searched_at"))
            row[site + "_new"] = s.get("new") or 0
        row["fb_slow"] = _cable_part_number(t)  # searched on Facebook every 3 days (see telex.run_wanted_sweep)
        row["fb_at"] = (st.get((t, "fb")) or {}).get("searched_at")
        term_rows.append(row)
    # How long Facebook really takes to come round: the oldest search among terms in the normal rotation
    # (connector part numbers, every 3 days by design, and terms covered by a brand search are left out).
    fb_round_days = None
    try:
        ages = []
        for r in term_rows:
            if r.get("fb_slow") or not r.get("fb_at"):
                continue
            d = datetime.fromisoformat(r["fb_at"])
            d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
            h = (datetime.now(timezone.utc) - d).total_seconds() / 3600
            if h < 200:  # older than that means "not in the rotation", not "waiting its turn"
                ages.append(h)
        if ages:
            fb_round_days = round(max(ages) / 24, 1)
    except Exception:
        fb_round_days = None
    items = _feed_items(cfg)
    # Freshness: for Feed listings found in the last day with a known posting
    # time, how long after the seller posted Gear Scout found them.
    lags = []
    for l in items:
        if l.get("age_known") and l.get("posted_at") and l.get("first_seen"):
            try:
                p = datetime.fromisoformat(l["posted_at"])
                f = datetime.fromisoformat(l["first_seen"])
                p = p if p.tzinfo else p.replace(tzinfo=timezone.utc)
                f = f if f.tzinfo else f.replace(tzinfo=timezone.utc)
                # Ads posted in the last 3 days and found in the last day (an
                # old ad found late says nothing about how fast new ones arrive).
                now = datetime.now(timezone.utc)
                if now - f < timedelta(days=1) and now - p < timedelta(days=3):
                    lags.append(max(0.0, (f - p).total_seconds() / 3600))
            except ValueError:
                pass
    lags.sort()
    lag = {"n": len(lags), "median": round(lags[len(lags) // 2], 1) if lags else None,
           "within_1h": sum(x <= 1 for x in lags), "within_6h": sum(x <= 6 for x in lags)}
    # The top of the Feed (what you actually scroll through) — the long tail
    # of older ads is re-checked more slowly.
    top = items[:200]
    six_h = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    checks = {"total": len(top), "fresh": sum(1 for l in top if (l.get("confirmed_live_at") or "") >= six_h)}
    sweep = None
    try:
        info = json.loads(Path("/data/last_sweep.json").read_text())
        sweep = {"ago": _ago(info["finished"]), "new": info.get("new", 0)}
    except Exception:
        pass
    try:
        refresh = json.loads(Path("/data/last_refresh.json").read_text())
        refresh = {"ago": _ago(refresh["finished"]), "new": refresh.get("new_count", 0)}
    except Exception:
        refresh = None
    email = None
    try:
        es = json.loads(Path("/data/email_status.json").read_text())
        email = {"ok_ago": _ago(es["last_ok"]) if es.get("last_ok") else None,
                 "failing_ago": _ago(es["failing_since"]) if es.get("failing_since") else None,
                 "why": es.get("last_fail_why") or ""}
    except Exception:
        pass
    try:
        from scrapers import term_silence
        silent = _health_cached("silent", term_silence.silent_terms, [])
    except Exception:
        silent = []
    try:
        from scrapers import term_hit_rate
        noisy = term_hit_rate.cached_noisy_lines(cfg)
    except Exception:
        noisy = []
    try:
        from scrapers.telex_suggest import suggest_brand_models
        sharper_brands = bg_cache.get(
            "health-sharper-brands",
            lambda: suggest_brand_models(_telex_terms(cfg), [f.get("title") for f in favorite_listings(limit=300)],
                                         term_for=_telex_term_for),
            1800, [])
    except Exception:
        sharper_brands = []
    # These three read thousands of stored ads (1-2 s each): shown from a background cache,
    # refreshed off the page (first ever load shows them empty, the next one has them).
    from scrapers import bg_cache
    try:
        from scrapers import hide_patterns
        hide_sugg = bg_cache.get("health-hide-sugg", hide_patterns._compute, 1800,
                                 {"words": [], "sellers": []})
    except Exception:
        hide_sugg = {"words": [], "sellers": []}
    try:
        hidden_top = bg_cache.get("health-hidden-top", lambda: hide_patterns._compute_top(15), 1800, [])
    except Exception:
        hidden_top = []
    try:
        from scrapers import hide_guess
        hide_guesses = bg_cache.get("health-hide-guess", hide_guess.top_guesses, 600, [])
    except Exception:
        hide_guesses = []
    try:
        from scrapers import push_budget
        push_budget_rows = bg_cache.get("health-push-budget", push_budget.report_from_db, 600, [])
    except Exception:
        push_budget_rows = []
    try:
        from scrapers import non_audio_report
        non_audio = bg_cache.get("health-non-audio", lambda: non_audio_report.report(cfg), 900, [])
    except Exception:
        non_audio = []
    try:
        from scrapers import housewares_guard
        housewares = bg_cache.get("health-housewares", lambda: housewares_guard.report(cfg), 900, [])
    except Exception:
        housewares = []
    try:
        from scrapers import home_junk_check
        home_junk = bg_cache.get("health-home-junk", lambda: home_junk_check.report(cfg), 900, [])
    except Exception:
        home_junk = []
    try:
        from scrapers import home_pair_lot_check
        pair_lot = bg_cache.get("health-pair-lot", lambda: home_pair_lot_check.report(cfg), 900, [])
    except Exception:
        pair_lot = []
    try:
        from scrapers import telex_dead_terms
        telex_dead = bg_cache.get("health-telex-dead", lambda: telex_dead_terms.report(cfg), 3600, [])
    except Exception:
        telex_dead = []
    try:
        from scrapers import stale_proposals
        stale_proposals_rows = bg_cache.get("health-stale-proposals", stale_proposals.report, 3600, [])
    except Exception:
        stale_proposals_rows = []
    try:
        from scrapers import successor_dip
        succ_dip = bg_cache.get("health-successor-dip", lambda: successor_dip.report(cfg), 3600, [])
    except Exception:
        succ_dip = []
    try:
        from scrapers import network_blips
        blips = bg_cache.get("health-blips", network_blips.lines, 300, [])
    except Exception:
        blips = []
    try:
        from scrapers import arrival_heatmap
        arrivals = bg_cache.get("health-arrivals", arrival_heatmap.report, 3600, [])
    except Exception:
        arrivals = []
    try:
        from scrapers import gap_finder
        quiet_hours = bg_cache.get("health-gap-finder", gap_finder.compute, 1800, None)
    except Exception:
        quiet_hours = None
    try:
        from scrapers import phone_width_check
        phone_width =bg_cache.get("health-phone-width", lambda: phone_width_check.report(cfg), 3600, None)
    except Exception:
        phone_width = None
    try:
        from scrapers import home_recheck_age
        recheck_age = bg_cache.get("health-recheck-age", lambda: home_recheck_age.report(cfg), 900,
                                   {"total": 0, "stale": 0, "never": 0, "oldest_hours": None})
    except Exception:
        recheck_age = {"total": 0, "stale": 0, "never": 0, "oldest_hours": None}
    try:
        from scrapers import reverb_town_count
        reverb_towns = bg_cache.get("health-reverb-towns", lambda: reverb_town_count.report(cfg), 900,
                                    {"total": 0, "no_town": 0, "with_town": 0})
    except Exception:
        reverb_towns = {"total": 0, "no_town": 0, "with_town": 0}
    try:
        from scrapers import comp_sanity_check
        comp_sanity = bg_cache.get("health-comp-sanity", lambda: comp_sanity_check.report(cfg), 900, [])
    except Exception:
        comp_sanity = []
    try:
        from scrapers import home_comp_strength
        comp_strength = bg_cache.get("health-home-comp-strength", lambda: home_comp_strength.report(cfg), 900, None)
    except Exception:
        comp_strength = None
    try:
        from scrapers import model_key_check
        coarse_keys = bg_cache.get("health-model-key", lambda: model_key_check.report(cfg), 900, [])
    except Exception:
        coarse_keys = []
    try:
        from scrapers import comp_sanity_check as _csc_audit
        comp_audit = bg_cache.get("health-comp-audit", lambda: _csc_audit.audit_report(cfg), 900, [])
    except Exception:
        comp_audit = []
    try:
        from scrapers import search_effort
        effort = search_effort.cached_report(cfg)
    except Exception:
        effort = []
    try:
        from scrapers import falling_market
        falling = falling_market.cached_falling("/data/seen_listings.db")
    except Exception:
        falling = []
    try:
        from scrapers import rising_market
        rising = rising_market.cached_rising("/data/seen_listings.db")
    except Exception:
        rising = []
    try:
        from scrapers import hidden_regret
        regret = hidden_regret.cached_regret("/data/seen_listings.db")
    except Exception:
        regret = []
    try:
        from scrapers import junk_word_suggestions
        junk_words = junk_word_suggestions.cached_report("/data/seen_listings.db", _telex_terms(cfg))
    except Exception:
        junk_words = []
    try:
        from scrapers import nickname_learner
        nicknames = nickname_learner.cached_report("/data/seen_listings.db", _telex_terms(cfg))
    except Exception:
        nicknames = []
    try:
        from scrapers import accessory_terms
        acc_terms = accessory_terms.cached_report("/data/seen_listings.db", _telex_terms(cfg))
    except Exception:
        acc_terms = []
    try:
        from scrapers import lowest_price
        lowest =lowest_price.cached_report("/data/seen_listings.db")
    except Exception:
        lowest = []
    try:
        from scrapers import quiet_sellers
        quiet = quiet_sellers.cached_report("/data/seen_listings.db")
    except Exception:
        quiet = []
    try:
        from scrapers import learned_buy_price
        learned = learned_buy_price.cached_report()
    except Exception:
        learned = {"models": 0, "rows": []}
    try:
        from scrapers import hidden_brand_peek
        peek = hidden_brand_peek.cached_report()
    except Exception:
        peek = {"rows": []}
    try:
        from scrapers import near_miss
        near = near_miss.cached_report()
    except Exception:
        near = {"rows": [], "brands": []}
    try:  # Home ads the stale check flags, from stored data, built in the background
        from scrapers import bg_cache, freshness_check as _FC
        stale = bg_cache.get("stale_report", _FC.report, 600, {"total": 0, "rows": []})
    except Exception:
        stale = {"total": 0, "rows": []}
    try:
        from scrapers import bg_cache, maker_sources as _MS
        maker_sources = bg_cache.get("maker_sources", _MS.find, 3600, {"sites": [], "rows": []})
    except Exception:
        maker_sources = {"sites": [], "rows": []}
    try:  # when you usually star gear, from saved data, built in the background
        from scrapers import bg_cache, star_habit as _SH
        star_habit = bg_cache.get("star_habit", _SH.find, 3600, None)
    except Exception:
        star_habit = None
    try:  # dry-spell line: only when nothing starred for 7+ days; saved data only
        from scrapers import bg_cache, dry_spell as _DS
        dry_spell = bg_cache.get("dry_spell", _DS.find, 600, None)
    except Exception:
        dry_spell = None
    try:  # quick-hide report: ads hidden within an hour of a push; saved data only
        from scrapers import bg_cache, quick_hide as _QH
        quick_hide = bg_cache.get("quick_hide", _QH.find, 600, None)
    except Exception:
        quick_hide = None
    try:  # dead-gear count (build_next 286): parts-only / not-working ads kept off Home this week
        from scrapers import bg_cache, dead_gear as _DG
        dead_gear = bg_cache.get("dead_gear", _DG.find, 600, None)
    except Exception:
        dead_gear = None
    from scrapers import gemini_pause
    try:
        from scrapers.store import gone_report, recent_gone
        gone, gone_recent = _health_cached("gone", lambda: (gone_report(7), recent_gone(7)[:15]),
                                            ({"total": 0, "rows": []}, []))
    except Exception:
        logging.exception("Gone report failed")
        gone, gone_recent = {"total": 0, "rows": []}, []
    try:
        from scrapers import push_log
        push_rows = _health_cached("push_rows", lambda: push_log.summary(14), [])
    except Exception:
        push_rows = []
    try:  # self-test of push-open tracking (temp database only) plus a check the site is wired up
        from scrapers import push_log
        push_track = _health_cached("push_track", push_log.tracking_check, None)
        if push_track:
            push_track = dict(push_track)
            hooked = any(getattr(f, "__name__", "") == "_note_push_open"
                         for f in app.before_request_funcs.get(None, []))
            has_rule = any(r.rule.startswith("/pl/") for r in app.url_map.iter_rules())
            if not hooked or not has_rule:
                push_track = {"ok": False, "note": "Tracking looks broken: the site is not set up to notice push opens."}
    except Exception:
        push_track = None
    try:
        push_taps = _health_cached("push_taps", push_log.real_tap_status, None)
    except Exception:
        push_taps = None
    try:  # read-only "what if one hourly top-3 push" report (build_next 515); stored data only
        from scrapers import push_rollup
        push_rollup_data = _health_cached("push_rollup", push_rollup.build, {})
    except Exception:
        push_rollup_data = {}
    try:  # one-line 7-day summary of stars/opens/hides (build_next 464); stored data only
        from scrapers import owner_habits_line
        habits_line = _health_cached("habits_line", owner_habits_line.line, "")
    except Exception:
        habits_line = ""
    try:  # open rate of the last 50 pushes (build_next 302); cheap read-only query
        from scrapers import push_open_rate
        open_rate_rows = _health_cached("open_rate_rows", lambda: push_open_rate.open_rates(50), [])
    except Exception:
        open_rate_rows = []
    try:  # Craigslist region payoff, last 30 days (build_next 305); stored data only
        from scrapers import cl_region_payoff
        cl_region_rows = bg_cache.get("cl_region_payoff", cl_region_payoff.region_payoff, 1800, [])
    except Exception:
        cl_region_rows = []
    try:  # Facebook region payoff, last 30 days (build_next 413); stored data only
        from scrapers import fb_region_payoff
        fb_region_rows = bg_cache.get("fb_region_payoff", fb_region_payoff.region_payoff, 1800, [])
    except Exception:
        fb_region_rows = []
    try:  # missed-ad audit (build_next 322): slow sites by ads you starred/opened 12+ h after we found them
        from scrapers import bg_cache, missed_ad_audit as _MAA
        missed_audit = bg_cache.get("missed_ad_audit", _MAA.find, 1800, None)
    except Exception:
        missed_audit = None
    try:  # gone-fast report (build_next 326): which sites' starred/opened gear sells fastest
        from scrapers import bg_cache, gone_fast as _GF
        gone_fast = bg_cache.get("gone_fast", _GF.find, 1800, None)
    except Exception:
        gone_fast = None
    try:
        from scrapers.nightly_backup import last_backup_info
        _bk = last_backup_info()
        if _bk:
            backup_line = "Last copy of your lists: %s, %.0f MB" % (str(_bk.get("finished", ""))[:10], (_bk.get("size_bytes") or 0) / 1048576.0)
        else:
            backup_line = "Last copy of your lists: not yet - first copy runs at 3:40 AM"
    except Exception:
        backup_line = ""
    return render_template("health.html", backup_line=backup_line, reverb_towns=reverb_towns, blips=blips, arrivals=arrivals, quiet_hours=quiet_hours, missed_audit=missed_audit, gone_fast=gone_fast,cl_region_rows=cl_region_rows,fb_region_rows=fb_region_rows,open_rate_rows=open_rate_rows,habits_line=habits_line,push_rows=push_rows,push_track=push_track,push_taps=push_taps,push_rollup=push_rollup_data,gone=gone, gone_recent=gone_recent, star_habit=star_habit, dry_spell=dry_spell, quick_hide=quick_hide, dead_gear=dead_gear, maker_sources=maker_sources,peek=peek, near=near, stale=stale, learned=learned, acc_terms=acc_terms, nicknames=nicknames, quiet=quiet, lowest=lowest, effort=effort, non_audio=non_audio, housewares=housewares, home_junk=home_junk, pair_lot=pair_lot, telex_dead=telex_dead, stale_proposals=stale_proposals_rows, succ_dip=succ_dip, phone_width=phone_width, recheck_age=recheck_age, comp_sanity=comp_sanity, comp_strength=comp_strength, coarse_keys=coarse_keys, comp_audit=comp_audit, regret=regret, junk_words=junk_words, falling=falling, rising=rising, sharper_brands=sharper_brands, hide_sugg=hide_sugg, hidden_top=hidden_top, hide_guesses=hide_guesses, push_budget_rows=push_budget_rows, sites=sites, term_rows=term_rows, fb_round_days=fb_round_days, lag=lag, checks=checks,
                           gemini=gemini_pause.calls_today(), gemini_paused=gemini_pause.paused(), sweep=sweep, refresh=refresh, email=email, silent=silent, noisy=noisy,
                           fast_every=FAST_EVERY_MIN, ebay_every=EBAY_EVERY_MIN,
                           strip_drops=_health_cached("strip_drops", _strip_drops, []),
                           live_sound=_health_cached("live_sound", _live_sound_leftovers, []),
                           star_reason_line=_health_cached("star_reason", lambda: __import__("scrapers.star_reason", fromlist=["x"]).summary(), None),
                           health_updating=_health_updating(),
                           page_speed=_page_speed_line())


@app.route("/dashboard")
def index():
    cfg = load_config_raw()
    data = _index_listings(cfg)
    # "New since your last visit": everything (all sites, newest first) found
    # after your previous visit; a visit within 30 minutes counts as the same.
    since = _visit_marker()
    every = [l for _, items in data["grouped"] for l in items]
    for l in every:
        l["is_new"] = bool(since and (l.get("first_seen") or "") > since)
    new_items = sorted((l for l in every if l["is_new"]), key=lambda l: l.get("first_seen") or "", reverse=True)
    fbm_regions = [{"name": name, "location_id": location_id} for name, location_id in FACEBOOK_MARKETPLACE_REGIONS]
    last_refresh = None
    try:
        info = json.loads(Path("/data/last_refresh.json").read_text())
        mins = int((datetime.now(timezone.utc) - datetime.fromisoformat(info["finished"])).total_seconds() // 60)
        last_refresh = {"mins": mins, "new_count": info.get("new_count", 0)}
    except Exception:
        pass
    return render_template(
        "index.html",
        last_refresh=last_refresh,
        no_comp=data["no_comp"][:150], no_comp_total=len(data["no_comp"]),
        old_items=data.get("old", []),
        usually_hidden=data.get("usually_hidden", [])[:150],
        usually_hidden_total=len(data.get("usually_hidden", [])),
        shop_folds=data.get("shop_folds", []),
        usually_hidden_brands=sorted({l.get("hidden_brand") for l in data.get("usually_hidden", []) if l.get("hidden_brand")}),
        new_items=new_items[:48], new_total=len(new_items), new_since=since,
        auctions=data.get("auctions", []),
        scraped_at=_last_scraped_by_site(),
        for_you=data["for_you"],
        for_you_ceiling=_for_you_cache.get("ceiling"),
        deals=data["deals"],
        status=load_run_status(),
        grouped_listings=data["grouped"],
        db_stats=db_stats(),
        next_run=next_run_time(cfg),
        fb_session=fb_session_status(),
        source_count=len(cfg.get("sources", [])),
        fbm_regions=fbm_regions,
        watches=_watch_rows(cfg),
    )


_index_cache: dict = {"key": None, "at": 0.0, "data": None}
_index_state = {"running": False}
VISIT_FILE = Path("/data/last_visit.json")


def _visit_marker() -> Optional[str]:
    return _browser_visit("dash")


_mismatch_cache: dict = {"key": None, "at": 0.0, "n": 0}


def _mismatched_count(keywords) -> int:
    """Settings → Data statistic (checks every stored listing against every
    term — ~1.5s); reused for 10 minutes."""
    key = len(keywords)
    if _mismatch_cache["key"] != key or time.time() - _mismatch_cache["at"] > 600:
        _mismatch_cache.update(key=key, at=time.time(), n=count_mismatched(keywords))
    return _mismatch_cache["n"]


def _index_listings(cfg) -> dict:
    """The Dashboard's listings (the slow part: comps for ~3,000 listings),
    reused for 3 minutes unless something changed (hide, favorite, settings,
    a finished scrape). The cache warmer keeps the default view ready."""
    key = (request.query_string, _last_change_marker())
    if _index_cache["key"] == key and time.time() - _index_cache["at"] < PAGE_REFRESH:
        return _index_cache["data"]
    # Right after a restart: show the last Dashboard saved on disk at once
    # and rebuild in the background (the cache warmer does it).
    if _index_cache["data"] is None and not request.query_string:
        snap = _snapshot_load("index")
        if snap is not None:
            _index_cache.update(key=None, at=0.0, data=snap)
            return snap
    # Something changed: show the current Dashboard right away and refresh
    # it in the background, instead of making you wait 30-40s.
    if _index_cache["data"] is not None and not request.query_string and not request.headers.get("X-Warm"):
        if not _index_state["running"]:
            def rebuild():
                _index_state["running"] = True
                try:
                    with app.test_request_context("/dashboard", headers={"X-Warm": "1"}):
                        _index_listings(load_config_raw())
                except Exception:
                    logging.exception("Dashboard rebuild failed")
                finally:
                    _index_state["running"] = False
            threading.Thread(target=rebuild, name="index-rebuild", daemon=True).start()
        return _index_cache["data"]
    data = _build_index_listings(cfg)
    _index_cache.update(key=key, at=time.time(), data=data)
    if not request.query_string:
        _snapshot_save("index", data)
    _verify_top_listings()
    return data


def _last_change_marker() -> str:
    """Changes when a scrape finishes or settings are saved."""
    marker = ""
    # A manual scrape counts when it finishes — not on every progress update
    # (that made every page rebuild over and over while a scrape ran).
    for p in (Path("/data/last_run.json"), Path("/data/last_refresh.json"), Path("/data/manual_scrape_finished")):
        try:
            marker += str(int(p.stat().st_mtime))
        except OSError:
            pass
    return marker


def _build_index_listings(cfg) -> dict:
    listings = recent_listings(limit=3000)
    # Same relevance check the scrapes now use, so listings stored before it
    # (found only through a broad word like "mic") don't crowd the page.
    if cfg.get("relevance_check", True):
        from scrapers.enrich import is_relevant
        from scrapers.learning import keywords_with_learned
        terms = tuple(keywords_with_learned(cfg))
        listings = [l for l in listings if l.get("favorite") or is_relevant(l.get("title"), l.get("price"), terms)]
    # Only what's worth your time: 10%+ under its comp. The rest of what has
    # no comp yet sits in one collapsed group at the bottom.
    worth, no_comp = _apply_comp_rule(_decorate(listings))
    # Ads the seller posted 30+ days ago (Gear Scout often finds those deep in
    # Reverb/eBay) go to their own section at the bottom; favorites stay put.
    for l in worth:
        l["age_days"] = _age_days(l)
    old = sorted((l for l in worth if not l.get("favorite") and (l.get("age_days") or 0) > FRESH_DAYS),
                 key=lambda l: -(l.get("comp") or {}).get("pct", 0))
    old_ids = {id(l) for l in old}
    worth = [l for l in worth if id(l) not in old_ids]
    # Brands you keep hiding drop to a collapsed line (unless 60%+ under comp).
    usually_hidden, kept = [], []
    try:
        from scrapers.hidden_brands import is_usually_hidden, usually_hidden_brands
        _hb = usually_hidden_brands()
        for l in worth:
            b = is_usually_hidden(l, _hb)
            if b:
                l["hidden_brand"] = b
                usually_hidden.append(l)
            else:
                kept.append(l)
        worth = kept
    except Exception:
        logging.exception("Hidden-brand memory failed")
    # Reverb shops' new / B-stock Lauten and Warm Audio copies: one line per model.
    shop_folds = []
    try:
        from scrapers.shop_fold import fold_shop_stock
        worth, shop_folds = fold_shop_stock(worth)
    except Exception:
        logging.exception("Shop-stock fold failed")
    grouped = _group_by_source(worth[:300], decorated=True)
    from zoneinfo import ZoneInfo
    now_s = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d %H:%M")  # ShopGoodwill times are Pacific
    auctions = sorted((a for a in getattr(_apply_comp_rule, "auctions", []) if (a.get("auction_ends") or "9") >= now_s),
                      key=lambda a: a.get("auction_ends") or "9")
    for_you = _for_you(grouped)
    # Tell the hourly sold/pending checker what's on screen, so it re-checks
    # these first (what you see shouldn't linger after it sells).
    try:
        shown = [l["url"] for l in for_you] + [l["url"] for _, items in grouped for l in items]
        Path("/data/shown_dashboard.txt").write_text("\n".join(dict.fromkeys(u for u in shown if u)))
    except OSError:
        pass
    picked = {l.get("url") for l in for_you}
    return {"grouped": grouped, "no_comp": no_comp, "for_you": for_you,
            "deals": [l for l in _deals_from(grouped) if l.get("url") not in picked],  # each ad once
            "auctions": auctions, "old": old, "usually_hidden": usually_hidden,
            "shop_folds": shop_folds}


@app.route("/scrape/start", methods=["POST"])
def scrape_start():
    global _manual_scrape_thread
    if _manual_scrape_thread is None or not _manual_scrape_thread.is_alive():
        _write_manual_scrape_status({"state": "running", "done": 0, "total": 0, "current_source": None})
        _manual_scrape_thread = threading.Thread(target=_run_manual_scrape_job, daemon=True)
        _manual_scrape_thread.start()
    nxt = request.form.get("next", "")
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("index"))


@app.route("/scrape/status")
def scrape_status():
    return jsonify(_load_manual_scrape_status())


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    show_stale = request.args.get("stale") == "1"
    hidden_rows: list = []
    listings = search_listings(q, limit=300, include_stale=show_stale, stale_out=hidden_rows) if q else []
    grouped_listings = _group_by_source(listings)
    ebay_api = load_config_raw().get("ebay_api") or {}
    return render_template(
        "search.html",
        deals=_deals_from(grouped_listings),
        q=q,
        grouped_listings=grouped_listings,
        result_count=len(listings),
        stale_hidden=len(hidden_rows),
        show_stale=show_stale,
        ebay_api_configured=bool(ebay_api.get("client_id") and ebay_api.get("client_secret")),
        is_watched=_is_watched(q),
        watch_saved=request.args.get("watch_saved"),
    )


@app.route("/search/live/start", methods=["POST"])
def search_live_start():
    global _live_search_thread
    query = request.form.get("q", "").strip()
    if not query:
        return redirect(url_for("search"))
    if _live_search_thread is None or not _live_search_thread.is_alive():
        _write_live_search_status({"state": "running", "query": query, "done": 0, "total": 0, "current_source": None})
        _live_search_thread = threading.Thread(target=_run_live_search_job, args=(query,), daemon=True)
        _live_search_thread.start()
    return redirect(url_for("search", q=query))


@app.route("/search/live/status")
def search_live_status():
    return jsonify(_load_live_search_status())


@app.route("/jobs/active")
def jobs_active():
    """Manual scrapes/searches running in the background (they keep going
    when you switch pages) — shown in a small bar on every page."""
    jobs = [
        ("scrape", MANUAL_SCRAPE_STATUS_PATH, lambda: _manual_scrape_thread, "Scraping every source", "index"),
        ("telex", TELEX_STATUS_PATH, lambda: _telex_thread, "Telex search", "telex"),
        ("live", LIVE_SEARCH_STATUS_PATH, lambda: _live_search_thread, "Live search", "search"),
        ("lowest", LOWEST_STATUS_PATH, lambda: _lowest_thread, "Lowest-price search", "lowest"),
        ("fbposts", FBPOSTS_STATUS_PATH, lambda: _fbposts_thread, "Facebook post search", "fb_posts_page"),
    ]
    out = []
    for kind, path, thread, label, page in jobs:
        try:
            st = json.loads(path.read_text())
        except Exception:
            continue
        t = thread()
        if st.get("state") != "running" or t is None or not t.is_alive():
            continue
        q = st.get("query") or ""
        out.append({"kind": kind, "label": label + (f" “{q}”" if q else ""), "done": st.get("done", 0),
                    "total": st.get("total", 0), "started": st.get("started"),
                    "current_source": st.get("current_source"),
                    "url": url_for(page, q=q) if kind in ("live", "lowest") and q else url_for(page)})
    return jsonify(jobs=out)


_starred_new_cache: dict = {"at": 0.0, "ctx": None, "opened": 0.0, "thread": False}
_starred_new_lock = threading.Lock()
STARRED_NEW_TTL = 90  # seconds the computed page data is reused (cold build can take ~70s)
STARRED_NEW_MAX_STALE = 1800  # a built copy older than this is never shown; the page waits for a fresh one
STARRED_NEW_REFRESH = 60      # background rebuild every this many seconds...
STARRED_NEW_WATCH = 1800      # ...but only while the page was opened in the last 30 minutes


def _starred_new_rebuild() -> bool:
    """Builds the page data (one builder at a time) and keeps it. Safe from any thread."""
    with _starred_new_lock:
        if _starred_new_cache["ctx"] is not None and time.time() - _starred_new_cache["at"] < 5:
            return False  # someone just built it
        with app.test_request_context("/starred-new"):
            ctx = _starred_new_context()
        _starred_new_cache.update(at=time.time(), ctx=ctx)
    _snapshot_save("starred_new", {"at": time.time(), "ctx": ctx})  # survives a restart
    return True


def _starred_new_restore() -> bool:
    """Right after a restart the memory copy is empty (a cold build takes 20-70s): reuse the
    copy saved on disk by the last build, if it is within the same 30-minute limit."""
    if _starred_new_cache["ctx"] is not None:
        return True
    snap = _snapshot_load("starred_new", STARRED_NEW_MAX_STALE)
    try:
        if snap and snap.get("ctx") is not None and time.time() - snap["at"] < STARRED_NEW_MAX_STALE:
            if _starred_new_cache["ctx"] is None:
                _starred_new_cache.update(at=snap["at"], ctx=snap["ctx"])
            return True
    except Exception:
        logging.exception("starred-new snapshot restore")
    return False


def _starred_new_prewarm() -> bool:
    """Warm-up step: fill /starred-new's cache if empty or past its TTL, so the first open is instant."""
    try:
        if _starred_new_cache["ctx"] is None or time.time() - _starred_new_cache["at"] >= STARRED_NEW_TTL:
            return _starred_new_rebuild()
    except Exception:
        logging.exception('Cache warm-up: starred-new prewarm failed')
    return False


def _starred_new_keeper():
    """Keeps the built page warm: every minute, only while someone opened it in the last
    30 minutes, so an unused page costs nothing."""
    while True:
        time.sleep(STARRED_NEW_REFRESH)
        try:
            if time.time() - _starred_new_cache["opened"] < STARRED_NEW_WATCH:
                if time.time() - _starred_new_cache["at"] >= STARRED_NEW_REFRESH - 5:
                    _starred_new_rebuild()
        except Exception:
            logging.exception("starred-new keep-warm")


@app.route("/starred-new")
def starred_new():
    """Ads first seen in the last 24 hours from the makers you star most (saved data only).
    The last built copy is shown at once (a background thread refreshes it every minute
    while the page is in use); only a first-ever or 30-minute-old copy makes it wait."""
    _starred_new_cache["opened"] = time.time()
    if not _starred_new_cache["thread"]:
        _starred_new_cache["thread"] = True
        threading.Thread(target=_starred_new_keeper, name="starred-new-keeper", daemon=True).start()
    if _starred_new_cache["ctx"] is None:
        _starred_new_restore()
    ctx = _starred_new_cache["ctx"]
    age = time.time() - _starred_new_cache["at"]
    if ctx is not None and age < STARRED_NEW_MAX_STALE:
        if age >= STARRED_NEW_TTL and not _starred_new_lock.locked():
            threading.Thread(target=_starred_new_rebuild, name="starred-new-refresh", daemon=True).start()
        return render_template("starred_new.html", **ctx)
    with _starred_new_lock:  # nothing usable yet: wait for one builder, then reuse its result
        ctx = _starred_new_cache["ctx"]
        if ctx is None or time.time() - _starred_new_cache["at"] >= STARRED_NEW_MAX_STALE:
            ctx = _starred_new_context()
            _starred_new_cache.update(at=time.time(), ctx=ctx)
            _snapshot_save("starred_new", {"at": time.time(), "ctx": ctx})
    return render_template("starred_new.html", **ctx)


def _starred_new_context() -> dict:
    from scrapers import starred_arrivals as _SA
    if _price_index_cache["at"] == 0:
        # Cold start: the price history (its own process) and the market values (this
        # process) are independent, so build them side by side instead of one after the other.
        threading.Thread(target=lambda: _price_index(), name="starred-new-prewarm", daemon=True).start()
    try:
        res = _SA.arrivals(lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("starred arrivals")
        res = {"brands": [], "items": [], "stars": 0}
    try:
        listings = _group_by_source([dict(x) for x in res["items"]])
    except Exception:
        app.logger.exception("starred arrivals decorate")
        listings = []
    rhythm = {}
    try:  # "usually every N days" per starred maker; stored data only, a failure just hides the line
        from scrapers import arrival_forecast as _AF
        rhythm = _AF.for_brands([b for b, _ in res["brands"]])
    except Exception:
        app.logger.exception("arrival forecast")
        rhythm = {}
    weekdays = {}
    try:  # memory lookup only; a background thread fills it in
        from scrapers import brand_weekday as _BW
        weekdays = _BW.lookup([b for b, _ in res["brands"]])
    except Exception:
        weekdays = {}
    unsearched = []
    try:  # display-only hint; never added to settings, a failure just hides it
        from scrapers import term_suggester as _TS
        unsearched = _TS.suggest([f.get("title") for f in favorite_listings(limit=300)], _telex_terms(load_config_raw()))
    except Exception:
        app.logger.exception("term suggester")
        unsearched = []
    thin_comps = []
    try:  # stored data only; a failure just hides the panel
        from scrapers import thin_comps as _TC
        thin_comps = _TC.thin_models([f.get("title") for f in favorite_listings(limit=300)])
    except Exception:
        app.logger.exception("thin comps")
        thin_comps = []
    dated_comps = []
    try:  # stored data only; a failure just hides the panel
        from scrapers import dated_values as _DV
        dated_comps = _DV.dated_models([f.get("title") for f in favorite_listings(limit=300)])
    except Exception:
        app.logger.exception("dated comps")
        dated_comps = []
    cheaper = []
    try:  # stored data only; a failure just hides the line
        from scrapers import cheaper_sibling as _CS
        cheaper = _CS.for_starred([f.get("title") for f in favorite_listings(limit=300)],
                                  lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("cheaper sibling")
        cheaper = []
    sold_live = []
    try:  # stored data only; a failure just hides the box
        from scrapers import sold_star_live as _SSL
        sold_live = _SSL.lines(lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("sold star live")
        sold_live = []
    cheapest = []
    try:  # stored data only; a failure just hides the panel
        from scrapers import cheapest_copy as _CC
        cheapest = _CC.lines(lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("cheapest copy")
        cheapest = []
    dormant = []
    try:  # stored data only; a failure just hides the panel
        from scrapers import dormant_shelf as _DS
        dormant = _DS.lines(lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("dormant shelf")
        dormant = []
    road_trips = []
    try:  # stored data only; a failure just hides the panel
        from scrapers import road_trip as _RT
        road_trips = _RT.lines(lambda items: _sf(items, "feed"))
    except Exception:
        app.logger.exception("road trip")
        road_trips = []
    return dict(brands=res["brands"], stars=res["stars"], rhythm=rhythm, weekdays=weekdays, cheaper=cheaper, sold_live=sold_live, cheapest=cheapest, dormant=dormant, road_trips=road_trips,
                unsearched=unsearched, thin_comps=thin_comps, dated_comps=dated_comps,grouped_listings=listings, result_count=sum(len(i) for _, i in listings))


@app.route("/listing/opened", methods=["POST"])
def listing_opened():
    """Counts a tap on an ad (feeds the Second chance page). Stored locally only."""
    if not request.headers.get("X-GearScout-Test"):
        try:
            from scrapers.store import record_open
            record_open(request.form.get("global_id", ""), request.form.get("s", ""))
        except Exception:
            app.logger.exception("record ad open")
    return ("", 204)


@app.route("/second-chance")
def second_chance():
    """Ads you opened 2+ times but never starred or hid, still for sale and fresh,
    newest price drops first. Saved data only; nothing is fetched or sent."""
    from scrapers import freshness
    from scrapers.store import second_chance_rows
    items = []
    try:
        items = freshness.keep(_decorate(second_chance_rows()))
    except Exception:
        app.logger.exception("second chance")
    items.sort(key=lambda l: l.get("price_dropped_at") or "" if l.get("previous_price") else "", reverse=True)
    return render_template("second_chance.html", items=items)


@app.route("/quiet-brands")
def quiet_brands():
    """Brands you usually skip (hidden 20+ times, never starred). Read-only list."""
    from scrapers import brand_mute
    return render_template("quiet_brands.html", rows=brand_mute.report(), min_hidden=brand_mute.MIN_HIDDEN)


@app.route("/auctions.ics")
def auctions_ics():
    """Calendar feed of when your starred auctions end (read-only)."""
    from flask import Response
    from scrapers.auction_calendar import build_ics
    body = build_ics(favorite_listings(limit=300), countdown=auction_countdown)
    return Response(body, mimetype="text/calendar", headers={"Cache-Control": "no-store"})


@app.route("/favorites")
def favorites():
    """Starred ads. The page build (market values, per-card checks) is the slow part, so a
    build is reused for HTML_TTL seconds (the warm-up keeps one ready after a restart).
    Any star/hide/setting change is a POST, which clears the saved build at once."""
    if not set(request.args) <= {"sort", "stale"}:
        return _favorites_render()
    key = "favorites?" + "&".join(f"{k}={request.args.get(k)}" for k in sorted(request.args))
    return _ttl_html(key, _favorites_render)


def _favorites_render():
    listings = all_favs = favorite_listings(limit=300)
    hidden_n = 0
    if request.args.get("stale") != "1":  # sold or vanished ads drop off (?stale=1 shows them)
        from scrapers import freshness as _FR
        shown = _FR.keep_browsable(listings)
        hidden_n, listings = len(listings) - len(shown), shown
    listings_kept_316 = list(listings)
    _bom_cut = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()  # "Back on the market" tag
    for _l in listings:
        _l["back_on_market"] = bool(_l.get("back_on_market_at") and _l["back_on_market_at"] >= _bom_cut
                                    and not _l.get("sold") and not _l.get("pending"))
    try:
        from scrapers.store import price_history_for as _phf
        _hist = _phf([l.get("global_id") for l in listings])
    except Exception:
        app.logger.exception("favorites price history")
        _hist = {}
    try:
        from scrapers import seller_activity as _SA
        seller_activity = _SA.lines_for(listings, _hist)
    except Exception:
        app.logger.exception("seller activity")
        seller_activity = {}
    try:
        from scrapers import opened_once as _OO
        opened_once = _OO.notes_for(listings)
    except Exception:
        app.logger.exception("opened once")
        opened_once = {}
    try:
        from scrapers import repeat_look as _RL
        repeat_look = _RL.notes_for(listings)
    except Exception:
        app.logger.exception("repeat look")
        repeat_look = {}
    try:
        from scrapers import opened_price_cut as _OPC
        opened_price_cut = _OPC.notes_for(listings)
    except Exception:
        app.logger.exception("opened price cut")
        opened_price_cut = {}
    try:
        from scrapers import star_reason as _SR471
        star_reasons = _SR471.reasons_for([l.get("global_id") for l in listings])
    except Exception:
        app.logger.exception("star reasons")
        star_reasons = {}
    star_reason_choices = _SR471.REASONS if "_SR471" in locals() else ()
    sort_active = request.args.get("sort") == "active"
    if sort_active:  # show-time reorder only: active sellers first, same order otherwise
        try:
            listings = _SA.sort_active_first(listings, seller_activity)
        except Exception:
            app.logger.exception("active sellers first")
    sort_cuts = request.args.get("sort") == "cuts"
    if sort_cuts:  # show-time reorder only: most price cuts first, same order otherwise
        try:
            from scrapers import cut_streak as _CS
            listings = _CS.sort_most_cuts_first(listings, _hist)
        except Exception:
            app.logger.exception("most cuts first")
    sort_same = request.args.get("sort") == "same"
    if sort_same:  # show-time reorder only: 'room to offer' ads first, same order otherwise
        try:
            from scrapers import same_price as _SP
            listings = _SP.sort_room_to_offer_first(listings, _hist)
        except Exception:
            app.logger.exception("room to offer first")
    try:
        from scrapers import fav_fold as _FF488
        _folded488 = _FF488.fold(listings)  # show-time only; stored stars untouched
    except Exception:
        app.logger.exception("favorites fold")
        _folded488 = listings
    grouped_listings = _group_by_source(_folded488)
    try:
        from scrapers import market_value as _MV
        star_offers = _MV.star_offer_notes(all_favs)  # needs the sold ones too
    except Exception:
        app.logger.exception("star offer notes")
        star_offers = []
    try:
        from scrapers import relisted_cheaper as _RCH, saved_changes as _SC
        saved_changes = _SC.changes(listings, _RCH.chip)
    except Exception:
        app.logger.exception("saved changes")
        saved_changes = []
    try:
        from scrapers import wishlist_drift as _WD
        wishlist_drift = _WD.drift(listings)
    except Exception:
        app.logger.exception("wishlist drift")
        wishlist_drift = []
    try:
        from scrapers import flips as _FL
        bought_items = _FL.load()
        bought_map = {b["url"]: b for b in bought_items if b.get("url")}
    except Exception:
        app.logger.exception("favorites purchases")
        bought_items, bought_map = [], {}
    try:
        from scrapers import star_drop as _SD
        star_drops = _SD.lines_for(listings, _hist)
    except Exception:
        app.logger.exception("star drop lines")
        star_drops = {}
    try:
        from scrapers import drop_odds as _DO
        drop_odds = _DO.lines_for(listings)  # memory lookup only; builds in background
    except Exception:
        app.logger.exception("drop odds")
        drop_odds = {}
    try:
        from scrapers import pair_up as _PU
        pair_ups = _PU.lines_for(listings)  # memory lookup only; builds in background
    except Exception:
        app.logger.exception("pair up")
        pair_ups = {}
    try:
        same_count = _deals_same_count(listings)
    except Exception:
        app.logger.exception("saved same count")
        same_count = 0
    try:
        cut_count = _deals_cut_count(listings)
    except Exception:
        app.logger.exception("saved cut count")
        cut_count = 0
    try:
        from scrapers import pickup_cash as _PC
        from scrapers import freshness as _FR2
        pickup_cash_line = _PC.line(_FR2.keep_browsable(all_favs))  # live ads only, even on ?stale=1
    except Exception:
        app.logger.exception("pickup cash")
        pickup_cash_line = ""
    try:
        from scrapers import star_scoreboard as _SB435
        star_scoreboard_line = _SB435.line(all_favs)
    except Exception:
        app.logger.exception("star scoreboard")
        star_scoreboard_line = ""
    act_by_notes = {}
    try:
        _med437 = _SB435.site_medians(all_favs)
        if _med437:
            for _l in listings:
                _n437 = _SB435.act_by_note(_l, _med437)
                if _n437 and _l.get("global_id"):
                    act_by_notes[_l["global_id"]] = _n437
    except Exception:
        app.logger.exception("act by notes")
        act_by_notes = {}
    try:
        from scrapers import value_drift as _VD469
        value_drift_lines = _VD469.lines_for(all_favs)  # memory only; builds in background
    except Exception:
        app.logger.exception("value drift lines")
        value_drift_lines = []
    try:
        from scrapers import starred_sold_fast as _SF466
        starred_sold_fast_line = _SF466.cached_line()  # memory only; builds in background
    except Exception:
        app.logger.exception("starred sold fast")
        starred_sold_fast_line = ""
    try:
        from scrapers import hold_request as _HR481
        from scrapers import freshness as _FR481
        _live481 = {l.get("global_id") for l in _FR481.keep_browsable(listings)}
        hold_msgs = _HR481.messages_for(listings, _live481)  # draft text only; nothing is sent
    except Exception:
        app.logger.exception("hold request drafts")
        hold_msgs = {}
    try:
        from scrapers import pickup_share as _PS494
        pickup_msgs = _PS494.messages_for(listings, _live481)  # draft text only; nothing is sent
    except Exception:
        app.logger.exception("pickup share drafts")
        pickup_msgs = {}
    try:
        from scrapers import stale_comp as _SC485
        from scrapers import market_value as _MV485
        _MV485.index()  # stored/cached data only; makes sure the newest-sale dates are loaded
        _newest485 = _MV485._cache.get("sold_newest") or {}
        stale_notes = _SC485.notes_for(listings, lambda t: _newest485.get(_MV485._key(t or "")))
    except Exception:
        app.logger.exception("stale comp notes")
        stale_notes = {}
    try:
        from scrapers import bench_tech as _BT486
        bench_rows = _BT486.rows_for(listings)  # stored shops only; nothing is looked up or sent
    except Exception:
        app.logger.exception("bench check rows")
        bench_rows = {}
    gone_copies = []
    if request.args.get("stale") != "1":
        try:
            from scrapers import sold_snapshots as _SS316
            gone_copies = _SS316.build(all_favs, listings_kept_316)
        except Exception:
            app.logger.exception("sold snapshots")
    try:
        from scrapers import sweet_spot as _SS501
        sweet_spot = _SS501.panel(all_favs)
    except Exception:
        app.logger.exception("sweet spot")
        sweet_spot = []
    try:
        from scrapers import starred_lowest as _SL539
        starred_lowest = _SL539.build(listings)  # one batched, cached pass; show-time only
    except Exception:
        app.logger.exception("starred lowest seen")
        starred_lowest = {}
    return render_template(
        "favorites.html",
        starred_lowest=starred_lowest,
        sweet_spot=sweet_spot,
        bench_rows=bench_rows,
        star_reasons=star_reasons,
        star_reason_choices=star_reason_choices,
        hold_msgs=hold_msgs,
        pickup_msgs=pickup_msgs,
        stale_notes=stale_notes,
        gone_copies=gone_copies,
        value_drift_lines=value_drift_lines,
        pickup_cash_line=pickup_cash_line,
        star_scoreboard_line=star_scoreboard_line,
        starred_sold_fast_line=starred_sold_fast_line,
        act_by_notes=act_by_notes,
        same_count=same_count,
        cut_count=cut_count,
        pair_ups=pair_ups,
        star_drops=star_drops,
        seller_activity=seller_activity,
        opened_once=opened_once,
        repeat_look=repeat_look,
        opened_price_cut=opened_price_cut,
        sort_active=sort_active,
        sort_cuts=sort_cuts,
        sort_same=sort_same,
        drop_odds=drop_odds,
        bought_items=bought_items,
        bought_map=bought_map,
        saved_changes=saved_changes,
        wishlist_drift=wishlist_drift,
        star_offers=star_offers,
        deals=_deals_from(grouped_listings),
        grouped_listings=grouped_listings,
        result_count=len(listings),
        stale_hidden=hidden_n,
    )


def _compare_rows(ids: list) -> list:
    """Saved data only: one dict per ticked starred ad (up to 4) with price,
    used value, per-channel price, seller tag, ship status and age."""
    from scrapers import market_value as _mv
    from scrapers.enrich import parse_price
    from scrapers.ship_tag import ship_status
    by_id = {l.get("global_id"): l for l in favorite_listings(limit=300)}
    rows = []
    for gid in ids:
        l = by_id.get(gid)
        if not l:
            continue
        price = l.get("price")
        try:
            price = parse_price(price) if isinstance(price, str) else (float(price) if price else None)
        except (TypeError, ValueError):
            price = None
        used = None
        try:
            used = _mv.value(l.get("title"), l.get("description"))[0]
        except Exception:
            app.logger.exception("compare used value")
        age = _age_days(l)
        ship = ship_status(l.get("title"), l.get("description"), l.get("source_name"))
        rows.append({
            "listing": l, "title": l.get("title") or "", "url": l.get("url"),
            "price": price or None, "used": used,
            "pct": round((1 - price / used) * 100) if price and used else None,
            "per_channel": _per_channel(l),
            "source": _source_tag_filter(l.get("source_name"))[0],
            "seller": l.get("seller") or "",
            "ship": {"ships": "Ships", "pickup": "Pickup only"}.get(ship, "Not stated"),
            "age": (("today" if age < 1 else f"{int(age)} days") if age is not None else "unknown"),
        })
    return rows


def _best_buy_line(rows: list) -> str:
    rated = [r for r in rows if r["pct"] is not None]
    if len(rated) < 2:
        return "Not enough used-value data to name a best buy yet — compare price and age yourself."
    best = max(rated, key=lambda r: r["pct"])
    name = best["title"][:60]
    if best["pct"] >= 0:
        return f"Best buy: {name} at ${best['price']:,.0f}, about {best['pct']}% under its used value of ${best['used']:,.0f}."
    return f"Nothing here is under used value. Closest: {name} at ${best['price']:,.0f} ({-best['pct']}% over ${best['used']:,.0f})."


@app.route("/compare")
def compare():
    raw = [x.strip() for x in (request.args.get("ids") or "").split(",") if x.strip()]
    ids = list(dict.fromkeys(raw))[:4]
    rows = _compare_rows(ids) if ids else []
    return render_template("compare.html", rows=rows, best_line=_best_buy_line(rows) if rows else "")


@app.route("/packet")
def packet():
    gid = (request.args.get("id") or "").strip()
    pk = None
    try:
        l = next((x for x in favorite_listings(limit=300) if gid and x.get("global_id") == gid), None)
        if l:
            from scrapers import buy_packet
            pk = buy_packet.build(l)
    except Exception:
        app.logger.exception("buy-day packet")
    return render_template("packet.html", pk=pk)


@app.route("/verdict")
def verdict_page():
    """Read-only verdict on one stored ad (any ad, not just saved). Stored data only."""
    gid = (request.args.get("id") or "").strip()
    vd = None
    try:
        from scrapers import verdict_page as _vp
        _row = _vp.load_listing(gid)
        if not _row:  # item 313: ad gone from listings, use the copy saved when starred
            from scrapers import star_snapshot as _SS
            _row = _SS.get_snapshot_listing(gid)
        vd = _vp.build(_row) or None
    except Exception:
        app.logger.exception("verdict page")
    return render_template("verdict.html", vd=vd)


@app.route("/triage")
def triage():
    """Quick look: one newest fresh ad at a time (stored data only). Skipped ids live in the link."""
    from scrapers import triage as _triage
    skip = [s for s in request.args.get("skip", "").split(",") if s][-200:]
    ad = _triage.next_ad(skip, lambda items: _sf(items, "feed"))
    return render_template("triage.html", ad=ad, skip=skip, skip_csv=",".join(skip))


@app.route("/auction-board")
def auction_board():
    """Buy-list auctions ending in the next 24 hours, soonest first (stored data only)."""
    from scrapers import auction_board as _AB
    rows = []
    try:
        rows = _AB.find(load_config_raw())
    except Exception:
        app.logger.exception("auction board")
    return render_template("auction_board.html", rows=rows)


@app.route("/listing/favorite", methods=["POST"])
def listing_favorite():
    global_id = request.form.get("global_id", "")
    favorite = request.form.get("favorite") == "1"
    if global_id:
        set_favorite(global_id, favorite)
        _patch_cached(global_id, favorite=favorite)
    return redirect(request.form.get("next") or url_for("index"))


@app.route("/listing/star-reason", methods=["POST"])
def listing_star_reason():
    """Item 471: one tap remembers why an ad was starred (price/brand/rare/parts).
    Memory only: no ranking change, nothing sent."""
    from scrapers import star_reason as _SR
    _SR.set_reason(request.form.get("global_id", ""), request.form.get("reason", ""))
    for k in [k for k in list(_html_ttl_cache) if str(k).startswith("favorites?")]:
        _html_ttl_cache.pop(k, None)  # only the Favorites page, so the chip shows right away
    nxt = request.form.get("next") or ""
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("favorites"))


def _watch_rows(cfg: dict) -> list[dict]:
    from scrapers.watches import get_watches, watch_status
    status = watch_status()
    rows = []
    for w in get_watches(cfg):
        st = status.get(w["query"], {})
        rows.append({**w, **st})
    return rows


def _is_watched(q: str) -> bool:
    from scrapers.watches import get_watches, normalize_query
    return bool(q) and any(w["query"] == normalize_query(q) for w in get_watches(load_config_raw()))


@app.route("/watches/add", methods=["POST"])
def watches_add():
    from scrapers.watches import normalize_query, seed_from_stored
    q = normalize_query(request.form.get("q", ""))
    if not q:
        return redirect(url_for("search"))
    max_price = request.form.get("max_price", "").replace("$", "").replace(",", "").strip()
    try:
        max_price = float(max_price) if max_price else None
    except ValueError:
        max_price = None
    cfg = load_config_for_edit()
    watches = cfg.setdefault("watches", [])
    for w in watches:
        if normalize_query(w.get("query", "")) == q:
            w["max_price"] = max_price
            break
    else:
        watches.append({"query": q, "max_price": max_price, "enabled": True})
    save_config_raw(cfg)
    # Everything already found for this search counts as seen — only listings
    # that show up from now on will alert.
    seed_from_stored(q, max_price)
    return redirect(url_for("search", q=q, watch_saved=1))


@app.route("/watches/delete", methods=["POST"])
def watches_delete():
    from scrapers.watches import normalize_query
    q = normalize_query(request.form.get("q", ""))
    cfg = load_config_for_edit()
    cfg["watches"] = [w for w in (cfg.get("watches") or []) if normalize_query(w.get("query", "")) != q]
    save_config_raw(cfg)
    return redirect(request.form.get("next") or url_for("index"))


@app.route("/settings/notifications", methods=["POST"])
def settings_notifications():
    cfg = load_config_for_edit()
    ncfg = cfg.setdefault("notifications", {})
    ncfg["ntfy_topic"] = re.sub(r"[^A-Za-z0-9_-]", "", request.form.get("ntfy_topic", ""))[:64]
    ncfg["ntfy_server"] = request.form.get("ntfy_server", "").strip() or "https://ntfy.sh"
    ncfg["watch_email"] = request.form.get("watch_email") == "1"
    try:
        ncfg["watch_interval_minutes"] = max(15, int(request.form.get("watch_interval_minutes", "60")))
    except ValueError:
        pass
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="notifications"))


@app.route("/settings/notifications/test", methods=["POST"])
def settings_notifications_test():
    from scrapers.notify import send_push
    ok = send_push(load_config_raw(), "Gear Scout test", "Notifications are working 🎛",
                   tags=["white_check_mark"])
    return redirect(url_for("settings", saved="push_ok" if ok else "push_fail"))


LOWEST_STATUS_PATH = Path("/data/lowest_status.json")
_lowest_thread = None


def _write_lowest_status(status: dict):
    LOWEST_STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOWEST_STATUS_PATH.write_text(json.dumps(status))


def _load_lowest_status() -> dict:
    try:
        return json.loads(LOWEST_STATUS_PATH.read_text())
    except Exception:
        return {"state": "idle"}


def _run_lowest_job(query: str):
    from scrapers.lowest import check_lowest

    started = time.time()

    def on_progress(done, total, current):
        _write_lowest_status({"state": "running", "query": query, "done": done,
                              "total": total, "current_source": current, "started": started})
    try:
        res = check_lowest(query, load_config_raw(), on_progress=on_progress)
        _write_lowest_status({"state": "done", "query": query, "found": len(res["top"])})
    except Exception as e:
        logging.exception("Lowest-price lookup failed")
        _write_lowest_status({"state": "failed", "query": query, "reason": str(e)})


def _start_lowest_job(query: str) -> bool:
    global _lowest_thread
    if _lowest_thread is not None and _lowest_thread.is_alive():
        return False
    _write_lowest_status({"state": "running", "query": query, "done": 0, "total": 0})
    _lowest_thread = threading.Thread(target=_run_lowest_job, args=(query,), daemon=True)
    _lowest_thread.start()
    return True


# ---------------------------------------------------------------------------
# Saved: what you paid for your gear vs. new, with social slides
# ---------------------------------------------------------------------------
_savings_cache: dict = {"key": None, "at": 0.0, "data": None}


def _savings_data(refresh: bool = False):
    from scrapers import savings
    url = (load_config_raw().get("savings_sheet_url") or "").strip()
    if not url:
        return url, None
    c = _savings_cache
    if not refresh and c["key"] == url and c["data"] is not None and time.time() - c["at"] < 600:
        return url, c["data"]
    d = savings.build(url, refresh=refresh)
    c.update(key=url, at=time.time(), data=d)
    return url, d


@app.route("/saved")
def savings_page():
    from scrapers import savings_slides
    url, d = _savings_data()
    slides = savings_slides.slides(d) if d and d.get("count") else []
    try:
        from scrapers import deal_calibration
        calib = deal_calibration.report(d.get("items") or []) if d else None
    except Exception:
        calib = None
    try:
        from scrapers import resale_drafter
        resale = resale_drafter.drafts(d.get("items") or []) if d else {}
    except Exception:
        resale = {}
    try:
        from scrapers.price_num import price_range
        from scrapers.store import _conn
        with _conn() as conn:
            star_range = price_range([p for (p,) in conn.execute(
                "SELECT price FROM seen WHERE favorite = 1")])
    except Exception:
        star_range = None
    return render_template("savings.html", sheet_url=url, d=d, slides=slides, calib=calib, resale=resale,
                           star_range=star_range,
                           version=int(_savings_cache.get("at") or 0))


@app.route("/saved/sheet", methods=["POST"])
def savings_sheet():
    cfg = load_config_for_edit()
    cfg["savings_sheet_url"] = request.form.get("sheet_url", "").strip()
    save_config_raw(cfg)
    _savings_cache.update(key=None, data=None)
    return redirect(url_for("savings_page"))


@app.route("/saved/refresh", methods=["POST"])
def savings_refresh():
    _savings_data(refresh=True)
    return redirect(url_for("savings_page"))


@app.route("/saved/slide/<int:n>.svg")
def savings_slide(n: int):
    from flask import Response
    from scrapers import savings_slides
    _, d = _savings_data()
    slides = savings_slides.slides(d) if d and d.get("count") else []
    if not 1 <= n <= len(slides):
        return ("No such slide", 404)
    return Response(slides[n - 1], mimetype="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.route("/lowest")
def lowest():
    from scrapers.ebay_api import ebay_manual_lowest_url
    from scrapers.lowest import get_state, normalize, tracked_queries
    cfg = load_config_raw()
    q = normalize(request.args.get("q", ""))
    tracked = tracked_queries(cfg)
    from scrapers import board as price_board
    b = price_board.load()
    rows = b.get("rows") or []
    with_deal = sorted((r for r in rows if r.get("best")), key=lambda r: -r["best"]["pct"])
    cheapest_only = sorted((r for r in rows if not r.get("best") and r.get("cheapest")),
                           key=lambda r: -((r.get("comp") or {}).get("pct") or -999))
    empty = [r for r in rows if not r.get("best") and not r.get("cheapest")]
    return render_template(
        "lowest.html", board_rows=with_deal + cheapest_only, board_empty=empty, board_built=b.get("built"),
        q=q,
        current=get_state(q) if q else None,
        is_tracked=q in tracked,
        tracked=[(t, get_state(t)) for t in tracked],
        status=_load_lowest_status(),
        ebay_included=bool((cfg.get("ebay_api") or {}).get("client_id")
                           and (cfg.get("ebay_api") or {}).get("client_secret")),
        ebay_url=ebay_manual_lowest_url(q) if q else "",
    )


@app.route("/lowest/run", methods=["POST"])
def lowest_run():
    from scrapers.lowest import normalize
    q = normalize(request.form.get("q", ""))
    if q:
        _start_lowest_job(q)
    return redirect(url_for("lowest", q=q) if q else url_for("lowest"))


@app.route("/lowest/status")
def lowest_status():
    st = _load_lowest_status()
    if st.get("state") == "running" and (_lowest_thread is None or not _lowest_thread.is_alive()):
        st = {"state": "failed", "query": st.get("query"),
              "reason": "That search was interrupted (Gear Scout restarted) — run it again."}
        _write_lowest_status(st)
    return jsonify(st)


@app.route("/lowest/track", methods=["POST"])
def lowest_track():
    from scrapers.lowest import get_state, normalize, tracked_queries
    q = normalize(request.form.get("q", ""))
    if not q:
        return redirect(url_for("lowest"))
    cfg = load_config_for_edit()
    if q not in tracked_queries(cfg):
        cfg.setdefault("price_trackers", []).append({"query": q, "enabled": True})
        save_config_raw(cfg)
    # First check records today's 10 lowest; alerts start from the next one.
    if not get_state(q):
        _start_lowest_job(q)
    return redirect(url_for("lowest", q=q))


@app.route("/lowest/untrack", methods=["POST"])
def lowest_untrack():
    from scrapers.lowest import forget, normalize
    q = normalize(request.form.get("q", ""))
    cfg = load_config_for_edit()
    cfg["price_trackers"] = [
        t for t in (cfg.get("price_trackers") or [])
        if normalize(t.get("query", "") if isinstance(t, dict) else str(t)) != q
    ]
    save_config_raw(cfg)
    forget(q)
    return redirect(url_for("lowest"))


FBPOSTS_STATUS_PATH = Path("/data/fbposts_status.json")
_fbposts_thread = None


def _fbposts_rows(days: int = 14) -> list[dict]:
    """Facebook post-search finds first seen in the last `days` days."""
    import sqlite3
    from datetime import timedelta
    from scrapers.store import _conn
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT * FROM seen WHERE source_name LIKE 'FB Posts%' AND hidden = 0 AND duplicate = 0
               AND posted_at >= ? ORDER BY posted_at DESC LIMIT 400""", (cutoff,)).fetchall()
    return [dict(r) for r in rows]


def _run_fbposts_job(term: str):
    from scrapers.fb_posts import scrape_facebook_posts
    from scrapers.store import mark_seen
    try:
        from scrapers.fb_posts_background import facebook_paused
        if facebook_paused():  # Facebook asked the account to slow down: no searches until it ends
            FBPOSTS_STATUS_PATH.write_text(json.dumps(
                {"state": "failed", "query": term,
                 "reason": "Facebook searching is paused for a few hours because Facebook asked the account to slow down. It resumes on its own."}))
            return
        started = time.time()
        FBPOSTS_STATUS_PATH.write_text(json.dumps({"state": "running", "query": term, "started": started}))

        def on_progress(done, total, step):
            FBPOSTS_STATUS_PATH.write_text(json.dumps({"state": "running", "query": term, "started": started,
                                                       "done": done, "total": total, "current_source": step}))
        res = scrape_facebook_posts({"name": f"FB Posts — Manual: {term}"}, [term], load_config_raw(),
                                    on_progress=on_progress)
        for l in res.listings:
            l.source_name = f"FB Posts — Manual: {term}"
            mark_seen(l)
        FBPOSTS_STATUS_PATH.write_text(json.dumps(
            {"state": "done" if res.success else "failed", "query": term,
             "found": len(res.listings), "reason": res.error}))
    except Exception as e:
        logging.exception("FB post search failed")
        FBPOSTS_STATUS_PATH.write_text(json.dumps({"state": "failed", "query": term, "reason": str(e)}))


@app.route("/fb-posts")
def fb_posts_page():
    from scrapers.fb_posts import priority_terms
    cfg = load_config_raw()
    rows = _fbposts_rows()
    # Same rule as everywhere: posts 10%+ under their comp; the rest of the
    # posts with no comp (most posts have no clear price) are collapsed.
    worth, no_comp = _apply_comp_rule(_decorate(rows))
    groups: dict[str, list[dict]] = {}
    for r in worth:
        groups.setdefault(r["source_name"].replace("FB Posts — ", ""), []).append(r)
    try:
        status = json.loads(FBPOSTS_STATUS_PATH.read_text())
    except Exception:
        status = {"state": "idle"}
    return render_template(
        "fb_posts.html",
        groups=sorted(groups.items()),
        no_comp=no_comp,
        terms=priority_terms(cfg),
        enabled=any(s.get("type") == "facebook_posts" and s.get("enabled", True) for s in cfg.get("sources", [])),
        status=status,
        q=request.args.get("q", ""),
        bg=_fb_bg_view(cfg),
        saved=request.args.get("saved"),
    )


def _fb_bg_view(cfg) -> dict:
    from scrapers import fb_posts_background as fbbg
    st, s = fbbg.state(), fbbg.settings(cfg)
    total = st.get("total_terms") or len(fbbg.all_terms(cfg))
    cursor = st.get("cursor") or 0
    active_hours = max(1, s["end_hour"] - s["start_hour"])
    per_day = s["per_hour"] * active_hours
    paused = st.get("paused_until")
    if paused and datetime.fromisoformat(paused) <= datetime.now(timezone.utc):
        paused = None
    return {
        **s, "total": total, "cursor": cursor,
        "pct": round(100 * cursor / total) if total else 0,
        "today_count": st.get("today_count") or 0, "today_hits": st.get("today_hits") or 0,
        "last_term": st.get("last_term"), "passes_done": st.get("passes_done") or 0,
        "per_day": per_day, "days_per_pass": round(total / per_day, 1) if per_day else None,
        "paused_until": paused, "pause_reason": st.get("pause_reason") if paused else None,
    }


@app.route("/settings/fb-posts-background", methods=["POST"])
def settings_fb_posts_background():
    def num(name, lo, hi, default):
        try:
            return max(lo, min(hi, int(request.form.get(name, default))))
        except ValueError:
            return default
    cfg = load_config_for_edit()
    fps = cfg.setdefault("fb_post_search", {})
    start, end = num("start_hour", 0, 23, 6), num("end_hour", 1, 24, 22)
    fps["background"] = {
        "enabled": request.form.get("enabled") == "1",
        "per_hour": num("per_hour", 8, 200, 60),
        "start_hour": start, "end_hour": max(end, start + 1),
        "roundup_hour": num("roundup_hour", 0, 23, 15),
    }
    save_config_raw(cfg)  # picked up by the next 15-minute batch — no restart needed
    return redirect(url_for("fb_posts_page", saved="bg"))


@app.route("/fb-posts/search", methods=["POST"])
def fb_posts_search():
    global _fbposts_thread
    term = " ".join(request.form.get("q", "").split())
    if term and (_fbposts_thread is None or not _fbposts_thread.is_alive()):
        _fbposts_thread = threading.Thread(target=_run_fbposts_job, args=(term,), daemon=True)
        _fbposts_thread.start()
    return redirect(url_for("fb_posts_page", q=term))


@app.route("/fb-posts/status")
def fb_posts_status():
    try:
        st = json.loads(FBPOSTS_STATUS_PATH.read_text())
    except Exception:
        return jsonify({"state": "idle"})
    if st.get("state") == "running" and (_fbposts_thread is None or not _fbposts_thread.is_alive()):
        st = {"state": "failed", "query": st.get("query"),
              "reason": "That search was interrupted (Gear Scout restarted) — run it again."}
        FBPOSTS_STATUS_PATH.write_text(json.dumps(st))
    return jsonify(st)


@app.route("/settings/fb-posts", methods=["POST"])
def settings_fb_posts():
    from scrapers.fb_posts import parse_priority_list
    cfg = load_config_for_edit()
    cats = parse_priority_list(request.form.get("priority", ""))
    cfg.setdefault("fb_post_search", {})["categories"] = cats
    # Make sure the source exists when there's something to search.
    if cats and not any(s.get("type") == "facebook_posts" for s in cfg.get("sources", [])):
        cfg["sources"].append({"name": "FB Posts", "url": "https://www.facebook.com/search/posts/",
                               "type": "facebook_posts", "enabled": True})
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="fbposts"))


def _note_disputed_comp(gid: str) -> None:
    """Hiding something Gear Scout called a deal / worth it = its comp was probably wrong;
    Gear Scout re-checks comps you dispute. Slow, so it runs after the page has its answer."""
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            row = conn.execute("SELECT title, price, description FROM seen WHERE global_id = ?", (gid,)).fetchone()
        if row:
            from scrapers.enrich import model_key, price_context, value_key
            from scrapers.learning import record_comp_hide
            from scrapers.market import load_market
            ctx = price_context(row[0], row[1], _price_index(), load_market(), description=row[2])
            if ctx.get("deal") or ctx.get("worth"):
                key = model_key(row[0]) if ctx.get("source") in ("local", "sold") else value_key(row[0])
                record_comp_hide(key)
    except Exception:
        logging.exception("Couldn't record disputed comp")


@app.route("/listing/hide", methods=["POST"])
def listing_hide():
    global_id = request.form.get("global_id", "")
    hidden = request.form.get("hidden", "1") == "1"
    _patch_cached(global_id, hidden=hidden)
    if global_id:
        set_hidden(global_id, hidden)
        if hidden:
            threading.Thread(target=_note_disputed_comp, args=(global_id,), daemon=True).start()
    # In-page ✕: no redirect, or the browser would load a whole page before showing anything.
    if request.headers.get("X-Requested-With") == "fetch":
        return ("", 204)
    return redirect(request.form.get("next") or url_for("index"))


@app.route("/listing/gone", methods=["POST"])
def listing_gone():
    """🚫 Gone: the owner says this ad was removed or sold. Marks every copy of the link sold (the
    show-time freshness rule then hides it on every page, including cached ones) and files it for the
    Health page's 'Reported gone by you' line. Undoable with /listing/gone_restore."""
    from scrapers.store import report_gone
    got = report_gone(request.form.get("global_id", ""))
    if not got:
        return jsonify({"ok": False}), 404
    return jsonify({"ok": True, "url": got["url"]})


@app.route("/listing/gone_restore", methods=["POST"])
def listing_gone_restore():
    from scrapers.store import restore_gone
    url = request.form.get("url", "")
    ok = restore_gone(url)
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify({"ok": ok})
    return redirect(request.form.get("next") or url_for("health"))


@app.route("/listing/hide_options")
def listing_hide_options():
    """For the 'Hide more like this?' prompt after the owner hides one ad.
    Read-only: {seller, source, words:[...]}."""
    gid = request.args.get("global_id", "")
    out = {"seller": "", "source": "", "words": [],
           "word_counts": {}, "seller_count": {"total": 0, "starred": 0}}
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            row = conn.execute("SELECT title, seller, source_name FROM seen WHERE global_id = ?", (gid,)).fetchone()
        if row:
            seller = str(row[1] or "").strip()
            source = str(row[2] or "").strip()
            if seller and source:
                out["seller"], out["source"] = seller, source
            from scrapers.hide_patterns import candidate_words
            out["words"] = candidate_words(row[0], 2)
            from scrapers.hide_patterns import preview_counts
            out.update(preview_counts(conn, out["words"], out["source"], out["seller"]))
    except Exception:
        logging.exception("Couldn't build hide options")
    return jsonify(out)


@app.route("/listing/hide_reason", methods=["POST"])
def listing_hide_reason():
    """Remembers why an ad was hidden. Store only, no side effects."""
    from scrapers.hide_reasons import REASONS, record_hide_reason
    gid = request.form.get("global_id", "").strip()
    reason = request.form.get("reason", "").strip()
    note = request.form.get("note", "").strip()[:300]
    if reason not in REASONS or not gid:
        return jsonify(ok=False, error="bad reason"), 400
    try:
        record_hide_reason(gid, reason, note)
    except Exception:
        logging.exception("Couldn't save hide reason")
        return jsonify(ok=False, error="couldn't save"), 500
    return jsonify(ok=True)


@app.route("/listing/hide_word", methods=["POST"])
def listing_hide_word():
    """Adds one word to the 'hide ads containing' list (exclude_words)."""
    word = re.sub(r"\s+", " ", request.form.get("word", "").strip().lower())
    if not re.fullmatch(r"[a-z0-9][a-z0-9 -]{2,28}[a-z0-9]", word):
        return jsonify(ok=False, error="bad word"), 400
    cfg = load_config_for_edit()
    words = list(cfg.get("exclude_words") or [])
    if word not in [str(w).strip().lower() for w in words]:
        words.append(word)
        cfg["exclude_words"] = words
        save_config_raw(cfg)
        _data_changed()
    return jsonify(ok=True, word=word)


@app.route("/settings/accessories", methods=["POST"])
def settings_accessories():
    cfg = load_config_for_edit()
    cfg["hide_accessories"] = request.form.get("hide_accessories") == "1"
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="exclude"))


@app.route("/settings/exclude", methods=["POST"])
def settings_exclude():
    cfg = load_config_for_edit()
    words = [w.strip() for w in request.form.get("exclude_words", "").splitlines() if w.strip()]
    cfg["exclude_words"] = words
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="exclude"))


@app.route("/settings/location", methods=["POST"])
def settings_location():
    cfg = load_config_for_edit()
    cfg["home_zip"] = re.sub(r"\D", "", request.form.get("home_zip", ""))[:5]
    cfg["local_zip"] = re.sub(r"\D", "", request.form.get("local_zip", ""))[:5] or "98026"
    radius = re.sub(r"\D", "", request.form.get("local_radius_miles", ""))[:3]
    cfg["local_radius_miles"] = max(1, int(radius)) if radius else 25
    save_config_raw(cfg)
    _finder_cache.pop("local", None)  # show the new area on the next Home load
    return redirect(url_for("settings", saved="location"))


@app.route("/local/travel", methods=["POST"])
def local_travel():
    """Set or clear travel mode. Writes only /data/travel.json, never config.yaml."""
    from scrapers import travel_mode
    if request.form.get("action") == "clear":
        travel_mode.clear()
        msg = "home"
    elif travel_mode.set(request.form.get("zip", ""), request.form.get("until", "")):
        msg = "set"
    else:
        msg = "bad"
    _finder_cache.pop("local", None)
    _finder_cache.pop("meetup", None)
    return redirect(url_for("meetup_page", travel=msg))


@app.route("/settings/unhide", methods=["POST"])
def settings_unhide():
    n = unhide_all()
    return redirect(url_for("settings", saved=f"unhide:{n}"))


@app.route("/listing/tags", methods=["POST"])
def listing_tags():
    global_id = request.form.get("global_id", "")
    tags_raw = request.form.get("tags", "")
    if global_id:
        set_tags(global_id, tags_raw.split(","))
    return redirect(request.form.get("next") or url_for("index"))


@app.route("/sources")
def sources():
    cfg = load_config_raw()
    from scrapers import catch_speed
    speed = [dict(r, median_text=catch_speed.fmt(r["median"]), p90_text=catch_speed.fmt(r["p90"]))
             for r in catch_speed.scoreboard()]  # read-only, cached 10 min
    return render_template(
        "sources.html",
        catch_speed=speed,
        sources=cfg.get("sources", []),
        source_types=SOURCE_TYPES,
        fb_session=fb_session_status(),
    )


from scrapers import hidden_sellers as _hidden_sellers_mod  # noqa: E402


@app.route("/settings")
def settings():
    cfg = load_config_raw()
    email_cfg = cfg.get("email", {})
    schedule_cfg = cfg.get("schedule", {})
    keywords = cfg.get("keywords", []) or []
    try:
        from scrapers.shopify_store import paused_shops
        shops_paused = paused_shops()
    except Exception:
        shops_paused = []
    return render_template(
        "settings.html", shops_paused=shops_paused,
        hide_accessories=load_config_raw().get("hide_accessories", True),
        ai_key_set=bool(((load_config_raw().get("ai") or {}).get("gemini_api_key") or "").strip()),
        email_cfg=email_cfg,
        schedule_cfg=schedule_cfg,
        keywords_text="\n".join(keywords),
        keyword_count=len(keywords),
        db_stats=db_stats(),
        mismatched_count=_mismatched_count(keywords),
        notif_cfg=cfg.get("notifications") or {},
        home_zip=cfg.get("home_zip") or "",
        local_zip=cfg.get("local_zip") or "98026",
        local_radius=cfg.get("local_radius_miles") or 25,
        suggested_topic="gearscout-" + secrets.token_hex(8),
        fb_priority_text="\n".join(
            f"[{c}]\n" + "\n".join(str(t) for t in (terms or []))
            for c, terms in (((cfg.get("fb_post_search") or {}).get("categories")) or {}).items()
        ),
        exclude_text="\n".join(str(w) for w in (cfg.get("exclude_words") or [])),
        hidden_count=count_hidden(),
        hidden_sellers=_hidden_sellers_mod.load(),
        ebay_client_id=(cfg.get("ebay_api") or {}).get("client_id", ""),
        ebay_has_secret=bool((cfg.get("ebay_api") or {}).get("client_secret")),
        ebay_runame_set=bool(str((cfg.get("ebay_api") or {}).get("runame") or "").strip()),
        ebay_budget=_ebay_budget(),
        saved=request.args.get("saved"),
    )


def _ebay_budget() -> dict:
    """Today's eBay calls used / left (a tiny file in /data, written by every eBay call)."""
    try:
        from scrapers.ebay_api import budget_status
        return budget_status()
    except Exception:
        return {}


@app.route("/ebay/budget")
def ebay_budget_json():
    return jsonify(_ebay_budget())


@app.route("/settings/ebay", methods=["POST"])
def settings_ebay():
    cfg = load_config_for_edit()
    ebay_cfg = cfg.setdefault("ebay_api", {})
    ebay_cfg["client_id"] = request.form.get("client_id", "").strip()
    # Same as the email app password: the field ships blank, so only a newly
    # typed secret replaces the saved one.
    new_secret = request.form.get("client_secret", "").strip()
    if new_secret:
        ebay_cfg["client_secret"] = new_secret
    if request.form.get("clear") == "1":
        ebay_cfg["client_id"] = ""
        ebay_cfg["client_secret"] = ""
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="ebay"))


@app.route("/settings/cleanup", methods=["POST"])
def settings_cleanup():
    cfg = load_config_raw()
    deleted = purge_mismatched(cfg.get("keywords", []) or [])
    return redirect(url_for("settings", saved=f"cleanup:{deleted}"))


@app.route("/settings/reset-data", methods=["POST"])
def settings_reset_data():
    deleted = purge_all()
    return redirect(url_for("settings", saved=f"reset:{deleted}"))


@app.route("/settings/email", methods=["POST"])
def settings_email():
    cfg = load_config_for_edit()
    email_cfg = cfg.setdefault("email", {})
    email_cfg["from"] = request.form.get("from", "").strip()
    email_cfg["to"] = request.form.get("to", "").strip()
    email_cfg["smtp_host"] = request.form.get("smtp_host", "").strip()
    try:
        email_cfg["smtp_port"] = int(request.form.get("smtp_port", "").strip())
    except ValueError:
        pass
    email_cfg["subject"] = request.form.get("subject", "").strip()
    # Only overwrite the saved app password if a new one was actually typed
    # — the field ships blank (not pre-filled) so this never round-trips
    # the real secret back into the page source.
    # Google shows app passwords as "abcd efgh ijkl mnop": the spaces go.
    new_password = re.sub(r"\s+", "", request.form.get("password", ""))
    pw_warning = False
    if new_password:
        email_cfg["password"] = new_password
        gmail = "gmail" in (email_cfg.get("smtp_host") or "smtp.gmail.com").lower()
        pw_warning = gmail and not re.fullmatch(r"[a-zA-Z]{16}", new_password)
    # Gear Scout's own sign-in password (separate from the email one).
    new_login = request.form.get("login_password", "")
    login_short = False
    if new_login:
        if len(new_login) >= 8:
            from werkzeug.security import generate_password_hash
            cfg["login"] = {**(cfg.get("login") or {}), "password_hash": generate_password_hash(new_login)}
        else:
            login_short = True

    try:
        email_cfg["max_listings_per_source"] = max(1, int(request.form.get("max_listings_per_source", "").strip()))
    except ValueError:
        pass
    try:
        email_cfg["max_total_listings"] = max(1, int(request.form.get("max_total_listings", "").strip()))
    except ValueError:
        pass
    email_cfg["dashboard_url"] = request.form.get("dashboard_url", "").strip() or "http://localhost:8420"

    schedule_cfg = cfg.setdefault("schedule", {})
    schedule_cfg["timezone"] = request.form.get("timezone", "").strip()
    cron = request.form.get("cron", "").strip()
    if cron:
        schedule_cfg["cron"] = cron

    save_config_raw(cfg)
    return redirect(url_for("settings", saved="email_pw_warn" if pw_warning else "login_short" if login_short else "email"))


@app.route("/settings/keywords", methods=["POST"])
def settings_keywords():
    cfg = load_config_for_edit()
    raw = request.form.get("keywords", "")
    new_keywords = [line.strip() for line in raw.splitlines() if line.strip()]
    cfg["keywords"] = new_keywords
    save_config_raw(cfg)
    return redirect(url_for("settings", saved="keywords"))


@app.route("/sources/add", methods=["POST"])
def add_source():
    cfg = load_config_for_edit()

    name = request.form.get("name", "").strip()
    url = request.form.get("url", "").strip()
    stype = request.form.get("type", "html").strip()
    rss_url = request.form.get("rss_url", "").strip()

    if not name or not url:
        return redirect(url_for("sources"))

    new_source = {"name": name, "url": url, "type": stype, "enabled": True}
    if stype in ("rss", "ebay_rss") and rss_url:
        new_source["rss_url"] = rss_url

    cfg.setdefault("sources", []).append(new_source)
    save_config_raw(cfg)
    return redirect(url_for("sources"))


@app.route("/sources/toggle", methods=["POST"])
def toggle_source():
    name = request.form.get("name", "")
    cfg = load_config_for_edit()
    for s in cfg.get("sources", []):
        if s.get("name") == name:
            s["enabled"] = not s.get("enabled", True)
            break
    save_config_raw(cfg)
    return redirect(url_for("sources"))


@app.route("/sources/delete", methods=["POST"])
def delete_source():
    name = request.form.get("name", "")
    cfg = load_config_for_edit()
    cfg["sources"] = [s for s in cfg.get("sources", []) if s.get("name") != name]
    save_config_raw(cfg)
    return redirect(url_for("sources"))


@app.route("/sources/edit", methods=["POST"])
def edit_source():
    cfg = load_config_for_edit()
    original_name = request.form.get("original_name", "")
    new_name = request.form.get("name", "").strip()
    new_url = request.form.get("url", "").strip()
    new_type = request.form.get("type", "html").strip()
    new_rss_url = request.form.get("rss_url", "").strip()

    if not new_name or not new_url:
        return redirect(url_for("sources"))

    for s in cfg.get("sources", []):
        if s.get("name") == original_name:
            s["name"] = new_name
            s["url"] = new_url
            s["type"] = new_type
            if new_type in ("rss", "ebay_rss") and new_rss_url:
                s["rss_url"] = new_rss_url
            elif "rss_url" in s and new_type not in ("rss", "ebay_rss"):
                del s["rss_url"]
            break

    save_config_raw(cfg)
    return redirect(url_for("sources"))


@app.route("/sources/test", methods=["POST"])
def test_source():
    name = request.form.get("name", "")
    cfg = load_config_raw()
    source = next((s for s in cfg.get("sources", []) if s.get("name") == name), None)
    if not source:
        return jsonify({"success": False, "error": "Source not found — it may have just been renamed or removed."})
    if str(source.get("type", "")).startswith("facebook"):
        try:
            from scrapers.fb_posts_background import facebook_paused
            paused = facebook_paused()
        except Exception:
            paused = False
        if paused:  # Facebook asked the account to slow down: no Facebook searches, not even a test
            return jsonify({"success": False, "error": "Facebook searching is paused for a few hours because Facebook "
                                                       "asked the account to slow down. It resumes on its own."})

    start = time.time()
    try:
        result = dispatch_scrape(dict(source), cfg.get("keywords", []) or [], cfg)
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "duration": round(time.time() - start, 1),
        })

    if result is None:
        return jsonify({"success": False, "error": f"Unknown source type '{source.get('type')}'."})

    return jsonify({
        "success": result.success,
        "blocked": result.blocked,
        "count": len(result.listings),
        "error": result.error,
        "fix_hint": result.fix_hint,
        "duration": round(result.duration_seconds, 1),
    })


def _load_fb_login_status() -> dict:
    if FB_LOGIN_STATUS_PATH.exists():
        try:
            return json.loads(FB_LOGIN_STATUS_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return {"state": "idle"}


@app.route("/facebook/login")
def facebook_login_page():
    return render_template("facebook_login.html", status=_load_fb_login_status())


@app.route("/vnc/<path:filename>")
def vnc_static(filename):
    # noVNC's own web client (HTML/JS/CSS), served under our own origin/port
    # instead of a separate one — a second port isn't reachable through a
    # single-port tunnel like ngrok, which is exactly what left this blank
    # when accessed over the public URL.
    return send_from_directory(NOVNC_STATIC_DIR, filename)


@sock.route("/vnc/vnc-ws")
def vnc_ws(ws):
    """Proxies the noVNC client's WebSocket to the VNC server's raw TCP
    socket — a minimal websockify, running inside Flask itself so it shares
    the dashboard's own port rather than needing one of its own."""
    try:
        vnc_socket = socket.create_connection(("localhost", VNC_TCP_PORT), timeout=5)
    except OSError:
        return  # no active login session to connect to

    stop = threading.Event()

    def pump_vnc_to_ws():
        try:
            while not stop.is_set():
                data = vnc_socket.recv(4096)
                if not data:
                    break
                ws.send(data)
        except Exception:
            pass
        finally:
            stop.set()

    reader = threading.Thread(target=pump_vnc_to_ws, daemon=True)
    reader.start()

    try:
        while not stop.is_set():
            data = ws.receive(timeout=1)
            if data is None:
                continue
            if isinstance(data, str):
                data = data.encode("latin-1")
            vnc_socket.sendall(data)
    except Exception:
        pass
    finally:
        stop.set()
        vnc_socket.close()


@app.route("/facebook/login/start", methods=["POST"])
def facebook_login_start():
    global _fb_login_process
    if _fb_login_process is None or _fb_login_process.poll() is not None:
        FB_LOGIN_STATUS_PATH.unlink(missing_ok=True)
        # New session/process group (setsid) so Cancel below can kill the
        # whole tree (Xvfb, x11vnc, websockify, Chromium) at once — a plain
        # terminate() only signals this one Python process, and a raw SIGTERM
        # skips its finally-block cleanup, orphaning every child process.
        _fb_login_process = subprocess.Popen(
            ["python3", str(Path(__file__).parent / "facebook_login_service.py")],
            preexec_fn=os.setsid,
        )
    return redirect(url_for("facebook_login_page"))


@app.route("/facebook/login/status")
def facebook_login_status():
    return jsonify(_load_fb_login_status())


@app.route("/facebook/login/done", methods=["POST"])
def facebook_login_done():
    FB_LOGIN_SIGNAL_PATH.touch()
    return ("", 204)


@app.route("/facebook/login/cancel", methods=["POST"])
def facebook_login_cancel():
    global _fb_login_process
    if _fb_login_process is not None and _fb_login_process.poll() is None:
        try:
            os.killpg(os.getpgid(_fb_login_process.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass
    _fb_login_process = None
    FB_LOGIN_STATUS_PATH.write_text(json.dumps({"state": "idle"}))
    FB_LOGIN_SIGNAL_PATH.unlink(missing_ok=True)
    return redirect(url_for("sources"))


def _deals_prewarm():
    """Builds what /deals needs ahead of the first visit: the deals data (real rebuild, not the
    saved copy) and then one throw-away render of the page, which also warms the market-value
    and similar-listings indexes the cards use. Never raises."""
    try:
        with app.test_request_context("/deals", headers={"X-Warm": "1"}):
            _all_deals(background=True)
        _page_save("deals", "/deals", _deals_render)  # also marks Deals ready for visitors
    except Exception:
        logging.exception("Cache warm-up: deals page failed")


def _warm_favorites() -> bool:
    """Builds the Starred ads page ahead (same cache key /favorites uses) and logs how long
    it took to the dashboard log only. Returns True if the build was saved."""
    t0 = time.time()
    try:
        with app.test_request_context("/favorites", headers={"X-Warm": "1"}):
            html = _favorites_render()
        _html_ttl_cache["favorites?"] = (time.time(), html, WARM_HTML_TTL)
        logging.info("Cache warm-up: favorites built in %.1f s", time.time() - t0)
        return True
    except Exception:
        logging.exception("Cache warm-up: favorites failed")
        return False


def _favorites_store(html):
    _html_ttl_cache["favorites?"] = (time.time(), html, WARM_HTML_TTL)


def _favorites_render_warm():
    with app.test_request_context("/favorites", headers={"X-Warm": "1"}):
        return _favorites_render()


def _favorites_watch():
    """Item 616: rebuild the Starred ads page (and the relist index it needs) right after each
    scrape finishes, so opening it never waits on a cold build."""
    from scrapers import favorites_warm as _FW
    time.sleep(20)
    _FW.watch(_favorites_render_warm, _favorites_store)


def _keep_caches_warm():
    """Pre-computes the slow parts of page loads (price history, taste,
    sale speeds, market values) at start-up and every 4 minutes, so pages
    open fast even right after a restart or a big scrape."""
    passes = 0
    time.sleep(10)  # after a restart, let the first page loads in before the warm-up competes with them
    while True:
        passes += 1
        try:
            # Only what's out of date gets redone (it used to force every
            # rebuild every 3 minutes — a constant load on the old Mac).
            _price_index()
            from scrapers.learning import sale_stats, taste
            taste()
            sale_stats()
            from scrapers.market import load_market
            load_market()
            from scrapers import market_value as _mvw
            _mvw.index(max_age=1200)  # refreshed here, before page loads find it stale
            # The pages people open first go right after the cheap caches, so a restart answers
            # them (fresh, not the saved copy) in about a minute; the heavy panels below come after.
            try:  # the card notes "Seen at $X before" / "Last N sold ads" cost ~5 s each on a cold
                # cache, paid inside the Dashboard page; refresh them here before they expire (30 min)
                from scrapers import seen_cheaper as _SC, sold_for_note as _SFN
                for _m in (_SC, _SFN):
                    if time.time() - _m._cache["at"] > 15 * 60:
                        _m._cache["at"] = 0.0
                    getattr(_m, "_load_blocking", _m._load)()
            except Exception:
                logging.exception("Cache warm-up: card notes failed")
            try:  # item 616: the relist index Favorites/Home need, refreshed before it expires
                from scrapers import favorites_warm as _FW616
                _FW616.prime_first_seen()
            except Exception:
                logging.exception("Cache warm-up: relist index failed")
            _feed_items(load_config_raw())  # the Feed (home page) first
            _page_save("home", "/", _home_page)  # these two also end the saved-copy note after a restart
            _warm_favorites()  # Starred ads: built right after Home, not behind the slow pages (491)
            _deals_prewarm()  # Deals is opened first too: its data and page code paths, built ahead
            _page_save("mics", "/mics", _mics_render)
            try:
                _page_save("meetup", "/meetup", _meetup_render)
            except Exception:
                logging.exception("Cache warm-up: meetup failed")
            try:  # printable /trip sheet (item 529): built ahead from the same meetup rows
                with app.test_request_context("/trip", headers={"X-Warm": "1"}):
                    _trip_rows_cached()
            except Exception:
                logging.exception("Cache warm-up: trip sheet failed")
            try:  # Telex List: built ahead and saved, so the first open after a restart is instant
                _page_save("telex", "/telex", _telex_render)
            except Exception:
                logging.exception("Cache warm-up: telex failed")
            try:  # "What it's learned" page: built ahead too (it was ~100 s cold)
                with app.test_request_context("/learning", headers={"X-Warm": "1"}):
                    _learn_html = _learning_render()
                _html_ttl_cache["learning"] = (time.time(), _learn_html, WARM_HTML_TTL)
            except Exception:
                logging.exception("Cache warm-up: learning page failed")
            try:  # Outboard and Fresh header pages: their lists built ahead, so a click never builds them
                from scrapers import outboard as _OB
                _hcfg = load_config_raw()
                with app.test_request_context("/outboard", headers={"X-Warm": "1"}):
                    _cached_find("outboard", _OB.find, _hcfg, ttl=240)
                    _cached_find("outboard_fresh", _OB.fresh_all, _hcfg, ttl=240)
                with app.test_request_context("/fresh", headers={"X-Warm": "1"}):
                    _cached_find("fresh_unlisted", _fresh_unlisted, _hcfg, ttl=240)
                from scrapers import hunt_board as _HB
                with app.test_request_context("/hunt", headers={"X-Warm": "1"}):  # /hunt list built ahead (544)
                    _cached_find("hunt_board", lambda c: _HB.fresh_rows(c), _hcfg)
                # The decorated lanes too (569): the first open used to build them while the page waited.
                # Refresh in the background copy only once it is stale, so this costs nothing most passes.
                try:  # the 'may be sold' per-source scan (~2.5 s) read ahead as well
                    from scrapers import maybe_sold as _MS
                    _MS._scan()
                except Exception:
                    logging.exception("Cache warm-up: maybe-sold map failed")
                _ent = _hunt_page_cache.get("hunt_page")
                if not _ent or time.time() - _ent[0] >= HUNT_PAGE_TTL:
                    with app.test_request_context("/hunt", headers={"X-Warm": "1"}):
                        _hv = _hunt_build(_hcfg)
                    _hunt_page_cache["hunt_page"] = (time.time(), _hv)
            except Exception:
                logging.exception("Cache warm-up: outboard / fresh failed")
            time.sleep(2)  # let page requests have the interpreter between big steps
            try:
                from scrapers import market_pulse as _MP
                _MP.pulse(load_config_raw())
            except Exception:
                logging.exception('Cache warm-up: market pulse failed')
            # The Mics page's other panels each scan the listings table when their cache is
            # cold (price targets ~10 s, history / best month seconds each).
            try:
                from scrapers import best_month as _BM, flips as _FL, price_history as _PH, price_targets as _PT
                _wcfg = load_config_raw()
                for _fn in (_PT.status, _PH.history, _BM.best_months, _FL.find):
                    _fn(_wcfg)
                from scrapers import star_sold_tracker as _SST
                _SST.tracker()
            except Exception:
                logging.exception("Cache warm-up: Mics panels failed")
            from scrapers import clone_makers as _CM, mislabeled as _ML, motivated as _MOT, quiet_auctions as _QA
            from scrapers import maker_auctions as _MAU
            from scrapers import lot_hunter as _LH, fixer_upper as _FU, mod_finder as _MF, parts_radar as _PR, local_deals as _LD, wanted_ads as _WA
            _cfg = load_config_raw()
            try:
                from scrapers import relisted_cheaper as _RC
                _RC.refresh()  # the "Relisted cheaper" card tag
            except Exception:
                logging.exception("Cache warm-up: relisted cheaper failed")
            try:
                from scrapers import hold_tracker as _HT
                _HT.stats()  # the Mics page's Hold-value card (own 30-min cache)
            except Exception:
                logging.exception("Cache warm-up: hold tracker failed")
            for _n, _f in (("mislabeled", _ML.find), ("quiet", _QA.find), ("motivated", _MOT.find), ("clones", _CM.find), ("maker_auctions", _MAU.find), ("your_makers", __import__("scrapers.your_makers", fromlist=["find"]).find), ("local", _LD.find), ("lots", _LH.find), ("wanted_ads", _WA.find), ("fixers", _FU.find), ("mods", _MF.find), ("parts_radar", _PR.find)):
                try:
                    _cached_find(_n, _f, _cfg, ttl=240)
                except Exception:
                    logging.exception("Cache warm-up: %s failed", _n)
                time.sleep(1)
            try:
                from scrapers import shopping_list as _SL
                _SL.build()  # the /shopping page's 10-minute cache (and its bundle offers)
            except Exception:
                logging.exception("Cache warm-up: shopping list failed")
            try:
                from scrapers import deal_calibration as _DC
                _DC.report((_savings_data()[1] or {}).get("items") or [])  # the Saved page's Deal calibration card
            except Exception:
                logging.exception("Cache warm-up: deal calibration failed")
            try:
                from scrapers import price_windows as _PW
                _cached_find("windows", _PW.find, _cfg, ttl=1500)  # reads ~75 days of ads: its own slower refresh
            except Exception:
                logging.exception("Cache warm-up: windows failed")
            try:
                from scrapers import starred_arrivals as _SA
                _SA.arrivals(lambda items: _sf(items, 'feed'))  # /starred-new's slow cold indexes, built ahead
            except Exception:
                logging.exception('Cache warm-up: starred arrivals failed')
            _starred_new_prewarm()  # fills /starred-new's page cache (own try/except inside)
            _older_ads()  # the Offers page's older-ads list (its own 30-minute cache)
            # The Dashboard's default view, ready before anyone asks. Every third pass: it's the
            # costliest step here, and the page already serves its last copy while it rebuilds.
            if passes % 3 == 1:
                with app.test_request_context("/dashboard", headers={"X-Warm": "1"}):
                    if _index_cache["key"] is None and _index_cache["data"] is not None:
                        # Showing the saved copy from before the restart: rebuild for real now.
                        data = _build_index_listings(load_config_raw())
                        _index_cache.update(key=(b"", _last_change_marker()), at=time.time(), data=data)
                        _snapshot_save("index", data)
                    else:
                        _index_listings(load_config_raw())
            _mismatched_count(load_config_raw().get("keywords") or [])
            _deals_prewarm()
            _verify_top_listings()
        except Exception:
            logging.exception("Cache warm-up failed")
        try:  # the front page again, now that every panel is warm (~0.1 s): its saved copy otherwise
            # ages out during the long pass + 5-minute sleep, and the next open pays the ~2 s build
            _page_save("mics", "/mics", _mics_render)
        except Exception:
            logging.exception("Cache warm-up: front page refresh failed")
        try:  # Home too: the early build above ran while its strips were still cold; this one is quick
            _page_save("home", "/", _home_page)
        except Exception:
            logging.exception("Cache warm-up: Home refresh failed")
        _load_live_search_status()  # clears a search left 'running' by a crash or restart
        time.sleep(240)


def _startup_stagger(steps, gap: float = 5.0, wait: float = None) -> threading.Thread:
    """Runs the start-up warm-up steps one at a time on one thread (they used to start
    together and slowed Home and Mics for minutes). Waits until Home and Mics have their
    first fresh build (or the start-up window ends), then runs each step with a small gap.
    A failing step is logged and the next one still runs."""
    def run():
        end = _started_at + (PAGE_SNAPSHOT_WINDOW if wait is None else wait)
        for key in ("home", "mics"):
            _page_warm[key].wait(max(0.0, end - time.time()))
        for step in steps:
            time.sleep(gap)
            try:
                step()
            except Exception:
                logging.exception("start-up warm-up step failed")
    t = threading.Thread(target=run, name="startup-stagger", daemon=True)
    t.start()
    return t


def _singleflight_builders():
    """Page builders keep a 30-minute cache but not a lock, so a cold cache
    (every restart) let every open page rebuild at once and stall the site.
    Wrap them so concurrent callers queue behind one build, then hit its cache."""
    import functools
    import importlib
    targets = (("best_month", "best_months"), ("price_history", "history"),
               ("market_pulse", "pulse"), ("flips", "find"), ("price_targets", "status"), ("price_targets", "hits"),
               ("wait_signal", "signals"), ("seller_watch", "watched"), ("offer_log", "summary"),
               ("hold_tracker", "stats"))
    for mod_name, fn_name in targets:
        try:
            mod = importlib.import_module(f"scrapers.{mod_name}")
            fn = getattr(mod, fn_name, None)
            if fn is None or getattr(fn, "_singleflight", False):
                continue
            lock = threading.RLock()

            def make(fn=fn, lock=lock):
                @functools.wraps(fn)
                def wrapper(*a, **k):
                    with lock:
                        return fn(*a, **k)
                wrapper._singleflight = True
                return wrapper
            setattr(mod, fn_name, make())
        except Exception:
            logging.exception("single-flight wrap failed for %s.%s", mod_name, fn_name)


_singleflight_builders()


if __name__ == "__main__":
    from scrapers import logfile as _logfile
    _logfile.setup("dashboard")
    stall_watch.start()
    threading.Thread(target=_keep_caches_warm, name="cache-warm", daemon=True).start()
    threading.Thread(target=_favorites_watch, name="favorites-watch", daemon=True).start()
    try:  # drive-or-ship and price-trend indexes: same idea, one after the other, off the page thread
        def _warm_show_indexes():
            from scrapers import drive_or_ship as _ds_boot, price_trend as _pt_boot
            for _m in (_ds_boot, _pt_boot):
                try:
                    _m._refresh_blocking()
                except Exception:
                    logging.exception("show-time index pre-warm failed")
        def _warm_more_indexes():  # sold-for note, Reverb last-sold map, sale stats (model keys)
            import importlib
            for _name in ("scrapers.sold_for_note:_load_blocking", "scrapers.sold_nearby:_load_blocking",
                          "scrapers.last_sold:_map_blocking", "scrapers.brand_fit:brand_scores_blocking",
                          "scrapers.sold_low:sold_map_blocking", "scrapers.clone_floor:_load_floors_blocking",
                          "scrapers.pricey_comeback:_load_blocking",
                          "scrapers.star_snapshot:backfill_blocking",
                          "scrapers.learning:sale_stats"):
                try:
                    _mod, _fn = _name.split(":")
                    getattr(importlib.import_module(_mod), _fn)()
                except Exception:
                    logging.exception("card-note index pre-warm failed")
            _cut_warm_start()  # price history for the "Cut N times" tag
            _seller_counts_refresh_start()
        from scrapers import seen_cheaper as _sc_boot
        # Item 503: one at a time, after Home and Mics are built (not all at once at start)
        _startup_stagger([_sc_boot._load_blocking, _deals_boot_build, _warm_show_indexes, _warm_more_indexes])
    except Exception:
        logging.exception("show-time index pre-warm failed to start")
    # A live search's progress lives only in this process's background
    # thread — if the container restarts mid-search (a rebuild, a crash),
    # the thread is gone but the status file was last written mid-run, so
    # it'd otherwise say "running" forever with no thread left to finish it
    # and no way for the polling JS to ever see it complete. Reset that on
    # startup so a restart always leaves the UI in a recoverable state.
    stale = _load_live_search_status()
    if stale.get("state") == "running":
        _write_live_search_status({
            "state": "failed",
            "query": stale.get("query"),
            "reason": "Dashboard restarted before this search finished — try again.",
        })

    # Every other background search: a "running" left over from before the
    # restart can't still be running.
    for path in (TELEX_STATUS_PATH, LOWEST_STATUS_PATH, FBPOSTS_STATUS_PATH, MANUAL_SCRAPE_STATUS_PATH):
        try:
            st = json.loads(path.read_text())
            if st.get("state") == "running":
                path.write_text(json.dumps({"state": "failed", "query": st.get("query"),
                                            "reason": "Gear Scout restarted before this finished — run it again."}))
        except Exception:
            pass

    stale_scrape = _load_manual_scrape_status()
    if stale_scrape.get("state") == "running":
        _write_manual_scrape_status({
            "state": "failed",
            "reason": "Dashboard restarted before this scrape finished — try again.",
        })

    # threaded=True: the /vnc-ws route holds a long-lived connection open for
    # the whole login session, which would otherwise block every other
    # request (including the status-polling JS) on Flask's single-threaded
    # dev server.
    app.run(host="0.0.0.0", port=8420, threaded=True)
