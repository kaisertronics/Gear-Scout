"""Ribbon note: real ribbon mics keep it, non-ribbon gear that merely mentions
ribbon mics does not (item 152). Run: python test_ribbon_false_hits.py"""
import sys
from scrapers.ribbon_note import ribbon_note

KEEP = [
    ("Royer R-121 Ribbon Microphone", ""),
    ("Royer R-121", "Great used mic"),
    ("AEA R84 ribbon mic", "ribbon is fine"),
    ("Coles 4038 pair", ""),
    ("RCA 44A 1940s", "Legendary vintage ribbon Microphone. In good working order."),
    ("Aiwa VM-15 1960s", "Serviced by Pitman's Professional Ribbon Mic shop (XLR terminal added and new ribbon)."),
    ("Peluso R 14 Ribbon Microphone", ""),
    ("Silvia Classics SC-55 2010 - Black", "The SILVIA Classics SC-55 Ribbon Microphone AKA TELEFUNKEN RC-5"),
    ("Shure 508", "Shure 508 Ribbon Microphone. Rare ribbon version of the Shure zeppelin."),
]
DROP = [
    ("Mojave Audio MA-200", "Three mics: Mojave Audio MA-200 AEA Ribbon Mics R-84 Stager SR-2N."),
    ("Mojave Audio MA-200 Tube Condenser Mic", ""),
    ("Cloud Microphones Cloudlifter CL-1 Mic Activator", "Adds gain to dynamic and ribbon mics like the SM7B."),
    ("Manley Labs SLAM Stereo Limiter and Microphone Preamp", "for soft singers using low output ribbon mics."),
    ("Maag Audio PREQ4 500 Series Mic Pre / EQ Module", "lovely with ribbon microphones."),
    ("Harrison 32Cpre+ - 500 module", "+20 to +70 dB gain for many types, including ribbon microphones"),
    ("Grace Design m108 8-Channel Microphone Preamp", "ribbon mic friendly, ribbon mic ok"),
    ("Studio gear", "Royer R121 ribbon mic (mint condition): $1200"),
    ("JZ Microphones V11 Microphone", "creamy sound of a vintage ribbon microphone with the detail of a condenser"),
    ("Selling a brand new Warm Audio WA-87jr Microphone", "hopes of getting a ribbon mic."),
    ("Shure 300 1950s - Red White and Blue", "microphone box for thinner type mics such as model 300, 315 and 330 ribbon mics."),
    ("Rare vintage cable for Bang & Olufsen B&O BM3 1950s", "for the ribbon microphone"),
    ("RCA 77-D microphone base c 1940 - Chrome original", "base for the ribbon microphone"),
    ("Altec WE 639A/B Microphone Reproduction Yoke - Custom Made", "for ribbon microphone"),
]

bad = 0
for t, d in KEEP:
    if not ribbon_note(t, d):
        bad += 1
        print("SHOULD KEEP NOTE:", t)
for t, d in DROP:
    n = ribbon_note(t, d)
    if n:
        bad += 1
        print("SHOULD HAVE NO NOTE:", t, "->", n)
print("FAIL" if bad else "ok: ribbon false hits", bad)
sys.exit(1 if bad else 0)
