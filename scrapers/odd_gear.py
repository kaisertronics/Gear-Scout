"""Keeps synth / modular / CV-only boxes (Eurorack modules, "CV output" boxes) out of Home's
"New" and "Local" lists, unless a Telex List term names them. Nothing is deleted."""
import re

_ODD_TERMS = (
    r"eurorack", r"euro rack", r"modular synth\w*", r"cv output", r"cv outputs", r"cv/gate", r"cv gate",
    r"cv box", r"cv interface", r"vco", r"vcf", r"vca module", r"lfo module", r"lfo", r"doepfer",
    r"mutable instruments", r"make noise", r"intellijel", r"4ms", r"eurorack module",
    # DJ gear
    r"serato", r"rane sl\s?\d?", r"scratch live", r"turntables?", r"dj controllers?", r"dj\s*(?:&|and)\s*pa",
    # DAW controllers / control surfaces
    r"control surfaces?", r"daw controllers?", r"uf\s?[18]", r"uc\s?1", r"faderport", r"mackie control",
)
_ODD = re.compile(r"(?<![a-z0-9])(?:" + "|".join(_ODD_TERMS) + r")(?![a-z0-9])", re.I)


def is_odd_gear(l):
    return bool(_ODD.search(l.get("title") or ""))


# Handheld / portable field recorders: Tascam DR-series ("DR600", "DR-40X"), Sound Devices MixPre,
# and Zoom H / F recorders (only when "zoom" is in the title, so a bare "H6" or "F8" doesn't match).
_FIELD_DR = re.compile(r"(?<![a-z0-9])dr[\s-]?\d{1,3}[a-z]{0,2}(?![a-z0-9])", re.I)
_FIELD_MIXPRE = re.compile(r"(?<![a-z0-9])mix[\s-]?pre(?![a-z])", re.I)
_HP_AMP = re.compile(
    r"(?<![a-z0-9])(?:headphone\s+amp(?:lifier)?s?|head\s?amps?|bottlehead\s+crack|single\s+speaker)(?![a-z0-9])", re.I)
_MIXCUBE = re.compile(r"(?<![a-z0-9])mix\s?cubes?(?![a-z0-9])", re.I)
_PAIR_WORDS = re.compile(
    r"(?<![a-z0-9])(?:pairs?|pr|two|set\s+of|\(2\)|2\s?x|x\s?2|matched)(?![a-z0-9])|\b2\s?x\b", re.I)


def is_headphone_or_single_speaker(l):
    """Headphone amps and a single (not paired) Avantone MixCube-type speaker. Studio preamps
    and monitor pairs do not match."""
    t = l.get("title") or ""
    if _HP_AMP.search(t):
        return True
    return bool(_MIXCUBE.search(t) and not _PAIR_WORDS.search(t))


_FIELD_ZOOM = re.compile(r"(?<![a-z0-9])(?:h\d{1,2}(?:[nx]|\s?essential)?|f\d{1,2}(?:n|\s?pro)?)(?![a-z0-9])", re.I)


# Entry-level hobby recorders and small mixers (10 channels or fewer): Tascam Portastudio / DP-0x,
# Yamaha MG06-MG12 (MG10XU, MG10XUF, MG12XU), Zoom R / L / LiveTrak multitrack recorders.
# Mackie 1604, Neve / API / SSL desks and 16+ channel mixers never match.
_SMALL_TASCAM = re.compile(r"(?<![a-z0-9])(?:portastudio|dp[\s-]?0\d{1,2}[a-z]{0,3})(?![a-z0-9])", re.I)
_SMALL_YAMAHA_MG = re.compile(r"(?<![a-z0-9])mg[\s-]?(?:06|08|10|12)(?:x|xu|xuf|xu-?f)?(?![a-z0-9])", re.I)
_SMALL_ZOOM = re.compile(r"(?<![a-z0-9])(?:r\d{1,2}(?:n|\s?pro)?|l[\s-]?\d{1,2}|livetrak)(?![a-z0-9])", re.I)


def is_small_hobby_mixer(l):
    t = l.get("title") or ""
    low = t.lower()
    if "tascam" in low or "portastudio" in low:
        if _SMALL_TASCAM.search(t):
            return True
    if "yamaha" in low or re.search(r"(?<![a-z0-9])mg[\s-]?1[02]xu", low):
        if _SMALL_YAMAHA_MG.search(t):
            return True
    return "zoom" in low and bool(_SMALL_ZOOM.search(t))


def is_field_recorder(l):
    t = l.get("title") or ""
    if _FIELD_MIXPRE.search(t):
        return True
    low = t.lower()
    if "tascam" in low and _FIELD_DR.search(t):
        return True
    return "zoom" in low and bool(_FIELD_ZOOM.search(t))


# Conference / installed-sound mics (ceiling arrays, Shure MXA / Microflex, Sennheiser TeamConnect,
# boundary and gooseneck conference mics): not studio gear.
_CONFERENCE = re.compile(
    r"(?<![a-z0-9])(?:mxa\s?-?\d{3}\w*|microflex|teamconnect|ceiling\s+(?:array|mic\w*)|array\s+mic\w*"
    r"|conferenc\w*|(?:biamp|crestron)\s+(?:\w+\s+)?(?:mic\w*|conferenc\w*))(?![a-z0-9])", re.I)


def is_conference_mic(l):
    return bool(_CONFERENCE.search(l.get("title") or ""))


# Shotgun / camera / video mics (MKE 600, VideoMic, on-camera): not studio gear.
_SHOTGUN = re.compile(
    r"(?<![a-z0-9])(?:shotgun|mke\s?-?(?:600|400)|videomic\w*|on[\s-]camera)(?![a-z0-9])", re.I)


def is_shotgun_mic(l):
    return bool(_SHOTGUN.search(l.get("title") or ""))


# USB DAW controllers (Yamaha CC1, Stream Deck style); a "motorized fader" on a console / preamp /
# interface ad does not count.
_USB_CTRL = re.compile(
    r"(?<![a-z0-9])(?:usb\s+controller|stream\s?deck)(?![a-z0-9])", re.I)
_MOTOR_FADER = re.compile(r"(?<![a-z0-9])motori[sz]ed\s+faders?(?![a-z0-9])", re.I)
_CTRL_NOT = re.compile(
    r"console|preamp|pre-amp|mixer|mixing|interface|channel\s+strip|compressor|equalizer|\beq\b", re.I)


def is_usb_controller(l):
    t = l.get("title") or ""
    if _USB_CTRL.search(t):
        return True
    return bool(_MOTOR_FADER.search(t)) and not _CTRL_NOT.search(t)


# Empty mic bodies sold as parts ("TLM-103 microphone body shell", "housing only", "no capsule"):
# not a working mic. "U87 with capsule" and a normal mic ad never match.
_MIC_SHELL = re.compile(
    r"(?<![a-z0-9])(?:body\s+shell|empty\s+shell|housing\s+only|no\s+capsule)(?![a-z0-9])", re.I)


def is_mic_shell(l):
    return bool(_MIC_SHELL.search(l.get("title") or ""))


# Handheld stage / vocal dynamic mics (SM58, Beta 58, SM57, e835/e935, sE V3/V7/V8, "handheld
# dynamic"): not the boutique tube / ribbon / condenser studio gear Home is for. Studio dynamics
# (SM7B, RE20, MD421, PR40) and anything ribbon / condenser / tube never match.
_HANDHELD_MODEL = re.compile(
    r"(?<![a-z0-9])(?:sm\s?-?(?:58|57)\w{0,2}|beta\s?-?(?:57|58)\w?|e\s?-?(?:835|935|945|845|838)\w{0,2})(?![a-z0-9])", re.I)
_HANDHELD_SE = re.compile(r"(?<![a-z0-9])se\s+electronics?\b.*?(?<![a-z0-9])v\s?-?(?:3|5|7|8)(?![a-z0-9])", re.I)
_HANDHELD_WORDS = re.compile(
    r"handheld[^,;|]*dynamic|dynamic[^,;|]*handheld|dynamic\s+vocal|vocal\s+dynamic|handheld\s+vocal"
    r"|hand[\s-]held\s+(?:dynamic|vocal)", re.I)
_HANDHELD_NOT = re.compile(
    r"(?<![a-z0-9])(?:ribbons?|condensers?|tube|tubes|valve|large[\s-]diaphragm|sm\s?-?7\s?b?|re\s?-?20|re\s?-?27"
    r"|md\s?-?4[0-9]{2}\w?|pr\s?-?40|pr\s?-?30|m\s?-?160\w*|m\s?-?500\w*|r\s?-?121|r\s?-?88)(?![a-z0-9])", re.I)


# A title that calls a condenser-only model a "dynamic" mic contradicts itself (a mislabeled or
# fake ad): "Neumann XLR Professional Dynamic Microphone - TLM 103 MT". Narrow on purpose.
_CONDENSER_ONLY = re.compile(
    r"(?<![a-z0-9])(?:tlm\s?-?\d{2,3}\w{0,2}|u\s?-?(?:87|47|67|89|86)\w{0,2}|km\s?-?\d{2,3}\w{0,2}"
    r"|c\s?-?(?:414|12|24|451|452|480|214|314)\w{0,3}|ck\s?-?12|nt\s?-?(?:1|2|5)a?)(?![a-z0-9])", re.I)
_CONDENSER_BRAND = re.compile(r"(?<![a-z0-9])(?:neumann|akg|rode|røde|schoeps|telefunken)(?![a-z0-9])", re.I)
_SAYS_DYNAMIC = re.compile(r"(?<![a-z0-9])dynamic(?![a-z0-9])", re.I)
_DYN_OK = re.compile(r"(?<![a-z0-9])(?:condensers?|large[\s-]diaphragm|fet|tube|switchable)(?![a-z0-9])", re.I)


def is_contradictory_dynamic(l):
    """True when the title has a known condenser-only model (with a condenser brand) AND the word
    "dynamic", and nothing like "condenser" to explain it. Likely fake / mislabeled."""
    t = l.get("title") or ""
    return bool(t and _SAYS_DYNAMIC.search(t) and _CONDENSER_ONLY.search(t)
                and _CONDENSER_BRAND.search(t) and not _DYN_OK.search(t))


def is_handheld_vocal_mic(l):
    t = l.get("title") or ""
    if not t or _HANDHELD_NOT.search(t):
        return False
    return bool(_HANDHELD_MODEL.search(t) or _HANDHELD_SE.search(t) or _HANDHELD_WORDS.search(t))


# Headset / lavalier / lapel / clip-on / wireless bodypack mics (AKG C520 headset, lav mics): worn
# on the body for stage or video, not studio gear. A Telex term that names them still keeps them.
_HEADSET_MIC = re.compile(
    r"(?<![a-z0-9])(?:headset|head[\s-]?worn|lavali[eè]re?|lavs?|lapel|clip[\s-]?on|(?:wireless\s+)?body[\s-]?pack)(?![a-z0-9])", re.I)
_HEADSET_NOT = re.compile(r"(?<![a-z0-9])(?:headphones?|ribbons?)(?![a-z0-9])", re.I)


def is_headset_mic(l):
    t = l.get("title") or ""
    if not t or _HEADSET_NOT.search(t):
        return False
    return bool(_HEADSET_MIC.search(t))


# Tape machines (reel-to-reel, cassette decks, ReVox, Studer A8xx / C27x): not what Home is for, so
# they go to the parts / odd strips. A Telex term that names them still keeps them. Mics never match.
_TAPE_MACHINE = re.compile(
    r"(?<![a-z0-9])(?:reel[\s-]?to[\s-]?reel|tape\s+(?:machine|deck|recorder)s?|cassette\s+(?:deck|player|recorder)s?"
    r"|re[\s-]?vox|studer\s+[ac][\s-]?(?:8\d\d|27\d))(?![a-z0-9])", re.I)
_TAPE_NOT = re.compile(r"(?<![a-z0-9])(?:microphones?|mics?|plug-?ins?|emulation)(?![a-z0-9])", re.I)


def is_tape_machine(l):
    t = l.get("title") or ""
    if not t or _TAPE_NOT.search(t):
        return False
    return bool(_TAPE_MACHINE.search(t))


# Mic room-treatment accessories (SE Reflexion Filter, vocal booths, isolation / vocal shields):
# not a microphone, so they leave the mic strips (Home New / Local) and stay on the parts /
# accessory pages. A Telex term that names them still keeps them. Real mics never match.
_MIC_ACCESSORY = re.compile(
    r"(?<![a-z0-9])(?:reflexion\s+filters?|vocal\s+booths?|isolation\s+shields?|vocal\s+shields?)(?![a-z0-9])", re.I)


def is_mic_accessory(l):
    return bool(_MIC_ACCESSORY.search(l.get("title") or ""))


# Guitar-amp-side gear: UA Ox Amp Top Box / Ox Box, and the classic guitar-cab mics
# (Sennheiser e609 / e606 / e906, tolerating "Senheiser"). Studio mics never match.
_GUITAR_AMP_BOX = re.compile(
    r"(?<![a-z0-9])(?:ox\s+amp\s+top\s+box|ox\s+top\s+box|ox\s+box)(?![a-z0-9])", re.I)
_GUITAR_AMP_MIC = re.compile(r"(?<![a-z0-9])e\s?-?(?:609|606|906)\w{0,2}(?![a-z0-9])", re.I)


# Instrument amps (not studio): "bass amp", "guitar amplifier", "bass head", "combo amp",
# "amp head", "guitar head", and cabinets/cabs from amp makers. Studio "mic preamp",
# "power amp", "headphone amp", "reamp" never match.
_INSTRUMENT_AMP = re.compile(
    r"(?<![a-z0-9])(?:(?:bass|guitar)\s+amp(?:lifier)?s?|bass\s+head|guitar\s+head|combo\s+amp|amp\s+head)(?![a-z0-9])",
    re.I)
_AMP_MAKERS = r"(?:markbass|ampeg|orange|marshall|fender|vox|peavey|mesa|hartke|gallien|aguilar)"
_INSTRUMENT_CAB = re.compile(
    r"(?<![a-z0-9])" + _AMP_MAKERS + r"\b[^,;|]{0,40}?\b(?:cab|cabinet)s?(?![a-z0-9])", re.I)


def is_guitar_amp_gear(l):
    t = l.get("title") or ""
    if not t:
        return False
    return bool(_GUITAR_AMP_BOX.search(t) or _GUITAR_AMP_MIC.search(t)
                or _INSTRUMENT_AMP.search(t) or _INSTRUMENT_CAB.search(t))


# PA / install gear (not studio): BSS Soundweb / BLU-link DSP, dbx DriveRack, PA power amps
# (Crown, QSC, ART SLA, Behringer EP), line arrays, speaker processors.
_PA_INSTALL = re.compile(
    r"(?<![a-z0-9])(?:soundweb|blu[\s-]?link|blu[\s-]?\d{2,3}|drive?[\s-]?rack|driver[\s-]?rack|line\s+arrays?|speaker\s+processors?"
    r"|(?:crown|qsc|behringer|art)\b[^,;]{0,40}?(?:power\s+)?amp(?:lifier)?s?"
    r"|vocal\s?master|pa\b[^,;]{0,40}?speaker\s+cab(?:inet)?s?|speaker\s+cab(?:inet)?s?\b[^,;]{0,40}?\bpa"
    r"|art\s+sla\s?-?\d*|behringer\s+ep\s?-?\d{3,4}|(?:power\s+amp(?:lifier)?s?))(?![a-z0-9])", re.I)


_PA_DSP = re.compile(
    r"(?<![a-z0-9])(?:soundweb|blu[\s-]?link|blu[\s-]?\d{2,3}"
    r"|biamp|tesira|nexia|audia"
    r"|symetrix\s+(?:jupiter|radius|edge|symnet|composer)|symnet"
    r"|zone[\s-]?pro|drive[\s-]?core)(?![a-z0-9])", re.I)


def is_pa_dsp(l):
    """Install-sound DSP (BSS Soundweb/BLU-link, Biamp, Symetrix Jupiter/Radius/Edge/SymNet, dbx ZonePRO, Crown DriveCore): a brand-only Telex term must not rescue it. Bare "Symetrix" (528E) is studio gear and not matched."""
    return bool(_PA_DSP.search(l.get("title") or ""))


def is_pa_install_gear(l):
    t = l.get("title") or ""
    if not t:
        return False
    return bool(_PA_INSTALL.search(t))


# Live-sound powered PA mixers / PA heads / karaoke (item 375): Behringer Europower PMP / EPA, Peavey XR
# heads, "powered mixer", "PA system", "PA speaker". Never rescued by a Telex term. Studio desks
# (Soundcraft EPM, Yamaha 01V, Mackie / SSL / API, Shure SCM) never match.
_PA_MIXER = re.compile(
    r"(?<![a-z0-9])(?:europower|euro\s+power|pmp\s?-?\d{3,4}\w{0,2}|epa\s?-?\d{2,4}\w{0,2}"
    r"|peavey\s+xr\s?-?\d{3,4}\w{0,2}|powered\s+mixers?|power\s+mixers?|pa\s+(?:systems?|speakers?|heads?|mixers?)"
    r"|karaoke)(?![a-z0-9])", re.I)


def is_pa_mixer(l):
    return bool(_PA_MIXER.search(l.get("title") or ""))


# Power tools (Bauer / Harbor Freight breaker hammers, demolition tools): not audio at all.
# Matches tool phrases, or a bare "15 Amp ... lb" tool pattern. Real audio titles never match.
_POWER_TOOL = re.compile(
    r"(?<![a-z0-9])(?:breaker\s+hammers?|jack\s?hammers?|demolition(?:\s+hammers?)?|hex\s+lower[\s-]?wall"
    r"|(?:ac|water|sump|well|fuel|oil|transfer|magnetic[\s-]drive)\s+pumps?|magnetic[\s-]drive"
    r"|(?:table|band|miter|mitre|radial[\s-]arm|circular|chop|scroll|panel)\s+saws?|wood\s?(?:lathe|planer|shaper)"
    r"|thickness\s+planer|jointer|drill\s+press|router\s+table"
    r"|\d{1,2}(?:\.\d)?\s?-?\s?amps?\b[^,;|]{0,40}?\d+\s?-?\s?lbs?)(?![a-z0-9])", re.I)


def is_power_tool(l):
    t = l.get("title") or ""
    if not t:
        return False
    return bool(_POWER_TOOL.search(t))


# Camera / drone / aviation gear (hot-shoe mounts, rigs, gimbals, intercoms, aircraft headsets):
# not studio audio. Real studio titles never match.
_CAMERA_AVIATION = re.compile(
    r"(?<![a-z0-9])(?:hot[\s-]?shoe|camera\s+rig|gimbal|drone|intercom|aviation"
    r"|headset\s*\(aircraft\))(?![a-z0-9])"
    # Camera bodies sold with a little mic ("Sony Alpha 7 IV Camera with Comica V30 Lite Microphone")
    r"|(?<![a-z0-9])(?:camera|camcorder)\s+(?:with|w/|body|kit|bundle)(?![a-z0-9])"
    r"|(?<![a-z0-9])(?:sony\s+)?(?:alpha\s*7|a7[rsc]?)\s*(?:iv|iii|ii|v|i)?\s+camera"
    r"|(?<![a-z0-9])eos\s*r\d+\w*(?![a-z0-9])", re.I)


def is_camera_aviation_gear(l):
    t = l.get("title") or ""
    if not t:
        return False
    return bool(_CAMERA_AVIATION.search(t))


# Side phrases: a Telex term that only appears inside one of these is not the main gear
# ("Legacy SSL Drivers", "works with SSL", "for SSL consoles"), so it doesn't count as wanted.
_SIDE = re.compile(
    r"(?:legacy\s+)?\S+\s+(?:drivers?|software|firmware)\b"
    r"|\b(?:compatible\s+with|works?\s+with|for(?!\s+sale\b))\b[^,;|()\-]*",
    re.I,
)


def wanted_by_main_gear(l):
    """True when a Telex term (l["wanted"]) matches the title outside any side phrase."""
    title = (l.get("title") or "")
    spans = [m.span() for m in _SIDE.finditer(title)]
    for t in l.get("wanted") or []:
        t = str(t or "").strip()
        if not t:
            continue
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", title, re.I):
            if not any(a <= m.start() and m.end() <= b for a, b in spans):
                return True
    return False


# Console parts: "Pair of Yamaha PM 1000 Modules" is a piece of a desk, not a whole console.
_PARTS_WORDS = re.compile(r"(?<![a-z0-9])(?:modules?|channel\s+strips?\s+only|console\s+parts?)(?![a-z0-9])", re.I)
_CONSOLE_GEAR = re.compile(
    r"(?<![a-z0-9])(?:yamaha\s+pm\s?-?\d+\w*|neve\s+console|ssl\s+console|ssl\s+sl\s?-?\d{4}|sl\s?-?4000"
    r"|api\s+console|trident|soundcraft|mackie|midas|allen\s*(?:&|and)\s*heath|harrison|amek)(?![a-z0-9])", re.I)
# 500-series / lunchbox modules are real studio gear, so they are never treated as console parts.
_LUNCHBOX = re.compile(r"500\s?-?\s?series|(?<![a-z0-9])500(?![a-z0-9])|lunch\s?box|(?<![a-z0-9])api\s?5\d\d\w?(?![a-z0-9])", re.I)


# "Yamaha PM 1000 Preamps & EQ's" (no "console" word) is the desk's guts being sold off.
_PARTS_PREAMP_EQ = re.compile(r"(?<![a-z0-9])(?:preamps|eq'?s|channel\s+strips?)(?![a-z0-9])", re.I)
_WHOLE_DESK = re.compile(r"(?<![a-z0-9])(?:consoles?|mixers?|mixing)(?![a-z0-9])", re.I)


def is_console_module(l):
    t = l.get("title") or ""
    if _LUNCHBOX.search(t) or not _CONSOLE_GEAR.search(t):
        return False
    if _PARTS_WORDS.search(t):
        return True
    return bool(_PARTS_PREAMP_EQ.search(t) and not _WHOLE_DESK.search(t))


# DAW controllers / control surfaces: a Telex term that only names the brand ("ssl") must not
# rescue these; only a term that itself names a controller (e.g. "UF8", "control surface") does.
_CONTROL = re.compile(
    r"(?<![a-z0-9])(?:control\s+surfaces?|daw\s+controllers?|midi\s+controllers?|uf\s?-?[18]|uc\s?-?1"
    r"|faderport|mackie\s+control|nucleus\s?2?|avid\s+s[1-6])(?![a-z0-9])", re.I)


def is_control_surface(l):
    return bool(_CONTROL.search(l.get("title") or ""))


def _wanted_names_control(l):
    return any(_CONTROL.search(str(t or "")) for t in l.get("wanted") or [])


# Full-size mixing consoles (16+ channels): Mackie / Soundcraft / Allen & Heath / Midas desks.
# They are real gear but not what Home's New / Local strips are for, so at show time they move
# to the "Preamps & consoles" strip (unless a Telex term names them). 500-series / lunchbox
# modules and small mixers (under 16 channels) are NOT big consoles.
_BIG_BRAND = re.compile(r"(?<![a-z0-9])(?:mackie|soundcraft|allen\s*(?:&|and|\+)?\s*heath|a\s?&\s?h|midas)(?![a-z0-9])", re.I)
_BIG_MODEL = re.compile(
    r"(?<![0-9$.,])(?:16|24|32|40|56)\s?[.\-x:\u2022]\s?[248](?![0-9])"  # Mackie 32.4, 24.4, 40.8
    r"|(?<![a-z0-9])(?:1604|1642|2404|3204|3208|4088|8\s?bus)(?![0-9])"  # Mackie 1604 VLZ, 24.8 ...
    r"|(?<![a-z0-9])(?:series\s?(?:5|five)|vi\s?\d|si\s?(?:expression|performer|impact)|ghost|venice|verona"
    r"|siena|legend|heritage|xl\s?[34]|gl\s?\d{4}|ml\s?\d{4}|zed\s?-?\d{3}|sq\s?-?\d|m\s?32)(?![a-z0-9])"
    r"|(?<![a-z0-9])onyx\s?(?:16|24|32|40)\d{2}[a-z]?(?![a-z0-9])"
    r"|(?<![a-z0-9])(?:ui|dl)\s?(?:16|24|32)(?![0-9])", re.I)
_BIG_NUM = re.compile(
    r"(?<![a-z0-9$.,#])(?:(?:fx|ui|tt|sr|zed|qu|dl|gb|onyx|signature|series|vi|si|ghost|venice|verona|siena|expression)\s?-?\s?)?"
    r"(\d{2,3})(?![0-9])(?!\s*(?:bit|khz|hz|gb|mb|k\b|v\b|w\b|watts?|\"|in\b|inch|yrs?|years?|mm|cm|lbs?|\u00b0|%))", re.I)
_BIG_CH = re.compile(r"(?<![0-9])(\d{2,3})\s?-?\s?(?:ch\b|channels?\b)", re.I)
_BIG_GENERIC = re.compile(r"mixing\s+(?:console|desk|board)|mixer|analog\s+(?:desk|console)|recording\s+(?:console|desk)", re.I)
_BIG_NOT = re.compile(
    r"(?<![a-z0-9])(?:cases?|covers?|manuals?|knobs?|faders?|power\s+supply|psu|stands?|bags?|replacement|cables?"
    r"|snakes?|stage\s?box|stagebox|meter\s?bridge|dust\s?cover|parts?|modules?|for\s+parts)(?![a-z0-9])", re.I)
_BIG_WITH = re.compile(
    r"(?<![a-z0-9])(?:with|w/|w|incl(?:uding|udes?)?|plus|and)\s+(?:an?\s+|the\s+|original\s+|road\s+|flight\s+|hard\s+|dust\s+|soft\s+)*"
    r"(?:cases?|covers?|manuals?|stands?|bags?|cables?|knobs?|power\s+supply|psu)(?![a-z0-9])", re.I)
_BIG_STAGEBOX = re.compile(r"(?<![a-z0-9])dl\s?(?:16|32|251|151|155)(?![0-9])", re.I)


# Broadcast / large-format desks whose titles carry no channel count ("SSL C10HD Broadcast Console").
_BCAST = re.compile(r"broadcast\s+(?:mixing|mixer|console)", re.I)
_BCAST_BRAND = re.compile(
    r"(?<![a-z0-9])(?:ssl|solid\s+state\s+logic|calrec|studer|lawo|euphonix|digico|harrison|amek|trident|neve|sony\s+oxf"
    r"|avid\s*(?:s6|s3|icon))(?![a-z0-9])", re.I)
_BCAST_WORD = re.compile(r"(?<![a-z0-9])(?:console|(?:mixing\s+|recording\s+)?desk|audio\s+mixer)(?![a-z0-9])", re.I)
_BCAST_NOT = re.compile(
    r"(?<![a-z0-9])(?:channel\s+strip|fusion|six|nucleus|alpha|bus\s+compressor|compressor|preamp|eq|module"
    r"|centerpiece|desktop)(?![a-z0-9])", re.I)
_SMALL_CH = re.compile(r"(?<![0-9])(?:[1-9]|1[0-5])\s?-?\s?(?:ch\b|channels?\b)", re.I)


def _is_broadcast_console(t):
    if _BCAST_NOT.search(t) or _SMALL_CH.search(t):  # a stated channel count under 16 is not a big desk
        return False
    if _BCAST.search(t):
        return True
    return bool(_BCAST_BRAND.search(t) and _BCAST_WORD.search(t))


def is_big_console(l):
    """True for full-size (16+ channel) mixing consoles. Pure title check; never raises."""
    try:
        t = l.get("title") or ""
        if not t or _LUNCHBOX.search(t):
            return False
        if _BIG_NOT.search(_BIG_WITH.sub(" ", t)):  # "Mixing Console with Case" is still the desk
            return False
        if _is_broadcast_console(t):
            return True
        brand = _BIG_BRAND.search(t)
        if brand:
            if _BIG_STAGEBOX.search(t) and not re.search(r"mackie", t, re.I):
                return False
            if _BIG_MODEL.search(t):
                return True
            for rx in (_BIG_NUM, _BIG_CH):
                for m in rx.finditer(t):
                    if 16 <= int(m.group(1)) <= 64:
                        return True
            return False
        if _BIG_GENERIC.search(t):
            return any(16 <= int(m.group(1)) <= 64 for m in _BIG_CH.finditer(t))
        return False
    except Exception:
        return False


_BRAND_ONLY = re.compile(
    r"(?:" + _BIG_BRAND.pattern + r"|" + _BCAST_BRAND.pattern + r")(?:\s+(?:" + _BIG_BRAND.pattern + r"|" + _BCAST_BRAND.pattern
    + r"))*", re.I)


def _wanted_names_console(l):
    """A Telex term rescues a big console only when it names more than a bare brand: a term
    like "SSL" matches every desk and every small SSL box, so it must not keep a console on New."""
    for t in l.get("wanted") or []:
        t = str(t or "").strip()
        if t and not _BRAND_ONLY.fullmatch(t):
            return True
    return False


def split_big_consoles(items, wanted=None):
    """Returns (kept, moved): big consoles go to `moved` unless starred, a mic-focus hit
    (a "mic" key), or named by a Telex term (a model or console name; a bare brand like "SSL"
    does not count). Nothing is deleted; same order."""
    kept, moved = [], []
    for l in items:
        try:
            named = _wanted_names_console(l) and (wanted_by_main_gear(l) or bool(wanted and wanted(l)))
            if is_big_console(l) and not l.get("favorite") and not l.get("mic") and not named:
                moved.append(l)
                continue
        except Exception:
            pass
        kept.append(l)
    return kept, moved


# Guitars / basses (the instrument itself): a Telex term that only matches a brand or a letter
# group inside the title ("SSL" in "Iceman ... PS60-SSL") must not rescue these; only a term that
# itself names an instrument ("iceman", "telecaster") does. Pedals, mics, preamps, Rhodes do not match.
_GUITAR = re.compile(
    r"(?<![a-z0-9])(?:iceman|stratocaster|telecaster|les\s+paul|fretboard|humbuckers?"
    r"|(?:electric|acoustic|bass|signature|semi[\s-]?hollow)\s+guitars?"
    r"|(?:ibanez|fender|gibson|epiphone|squier|esp|prs|jackson|gretsch)\s+(?:\S+\s+){0,3}?(?:guitars?|bass))"
    r"(?![a-z0-9])", re.I)


def is_guitar_body(l):
    return bool(_GUITAR.search(l.get("title") or ""))


def _wanted_names_guitar(l):
    return any(_GUITAR.search(str(t or "")) or re.search(r"(?i)\bguitar\b", str(t or ""))
               for t in l.get("wanted") or [])


# Non-audio hobby items (model trains, diecast, RC cars): a brand-only Telex term like "ssl" in
# "SSL&S B&O 2-8-2 Partial Kit" must not let them in. Only a star or a mic-focus hit keeps them.
_HOBBY = re.compile(
    r"(?<![a-z0-9])(?:locomotives?|rolling\s+stock|model\s+(?:train|railroad|rail\s?road)s?|railroads?|caboose"
    r"|(?:ho|n|o|z|s)[\s-]scale|diecast|die[\s-]cast|rc\s+(?:car|truck|crawler)s?"
    r"|a/?v\s+receivers?|home\s+(?:theat(?:er|re)|cinema)|soundbars?|surround\s+sound\s+receivers?"
    r"|b\s?&\s?o\s+(?:railroad|\d-\d+-\d)|(?<![\d/-])[024]-(?:4|6|8|10)-[0246](?![\d/-]))(?![a-z0-9])", re.I)


def is_hobby_junk(l):
    return bool(_HOBBY.search(l.get("title") or ""))


# Pumps / HVAC / plumbing / motors (item 304): "Koolair AC Pump PM1000-115 Magnetic Drive" matched the
# Yamaha-style "PM1000" Telex term. A bare "compressor" is studio gear, so it only counts next to
# air / refrigerant words. Only a Telex term that itself names a pump keeps these.
_PUMP_HVAC = re.compile(
    r"(?<![a-z0-9])(?:(?:ac|water|sump|well|pool|spa|fuel|oil|transfer|circulating|booster|centrifugal"
    r"|magnetic[\s-]drive)\s+pumps?|pumps?\s+motors?|magnetic[\s-]drive|centrifugal|pool\s+pumps?|hvac"
    r"|refrigerants?|(?:air|ac|a/c|refrigeration|scroll|piston)\s+compressors?)(?![a-z0-9])", re.I)


def is_pump_hvac(l):
    return bool(_PUMP_HVAC.search(l.get("title") or ""))


def _wanted_names_pump(l):
    return any(_PUMP_HVAC.search(str(t or "")) for t in l.get("wanted") or [])


# MIDI keyboard controllers / keyboards (item 304): "M-Audio Keystation 88 es". Not outboard studio
# gear; only a Telex term that itself names a keyboard keeps them.
_KEYBOARD = re.compile(
    r"(?<![a-z0-9])(?:keystation|midi\s+keyboards?|(?:keyboard|keys)\s+controllers?|controller\s+keyboards?"
    r"|(?:61|76|88)[\s-]?keys?|weighted\s+keys|(?:semi[\s-]?)?weighted\s+keyboard)(?![a-z0-9])", re.I)


def is_midi_keyboard(l):
    return bool(_KEYBOARD.search(l.get("title") or ""))


def _wanted_names_keyboard(l):
    return any(_KEYBOARD.search(str(t or "")) for t in l.get("wanted") or [])


# Sports / trading cards (item 342): "Topps 2026 NFL Topps Chrome ... 4-Card Lot Beck Ward" matched the
# "Ward-Beck" search. Sound/DSP/Dante/PCIe/expansion cards and card readers are not matched.
_SPORTS_CARD = re.compile(
    r"(?<![a-z0-9])(?:topps|panini|pokemon|pok[eé]mon|(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)[\s-]?cards?[\s-]+lots?"
    r"|cards?\s+lots?|refractors?|nfl|nba|mlb|nhl|rookie\s+cards?|trading\s+cards?|sports\s+cards?)(?![a-z0-9])", re.I)


def is_sports_card(l):
    return bool(_SPORTS_CARD.search(l.get("title") or ""))


# Look-alike names (item 343): searches that are also person names ("Ward-Beck", "Beck", "Lang") only
# count when the title also has an audio word. Show-time only.
_LOOKALIKE_NAMES = {"ward beck", "beck", "lang", "ward"}
_AUDIO_WORD = re.compile(
    r"(?<![a-z0-9])(?:mics?|microphones?|pre|preamps?|pres|compressors?|comp|limiters?|consoles?|mixers?|mixing|eq|equali[sz]ers?"
    r"|channel\s+strips?|strips?|modules?|racks?|500|api|lunchbox(?:es)?|amps?|amplifiers?|monitors?|speakers?|interfaces?"
    r"|audio|studio|analog|analogue|vintage|neve|ssl|tube|ribbon|outboard|fader|faders|input|inputs|channels?)(?![a-z0-9])", re.I)


def is_lookalike_name(l):
    """True when every matched search name is a look-alike person name and the title has no audio word."""
    names = [re.sub(r"[\s_-]+", " ", str(t or "")).strip().lower() for t in l.get("wanted") or []]
    names = [n for n in names if n]
    if not names or not all(n in _LOOKALIKE_NAMES for n in names):
        return False
    return not _AUDIO_WORD.search(l.get("title") or "")


# Home lighting / decor (pendant, swag, chandelier, sconce, mid-century lamps): not audio. Strong
# phrases always match; softer ones ("light fixture", "pull chain", mid century + lamp) are
# skipped when the title has a real audio word (mic / preamp / compressor / interface).
_LIGHT_STRONG = re.compile(
    r"(?<![a-z0-9])(?:pendant\s+(?:lights?|lamps?|lighting)|swag\s+(?:lights?|lamps?)|chandeliers?)(?![a-z0-9])", re.I)
_LIGHT_SOFT = re.compile(
    r"(?<![a-z0-9])(?:hanging\s+(?:lights?|lamps?)|lamp\s?shades?|sconces?|light\s+fixtures?|pull[\s-]chain"
    r"|mid[\s-]?century[^,;|]{0,60}?(?:lights?|lamps?|lighting))(?![a-z0-9])", re.I)
_LIGHT_AUDIO = re.compile(
    r"(?<![a-z0-9])(?:mics?|microphones?|pre-?amps?|compressors?|interfaces?)(?![a-z0-9])", re.I)


def is_lighting_decor(l):
    t = l.get("title") or ""
    if not t:
        return False
    if _LIGHT_STRONG.search(t):
        return True
    return bool(_LIGHT_SOFT.search(t)) and not _LIGHT_AUDIO.search(t)


def _wanted_names_lighting(l):
    return any(_LIGHT_STRONG.search(str(t or "")) or _LIGHT_SOFT.search(str(t or ""))
               for t in l.get("wanted") or [])


def drop_odd_gear(items, wanted=None, console_modules=False):
    """Returns items without synth/modular/CV-only boxes (and, when `console_modules`, console
    module / parts ads). Kept: starred, mic-focus hits (a "mic" key), and anything `wanted(item)`
    says a Telex term names. Never raises; on error the item is kept."""
    out = []
    for l in items:
        try:
            if is_control_surface(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_control(l):
                continue
            if is_hobby_junk(l) and not l.get("favorite") and not l.get("mic"):
                continue
            if is_sports_card(l) and not l.get("favorite"):
                continue
            if is_lookalike_name(l) and not l.get("favorite") and not l.get("mic"):
                continue
            if is_contradictory_dynamic(l) and not l.get("favorite"):
                continue
            if is_pump_hvac(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_pump(l):
                continue
            if is_midi_keyboard(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_keyboard(l):
                continue
            if is_lighting_decor(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_lighting(l):
                continue
            if is_guitar_body(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_guitar(l):
                continue
            odd = is_odd_gear(l) or is_field_recorder(l) or is_small_hobby_mixer(l) or is_headphone_or_single_speaker(l) \
                or is_conference_mic(l) or is_shotgun_mic(l) or is_usb_controller(l) or is_mic_shell(l) or is_handheld_vocal_mic(l) or is_headset_mic(l) or is_tape_machine(l) or is_guitar_amp_gear(l) or is_pa_install_gear(l) or is_power_tool(l) or is_camera_aviation_gear(l) or is_mic_accessory(l) or (console_modules and is_console_module(l))
            # A Telex term (e.g. "Pm1000") must not rescue a console part / channel-strip pair (item 180).
            if console_modules and is_console_module(l) and not (l.get("favorite") or l.get("mic")):
                continue
            if is_pa_dsp(l) and not (l.get("favorite") or l.get("mic")):
                continue
            # Shop machines (table saw "PM1000") are never rescued by a Telex term.
            if is_power_tool(l) and not (l.get("favorite") or l.get("mic")):
                continue
            # Live-sound PA mixers / heads are never rescued by a Telex term (item 375).
            if is_pa_mixer(l) and not (l.get("favorite") or l.get("mic")):
                continue
            if l.get("favorite") or l.get("mic") or not odd or (wanted and wanted(l)):
                out.append(l)
        except Exception:
            out.append(l)
    return out


# Live-sound mixers (item 181): 16+ channel desks from the live brands and Mackie SR / Soundcraft
# Spirit / Yamaha MG-style mixers are not what Home is for. A studio word in the title keeps them.
_LIVE_MODEL = re.compile(
    r"(?<![a-z0-9])(?:mackie\s+(?:sr|profx|cfx|dfx)\s?-?\s?\d|soundcraft\s+(?:spirit|efx|signature|notepad|gigrac|ui\s?\d)"
    r"|yamaha\s+(?:mg\s?-?\s?\d|mgp\s?\d|emx|stagepas)|behringer\s+(?:xenyx\s+)?(?:qx|x32))", re.I)
_STUDIO_WORD = re.compile(r"(?<![a-z0-9])(?:summing|mastering|tracking)(?![a-z0-9])", re.I)


def is_live_mixer(l):
    """True for live-sound mixers / 16+ channel live-brand desks, unless a studio word is in the title."""
    try:
        t = l.get("title") or ""
        if not t or _LUNCHBOX.search(t) or _STUDIO_WORD.search(t):
            return False
        if _LIVE_MODEL.search(t):
            return True
        return bool(_BIG_BRAND.search(t) and is_big_console(l))
    except Exception:
        return False


# Summing mixers / monitor controllers (item 246): Dangerous Music and Neve boxes that sit at the
# end of the chain. Tag only, so they are not read as channel gear (a preamp). Never hides anything.
_SUMMING_BRAND = re.compile(r"(?<![a-z0-9])(?:dangerous(?:\s+music)?|neve)(?![a-z0-9])", re.I)
_SUMMING_MODEL = re.compile(
    r"(?<![a-z0-9])(?:summing|monitor\s+(?:controller|section)|2[\s-]?bus(?:\s+lt)?|d[\s-]?box|liaison"
    r"|monitor\s+(?:st|sr)|8816|8804|5059)(?![a-z0-9])", re.I)
SUMMING_TAG = "Summing / monitoring, not a preamp"


def summing_tag(l):
    """SUMMING_TAG for a Dangerous Music / Neve summing mixer or monitor controller ad, else ''."""
    try:
        t = l.get("title") or ""
        if _SUMMING_BRAND.search(t) and _SUMMING_MODEL.search(t):
            return SUMMING_TAG
    except Exception:
        pass
    return ""


def drop_live_mixers(items):
    """Show-time only: live mixers leave Home strips. Starred ads and mic-focus hits stay."""
    out = []
    for l in items:
        try:
            if is_live_mixer(l) and not l.get("favorite") and not l.get("mic"):
                continue
        except Exception:
            pass
        out.append(l)
    return out
