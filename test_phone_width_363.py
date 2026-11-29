import json
import os
import tempfile
from scrapers import phone_width_check as h

ok = '<html><head><meta name="viewport" content="width=device-width"></head><body style="max-width:900px"><div style="width:300px;color:red"></div></body></html>'
r = h.check_html(ok)
assert r == {"viewport": True, "wide": []}, r

bad = '<html><body><div style="min-width: 620px"></div><td style=\'width:450px\'></td><p style="max-width:800px;line-height:1"></p></body></html>'
r = h.check_html(bad)
assert r["viewport"] is False and r["wide"] == ["min-width:620px", "width:450px"], r
assert h.check_html(None) == {"viewport": False, "wide": []}
assert h.check_html('<div style="width:400px">')["wide"] == []

class Fake:
    def __init__(self, code, body):
        self.status_code, self.body = code, body
    def get_data(self, as_text=False):
        return self.body

class FakeClient:
    def session_transaction(self):
        class C(dict):
            def __enter__(s): return s
            def __exit__(s, *a): return False
        return C()
    def get(self, p, headers=None):
        assert headers.get("X-GearScout-Test") == "1"
        if p == "/mics": return Fake(200, bad)
        if p == "/local": return Fake(404, "")
        return Fake(200, ok)

rows = {x["page"]: x for x in h.scan(["/", "/mics", "/local", "/health"], client=FakeClient())}
assert "/health" not in rows
assert rows["/"]["flag"] is False and rows["/mics"]["flag"] is True and rows["/local"]["flag"] is False
assert rows["/local"]["status"] == 404

d = tempfile.mkdtemp()
p = os.path.join(d, "c.json")
calls = []
def sc():
    calls.append(1)
    return [{"page": "/", "flag": False}]
assert h.report(path=p, scanner=sc) == [{"page": "/", "flag": False}]
assert h.report(path=p, scanner=sc) == [{"page": "/", "flag": False}] and len(calls) == 1  # cached
json.dump({"at": 0, "rows": []}, open(p, "w"))
h.report(path=p, scanner=sc)
assert len(calls) == 2  # old cache refreshed
assert "/health" not in h.PAGES
print("PASS")
