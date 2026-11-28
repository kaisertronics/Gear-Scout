"""Strip change watch: once a day, remember how many ads each Home strip had
and its first 10 titles, so /health can warn when a strip suddenly empties.
Stored data only; sends nothing. Never raises."""
import json
import os
from datetime import date

DEFAULT_PATH = "/data/strip_watch.json"
KEEP_DAYS = 7


def _strips(ctx):
    out = {}
    for key, val in (ctx or {}).items():
        if not isinstance(val, list) or not val:
            continue
        if key.endswith("_stacks"):
            n = 0
            titles = []
            for st in val:
                rows = st.get("rows") if isinstance(st, dict) else None
                if isinstance(rows, list):
                    n += len(rows)
                    titles += [str(r.get("title", "")) for r in rows if isinstance(r, dict)]
            out[key] = {"count": n, "titles": titles[:10]}
        elif all(isinstance(x, dict) for x in val) and any("title" in x for x in val):
            out[key] = {"count": len(val), "titles": [str(x.get("title", "")) for x in val[:10]]}
    return out


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def snapshot(ctx, path=DEFAULT_PATH, today=None):
    try:
        day = str(today or date.today().isoformat())
        data = _load(path)
        cur = data.get(day) if isinstance(data.get(day), dict) else {}
        for name, s in _strips(ctx).items():
            old = cur.get(name) or {}
            mx = max(int(old.get("max", 0) or 0), s["count"])
            keep_titles = s["titles"] if (s["count"] >= int(old.get("max", 0) or 0) or not old) else old.get("titles", s["titles"])
            cur[name] = {"count": s["count"], "max": mx, "titles": keep_titles}
        data[day] = cur
        for d in sorted(data)[:-KEEP_DAYS]:
            data.pop(d, None)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except Exception:
        pass


def drops(path=DEFAULT_PATH, threshold=0.7, min_prev=5):
    try:
        data = _load(path)
        days = sorted(d for d in data if isinstance(data[d], dict))
        if len(days) < 2:
            return []
        now_d, prev_d = data[days[-1]], data[days[-2]]
        out = []
        for name, p in prev_d.items():
            prev = int((p or {}).get("max", (p or {}).get("count", 0)) or 0)
            if prev < min_prev:
                continue
            now = int(((now_d.get(name) or {}).get("count", 0)) or 0)
            lost = (prev - now) / prev
            if lost >= threshold:
                out.append({"strip": name, "prev": prev, "now": now, "lost_pct": round(lost * 100)})
        return sorted(out, key=lambda x: -x["lost_pct"])
    except Exception:
        return []
