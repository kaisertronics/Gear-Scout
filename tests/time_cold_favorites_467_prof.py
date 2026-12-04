"""Like time_cold_favorites_467.py, but prints where the page thread is every 3 s (sampling)."""
import collections
import sys
import threading
import time
import traceback
sys.path.insert(0, "/tmp/gs")
import dashboard

main_id = threading.get_ident()
seen = collections.Counter()
stop = False


def sampler():
    while not stop:
        time.sleep(1.0)
        fr = sys._current_frames().get(main_id)
        if fr:
            st = [f"{f.name}@{f.filename.split('/')[-1]}:{f.lineno}" for f in traceback.extract_stack(fr)[-6:]]
            seen[" > ".join(st[-4:])] += 1


threading.Thread(target=sampler, daemon=True).start()
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
t = time.time()
r = c.get("/favorites", headers={"X-GearScout-Test": "1"})
print("cold /favorites", r.status_code, round(time.time() - t, 2), "s")
stop = True
for k, v in seen.most_common(12):
    print(v, "s", k)
