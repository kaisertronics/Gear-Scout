"""Item 603: known-fake check by model.

Run: python3 tests/test_known_fakes_603.py   (or in the container from /tmp/gs)
"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.known_fakes import copies_common_note  # noqa: E402

HITS = ["Neumann U87 Ai", "neumann u 87", "U87ai mic", "Neumann TLM103", "tlm 103 condenser",
        "Shure SM7B", "shure sm7b vocal mic", "Universal Audio 1176LN", "1176 compressor clone",
        "Telefunken ELA M 251", "Telefunken U47 style tube mic", "Neumann U-87"]
MISSES = ["Shure SM57", "SM58 mic", "Neumann U67", "Neumann TLM 49", "Hotel 11760 box", "SM7BX thing",
          "Focusrite Scarlett", "U47 tube mic (no brand)", "", None, "Neumann U8700"]

for t in HITS:
    n = copies_common_note(t)
    assert n and n.startswith("Copies are common: ask for a serial-plate photo"), t
for t in MISSES:
    assert copies_common_note(t) is None, t
print("ok")
