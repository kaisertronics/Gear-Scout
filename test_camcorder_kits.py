import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.enrich import is_accessory_only

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


for t in ("Sony XLR-K2M Adapter Kit with Shotgun Microphone and Soft Case", "Sony XLR-K1M XLR Adapter Kit",
          "Sony XLR-K3M Adapter Kit", "Camcorder Shotgun Microphone Kit"):
    check("accessory: " + t, is_accessory_only(t))
for t in ("Sony C-800G Tube Microphone", "Neumann U87 Ai Microphone", "Rode NT1 Condenser Microphone",
          "Sennheiser MKH 416 Shotgun Microphone"):
    check("not accessory: " + t, not is_accessory_only(t))

print("fails", fails)
sys.exit(1 if fails else 0)
