"""Mobile layout guard: every page keeps the phone viewport tag, has no big
fixed-pixel widths in inline styles, and the stylesheet keeps its phone rules
(swipeable menu, 16px inputs, no sideways page scroll).

Run: python test_mobile_layout.py   (inside the container, or anywhere the app imports)
"""
import re
import sys

import dashboard

PAGES = ["/", "/mics", "/deals", "/steals", "/outboard", "/telex", "/wanted", "/lowest", "/starred-new",
         "/favorites", "/second-chance", "/shopping", "/health", "/search?q=neve", "/sources", "/settings",
         "/offers", "/overseas", "/sellers", "/flips", "/saved", "/sweetwater", "/fb-posts", "/ask",
         "/learning", "/whats-new", "/meetup", "/login"]
H = {"X-GearScout-Test": "1"}
fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print("FAIL", msg)


c = dashboard.app.test_client()
for path in PAGES:
    r = c.get(path, headers=H)
    if r.status_code in (301, 302, 404):
        print("skip", path, r.status_code)
        continue
    html = r.get_data(as_text=True)
    check(r.status_code == 200, f"{path} status {r.status_code}")
    check('name="viewport" content="width=device-width, initial-scale=1"' in html, f"{path} viewport meta")
    check("user-scalable=no" not in html and "maximum-scale" not in html, f"{path} blocks pinch zoom")
    for style in re.findall(r'style="([^"]*)"', html):
        for prop, val in re.findall(r'(?<![-\w])(width|min-width)\s*:\s*(\d+)px', style):
            if int(val) > 360:
                check(False, f"{path} inline {prop}:{val}px is wider than a phone: {style[:80]}")
    print("ok  ", path, len(html))

css = open("static/style.css").read()
check("@media (max-width: 640px)" in css, "phone media query present")
check(re.search(r"input, select, textarea \{ font-size: 16px", css), "inputs 16px on phones (iOS zoom)")
check(re.search(r"\.topbar nav \{[^}]*flex-wrap: nowrap[^}]*overflow-x: auto", css, re.S), "menu is a swipeable strip")
check("env(safe-area-inset" in css, "safe-area insets used")
base = open("templates/base.html").read()
check("viewport-fit" not in base or "cover" in base, "viewport-fit sane")
print("FAILED" if fails else "ALL OK", len(fails))
sys.exit(1 if fails else 0)
