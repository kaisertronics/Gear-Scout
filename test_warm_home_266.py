"""Item 266: the background warm-up's Home/Mic Focus build is reused for 330 s, not 90 s."""
import time
import dashboard as d

calls = []


def render():
    calls.append(1)
    return "built"


d._html_ttl_cache.clear()
# warm-seeded copy, 200 s old: still reused
d._html_ttl_cache["mics"] = (time.time() - 200, "warm", d.WARM_HTML_TTL)
assert d._ttl_html("mics", render) == "warm" and not calls
# a normal 90 s entry of the same age is rebuilt
d._html_ttl_cache["mics"] = (time.time() - 200, "old")
assert d._ttl_html("mics", render) == "built" and len(calls) == 1
# warm-seeded copy past its window is rebuilt
d._html_ttl_cache["mics"] = (time.time() - 400, "warm", d.WARM_HTML_TTL)
assert d._ttl_html("mics", render) == "built" and len(calls) == 2
print("ok")
