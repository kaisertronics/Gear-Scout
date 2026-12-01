import re
import dashboard
c = dashboard.app.test_client()
for path in ("/deals", "/"):
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    print(path, r.status_code, len(r.data))
    html = r.get_data(as_text=True)
    bad = 0
    for card in re.split(r'<div class="listing', html)[1:]:
        m = re.search(r"real price \$[\d,]+, (\d+)% (under|over) used value", card)
        b = re.search(r"<strong>(-?\d+)% under</strong>", card)
        if m and b:
            real = int(m.group(1)) * (1 if m.group(2) == "under" else -1)
            if int(b.group(1)) - real > 2:
                bad += 1
                print("MISMATCH", b.group(1), real)
    print("mismatches", bad)
