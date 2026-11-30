from scrapers.odd_gear import drop_odd_gear

bad = [
    "Behringer Europower PMP 3000 Mixing Board",
    "Behringer PMP4000 powered mixer",
    "Behringer Europower EPA900 Amplifier",
    "Peavey XR 600G PA head",
    "Powered Mixer 8 channel",
    "Karaoke PA system with speakers",
    "Yamaha PA speaker pair",
]
good = [
    "Soundcraft EPM12 12 channel mixer",
    "Yamaha 01V digital mixing console",
    "Mackie 1604 VLZ Pro mixer",
    "SSL SiX desktop mixer",
    "API 1608 console",
    "Shure SCM262 mixer",
]
for t in bad:
    l = {"title": t}
    assert l not in drop_odd_gear([l], wanted=lambda x: True), t
    assert drop_odd_gear([dict(l, favorite=1)], wanted=lambda x: True), t
for t in good:
    l = {"title": t}
    assert l in drop_odd_gear([l], wanted=lambda x: True), t
print("ok")
