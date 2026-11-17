"""Render / and /mics with the Flask test client and print the status codes."""
import dashboard

app = dashboard.app
client = app.test_client()
with client.session_transaction() as s:
    s["authenticated"] = True
for path in ("/", "/mics"):
    r = client.get(path, headers={"X-GearScout-Test": "1"})
    body = r.get_data(as_text=True)
    print(path, r.status_code, "tag shown:", "Mixed lot or no model named" in body)
