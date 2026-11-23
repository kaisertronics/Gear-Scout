import time
import dashboard as d

calls = []
d._starred_new_rebuild = lambda: (calls.append(1), d._starred_new_cache.update(at=time.time(), ctx={"x": 1}), True)[2]

# cold: builds
d._starred_new_cache.update(at=0.0, ctx=None)
assert d._starred_new_prewarm() is True and len(calls) == 1
# fresh: skips
assert d._starred_new_prewarm() is False and len(calls) == 1
# stale: builds
d._starred_new_cache["at"] = time.time() - d.STARRED_NEW_TTL - 1
assert d._starred_new_prewarm() is True and len(calls) == 2
# errors are swallowed
def boom():
    raise RuntimeError("x")
d._starred_new_rebuild = boom
d._starred_new_cache.update(at=0.0, ctx=None)
assert d._starred_new_prewarm() is False

print("OK")
