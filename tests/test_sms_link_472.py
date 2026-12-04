import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.sms_link import extract_phone, sms_href, default_body

assert extract_phone("call 555-123-4567 now") == "5551234567"
assert extract_phone("Text (555) 123-4567") == "5551234567"
assert extract_phone("555.123.4567 Bob") == "5551234567"
assert extract_phone("reach me 5551234567") == "5551234567"
assert extract_phone("+1 555 123 4567") == "5551234567"
assert extract_phone("1-555-123-4567") == "5551234567"
assert extract_phone("Asking $1,500 or best offer, 2019 model") is None
assert extract_phone("Neumann U87 $2500") is None
assert extract_phone("serial 1234567890123") is None
assert extract_phone("ref #12345678") is None
assert extract_phone("") is None and extract_phone(None) is None

h = sms_href("5551234567", "Hi, is the U87 still available? Would you take $900?")
assert h.startswith("sms:+15551234567?&body=")
assert " " not in h and "%20" in h and "%3F" in h and "%24900" in h
assert sms_href("15551234567", "x") == "sms:+15551234567?&body=x"
assert default_body("U87", 900) == "Hi, is the U87 still available? Would you take $900?"
assert default_body("U87") == "Hi, is the U87 still available?"
print("ok")
