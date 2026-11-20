import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone

sys.path.insert(0, "/tmp/gs")
from scrapers import store, ad_edit

store.DB_PATH = Path(tempfile.mkdtemp()) / "t.db"
store._schema_ready = False


def L(gid, title, price):
    return SimpleNamespace(global_id=gid, source_name="Reverb", title=title, url="http://x/" + gid, price=price,
                           image_url=None, description="", posted_at=datetime.now(timezone.utc))


for gid in ("a", "b", "c"):
    store.mark_seen(L(gid, "Neve 1073 preamp", "$1,000"))
with store._conn() as conn:
    conn.execute("UPDATE seen SET favorite = 1")
    conn.commit()

store.mark_seen(L("a", "Neve 1073 preamp", "$900"))      # price changed
store.mark_seen(L("b", "Neve 1073 PREAMP!", "$1,000"))   # same title apart from case/punctuation
store.mark_seen(L("c", "Neve 1073 preamp rack", "$1,000"))  # title changed

with store._conn() as conn:
    conn.row_factory = __import__("sqlite3").Row
    rows = {r["global_id"]: dict(r) for r in conn.execute("SELECT * FROM seen")}

ad_edit._load_map(force=True)
na, nb, nc = (ad_edit.edit_note(rows[g]) for g in "abc")
print(na, "|", nb, "|", nc)
assert na == "Edited: was $1,000", na
assert nb is None, nb
assert nc == "Edited: title changed", nc
unstarred = dict(rows["a"], favorite=0)
assert ad_edit.edit_note(unstarred) is None
print("OK")
