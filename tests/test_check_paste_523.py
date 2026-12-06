import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dashboard

c = dashboard.app.test_client()
H = {"X-GearScout-Test": "1"}
with c.session_transaction() as s:
    s["authenticated"] = True

# the empty form
r = c.get("/check", headers=H)
assert r.status_code == 200 and b"Check it" in r.data, r.status_code

# a normal ad
r = c.post("/check", headers=H, data={"title": "Neumann U87 Ai", "price": "$1,800", "description": "Works great, local pickup."})
assert r.status_code == 200 and b"Used value" in r.data and b"Suggested offer" in r.data

# a scammy ad: flags show up, offer still built
res = dashboard._check_paste("Neve 1073 brand new", "900", "Pay by Zelle, text me at a@b.com. 3 available")
assert res["flags"], res
assert res["offer"] and res["offer"]["amount"] > 0, res

# no price: no offer, no crash; junk price too
assert dashboard._check_paste("Neumann U87 Ai", "", "")["offer"] is None
assert dashboard._check_paste("Neumann U87 Ai", "abc", "")["offer"] is None
assert dashboard._check_paste("", "100", "")["used"] is None

# the page escapes what was pasted
r = c.post("/check", headers=H, data={"title": "<script>x</script>", "price": "10"})
assert r.status_code == 200 and b"<script>x</script>" not in r.data
# copy button (item 526): present with the verdict, absent on the empty form
r = c.post("/check", headers=H, data={"title": "Neumann U87 Ai", "price": "1800"})
assert b'id="copy-verdict"' in r.data and b"Suggested offer: $" in r.data
assert b'id="copy-verdict"' not in c.get("/check", headers=H).data
r = c.post("/check", headers=H, data={"title": "Zzzz Unknown Thing", "price": ""})
assert r.status_code == 200 and b'id="copy-verdict"' in r.data
print("ok")
