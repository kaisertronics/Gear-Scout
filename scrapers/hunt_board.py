"""U87 and Distressor hunt board (build item 542).

One page of the cheapest FRESH, still-for-sale Neumann U87s and Distressors against the owner's
budget (docs/owner_purchases.md: 2 x U87 at about $1,000 each; Distressor single <= $1,300,
pair <= $2,400). Show-time only: reads the listings table, sends nothing, changes no settings.

`select` is a pure function over rows (no database, no clock) so it can be tested. `fresh_rows`
loads candidate rows and applies scrapers/freshness.py exactly as every other page does.
"""
import re
import sqlite3
from datetime import datetime, timedelta, timezone

U87_SINGLE = 1000
U87_PAIR = 2000
DIST_SINGLE = 1300
DIST_PAIR = 2400
LA2A_SINGLE = 1400       # budget line, display only
LA2A_PAIR = 2800
C1176_SINGLE = 1000      # budget line, display only
C1176_PAIR = 2000
EQP_SINGLE = 1200        # budget line, display only
EQP_PAIR = 2400
CONSOLE_LINE = 3200      # budget line for consoles with labor, display only
API500_SINGLE = 1000     # budget line for a 500-series module or chassis, display only (no sheet price)
API500_PAIR = 2000
MIN_PRICE = 150       # below this it's a part, case or mix-up, not the real thing
MAX_PRICE = 6000         # far past any budget; not worth showing

_U87 = re.compile(r"\bu[\s-]?87(?:\s?-?ai|\s?-?a\b|i\b)?", re.I)
_DIST = re.compile(r"\bdistressors?\b", re.I)
_LA2A = re.compile(r"\bla[\s-]?2a\b", re.I)
_LA2A_NOT = re.compile(r"\b(?:style|type|clone|inspired|replica|plug-?ins?|emulation|software|manual|"
                       r"knobs?|power supply|tubes?|wa-?2a|stam\w*)\b|\brack ?ears?\b|\bplug", re.I)
_C1176 = re.compile(r"(?<![\d$,.])1176(?!\d)", re.I)
_EQP = re.compile(r"\beqp[\s-]?1a\b", re.I)
_C1176_NOT = re.compile(r"\b(?:style|type|clone|inspired|replica|plug-?ins?|emulation|software|manual|"
                        r"knobs?|power supply)\b|\bplug", re.I)
_EQP_NOT = re.compile(_C1176_NOT.pattern + r"|\bpultec\s+(?:plug|emulation|software)", re.I)
# Build item 549: big consoles (SSL, Neve, API, Trident) whose ad text offers labor.
_CON_BRAND = re.compile(r"\bssl\b|solid state logic|\bneve\b|\bapi\b|\btrident\b", re.I)
_CON_FORM = re.compile(r"\bconsoles?\b|\bdesk\b|mixing board|recording board|tracking board|series 80|"
                       r"\b(?:8068|8048|8078|5088|8026|1604|1608|2448|3232)\b|\bsl ?[49]\d{3}\b|\baws ?9\d\d\b|"
                       r"\bduality\b|\bvision\b|\blegacy\b", re.I)
_CON_NOT = re.compile(r"\b(?:mackie|behringer|yamaha|soundcraft|allen ?(?:&|and)? ?heath|presonus|tascam|"
                      r"summing|rack(?:mount)?|lunchbox|preamps?|channel strips?|modules?|1073|500 ?series|"
                      r"six|nucleus|uf8|x-desk|plug-?ins?|software|manual|poster)\b|\b500\b", re.I)
# Build item 552: API / CAPI 500-series modules and 500 chassis (lunchbox, rack, frame).
_API_BRAND = re.compile(r"\bc?api\b|\bautomated processes\b", re.I)
_API_MODEL = re.compile(r"\b(?:512\s?[abc]?|550\s?[ab]?|560|535|525|312|313|vp[\s-]?(?:25|26|28|30)|"
                        r"lunch\s?box|500[\s-]?series|500\s?(?:rack|chassis|frame|module))\b", re.I)
_CHASSIS = re.compile(r"\b500[\s-]?(?:series\s+)?(?:lunch\s?box|chassis|rack|frame|enclosure)\b|"
                      r"\blunch\s?box(?:es)?\b.{0,30}\b500\b|\b500[\s-]?series\b.{0,30}\b(?:lunch\s?box|chassis|rack|frame)\b|"
                      r"\b(?:lunch\s?box|chassis|rack|frame)\b.{0,12}\b500[\s-]?series\b", re.I)
_API500_NOT = re.compile(r"\b(?:cables?|cases?|bags?|gig ?bags?|knobs?|caps?|parts?|screws?|faceplates?|"
                         r"blank|panels?|ears?|brackets?|manual|plug-?ins?|software|emulation|clone|style|type|"
                         r"inspired|replica|power ?supply|psu|cards?|ribbon|rails?|for parts|repair)\b|"
                         r"\bwant(?:ed)?\b|\bwtb\b", re.I)
_API500_OTHER = re.compile(r"\b(?:behringer|presonus|mackie|yamaha|dbx 5\d\d|sennheiser|shure|mxl|akg)\b", re.I)


def is_api500(title) -> bool:
    """API / CAPI 500-series module or any 500 chassis. Cables, cases, knobs, parts and clones are out."""
    t = title or ""
    if _API500_NOT.search(t) or _API500_OTHER.search(t):
        return False
    if _CHASSIS.search(t):
        return True
    return bool(_API_BRAND.search(t) and _API_MODEL.search(t))


# Sony C-56 / C-38 / C-37 (C-37A, C-37P, C-38B) condenser mics. No budget line, cheapest and spread only.
_SONY_BRAND = re.compile(r"\bsony\b", re.I)
_SONY_MODEL = re.compile(r"\bc[\s-]?(?:56|38[ab]?|37[abp]?)\b", re.I)
_SONYC_NOT = re.compile(r"\b(?:shock ?mounts?|mounts?|cases?|bags?|cables?|cords?|clips?|holders?|stands?|"
                        r"windscreens?|pop ?filters?|covers?|adapters?|power ?supply|psu|parts?|repair|"
                        r"manual|plug-?ins?|software|emulation|clone|style|type|inspired|replica|"
                        r"cartridges?|batter(?:y|ies)|headphones?|camcorder|walkman|radio|tv|"
                        r"for parts|not working|broken)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_sonyc(title) -> bool:
    """Sony C-56, C-38 or C-37 (A/P/B) microphone. Mounts, cases, cables, parts and clones are out."""
    t = title or ""
    if _SONYC_NOT.search(t):
        return False
    return bool(_SONY_BRAND.search(t) and _SONY_MODEL.search(t))


# Build item 559: Universal Audio Apollo Twin X and Apollo x8p interfaces. No budget line, cheapest and spread only.
_APOLLO_BRAND = re.compile(r"\bapollo\b", re.I)
_APOLLO_MODEL = re.compile(r"\btwin[\s-]?x\b|\bx[\s-]?8[\s-]?p\b", re.I)
_APOLLO_NOT = re.compile(r"\b(?:cables?|cords?|cases?|bags?|covers?|stands?|racks?|rack ?(?:ears?|mount|kit)|"
                         r"ears?|brackets?|rails?|panels?|power ?supply|power ?supplies|psu|adapters?|"
                         r"chargers?|thunderbolt cable|plug-?ins?|software|manual|parts?|repair|"
                         r"clone|style|inspired|replica|for parts|not working|broken)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_apollo(title) -> bool:
    """Apollo Twin X or Apollo x8p interface. Cables, cases, rack parts, power supplies and parts are out."""
    t = title or ""
    if _APOLLO_NOT.search(t):
        return False
    return bool(_APOLLO_BRAND.search(t) and _APOLLO_MODEL.search(t))


# Build item 561: Universal Audio 610 / 2-610 / LA-610 / 610-B (Teletronix-made) tube preamps.
# LA-2A / LA-3A stay in the la2a lane (checked first). No budget line, cheapest and spread only.
_UA610_BRAND = re.compile(r"\buniversal\W+audio\b|\bua\b|\bteletronix\b", re.I)
_UA610_MODEL = re.compile(r"(?<![\d$,.])610(?![\d.,]\d)", re.I)
_UA610_SURE = re.compile(r"\bla[\s-]?610\b|\b2[\s-]?610\b", re.I)
_UA610_NOT = re.compile(r"\b(?:cables?|cords?|cases?|bags?|covers?|tubes only|tubes? (?:set|kit)|replacement tubes?|new tubes|knobs?|manuals?|plug-?ins?|software|"
                        r"emulations?|uad|power ?supply|psu|rack ?ears?|parts?|repair|clones?|replicas?|"
                        r"style|type|inspired|for parts|not working|broken|la[\s-]?[23]a)\b|\bwant(?:ed)?\b|\bwtb\b|\bplug", re.I)


def is_ua610(title) -> bool:
    """UA 610, 2-610, LA-610 or 610-B preamp. Needs a UA / Teletronix name with 610, or LA-610 / 2-610."""
    t = title or ""
    if _UA610_NOT.search(t):
        return False
    return bool(_UA610_SURE.search(t) or (_UA610_BRAND.search(t) and _UA610_MODEL.search(t)))


# Build items 563 and 564: Ward Beck modules / consoles, and AudioScape / Golden Age gear.
# No budget line, cheapest and spread only. Neve / SSL / API consoles and Golden Age Pre-73 stay in their own lanes.
_WARDBECK_YES = re.compile(r"\bward[\s-]?beck\b", re.I)
_AUDIOSCAPE_YES = re.compile(r"\baudio[\s-]?scape\b|\bgolden[\s-]?age\b", re.I)
_BRAND_NOT = re.compile(r"\b(?:cables?|cords?|cases?|bags?|covers?|manuals?|plug-?ins?|software|emulations?|uad|"
                        r"knobs?|rack ?ears?|parts?|repair|clones?|replicas?|for parts|not working|broken)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_wardbeck(title) -> bool:
    """Ward Beck module, preamp, EQ or console. Accessories, parts and wanted ads are out."""
    t = title or ""
    return bool(_WARDBECK_YES.search(t) and not _BRAND_NOT.search(t))


# Build item 579: pro reel-to-reel tape machines (Studer, Ampex, Otari). No budget line, cheapest and spread only.
# Blank tape, empty reels, heads, belts, boards and other parts are out. Needs a maker name AND a real model.
_TAPE_STUDER = re.compile(r"\bstuder\b(?=.*(?<![\w$,.])(?:a[\s-]?(?:62|80|800|807|810|812|820)|b[\s-]?(?:62|67)|c[\s-]?37|j[\s-]?37)(?![\w.,]\d))", re.I | re.S)
_TAPE_AMPEX = re.compile(r"\bampex\b(?=.*(?<![\w$,.])(?:atr[\s-]?(?:100|102|124|700)|mm[\s-]?(?:1000|1100|1200)|ag[\s-]?(?:350|351|440)|"
                         r"350|351|440|300)(?![\w.,]\d))", re.I | re.S)
_TAPE_OTARI = re.compile(r"\botari\b(?=.*(?<![\w$,.])(?:mx[\s-]?(?:5050|55|70|80)|mtr[\s-]?(?:10|12|15|20|90|100))(?![\w.,]\d))", re.I | re.S)
_TAPE_NOT = re.compile(r"\b(?:blank|sealed|unopened|empty|tapes? only|reels? only|head ?(?:assembly|assemblies|blocks?|stacks?)|"
                       r"heads? only|replacement heads?|belts?|pinch ?rollers?|capstans?|motors?|circuit boards?|pcbs?|"
                       r"hubs?|adapters?|cables?|cords?|manuals?|knobs?|plug-?ins?|software|emulations?|"
                       r"clones?|replicas?|parts?|repair|for parts|not working|broken|modules?|bias)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)
# "Ampex 350/351" is also the name of a tube mic preamp (and Warm Audio's "Ampex 351" style WA-MPX): a title about
# a preamp / microphone that never says it is a recorder, deck or reel-to-reel is not a tape machine.
_TAPE_PREAMP = re.compile(r"\b(?:pre-?amps?|pre-?amplifiers?|peamp|mic pre|microphones?|warm audio)\b", re.I)
_TAPE_MACHINE_WORD = re.compile(r"\b(?:reel[\s-]?to[\s-]?reel|tape (?:machine|recorder|deck)|recorder|transport|deck)\b", re.I)


def is_tape_machine(title) -> bool:
    """Studer, Ampex or Otari reel-to-reel machine (A80, A800, A810, A820, B67, J37, ATR-102, MM-1200, 350/351/440, MX-5050, MTR-90 ...)."""
    t = title or ""
    if _TAPE_NOT.search(t):
        return False
    if _TAPE_PREAMP.search(t) and not _TAPE_MACHINE_WORD.search(t):
        return False
    return bool(_TAPE_STUDER.search(t) or _TAPE_AMPEX.search(t) or _TAPE_OTARI.search(t))


# Build item 608: Phase-2 mic hunt. Studio-list microphones: Sony C-56, Peluso 14, Vanguard V12, Advent,
# GAP (Great American Audio) ribbon, Neumann U47 FET. No budget line, cheapest and spread only.
# Needs a maker AND a model. Cases, cables, shock mounts, capsules only, parts, wanted ads, clones and plug-ins are out.
# A Sony C-56 is claimed by the Sony C-56 / C-38 / C-37 lane first (kind_of order), so it is never listed twice.
_P2_PATTERNS = (
    re.compile(r"\bsony\b(?=.*(?<![\w$,.])c[\s-]?56(?![\w.,]\d)\b)", re.I | re.S),
    re.compile(r"\bpeluso\b(?=.*(?<![\w$,.])14(?![\w.,]\d)\b)", re.I | re.S),
    re.compile(r"\bvanguard\b(?=.*(?<![\w$,.])v[\s-]?12(?![\w.,]\d)\b)", re.I | re.S),
    re.compile(r"\badvent\b(?=.*\b(?:microphone|mic)\b)", re.I | re.S),
    re.compile(r"\b(?:great american (?:audio|sound|recording)|gap)\b(?=.*\bribbon\b)", re.I | re.S),
    re.compile(r"\bneumann\b(?=.*(?<![\w$,.])u[\s-]?47[\s-]?fet\b)", re.I | re.S),
)
# Peluso 22 47 / 2247 are other mics: a Peluso ad that names them is not the Peluso 14.
_P2_PELUSO_OTHER = re.compile(r"\b22[\s-]?47\b|\b2247\b|\b22\s?251\b|\bp[\s-]?12\b|\bem[\s-]?172\b|\bem[\s-]?47\b", re.I)
_P2_NOT = re.compile(
    r"\b(?:(?:cases?|cables?|cords?|shock ?mounts?|mounts?|clips?|bags?|covers?|power ?supply|psu|stands?)\s+(?:only|for)|"
    r"(?:only|just)\s+(?:the\s+)?(?:cases?|cables?|cords?|shock ?mounts?|mounts?|clips?|power ?supply|capsules?)|"
    r"capsules?\s+(?:only|for)|replacement\s+capsules?|"
    r"empty\s+(?:flight\s+)?cases?|flight\s+cases?|"
    r"parts?|repair|for parts|not working|broken|manuals?|"
    r"clones?|replicas?|replicates?|inspired|style|type|like(?!\s+new)|copy|k47|tlm|"
    r"plug-?ins?|software|emulations?|uad|waves|softube|arturia|"
    r"head ?amp|dsp|mixer|speakers?|monitors?|toys?|calendar)\b|-style\b|\bwant(?:ed)?\b|\bwtb\b|\biso\b", re.I)


def is_phase2_mic(title) -> bool:
    """Sony C-56, Peluso 14, Vanguard V12, Advent mic, GAP ribbon mic or Neumann U47 FET. A maker AND a model
    are required. Accessories, capsules only, parts, wanted ads, clones and plug-ins are out."""
    t = title or ""
    if _P2_NOT.search(t):
        return False
    if _P2_PELUSO_OTHER.search(t) and re.search(r"\bpeluso\b", t, re.I):
        return False
    return any(p.search(t) for p in _P2_PATTERNS)


# Build item 582: outboard equalizers (Pultec, API 550A/550B, Neve 1081/1084/1066/1073 EQ, Lang PEQ).
# No budget line, cheapest and spread only. Lanes checked earlier (EQP-1A, API 500, Neve 1073) keep their own ads.
_EQ_PULTEC = re.compile(r"\bpultec\b|\b(?:meq[\s-]?5|eqp[\s-]?1[ar]3?|hlf[\s-]?\d+|eqh[\s-]?2|eqm[\s-]?1|mav[\s-]?4)\b", re.I)
_EQ_API = re.compile(r"\bapi\b(?=.*(?<![\w$,.])550[\s-]?[ab]?(?![\w.,]\d)\b)", re.I | re.S)
_EQ_NEVE = re.compile(r"\bneve\b(?=.*(?:(?<![\w$,.])(?:1081|1084|1066|31102)(?![\w.,]\d)|(?<![\w$,.])1073\W+(?:\w+\W+){0,3}?(?:eq|equali[sz]er)\b))", re.I | re.S)
_EQ_LANG = re.compile(r"\blang\b(?=.*\b(?:peq[\s-]?[12]|eq|equali[sz]er)\b)", re.I | re.S)
_EQ_NOT = re.compile(r"\b(?:clones?|replicas?|inspired|style|type|like|copy|behringer|warm audio|golden ?age|"
                     r"plug-?ins?|software|emulations?|uad|waves|softube|arturia|"
                     r"cases?|flight ?cases?|bags?|cables?|cords?|knobs?|caps?|parts?|repair|manuals?|"
                     r"rack ?ears?|ears?|brackets?|panels?|faceplates?|power ?supply|psu|transformers?|"
                     r"tubes? only|replacement tubes?|set of tubes|12a[xu]7|12au7|"
                     r"consoles?|desks?|mixers?|mixing|"
                     # ads that only borrow the Pultec name: compressors ("ssl / Pultec"), old line amps, DIY kits, 500-series copies
                     r"compressors?|line amplifiers?|kits?|diy|lindell|igs audio|"
                     r"for parts|not working|broken)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_outboard_eq(title) -> bool:
    """Pultec, API 550 or Neve 1081/1084/1073-style EQ, or a Lang PEQ. Clones, plugins, cases, cables,
    rack ears, tubes-only, parts and wanted ads are out."""
    t = title or ""
    if _EQ_NOT.search(t):
        return False
    return bool(_EQ_PULTEC.search(t) or _EQ_API.search(t) or _EQ_NEVE.search(t) or _EQ_LANG.search(t))


def is_audioscape(title) -> bool:
    """AudioScape or Golden Age (Project) gear. Accessories, plugins, parts and wanted ads are out."""
    t = title or ""
    return bool(_AUDIOSCAPE_YES.search(t) and not _BRAND_NOT.search(t))


# Neve 1073 and 1073-style preamps (1073LB,DPA/DPD, AMS Neve, Heritage, Golden Age Pre-73, Warm WA73).
# No budget line, cheapest and spread only. Consoles belong to the 'console' lane (checked first).
_N1073_YES = re.compile(r"\bneve\W+(?:\w+\W+){0,3}?1073|\b1073\s?(?:lb|dp[ad])\b|"
                        r"\b1073[\s-]?(?:style|clone|type|inspired)\b|\b(?:style|clone|type)\W+(?:of\W+)?1073\b|"
                        r"\bams\W+neve\b|\bneve\W+heritage\b|\bgolden\W*age\W+(?:\w+\W+){0,2}?pre[\s-]?73\b|"
                        r"\bwa[\s-]?73\b", re.I)
_N1073_NOT = re.compile(r"\b(?:cases?|cables?|cords?|knobs?|parts?|repair|manuals?|plug-?ins?|software|"
                        r"emulations?|uad|waves|softube|arturia|power ?supply|psu|rack ?ears?|"
                        r"(?:rack |front |blank )?panels?|for parts|not working|broken|"
                        r"consoles?|desks?|mixers?|mixing|5088|5059|5045|8068|8078|8048|8058|8026|8014|"
                        r"88rs?|vr|genesys|kcet|dfc|snp)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_n1073(title) -> bool:
    """Neve 1073 or a 1073-style preamp. Accessories, plugins, parts, wanted ads and consoles are out."""
    t = title or ""
    if _N1073_NOT.search(t):
        return False
    return bool(_N1073_YES.search(t))


# Build item 557: studio wiring (patch bays, snakes / multicores, rack rails, mounts and shelves).
# No budget line, cheapest and spread only.
WIRING_MIN_PRICE = 40  # patch bays and rails are cheap; the usual 150 floor would hide them
_WIRE_AUDIO = re.compile(r"\b(?:audio|studio|recording|xlr|trs|mic|microphone|neutrik|switchcraft|adc|bittree|"
                         r"middle atlantic|raxxess|furman|ada|redco|hosa|mogami|whirlwind|rapco|pro audio)\b", re.I)
_WIRE_BAY = re.compile(r"\bpatch\s?-?bays?\b", re.I)
_WIRE_SNAKE = re.compile(r"\b(?:snakes?|multi-?cores?|multi-?pair|stage ?box)\b", re.I)
_WIRE_RACK = re.compile(r"\brack\W+(?:mount\W+)?(?:rails?|shel(?:f|ves)|drawers?|mounts?|mount kits?)\b|"
                        r"\b(?:rails?|shel(?:f|ves)|drawers?)\W+(?:for\W+)?(?:a\W+)?(?:19\W+)?rack\b|"
                        r"\bmiddle atlantic\b|\braxxess\b", re.I)
_WIRE_GEAR = re.compile(r"\b(?:summing|mixers?|consoles?|amps?|amplifiers?|compressors?|preamps?|interface|"
                        r"processor|limiter|equalizer|eq|receiver|speakers?|monitors?|power|outlets?|lighting|racklink|management)\b", re.I)
_WIRE_LEN = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s?(ft|foot|feet|m|meters?|metres?)\b|(\d+)\s?'", re.I)
_WIRE_NOT = re.compile(r"\b(?:guitar|pedal ?boards?|pedals?|drum|drums|dj|djs|turntables?|server|servers|network|"
                       r"networking|rj-?45|cat ?[56]e?|ethernet|computer|keyboard|wall ?mount|tv|"
                       r"hockey|bike|bicycle|wine|gun|garage|kitchen|"
                       r"plug-?ins?|software|manuals?|for parts|not working|broken|parts?|repair)\b|\bwant(?:ed)?\b|\bwtb\b", re.I)


def is_wiring(title) -> bool:
    """Patch bay, snake / multicore, or audio rack rails / mount / shelf. Single patch cords, guitar
    pedalboards, drum / DJ / server racks and parts or wanted ads are out."""
    t = title or ""
    if _WIRE_NOT.search(t):
        return False
    if _WIRE_BAY.search(t):
        # a bay inside an interface, or loose connectors / panel-mount heads, is not a patch bay
        if _WIRE_SNAKE.search(t) and re.search(r"\bcables?\b", t, re.I):
            return False  # keyword-stuffed snake cable ad
        return not (_WIRE_GEAR.search(t) or re.search(r"\b(?:connectors?|heads?|panel ?mount|jacks?)\b", t, re.I))
    has_audio = bool(_WIRE_AUDIO.search(t))
    if _WIRE_SNAKE.search(t):
        longest = 0.0
        for m in _WIRE_LEN.finditer(t):  # a short snake is just a cable, not studio wiring
            n = float(m.group(1) or m.group(3))
            if m.group(2) and m.group(2).lower().startswith("m") and n > 100:
                continue  # a model number like 803M, not 803 metres
            longest = max(longest, n * 3.28 if (m.group(2) or "").lower().startswith("m") else n)
        if 0 < longest <= 15 or (not longest and re.search(r"\bcables?\b|\bdb-?25\b", t, re.I)):
            return False
        return has_audio or bool(re.search(r"\b(?:\d{1,2}\s?(?:ch|channel)\w*|channels?)\b", t, re.I))
    if _WIRE_RACK.search(t):
        if _WIRE_GEAR.search(t):
            return False
        return has_audio or bool(re.search(r"\bmiddle atlantic\b|\braxxess\b", t, re.I))
    return False


_LABOR_NEG =re.compile(r"\b(?:no|not|can'?t|cannot|unable to|won'?t)\s+(?:\w+\s+)?(?:deliver\w*|install\w*|set ?up)\b", re.I)
_LABOR = re.compile(r"\binstall(?:ation|ing)?\b|\bdeliver(?:y|ed)?\b|\bset ?up\b|\bstudio (?:is )?clos\w+|"
                    r"\bclos(?:ing|ed) (?:down )?(?:my |the |our )?studio\b|\bmoving\b|\bwhite ?glove\b|"
                    r"\bhelp (?:load|move)\w*", re.I)
_LABOR_FALSE = re.compile(r"\bmoving faders?\b|\bmotori[sz]ed\b", re.I)
_CLONE = re.compile(r"\b(?:style|type|clone|inspired|replica|like|copy|mod(?:ded)?|k87|tlm|"
                    r"capsule|plug-?ins?|emulation)\b|-style\b", re.I)
_DIST_NOT = re.compile(r"\bplug-?ins?\b|\bemulation\b|\bsoftware\b|\bpower supply\b|\brack ?ears?\b|"
                       r"\bmanual\b|\bknobs?\b|\bdistressor\s?(?:style|clone|type)\b|\b(?:style|clone)\b", re.I)
_PAIR = re.compile(r"\bpairs?\b|\bmatched\b|\b2\s?x\b|\bx\s?2\b|\btwo\b|\bset of 2\b|\b2 (?:units|mics|microphones|distressors)\b|\bstereo\b", re.I)
_LOT = re.compile(r"\blot\b|\b[3-9]\s?x\b|\bx\s?[3-9]\b|\b(?:three|four|five)\b", re.I)


def is_console(title) -> bool:
    t = title or ""
    return bool(_CON_BRAND.search(t) and _CON_FORM.search(t) and not _CON_NOT.search(t))


def has_labor(r) -> bool:
    """True when the ad's title or description offers install, delivery, setup or a studio closing."""
    text = "%s. %s" % (r.get("title") or "", r.get("description") or "")
    text = _LABOR_FALSE.sub(" ", _LABOR_NEG.sub(" ", text))
    return bool(_LABOR.search(text))


def is_local_source(r) -> bool:
    s = "%s %s" % (r.get("source_name") or "", r.get("url") or "")
    return bool(re.search(r"craigslist|facebook|\bfb\b|marketplace", s, re.I))


def kind_of(title):
    """'u87', 'distressor' or None for a listing title ('console' also needs labor words, see select)."""
    t = title or ""
    if is_console(t):
        return "console"
    if _DIST.search(t) and not _DIST_NOT.search(t):
        return "distressor"
    if _LA2A.search(t) and not _LA2A_NOT.search(t):
        return "la2a"
    if _C1176.search(t) and not _C1176_NOT.search(t):
        return "c1176"
    if _EQP.search(t) and not _EQP_NOT.search(t):
        return "eqp1a"
    if _U87.search(t) and not _CLONE.search(t):
        return "u87"
    if is_api500(t):
        return "api500"
    if is_sonyc(t):
        return "sonyc"
    if is_n1073(t):
        return "n1073"
    if is_apollo(t):
        return "apollo"
    if is_ua610(t):
        return "ua610"
    if is_wardbeck(t):
        return "wardbeck"
    if is_audioscape(t):
        return "audioscape"
    if is_tape_machine(t):
        return "tape"
    if is_outboard_eq(t):
        return "eq"
    if is_phase2_mic(t):
        return "phase2"
    if is_wiring(t):
        return "wiring"
    return None


def is_pair(title) -> bool:
    return bool(_PAIR.search(title or ""))


def _price(v):
    try:
        from scrapers.enrich import parse_price
        return parse_price(v)
    except Exception:
        return None


def _junk(r) -> bool:
    """The same junk / accessory / sold / repair checks Outboard's fresh list uses."""
    from scrapers import market_value as MV
    from scrapers.enrich import (is_accessory_only, is_not_audio, is_partial, item_form, needs_repair,
                                 title_says_sold)
    title = r.get("title") or ""
    return bool(MV.skip_listing(title) or title_says_sold(title) or is_accessory_only(title)
                or is_partial(title) or is_not_audio(title)
                or needs_repair(title, r.get("description")) or item_form(title) in ("plugin", "pedal", "kit"))


def select(rows, junk_fn=None):
    """Sort already-fresh rows into {"u87": [...], "distressor": [...]}, cheapest first.

    Each kept row is a copy with row["hunt"] = {"kind", "pair", "limit", "in_budget", "price"}.
    Rows with no usable price, or priced outside MIN_PRICE..MAX_PRICE, are dropped, as are
    lots of three or more and duplicate ads (same title and price). `junk_fn(row)` (default: the
    standard junk checks) returning True drops a row. Freshness is NOT judged here: pass rows
    that already went through scrapers.freshness.keep.
    """
    junk_fn = _junk if junk_fn is None else junk_fn
    out = {"u87": [], "distressor": [], "la2a": [],
           "c1176": [], "eqp1a": [], "console": [], "api500": [], "sonyc": [], "n1073": [], "wiring": [], "apollo": [], "ua610": [], "wardbeck": [], "audioscape": [], "tape": [], "eq": [], "phase2": []}
    seen = set()
    for r in rows or []:
        title = r.get("title") or ""
        kind = kind_of(title)
        if not kind or _LOT.search(title):
            continue
        if kind == "console" and not (has_labor(r) and is_local_source(r)):
            continue
        price = _price(r.get("price"))
        if not price or price < (WIRING_MIN_PRICE if kind == "wiring" else MIN_PRICE) or price > MAX_PRICE:
            continue
        if junk_fn(r):
            continue
        key = (title.lower().strip(), round(price))
        if key in seen:
            continue
        seen.add(key)
        pair = is_pair(title)
        if kind == "u87":
            limit = U87_PAIR if pair else U87_SINGLE
        elif kind == "la2a":
            limit = LA2A_PAIR if pair else LA2A_SINGLE
        elif kind == "c1176":
            limit = C1176_PAIR if pair else C1176_SINGLE
        elif kind == "eqp1a":
            limit = EQP_PAIR if pair else EQP_SINGLE
        elif kind == "api500":
            limit = API500_PAIR if pair else API500_SINGLE
        elif kind in ("sonyc", "n1073", "wiring", "apollo", "ua610", "wardbeck", "audioscape", "tape", "eq", "phase2"):
            limit = None  # no budget line for these, only cheapest and spread
        elif kind == "console":
            pair = False
            limit = CONSOLE_LINE
        else:
            limit = DIST_PAIR if pair else DIST_SINGLE
        c = dict(r)
        c["hunt"] = {"kind": kind, "pair": pair, "limit": limit, "price": price,
                     "in_budget": (price <= limit) if limit is not None else None}
        out[kind].append(c)
    for k in out:
        out[k].sort(key=lambda c: (c["hunt"]["price"], str(c.get("url") or "")))
        _mark_backup(out[k])
    return out


def age_tiebreak(cards):
    """Build item 571: sort a lane cheapest-first, and among ads at the same price put the one posted
    most recently (smaller age_days) first; an unknown age sorts last. Then redo the backup flags
    for the new order. Show-time only; never changes which ads are shown."""
    def _age(c):
        a = c.get("age_days")
        return (1, 0) if a is None or isinstance(a, bool) or not isinstance(a, (int, float)) else (0, a)
    cards.sort(key=lambda c: ((c.get("hunt") or {}).get("price") or 0, _age(c), str(c.get("url") or "")))
    for c in cards:
        h = c.get("hunt")
        if h:
            h.pop("backup", None)
            h.pop("backup_gap", None)
    _mark_backup([c for c in cards if c.get("hunt")])
    return cards


def _mark_backup(cards):
    """Build item 543: in a cheapest-first list, flag the second-cheapest copy (singles and pairs
    ranked separately, so a pair is never compared with a single) as the backup pick, with its
    dollar gap to the top pick in hunt["backup_gap"]. Display only."""
    top = {}
    seconds = set()
    for c in cards:
        h = c["hunt"]
        p = h["pair"]
        if p not in top:
            top[p] = c
        elif p not in seconds:
            seconds.add(p)
            h["backup"] = True
            h["backup_gap"] = round(h["price"] - top[p]["hunt"]["price"])


def fresh_rows(cfg=None, days=10):
    """Candidate rows from the listings table (live, US, not hidden / sold / pending), then
    scrapers.freshness.keep, the same freshness rule as everywhere. Newest first."""
    from scrapers import freshness
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url LIKE 'http%' AND hidden = 0 AND duplicate = 0"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 AND price IS NOT NULL"
            " AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND url NOT LIKE '%search/posts%' AND COALESCE(description, '') NOT LIKE 'Auction%'"
            " AND (LOWER(title) LIKE '%u87%' OR LOWER(title) LIKE '%u 87%' OR LOWER(title) LIKE '%u-87%'"
            "      OR LOWER(title) LIKE '%distressor%' OR LOWER(title) LIKE '%la-2a%'"
            "      OR LOWER(title) LIKE '%la2a%' OR LOWER(title) LIKE '%la 2a%'"
            "      OR LOWER(title) LIKE '%1176%' OR LOWER(title) LIKE '%eqp-1a%'"
            "      OR LOWER(title) LIKE '%eqp1a%' OR LOWER(title) LIKE '%eqp 1a%'"
            "      OR ((LOWER(title) LIKE '%ssl%' OR LOWER(title) LIKE '%solid state logic%'"
            "           OR LOWER(title) LIKE '%neve%' OR LOWER(title) LIKE '%api%' OR LOWER(title) LIKE '%trident%')"
            "          AND (LOWER(title) LIKE '%console%' OR LOWER(title) LIKE '%desk%'"
            "               OR LOWER(title) LIKE '%board%' OR LOWER(title) LIKE '%series 80%'"
            "               OR LOWER(title) LIKE '%vision%' OR LOWER(title) LIKE '%legacy%'))"
            "      OR LOWER(title) LIKE '%lunchbox%' OR LOWER(title) LIKE '%lunch box%'"
            "      OR (LOWER(title) LIKE '%500%' AND (LOWER(title) LIKE '%chassis%' OR LOWER(title) LIKE '%rack%'"
            "           OR LOWER(title) LIKE '%frame%' OR LOWER(title) LIKE '%series%'))"
            "      OR (LOWER(title) LIKE '%sony%' AND (LOWER(title) LIKE '%c-56%' OR LOWER(title) LIKE '%c56%'"
            "           OR LOWER(title) LIKE '%c-38%' OR LOWER(title) LIKE '%c38%' OR LOWER(title) LIKE '%c-37%'"
            "           OR LOWER(title) LIKE '%c37%' OR LOWER(title) LIKE '%c 56%' OR LOWER(title) LIKE '%c 38%'"
            "           OR LOWER(title) LIKE '%c 37%'))"
            "      OR LOWER(title) LIKE '%1073%' OR LOWER(title) LIKE '%golden age%'"
            "      OR LOWER(title) LIKE '%wa73%' OR LOWER(title) LIKE '%wa-73%' OR LOWER(title) LIKE '%wa 73%'"
            "      OR LOWER(title) LIKE '%ams neve%' OR LOWER(title) LIKE '%heritage%'"
            "      OR (LOWER(title) LIKE '%apollo%' AND (LOWER(title) LIKE '%twin x%' OR LOWER(title) LIKE '%twin-x%'"
            "           OR LOWER(title) LIKE '%x8p%' OR LOWER(title) LIKE '%x 8p%' OR LOWER(title) LIKE '%x-8p%'))"
            "      OR LOWER(title) LIKE '%610%'"
            "      OR LOWER(title) LIKE '%studer%' OR LOWER(title) LIKE '%ampex%' OR LOWER(title) LIKE '%otari%'"
            "      OR LOWER(title) LIKE '%peluso%' OR LOWER(title) LIKE '%vanguard%' OR LOWER(title) LIKE '%advent%'"
            "      OR LOWER(title) LIKE '%gap ribbon%' OR LOWER(title) LIKE '%great american%'"
            "      OR LOWER(title) LIKE '%u47%' OR LOWER(title) LIKE '%u 47%' OR LOWER(title) LIKE '%u-47%'"
            "      OR LOWER(title) LIKE '%pultec%' OR LOWER(title) LIKE '%meq%' OR LOWER(title) LIKE '%550%'"
            "      OR LOWER(title) LIKE '%1081%' OR LOWER(title) LIKE '%1084%' OR LOWER(title) LIKE '%1066%'"
            "      OR LOWER(title) LIKE '%31102%' OR LOWER(title) LIKE '%lang%'"
            "      OR LOWER(title) LIKE '%ward beck%' OR LOWER(title) LIKE '%wardbeck%' OR LOWER(title) LIKE '%ward-beck%'"
            "      OR LOWER(title) LIKE '%audioscape%' OR LOWER(title) LIKE '%audio scape%' OR LOWER(title) LIKE '%goldenage%'"
            "      OR LOWER(title) LIKE '%patch bay%' OR LOWER(title) LIKE '%patchbay%' OR LOWER(title) LIKE '%patch-bay%'"
            "      OR LOWER(title) LIKE '%snake%' OR LOWER(title) LIKE '%multicore%' OR LOWER(title) LIKE '%multi-core%'"
            "      OR LOWER(title) LIKE '%multi-pair%' OR LOWER(title) LIKE '%stage box%'"
            "      OR LOWER(title) LIKE '%rack rail%' OR LOWER(title) LIKE '%rack shel%' OR LOWER(title) LIKE '%rack mount%'"
            "      OR LOWER(title) LIKE '%rack drawer%' OR LOWER(title) LIKE '%rails for%'"
            "      OR LOWER(title) LIKE '%middle atlantic%' OR LOWER(title) LIKE '%raxxess%'"
            "      OR LOWER(title) LIKE '%studio rack%' OR LOWER(title) LIKE '%audio rack%' OR LOWER(title) LIKE '%recording rack%')"
            " AND COALESCE(posted_at, first_seen) >= ?", (cut,))]
    rows = [r for r in rows if kind_of(r.get("title"))]
    for r in rows:
        r["_when"] = r.get("posted_at") or r.get("first_seen") or ""
    rows = freshness.keep(rows)
    rows.sort(key=lambda r: str(r["_when"]), reverse=True)
    return rows


# Build item 584 (slice 1): generic maker lanes that grow from the owner's stars.
# A maker starred 2+ times that has no Hunt lane yet gets one: cheapest, dearest and spread, no budget
# line. Stored data only (starred titles + the listings table), freshness.keep decides what is fresh.
MAKER_MIN_STARS = 2
MAKER_MAX_LANES = 6
MAKER_MAX_ADS = 12
MAKER_DAYS = 10
# Makers that already have their own lane (canonical_brand names); never repeated as a maker lane.
MAKER_HAS_LANE = frozenset({"neumann", "empirical-labs", "teletronix", "urei", "universal-audio", "pultec", "api",
                            "capi", "sony", "sony-c", "neve", "ssl", "trident", "audioscape", "golden-age",
                            "studer", "ampex", "otari", "ward-beck", "peluso", "vanguard"})
# Makers canonical_brand doesn't know yet (kept local so nothing else changes).
_MAKER_EXTRA = (
    ("vanguard", re.compile(r"\bvanguard\b", re.I)),
    ("se-electronics", re.compile(r"\bs\.?e\.?\s+electronics\b|\bse[\s-]?(?:2200a?|2300|4400a?|x1|rn17|v7|z5600a?|gemini|titan|voodoo|vr1|t2)\b", re.I)),
    ("advanced-audio", re.compile(r"\badvanced audio\b", re.I)),
)
_MAKER_LABELS = {"se-electronics": "sE Electronics", "advanced-audio": "Advanced Audio", "warm-audio": "Warm Audio",
                 "vanguard": "Vanguard"}


def maker_of(title):
    """The maker of an ad title: canonical_brand, else a few makers it doesn't list. None if unknown."""
    try:
        from scrapers.enrich import canonical_brand
        b = canonical_brand(title)
    except Exception:
        b = None
    if b:
        return b
    t = title or ""
    for name, rx in _MAKER_EXTRA:
        if rx.search(t):
            return name
    return None


def maker_label(maker) -> str:
    if maker in _MAKER_LABELS:
        return _MAKER_LABELS[maker]
    s = str(maker).replace("-", " ")
    return s.upper() if len(s) <= 3 else s.title()


def starred_makers(star_titles) -> dict:
    """{maker: star count} for makers starred 2+ times that have no lane yet, most-starred first
    (at most MAKER_MAX_LANES)."""
    from collections import Counter
    n = Counter()
    for t in star_titles or []:
        m = maker_of(t)
        if m and m not in MAKER_HAS_LANE:
            n[m] += 1
    top = sorted(((m, c) for m, c in n.items() if c >= MAKER_MIN_STARS), key=lambda x: (-x[1], x[0]))
    return dict(top[:MAKER_MAX_LANES])


def maker_select(rows, makers, junk_fn=None):
    """Pure. {maker: [ad copies, cheapest first]} for the given makers. Same price rules as `select`
    (no lots, MIN..MAX price, no duplicates, no junk, no accessories) and ads that belong to an existing
    lane are left to that lane. Freshness is NOT judged here (pass rows that went through freshness.keep)."""
    junk_fn = _junk if junk_fn is None else junk_fn
    out = {m: [] for m in makers}
    seen = set()
    for r in rows or []:
        title = r.get("title") or ""
        m = maker_of(title)
        if m not in out or kind_of(title) or _LOT.search(title) or _BRAND_NOT.search(title):
            continue
        price = _price(r.get("price"))
        if not price or price < MIN_PRICE or price > MAX_PRICE or junk_fn(r):
            continue
        key = (title.lower().strip(), round(price))
        if key in seen:
            continue
        seen.add(key)
        c = dict(r)
        c["hunt"] = {"kind": "maker", "pair": is_pair(title), "limit": None, "in_budget": None, "price": price}
        out[m].append(c)
    for m in out:
        out[m].sort(key=lambda c: (c["hunt"]["price"], str(c.get("url") or "")))
        out[m] = out[m][:MAKER_MAX_ADS]
    return out


def maker_rows(makers, days=MAKER_DAYS):
    """Fresh stored ads from the given makers: a light title scan of the last `days`, full rows only for
    the matches, then scrapers.freshness.keep (the same freshness rule as everywhere). Newest first."""
    from scrapers import freshness
    from scrapers.store import _conn
    if not makers:
        return []
    cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    base = ("FROM seen WHERE url LIKE 'http%' AND hidden = 0 AND duplicate = 0"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 AND price IS NOT NULL"
            " AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND url NOT LIKE '%search/posts%' AND COALESCE(description, '') NOT LIKE 'Auction%'"
            " AND COALESCE(posted_at, first_seen) >= ?")
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        urls = [r["url"] for r in conn.execute("SELECT url, title " + base, (cut,)) if maker_of(r["title"]) in makers]
        rows = []
        for i in range(0, len(urls), 200):
            part = urls[i:i + 200]
            rows += [dict(r) for r in conn.execute(
                "SELECT * FROM seen WHERE url IN (%s)" % ",".join("?" * len(part)), part)]
    for r in rows:
        r["_when"] = r.get("posted_at") or r.get("first_seen") or ""
    rows = freshness.keep(rows)
    rows.sort(key=lambda r: str(r["_when"]), reverse=True)
    return rows


# Build item 565: vintage module value table (typical stored-ad price by module type).
# Stored data only, read-only. Ads for a pair are left out so one number means one module.
_NEVE_MODULE = re.compile(r"\bneve\b.*\b(?:1073|1084|1081|1066|1272|31102|31105|33609|bcm\d*)\b|"
                          r"\b(?:31102|bcm\d*)\b.*\bneve\b", re.I)
VALUE_TABLE_ROWS = (("wardbeck", "Ward Beck"), ("api", "API (500-series and legacy modules)"),
                    ("neve", "Neve-style (1073, 1084, 31102, BCM)"),
                    ("apollo", "Universal Audio Apollo interfaces (Twin, Solo, Arrow, x4 to x16)"),
                    ("ua", "Universal Audio hardware (610, 2-610, 4-710d, Solo 610/110, 6176, 1176)"),
                    ("neve_pre", "Neve mic preamps (1073LB/DPA/DPD, 1272, 8801, Portico)"),
                    ("api_pre", "API mic preamps (312, 3122, 3124+)"),
                    ("isa", "Focusrite ISA preamps (110, 130, 215, 428, 430, 828, One, Two)"),
                    ("patchbay", "Patch bays (rack patchbays)"),
                    ("snake", "Snakes, multicores and stage boxes (breakouts)"))
_WIRING_VALUE_KINDS = ("patchbay", "snake")
_value_cache = {"at": 0.0, "rows": None}
_VALUE_TTL = 6 * 3600

# Apollo interfaces of any size. Software, cables, cases and rack parts are out (same words as is_apollo).
_APOLLO_ANY = re.compile(r"\bapollo\s+(?:twin|solo|arrow|x[\s-]?(?:4|6|8p?|16))\b", re.I)
# UA hardware modules. Needs a UA / Universal Audio / Teletronix name unless the model is unmistakable.
_UA_HW_MODEL = re.compile(r"\b4[\s-]?710d?\b|\bsolo[\s-]?(?:610|110)\b|\b6176\b|(?<![\d$,.])1176[\s-]?(?:ln|lnp|ln[\s-]?rev|rev)?\b"
                          r"|\bla[\s-]?610\b|\b2[\s-]?610\b|(?<![\d$,.])610(?![\d.,]\d)", re.I)
_UA_HW_BRAND = re.compile(r"\buniversal\W+audio\b|\bua\b|\bteletronix\b|\buad\b", re.I)
_UA_HW_SURE = re.compile(r"\b4[\s-]?710d\b|\bsolo[\s-]?(?:610|110)\b|\b6176\b|\bla[\s-]?610\b|\b2[\s-]?610\b", re.I)
_UA_HW_NOT = re.compile(_UA610_NOT.pattern + r"|\bsoftware\b|\bnative\b|\bbundle\b|\bdownload\b|\bvst\b|\bapollo\b|"
                        r"\bplug", re.I)


def _is_ua_hardware(title) -> bool:
    t = title or ""
    if _UA_HW_NOT.search(t) or _C1176_NOT.search(t):
        return False
    if _UA_HW_SURE.search(t):
        return True
    return bool(_UA_HW_BRAND.search(t) and _UA_HW_MODEL.search(t))


# Build item 583: standalone mic preamps (Neve, API, Focusrite ISA). Module-style ads stay in the older rows;
# UA preamps (610, 2-610, 4-710d, Solo 610, 6176) are already in the "ua" row.
_PRE_NEVE = re.compile(r"\bneve\b(?=.*(?:\b1073[\s-]?(?:lbx?|dpa|dpd)\b|\b1272\b|\b8801\b|\bportico\b|\b50(?:12|17|32)\b))", re.I | re.S)
_PRE_API = re.compile(r"\bapi\b(?=.*(?<![\w$,.])(?:3124\+?|3122|312)(?![\w.,]\d)(?!\w))", re.I | re.S)
_PRE_ISA = re.compile(r"\bfocusrite\b(?=.*\bisa[\s-]?(?:110|130|215|220|428|430|828|one|two|\d{3})\b)|"
                      r"\bisa[\s-]?(?:110|130|215|220|428|430|828)\b(?=.*\b(?:focusrite|preamp|pre|mic)\b)", re.I | re.S)
_PRE_NOT = re.compile(_BRAND_NOT.pattern + r"|\bscarlett\b|\bhard ?case\b|\bmanuals?\b|\bpsu\b|\bpower ?supply\b|\bstyle\b|\btype\b", re.I)


def preamp_kind(title):
    """'neve_pre', 'api_pre', 'isa' or None for a standalone mic-preamp ad title."""
    t = title or ""
    if _PRE_NOT.search(t):
        return None
    if _PRE_NEVE.search(t):
        return "neve_pre"
    if _PRE_API.search(t):
        return "api_pre"
    if _PRE_ISA.search(t):
        return "isa"
    return None


def value_kind(title):
    """'wardbeck', 'api', 'neve', 'apollo', 'ua', preamp rows or None for a stored ad title (same matchers as the lanes)."""
    t = title or ""
    pk = preamp_kind(t)
    if pk:
        return pk
    k = kind_of(t)
    if k == "wardbeck":
        return "wardbeck"
    if k == "wiring":
        if _WIRE_BAY.search(t):
            return "patchbay"
        return "snake" if _WIRE_SNAKE.search(t) else None  # rack rails and shelves get no price row
    if k == "api500":
        return "api"
    if k == "n1073":
        return "neve"
    if k in (None, "eq") and _NEVE_MODULE.search(t) and not _N1073_NOT.search(t) and not _BRAND_NOT.search(t):
        return "neve"
    if k == "apollo" or (k in (None, "c1176", "ua610") and _APOLLO_ANY.search(t) and not _APOLLO_NOT.search(t)):
        return "apollo"
    if k in (None, "c1176", "ua610") and _is_ua_hardware(t):
        return "ua"
    return None


def value_table_from(rows, junk_fn=None):
    """[{kind, label, n, median, low, high}] from stored rows, same price window, lot, junk and
    duplicate rules as select(). Pair ads are left out. Pure function, no freshness rule (history)."""
    junk_fn = _junk if junk_fn is None else junk_fn
    prices = {k: [] for k, _ in VALUE_TABLE_ROWS}
    seen = set()
    for r in rows or []:
        title = r.get("title") or ""
        kind = value_kind(title)
        # "Apollo x6" is a model name, not "x6 units": hide it from the lot / pair words.
        check = _APOLLO_ANY.sub("Apollo", title) if kind == "apollo" else title
        if not kind or _LOT.search(check) or is_pair(check):
            continue
        price = _price(r.get("price"))
        floor = WIRING_MIN_PRICE if kind in _WIRING_VALUE_KINDS else MIN_PRICE
        if not price or price < floor or price > MAX_PRICE or junk_fn(r):
            continue
        key = (title.lower().strip(), round(price))
        if key in seen:
            continue
        seen.add(key)
        prices[kind].append(price)
    out = []
    for k, label in VALUE_TABLE_ROWS:
        p = sorted(prices[k])
        if not p:
            out.append({"kind": k, "label": label, "n": 0, "median": None, "low": None, "high": None})
            continue
        m = len(p) // 2
        med = p[m] if len(p) % 2 else (p[m - 1] + p[m]) / 2
        out.append({"kind": k, "label": label, "n": len(p), "median": round(med), "low": round(p[0]),
                    "high": round(p[-1])})
    return out


def typical_chip(title, price, pair, table):
    """Small 'N% under typical' chip for a hunt card, or None when we can't say honestly.
    pct is positive when the ad is under the typical (median) price. Pure, show-time only."""
    kind = value_kind(title)
    if not kind or pair or not price:
        return None
    row = next((r for r in table or [] if r.get("kind") == kind), None)
    if not row or (row.get("n") or 0) < 5 or not row.get("median"):
        return None
    med = row["median"]
    pct = int(round((med - price) / med * 100))
    label = {"wardbeck": "Ward Beck", "api": "API 500", "neve": "Neve module",
             "apollo": "Apollo interface", "ua": "UA module",
             "patchbay": "patch bay", "snake": "snake", "neve_pre": "Neve preamp",
             "api_pre": "API preamp", "isa": "Focusrite ISA"}.get(kind) or row.get("label") or kind
    money = "${:,.0f}".format(med)
    if abs(price - med) / med < 0.05:
        text = "about typical %s (%s)" % (label, money)
    elif pct > 0:
        text = "%d%% under typical %s (%s)" % (pct, label, money)
    else:
        text = "%d%% over typical %s (%s)" % (-pct, label, money)
    return {"kind": kind, "label": label, "median": med, "pct": pct, "text": text}


def age_label(days):
    """'posted today' / '1 day ago' / 'N days ago' for a hunt card, or None when the age is unknown."""
    if days is None or isinstance(days, bool):
        return None
    try:
        d = int(days)
    except (TypeError, ValueError):
        return None
    if d < 0:
        return None
    if d == 0:
        return "posted today"
    return "1 day ago" if d == 1 else "%d days ago" % d


def value_table(lookback=365):
    """Stored-ad value table for /hunt, cached 6 hours so the page pays nothing on a warm hit."""
    import time
    now_t = time.time()
    c = _value_cache
    if c["rows"] is not None and now_t - c["at"] < _VALUE_TTL:
        return c["rows"]
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(days=lookback)).isoformat()
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT title, description, price FROM seen WHERE url LIKE 'http%' AND hidden = 0 AND duplicate = 0"
            " AND price IS NOT NULL AND price NOT LIKE 'C$%' AND (country IS NULL OR country = 'US')"
            " AND COALESCE(description, '') NOT LIKE 'Auction%'"
            " AND (LOWER(title) LIKE '%ward beck%' OR LOWER(title) LIKE '%wardbeck%' OR LOWER(title) LIKE '%ward-beck%'"
            "      OR LOWER(title) LIKE '%api%' OR LOWER(title) LIKE '%500%' OR LOWER(title) LIKE '%lunchbox%'"
            "      OR LOWER(title) LIKE '%lunch box%' OR LOWER(title) LIKE '%neve%' OR LOWER(title) LIKE '%1073%'"
            "      OR LOWER(title) LIKE '%wa73%' OR LOWER(title) LIKE '%wa-73%' OR LOWER(title) LIKE '%31102%'"
            "      OR LOWER(title) LIKE '%apollo%' OR LOWER(title) LIKE '%universal audio%'"
            "      OR LOWER(title) LIKE '% ua %' OR LOWER(title) LIKE '%610%' OR LOWER(title) LIKE '%710%'"
            "      OR LOWER(title) LIKE '%6176%' OR LOWER(title) LIKE '%focusrite%' OR LOWER(title) LIKE '%isa%'"
            "      OR LOWER(title) LIKE '%patch bay%' OR LOWER(title) LIKE '%patchbay%' OR LOWER(title) LIKE '%patch-bay%'"
            "      OR LOWER(title) LIKE '%snake%' OR LOWER(title) LIKE '%multicore%' OR LOWER(title) LIKE '%multi-core%'"
            "      OR LOWER(title) LIKE '%multi core%' OR LOWER(title) LIKE '%multipair%' OR LOWER(title) LIKE '%multi-pair%'"
            "      OR LOWER(title) LIKE '%stage box%' OR LOWER(title) LIKE '%stagebox%')"
            " AND COALESCE(posted_at, first_seen) >= ?", (cut,))]
    out = value_table_from(rows)
    c["at"], c["rows"] = now_t, out
    return out


_LAST_SEEN_TTL = 1800  # 30 minutes
_last_seen_cache = {"at": 0.0, "days": {}, "past": {}}


def _days_since(when, now):
    try:
        d = datetime.fromisoformat(str(when).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return max(0, (now - d).days)
    except Exception:
        return None


def last_seen_days(kinds, lookback=120):
    """{kind: whole days since the newest stored ad matching that lane, or None if none in `lookback`
    days}. Stored data only (any status, so sold ads still count as 'seen'); same title matcher
    (kind_of) and console labor rule as select(). One cheap query, cached 30 minutes."""
    import time
    now_t = time.time()
    c = _last_seen_cache
    if now_t - c["at"] < _LAST_SEEN_TTL and all(k in c["days"] for k in kinds):
        return {k: c["days"][k] for k in kinds}
    from scrapers.store import _conn
    now = datetime.now(timezone.utc)
    cut = (now - timedelta(days=lookback)).isoformat()
    best = {}
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(
            "SELECT title, description, source_name, url, price, sold, COALESCE(posted_at, first_seen) AS w FROM seen"
            " WHERE url LIKE 'http%'"
            " AND (LOWER(title) LIKE '%u87%' OR LOWER(title) LIKE '%u 87%' OR LOWER(title) LIKE '%u-87%'"
            "      OR LOWER(title) LIKE '%distressor%' OR LOWER(title) LIKE '%la-2a%'"
            "      OR LOWER(title) LIKE '%la2a%' OR LOWER(title) LIKE '%la 2a%'"
            "      OR LOWER(title) LIKE '%1176%' OR LOWER(title) LIKE '%eqp-1a%'"
            "      OR LOWER(title) LIKE '%eqp1a%' OR LOWER(title) LIKE '%eqp 1a%'"
            "      OR LOWER(title) LIKE '%ssl%' OR LOWER(title) LIKE '%solid state logic%'"
            "      OR LOWER(title) LIKE '%neve%' OR LOWER(title) LIKE '%api%' OR LOWER(title) LIKE '%trident%'"
            "      OR LOWER(title) LIKE '%lunchbox%' OR LOWER(title) LIKE '%lunch box%'"
            "      OR (LOWER(title) LIKE '%500%' AND (LOWER(title) LIKE '%chassis%' OR LOWER(title) LIKE '%rack%'"
            "           OR LOWER(title) LIKE '%frame%' OR LOWER(title) LIKE '%series%'))"
            "      OR (LOWER(title) LIKE '%sony%' AND (LOWER(title) LIKE '%c-56%' OR LOWER(title) LIKE '%c56%'"
            "           OR LOWER(title) LIKE '%c-38%' OR LOWER(title) LIKE '%c38%' OR LOWER(title) LIKE '%c-37%'"
            "           OR LOWER(title) LIKE '%c37%' OR LOWER(title) LIKE '%c 56%' OR LOWER(title) LIKE '%c 38%'"
            "           OR LOWER(title) LIKE '%c 37%'))"
            "      OR LOWER(title) LIKE '%1073%' OR LOWER(title) LIKE '%golden age%'"
            "      OR LOWER(title) LIKE '%wa73%' OR LOWER(title) LIKE '%wa-73%' OR LOWER(title) LIKE '%wa 73%'"
            "      OR LOWER(title) LIKE '%ams neve%' OR LOWER(title) LIKE '%heritage%'"
            "      OR (LOWER(title) LIKE '%apollo%' AND (LOWER(title) LIKE '%twin x%' OR LOWER(title) LIKE '%twin-x%'"
            "           OR LOWER(title) LIKE '%x8p%' OR LOWER(title) LIKE '%x 8p%' OR LOWER(title) LIKE '%x-8p%'))"
            "      OR LOWER(title) LIKE '%610%'"
            "      OR LOWER(title) LIKE '%studer%' OR LOWER(title) LIKE '%ampex%' OR LOWER(title) LIKE '%otari%'"
            "      OR LOWER(title) LIKE '%peluso%' OR LOWER(title) LIKE '%vanguard%' OR LOWER(title) LIKE '%advent%'"
            "      OR LOWER(title) LIKE '%gap ribbon%' OR LOWER(title) LIKE '%great american%'"
            "      OR LOWER(title) LIKE '%u47%' OR LOWER(title) LIKE '%u 47%' OR LOWER(title) LIKE '%u-47%'"
            "      OR LOWER(title) LIKE '%pultec%' OR LOWER(title) LIKE '%meq%' OR LOWER(title) LIKE '%550%'"
            "      OR LOWER(title) LIKE '%1081%' OR LOWER(title) LIKE '%1084%' OR LOWER(title) LIKE '%1066%'"
            "      OR LOWER(title) LIKE '%31102%' OR LOWER(title) LIKE '%lang%'"
            "      OR LOWER(title) LIKE '%ward beck%' OR LOWER(title) LIKE '%wardbeck%' OR LOWER(title) LIKE '%ward-beck%'"
            "      OR LOWER(title) LIKE '%audioscape%' OR LOWER(title) LIKE '%audio scape%' OR LOWER(title) LIKE '%goldenage%'"
            "      OR LOWER(title) LIKE '%patch bay%' OR LOWER(title) LIKE '%patchbay%' OR LOWER(title) LIKE '%patch-bay%'"
            "      OR LOWER(title) LIKE '%snake%' OR LOWER(title) LIKE '%multicore%' OR LOWER(title) LIKE '%multi-core%'"
            "      OR LOWER(title) LIKE '%multi-pair%' OR LOWER(title) LIKE '%stage box%'"
            "      OR LOWER(title) LIKE '%rack rail%' OR LOWER(title) LIKE '%rack shel%' OR LOWER(title) LIKE '%rack mount%'"
            "      OR LOWER(title) LIKE '%rack drawer%' OR LOWER(title) LIKE '%rails for%'"
            "      OR LOWER(title) LIKE '%middle atlantic%' OR LOWER(title) LIKE '%raxxess%'"
            "      OR LOWER(title) LIKE '%studio rack%' OR LOWER(title) LIKE '%audio rack%' OR LOWER(title) LIKE '%recording rack%')"
            " AND COALESCE(posted_at, first_seen) >= ?", (cut,))
        cands = {}
        for r in cur:
            r = dict(r)
            k = kind_of(r.get("title"))
            if not k or (k == "console" and not (has_labor(r) and is_local_source(r))):
                continue
            w = str(r.get("w") or "")
            if w and w > best.get(k, ""):
                best[k] = w
            if w:
                cands.setdefault(k, []).append(r)
    past = {k: past_pick(v, now) for k, v in cands.items()}
    days = {k: (_days_since(best[k], now) if k in best else None)
            for k in ("u87", "distressor", "la2a", "c1176", "eqp1a", "console", "api500", "sonyc", "n1073", "wiring", "apollo", "ua610", "wardbeck", "audioscape", "tape", "eq", "phase2")}
    c["at"], c["days"], c["past"] = now_t, days, past
    return {k: days.get(k) for k in kinds}


PAST_MAX = 3
PAST_MIN_PRICE = 20


def past_pick(rows, now=None, limit=PAST_MAX):
    """Pure. The `limit` most recent stored copies of one lane as [{title, price, days, sold}], newest first.
    Rows need title, price, w (when). Skips no price or under $20, and repeats of the same title and price."""
    now = now or datetime.now(timezone.utc)
    out, seen = [], set()
    for r in sorted(rows or [], key=lambda r: str(r.get("w") or ""), reverse=True):
        p = _price(r.get("price"))
        if not p or p < PAST_MIN_PRICE:
            continue
        title = (r.get("title") or "").strip()
        key = (title.lower(), round(p))
        if key in seen:
            continue
        seen.add(key)
        if len(title) > 60:
            title = title[:57].rstrip() + "..."
        out.append({"title": title, "price": p, "days": _days_since(r.get("w"), now), "sold": bool(r.get("sold"))})
        if len(out) >= limit:
            break
    return out


def past_copies(kinds):
    """{kind: [{title, price, days, sold}]} from the same 30-minute cache as last_seen_days (fills it if cold)."""
    last_seen_days(kinds)
    p = _last_seen_cache.get("past") or {}
    return {k: list(p.get(k) or []) for k in kinds}


def past_line(item):
    """'Title, $1,200, 3 days ago, sold' for one past copy."""
    d = item.get("days")
    when = "" if d is None else (", today" if d <= 0 else ", %d day%s ago" % (d, "" if d == 1 else "s"))
    return "%s, $%s%s%s" % (item.get("title") or "", "{:,.0f}".format(item.get("price") or 0), when,
                            ", sold" if item.get("sold") else "")


def last_seen_line(days):
    """The one plain line for an empty lane (days: int or None)."""
    if days is None:
        return "None fresh now. Never seen in our saved ads."
    if days <= 0:
        return "None fresh now. Last seen today."
    return "None fresh now. Last seen %d day%s ago." % (days, "" if days == 1 else "s")


# Build item 585: one small "N new, N gone, N cut since you last opened" line under each lane.
# Stored data only (seen: first_seen, sold/sold_at, price_dropped_at); last 7 days; the day's rows are
# cached 10 minutes so opening the page never waits on the database.
CHANGES_DAYS = 7
_CHANGES_TTL = 600
_changes_cache = {"at": 0.0, "rows": []}


def _change_rows(conn=None, now=None):
    """[(lane_key, first_seen, sold_at, price_dropped_at)] for stored ads that appeared, went or were cut in 7 days."""
    import time
    c = _changes_cache
    if conn is None and time.time() - c["at"] < _CHANGES_TTL:
        return c["rows"]
    own = conn is None
    if own:
        from scrapers.store import _conn
        conn = _conn()
    try:
        conn.row_factory = sqlite3.Row
        cut = ((now or datetime.now(timezone.utc)) - timedelta(days=CHANGES_DAYS)).isoformat()
        cur = conn.execute(
            "SELECT title, description, source_name, url, first_seen, sold, sold_at, price_dropped_at, previous_price"
            " FROM seen WHERE url LIKE 'http%' AND (first_seen >= ? OR (sold = 1 AND sold_at >= ?)"
            " OR (previous_price IS NOT NULL AND price_dropped_at >= ?))", (cut, cut, cut))
        out = []
        for r in cur:
            r = dict(r)
            k = kind_of(r.get("title"))
            if k == "console" and not (has_labor(r) and is_local_source(r)):
                continue
            if not k:
                m = maker_of(r.get("title"))
                k = ("maker:" + m) if m else None
            if not k:
                continue
            out.append((k, r.get("first_seen") or "",
                        (r.get("sold_at") or "") if r.get("sold") else "",
                        (r.get("price_dropped_at") or "") if r.get("previous_price") is not None else ""))
    finally:
        if own:
            conn.close()
    if own:
        c["at"], c["rows"] = time.time(), out
    return out


def lane_changes(since, rows=None):
    """{lane_key: (new, gone, cut)} counted after the ISO time `since`; lanes with all zeros are left out."""
    since = str(since or "")
    out = {}
    for k, first, sold, dropped in (rows if rows is not None else _change_rows()):
        n = (1 if first > since else 0, 1 if sold and sold > since else 0, 1 if dropped and dropped > since else 0)
        if any(n):
            a = out.get(k, (0, 0, 0))
            out[k] = (a[0] + n[0], a[1] + n[1], a[2] + n[2])
    return out


def changes_line(counts):
    """'3 new, 1 gone, 2 cut since you last opened', or '' when all three are 0."""
    if not counts or not any(counts):
        return ""
    return "%d new, %d gone, %d cut since you last opened" % tuple(counts)
