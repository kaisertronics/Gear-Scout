from scrapers.enrich import model_key, model_query

K = "universal-audio:"

# Apollo Solo: Thunderbolt and USB are different products (and prices).
assert model_key("Universal Audio Apollo Solo Heritage Edition Thunderbolt 3 Audio Interface") == K + "apollo-solo-tb"
assert model_key("Universal Audio Apollo Solo USB Heritage Edition") == K + "apollo-solo-usb"
assert model_key("Universal Audio APLSU-HE Apollo Solo USB Heritage Edition Interface") == K + "apollo-solo-usb"
assert model_key("UA Apollo Solo Heritage Edition Thunderbolt 3 Audio Interface") == K + "apollo-solo-tb"
assert model_key("Universal Audio Apollo Solo") == K + "apollo-solo"

# Apollo Twin: generations stay apart, and the Solo/Duo/Quad core is part of the key.
assert model_key("Universal Audio Apollo Twin MkII Duo Thunderbolt Audio Interface") == K + "apollo-twin-mk2-duo"
assert model_key("Universal Audio Apollo Twin MK2 Solo Core") == K + "apollo-twin-mk2-solo"
assert model_key("UAD Apollo Twin MKII Quad Core Thunderbolt") == K + "apollo-twin-mk2-quad"
assert model_key("Universal Audio Apollo Twin Gen 1 Duo") == K + "apollo-twin-mk1-duo"
assert model_key("Universal Audio Apollo Twin Duo Thunderbolt Audio Interface") == K + "apollo-twin-duo"
assert model_key("Universal Audio Apollo Twin USB Duo Heritage Edition (Windows)") == K + "apollo-twin-usb"
assert model_key("Universal Audio Apollo Twin") == K + "apollo-twin"

# Twin X: Thunderbolt vs USB, Gen 1 vs Gen 2, Duo vs Quad.
assert model_key("Universal Audio Apollo Twin X Duo Thunderbolt 3 Audio Interface") == K + "apollo-twinx-duo-tb"
assert model_key("Universal Audio Apollo Twin X Duo USB Heritage Edition") == K + "apollo-twinx-duo-usb"
assert model_key("Universal Audio Apollo Twin X Duo Gen 2 Thunderbolt") == K + "apollo-twinx-gen2-duo-tb"
assert model_key("Apollo Twin X QUAD Gen 2 Studio+") == K + "apollo-twinx-gen2-quad"
assert model_key("Universal Audio Apollo Twin X Quad Thunderbolt 3") == K + "apollo-twinx-quad-tb"
assert model_key("Apollo twin x Audio interface [ Mac ]") == K + "apollo-twinx"
assert model_key("Universal Audio Apollo Twin X Duo") != model_key("Universal Audio Apollo Twin MkII Duo")
assert model_key("Universal Audio Apollo Twin X Duo") != model_key("Universal Audio Apollo Solo")

# Rack Apollos.
assert model_key("Universal Audio Apollo 8 QUAD Thunderbolt 2 Audio Interface") == K + "apollo-8-quad"
assert model_key("Universal Audio Apollo 8 DUO Thunderbolt Audio Interface") == K + "apollo-8-duo"
assert model_key("Universal Audio Apollo 8 MKII Quad") == K + "apollo-8-mk2-quad"
assert model_key("Universal Audio Apollo 8p Quad") == K + "apollo-8p"
assert model_key("Universal Audio Apollo 16 Thunderbolt 2 Interface") == K + "apollo-16"
assert model_key("Universal Audio Apollo 16 MkII Quad Thunderbolt 2") == K + "apollo-16-mk2"
assert model_key("Universal Audio Apollo Quad Firewire - Silver") == K + "apollo-quad"
assert model_key("Universal Audio Apollo Arrow Thunderbolt 3 Audio Interface") == K + "apollo-arrow"

# x-series keys are unchanged from before (x4, x6, x8, x8p, x16).
assert model_key("Apollo x8p Thunderbolt 3 Audio Interface 2020 - Present - Gray") == K + "x8p"
assert model_key("Apollo X4 Heritage Edition Thunderbolt 3") == K + "x4"
assert model_key("Apollo x6 thunderbolt bolt 3 audio interface") == K + "x6"
assert model_key("Apollo x16 Heritage Edition Rackmount") == K + "x16"
assert model_key("Universal Audio Apollo 8X interface") == K + "x8"

# Volt: model, generation and Max are separate.
assert model_key("Universal Audio Volt 1 USB-C Audio Interface") == K + "volt1"
assert model_key("Universal Audio Volt 2 USB Audio Interface") == K + "volt2"
assert model_key("UAD VOLT II AUDIO INTERFACE") == K + "volt2"
assert model_key("Universal Audio Volt 2 Gen 2 USB Audio Interface") == K + "volt2gen2"
assert model_key("Universal Audio Volt 2 Max 10x4 USB Audio Interface") == K + "volt2max"
assert model_key("Universal Audio Volt 276 USB-C Audio Interface") == K + "volt276"
assert model_key("Universal Audio Volt 2 76 USB Audio Interface") == K + "volt276"
assert model_key("Universal Audio Volt 476P USB Audio Interface") == K + "volt476p"
assert model_key("Universal Audio Volt 4 USB-C Audio Interface") == K + "volt4"
assert model_key("Universal Audio Volt 4P Max 12-in/6-out") == K + "volt4pmax"
assert model_key("Universal Audio Volt 1/76 Interface (USED)") == K + "volt176"

# UAD-2 Satellite: core and connection.
assert model_key("Universal Audio UAD-2 Satellite OCTO Core Thunderbolt 3 DSP Accelerator") == K + "satellite-octo-tb"
assert model_key("Universal Audio UAD-2 Satellite Octo USB 3 for Windows") == K + "satellite-octo-usb"
assert model_key("Universal Audio UAD-2 Satellite QUAD Core Firewire DSP Accelerator") == K + "satellite-quad-fw"
assert model_key("Universal Audio UAD-2 Satellite Duo Firewire") == K + "satellite-duo-fw"

# Things that must NOT be read as Universal Audio interfaces.
assert model_key("Sontronics Apollo 2 Stereo Ribbon Microphone") is None
assert model_key("1973 Apollo Soyuz Test Project medallion") is None
assert model_key("12 Volt Portable Air Compressor") is None
assert model_key("Universal Audio Volt Condenser Microphone") is None
assert model_key("Universal Audio Apollo Twin Decksaver Polycarbonate Cover") is None
assert model_key("Universal Audio Apollo X Series Power Supply") is None
assert model_key("UAD - Universal Audio Plugins (for: Apollo, Arrow, Satelite, Solo)") is None
assert model_key("Samson Satellite USB/iOS Broadcast Podcast Microphone") is None
assert model_key("Focusrite Scarlett Solo & VOLT 2 Audio Interface") != K + "volt2"
assert model_key("FOR PARTS Universal Audio Apollo Twin DUO MKII Thunderbolt 2 Audio Interface") == K + "apollo-twin-mk2-duo"

# Other gear keeps its keys.
assert model_key("Neumann U87 Ai microphone") == "neumann:u87ai"
assert model_key("Sennheiser 421 microphone") == "sennheiser:421"
assert model_key("Universal Audio 1176 Limiting Amplifier") == K + "1176"
assert model_key("Universal Audio LA-2A Teletronix") is not None

# Search words (used to look the model up on Reverb / eBay).
assert model_query("Universal Audio Apollo Twin X Duo Gen 2 Thunderbolt") == "Universal Audio Apollo Twin X Gen 2 Duo Thunderbolt"
assert model_query("UA Volt 2 Max USB interface") == "Universal Audio Volt 2 Max"
print("ok")
