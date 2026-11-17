from scrapers.addon_part import addon_part

TRUE_TITLES = [
    "sE Electronics SE8 Cardioid Capsule",
    "Neumann KM 100 capsule only",
    "Neumann KM 100 Capsule Only",
    "Yamaha MY16-AE optional card",
    "Dante card",
    "Neutrik NC3FXX connector",
]
FALSE_TITLES = [
    "Neumann KM 184 with capsule",
    "Neumann KM 184 w/ capsule",
    "Neumann KM 184 w/capsule",
    "Neumann KM 184 includes capsule",
    "Peluso capsule swap",
    "Neumann U87 mic with extra capsule",
    "sE Electronics SE8",
    "Yamaha CL5 with Dante card installed",
    "Behringer X32 mixer with XLR connector",
    "",
    None,
]

for t in TRUE_TITLES:
    assert addon_part(t) is True, t
for t in FALSE_TITLES:
    assert addon_part(t) is False, t
print("OK")
