from scrapers.enrich import model_key, model_query

# Antelope ---------------------------------------------------------------
A = "antelope:"
assert model_key("Antelope Audio Zen Q Synergy Core USB") == A + "zen-q-synergy-usb"
assert model_key("Antelope Audio Zen Tour Synergy Core") == A + "zen-tour-synergy"
assert model_key("Antelope Zen Studio+ Thunderbolt") == A + "zen-studio-plus-tb"
assert model_key("Antelope Audio Zen Go Synergy Core Thunderbolt/USB") == A + "zen-go-synergy"
assert model_key("Antelope Orion 32") == A + "orion-32"
assert model_key("Antelope Audio Orion 32 HD Gen 3 Interface") == A + "orion-32-hd-gen3"
assert model_key("Antelope Orion32+ Gen 3") == A + "orion-32-plus-gen3"
assert model_key("Antelope Audio Orion Studio Synergy Core") == A + "orion-studio-synergy"
assert model_key("Antelope Orion Studio Rev. 2") == A + "orion-studio-rev2"
assert model_key("Antelope Audio Discrete 4 Pro Synergy Core") == A + "discrete-4-pro-synergy"
assert model_key("Antelope Discrete 8 Pro Synergy Core Thunderbolt") == A + "discrete-8-pro-synergy"
assert model_key("Antelope Audio Goliath HD") == A + "goliath-hd"
assert model_key("Antelope Goliath") == A + "goliath"
assert model_key("Antelope Galaxy 32 Synergy Core") == A + "galaxy-32-synergy"
assert model_key("Antelope Audio Pure2") == A + "pure2"
assert model_key("Antelope Orion 32") != model_key("Antelope Orion32+ Gen 3")
assert model_key("Antelope Goliath") != model_key("Antelope Audio Goliath HD")
assert model_query("Antelope Audio Orion 32 HD Gen 3 Interface") == "Antelope Audio Orion 32 HD Gen 3"

# RME --------------------------------------------------------------------
R = "rme:"
assert model_key("RME Fireface UCX") == R + "fireface-ucx"
assert model_key("RME Fireface UCX II Audio Interface") == R + "fireface-ucx2"
assert model_key("RME UCX 2") == R + "fireface-ucx2"
assert model_key("RME Fireface UFX") == R + "fireface-ufx"
assert model_key("RME Fireface UFX II") == R + "fireface-ufx2"
assert model_key("RME Fireface UFX+") == R + "fireface-ufxplus"
assert model_key("RME Fireface 802") == R + "fireface-802"
assert model_key("RME Fireface 802 FS") == R + "fireface-802-fs"
assert model_key("RME Fireface 400 FireWire") == R + "fireface-400"
assert model_key("RME Fireface 800") == R + "fireface-800"
assert model_key("RME Babyface") == R + "babyface"
assert model_key("RME Babyface FS") == R + "babyface-fs"
assert model_key("RME Babyface Pro") == R + "babyface-pro"
assert model_key("RME Babyface Pro FS") == R + "babyface-pro-fs"
assert model_key("RME Digiface USB") == R + "digiface-usb"
assert model_key("RME Digiface AVB") == R + "digiface-avb"
assert model_key("RME MADI-FX") == R + "madi-fx"
assert model_key("RME ADI-2 DAC") == R + "adi2-dac"
assert model_key("RME ADI-2 DAC FS") == R + "adi2-dac-fs"
assert model_key("RME ADI-2 Pro FS") == R + "adi2-pro-fs"
assert model_key("RME ADI-2 Pro FS R Black Edition") == R + "adi2-pro-fsr-black"
assert model_key("RME ADI-2/4 Pro SE") == R + "adi2-4-pro-se"
assert model_key("RME Fireface UCX") != model_key("RME Fireface UCX II")
assert model_key("RME Babyface Pro") != model_key("RME Babyface Pro FS")
assert model_key("RME Fireface 802") != model_key("RME Fireface 802 FS")
assert model_query("RME Fireface UCX II Audio Interface") == "RME Fireface UCX II"

# Apogee -----------------------------------------------------------------
P = "apogee:"
assert model_key("Apogee Duet 2 USB audio interface") == P + "duet-2"
assert model_key("Apogee Duet 3") == P + "duet-3"
assert model_key("Apogee Duet FireWire") == P + "duet-fw"
assert model_key("Apogee Duet for iPad and Mac") == P + "duet"
assert model_key("Apogee Quartet") == P + "quartet"
assert model_key("Apogee ONE for Mac and iOS") == P + "one"
assert model_key("Apogee Symphony I/O Mk II 8x8 Thunderbolt") == P + "symphony-io-mk2-8x8-tb"
assert model_key("Apogee Symphony I/O 16x16") == P + "symphony-io-16x16"
assert model_key("Apogee Ensemble Thunderbolt") == P + "ensemble-tb"
assert model_key("Apogee Ensemble FireWire") == P + "ensemble-fw"
assert model_key("Apogee Element 88") == P + "element-88"
assert model_key("Apogee Element 46") == P + "element-46"
assert model_key("Apogee Rosetta 800") == P + "rosetta-800"
assert model_key("Apogee Rosetta 200 Mk2") == P + "rosetta-200-mk2"
assert model_key("Apogee Big Ben clock") == P + "big-ben"
assert model_key("Apogee Duet 2") != model_key("Apogee Duet 3")
assert model_key("Apogee Ensemble Thunderbolt") != model_key("Apogee Ensemble FireWire")

# Dangerous Music --------------------------------------------------------
D = "dangerous-music:"
assert model_key("Dangerous Music 2-Bus") == D + "2bus"
assert model_key("Dangerous Music 2-Bus LT") == D + "2bus-lt"
assert model_key("Dangerous 2-Bus+") == D + "2bus-plus"
assert model_key("Dangerous Music D-Box") == D + "dbox"
assert model_key("Dangerous Music D-Box+") == D + "dbox-plus"
assert model_key("Dangerous Music Monitor ST") == D + "monitor-st"
assert model_key("Dangerous Music Monitor SR") == D + "monitor-sr"
assert model_key("Dangerous Music Monitor ST-R") == D + "monitor-st-r"
assert model_key("Dangerous Music Convert-AD") == D + "convert-ad"
assert model_key("Dangerous Music Convert-DA") == D + "convert-da"
assert model_key("Dangerous Music Convert-AD+") == D + "convert-ad-plus"
assert model_key("Dangerous Music Compressor") == D + "compressor"
assert model_key("Dangerous Music Liaison") == D + "liaison"
assert model_key("Dangerous Music BAX EQ") == D + "bax-eq"
assert model_key("Dangerous Music 2-Bus") != model_key("Dangerous Music 2-Bus LT")
assert model_key("Dangerous Music D-Box") != model_key("Dangerous Music D-Box+")

# Black Lion Audio -------------------------------------------------------
B = "black-lion:"
assert model_key("Black Lion Audio Revolution 2x2") == B + "revolution-2x2"
assert model_key("Black Lion Audio Auteur") == B + "auteur"
assert model_key("Black Lion Audio Auteur Mk2") == B + "auteur-mk2"
assert model_key("Black Lion Audio Bluey") == B + "bluey"
assert model_key("Black Lion Audio Seventeen") == B + "seventeen"
assert model_key("Black Lion Audio B173 Quad") == B + "b173-quad"
assert model_key("Black Lion Audio Modded Apogee Duet 2") == B + "mod-apogee-duet-2"
assert model_key("Apogee Duet 2 Black Lion Audio Mod") == B + "mod-apogee-duet-2"
assert model_key("Black Lion Audio Modded RME Fireface UCX") == B + "mod-rme-fireface-ucx"
# A modded interface is not the stock one.
assert model_key("Black Lion Audio Modded Apogee Duet 2") != model_key("Apogee Duet 2")
assert model_key("Black Lion Audio Auteur") != model_key("Black Lion Audio Auteur Mk2")

# Rupert Neve Designs ----------------------------------------------------
N = "rupert-neve:"
assert model_key("Rupert Neve Designs 5059 Satellite Summing Mixer") == N + "5059"
assert model_key("Rupert Neve Designs 5060 Centerpiece") == N + "5060"
assert model_key("Rupert Neve Designs Portico 5033 EQ") == N + "portico-5033"
assert model_key("Rupert Neve Designs Portico 5042") == N + "portico-5042"
assert model_key("Rupert Neve Designs Portico 5088") == N + "portico-5088"
assert model_key("Neve Portico 5045 Primary Source Enhancer") == N + "portico-5045"
assert model_key("Rupert Neve Designs Portico II Master Buss Processor") == N + "portico-ii-master-buss"
assert model_key("Rupert Neve Designs Portico II Mic Pre") == N + "portico-ii-mic-pre"
assert model_key("Rupert Neve Designs Shelford Channel") == N + "shelford-channel"
assert model_key("Rupert Neve Designs 542 Tape Emulator 500 series") == N + "542-tape"
assert model_key("Rupert Neve Designs RMP-D8") == N + "rmp-d8"
assert model_key("Rupert Neve Designs Orion") == N + "orion"
assert model_key("Rupert Neve Designs Master Buss Transformer") == N + "master-buss-transformer"
# Same word, different brand: Antelope's Orion is not Rupert Neve's.
assert model_key("Antelope Orion 32") != model_key("Rupert Neve Designs Orion")

# Accessories are ignored (they fall back to the old generic reader).
for t in ("Apogee Duet case", "RME Fireface UCX carrying bag"):
    assert not (model_key(t) or "").startswith((P, R)), t

# Regression: gear that was already handled must keep exactly the same key
# (these were produced by the committed version before this change).
BASELINE = [
    ('Neumann U87 Ai', 'neumann:u87ai'),
    ('Neumann U 87 Ai Studio Microphone', 'neumann:u87ai'),
    ('Universal Audio 1176LN Limiting Amplifier', 'universal-audio:1176ln'),
    ('Universal Audio Apollo Twin X Duo Thunderbolt 3', 'universal-audio:apollo-twinx-duo-tb'),
    ('Universal Audio Apollo Solo USB Heritage Edition', 'universal-audio:apollo-solo-usb'),
    ('UAD Apollo x8p', 'universal-audio:x8p'),
    ('Teletronix LA-2A Leveling Amplifier', 'universal-audio:la2a'),
    ('Warm Audio WA-47 Tube Microphone', 'warm-audio:wa47'),
    ('Warm Audio WA-47jr', 'warm-audio:wa47jr'),
    ('Focusrite Scarlett 2i2 3rd Gen', 'focusrite:scarlett-2i2-gen3'),
    ('Focusrite Clarett+ 4Pre', 'focusrite:clarett-plus-4pre'),
    ('Focusrite ISA 428 MkII', 'focusrite:isa428ii'),
    ('Neve 1073 DPA', 'neve:1073'),
    ('Neve 1073 preamp 500 series', 'neve:1073|500'),
    ('Shure SM57', 'shure:sm57'),
    ('Shure SM7B', 'shure:sm7b'),
    ('Sennheiser MD 421 II', 'sennheiser:md421ii'),
    ('AKG C414 XLS', 'akg:c414xls'),
    ('AKG C414 XLII matched pair', 'akg:c414xlii'),
    ('API 512c Mic Preamp', 'api:512c'),
    ('API 2500 Stereo Compressor', 'api:2500'),
    ('SSL XLogic G Series Bus Compressor', None),
    ('Avalon VT-737SP', 'avalon:737'),
    ('Manley Massive Passive', None),
    ('Chandler Limited TG2 Preamp', 'chandler:tg2'),
    ('Tascam Portastudio 414', 'tascam:portastudio414'),
    ('Presonus Studio 2|4 USB interface', None),
    ('MOTU 828 mk3 hybrid', 'motu:828iii'),
    ('MOTU UltraLite-mk4', None),
    ('Lynx Aurora(n) 16', None),
    ('Universal Audio Apollo Twin MkII Duo', 'universal-audio:apollo-twin-mk2-duo'),
    ('Grace Design m101', 'grace:m101'),
    ('Burl B2 Bomber ADC', 'burl:b2'),
    ('Benchmark DAC3 HGC', 'benchmark:dac3'),
    ('Millennia HV-3C', 'millennia:hv3c'),
    ('Crane Song HEDD 192', 'crane-song:hedd192'),
    ('Pultec EQP-1A', 'pultec:eqp1a'),
    ('Empirical Labs Distressor EL8', 'empirical-labs:el8'),
    ('Daking Mic Pre IV', None),
    ('Great River MP-2NV', 'great-river:mp2nv'),
    ('Stam Audio SA-1073 Neve clone', None),
    ('Warm Audio WA-2A', 'warm-audio:wa2a'),
    ('Cable for Neumann U87', 'cable:u87'),
    ('Hard case for Focusrite Scarlett 2i2', 'hard:2i2'),
    ('Behringer UMC202HD interface', 'behringer:umc202hd'),
    ('Mackie 1604-VLZ Pro', 'mackie:1604'),
    ('Yamaha NS-10M', 'yamaha:ns10m'),
    ('Genelec 8040A', 'genelec:8040a'),
    ('Dynaudio BM15A', 'dynaudio:bm15a'),
    ('Eventide H3000', 'eventide:h3000'),
    ('Lexicon 480L', 'lexicon:480l'),
    ('Fender Stratocaster', None),
]
for title, expected in BASELINE:
    assert model_key(title) == expected, (title, model_key(title), expected)

print("interface values: all good")
