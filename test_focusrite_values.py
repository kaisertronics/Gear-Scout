from scrapers.enrich import model_key, model_query

K = "focusrite:"

# Scarlett: size + generation.
assert model_key("Focusrite Scarlett 2i2 3rd Gen USB Audio Interface") == K + "scarlett-2i2-gen3"
assert model_key("Focusrite Scarlett 2i2 (4th Gen)") == K + "scarlett-2i2-gen4"
assert model_key("Focusrite Scarlett 2i2 2nd Gen") == K + "scarlett-2i2-gen2"
assert model_key("Focusrite Scarlett 2i2 1st Gen") == K + "scarlett-2i2-gen1"
assert model_key("Focusrite Scarlett 2i2 Gen 3 USB Interface") == K + "scarlett-2i2-gen3"
assert model_key("Focusrite Scarlett Solo Gen 2") == K + "scarlett-solo-gen2"
assert model_key("Focusrite Scarlett 18i20 Gen 3") == K + "scarlett-18i20-gen3"
assert model_key("Focusrite Scarlett 18i8 2nd Generation") == K + "scarlett-18i8-gen2"
assert model_key("Focusrite Scarlett 4i4 3rd Gen") == K + "scarlett-4i4-gen3"
assert model_key("Focusrite Scarlett 6i6 USB Audio Interface") == K + "scarlett-6i6"
assert model_key("Focusrite Scarlett 8i6 Gen II") == K + "scarlett-8i6-gen2"
assert model_key("Focusrite Scarlett 16i16 4th Gen") == K + "scarlett-16i16-gen4"
assert model_key("Focusrite Scarlett 2i4 Interface") == K + "scarlett-2i4"
# No generation -> an ungenerationed key.
assert model_key("Focusrite Scarlett 2i2") == K + "scarlett-2i2"
assert model_key("Scarlett 2i2 USB interface") == K + "scarlett-2i2"
# Generations and sizes stay apart.
assert model_key("Focusrite Scarlett 2i2 3rd Gen") != model_key("Focusrite Scarlett 2i2 4th Gen")
assert model_key("Focusrite Scarlett 2i2 3rd Gen") != model_key("Focusrite Scarlett 2i2")
assert model_key("Focusrite Scarlett 2i2 3rd Gen") != model_key("Focusrite Scarlett 4i4 3rd Gen")
assert model_query("Focusrite Scarlett 2i2 3rd Gen USB") == "Focusrite Scarlett 2i2 3rd Gen"

# Saffire.
assert model_key("Focusrite Saffire Pro 40 Firewire Interface") == K + "saffire-pro40"
assert model_key("Focusrite Saffire PRO 24 DSP") == K + "saffire-pro24dsp"
assert model_key("Focusrite Saffire Pro 24") == K + "saffire-pro24"
assert model_key("Focusrite Saffire Pro 14") == K + "saffire-pro14"
assert model_key("Focusrite Saffire 6 USB") == K + "saffire-6usb"
assert model_key("Focusrite Saffire LE Firewire") == K + "saffire-le"

# Clarett: model + connection.
assert model_key("Focusrite Clarett 8Pre USB Audio Interface") == K + "clarett-8pre-usb"
assert model_key("Focusrite Clarett 8Pre Thunderbolt") == K + "clarett-8pre-tb"
assert model_key("Focusrite Clarett 2Pre USB") == K + "clarett-2pre-usb"
assert model_key("Focusrite Clarett+ 4Pre") == K + "clarett-plus-4pre"
assert model_key("Focusrite Clarett 4Pre USB") != model_key("Focusrite Clarett+ 4Pre")
assert model_key("Focusrite Clarett 8Pre USB") != model_key("Focusrite Clarett 8Pre Thunderbolt")

# RedNet.
assert model_key("Focusrite RedNet 1 8-channel A/D D/A") == K + "rednet-1"
assert model_key("Focusrite RedNet 3 Dante interface") == K + "rednet-3"
assert model_key("Focusrite RedNet MP8R 8 channel mic pre") == K + "rednet-mp8r"
assert model_key("Focusrite RedNet A16R MkII") == K + "rednet-a16r-mk2"
assert model_key("Focusrite RedNet D16R") == K + "rednet-d16r"
assert model_key("Focusrite RedNet HD32R") == K + "rednet-hd32r"

# Accessories / junk are ignored.
assert model_key("Hard case for Focusrite Scarlett 2i2") is None or not model_key("Hard case for Focusrite Scarlett 2i2").startswith("focusrite:scarlett")
assert not (model_key("Carrying bag for Scarlett 18i20 interface") or "").startswith(K + "scarlett")
assert not (model_key("Scarlett 2i2 USB cable") or "").startswith(K + "scarlett")

# Other brands unchanged.
assert model_key("Universal Audio Apollo Solo USB Heritage Edition") == "universal-audio:apollo-solo-usb"
assert model_key("Neumann U87 Ai") == "neumann:u87ai"
assert not (model_key("PreSonus Studio 2|4 USB interface") or "").startswith(K)
assert not (model_key("Behringer UMC202HD interface") or "").startswith(K)
print("focusrite values: all good")
