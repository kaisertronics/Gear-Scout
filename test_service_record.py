import sys
sys.path.insert(0, ".")
from scrapers.service_record import service_record as sr

tagged = [
    ("Neve 1073 preamp, fully recapped", "Sounds great", "Recapped"),
    ("Vintage Pultec EQP-1A", "New tubes installed last month, works perfectly.", "New tubes"),
    ("Teletronix LA-2A", "Serviced and calibrated, ready to go.", "Serviced"),
    ("Neumann U47 style mic", "Refurbished by Mike at Tube Works. Great shape.", "Serviced"),
    ("Telefunken ELA M 251", "Tech-checked in 2024.", "Serviced"),
]
untagged = [
    ("Neve 1073 preamp", "Works well. Original caps."),
    ("LA-2A", "Needs service, hum on one channel."),
    ("LA-2A", "Not serviced in years."),
    ("Pultec", "Never serviced, all original."),
    ("Pultec", "Needs recap."),
    ("Neve 33609", "Sold as is, unserviced."),
    ("Mic", "Serviced, sold as-is"),
    ("Mic", None),
]

bad = 0
for t, d, want in tagged:
    got = sr(t, d)
    if got != want:
        bad += 1
        print("FAIL tagged", t, d, got)
for t, d in untagged:
    got = sr(t, d)
    if got is not None:
        bad += 1
        print("FAIL untagged", t, d, got)
print("service_record: %s" % ("OK" if not bad else "%d FAILED" % bad))
sys.exit(1 if bad else 0)
