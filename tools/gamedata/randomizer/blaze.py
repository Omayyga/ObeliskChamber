"""Blaze Arts and Overblaze animations: whoever takes a slot that has them gets that slot's.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_blaze.cpp.

Those with an Overblaze animation of their own keep it.
Men and women have different skeletons, so a swap between them plays a copy of the motions, fitted to the other one.
"""
import struct

import gamedata_bin
import gamedata_edit

from .assets import MAHNA_AID, UNDERWORLD
from .common import fnv1a64
from .units import KASUMI_AID, SECOND_AID

T_ANIMSET = "AnimSet(バトル用)"   # バトル用 [for battle]
MOTIONS = ("BlazeArts1", "BlazeArts2", "BlazeArts3")
OVERBLAZE = "OverBlaze1"

COHEN_AID = "AID_コーエン"   # コーエン [Cohen]

# >> each slot's animation set, then the ones it has on a condition <<
SLOTS = {
    "AID_カイ": ("AB_017MA_W0", [("AID_カイ1章", "AB_717MA_W0")]),   # カイ [Cai], 1章 [chapter 1]
    "AID_ベルトラン": ("AB_018MA_W0", []),   # ベルトラン [Bertrand]
    "AID_ディートリヒ": ("AB_019MA_W0", []),   # ディートリヒ [Dietrich]
    "AID_タリムーン": ("AB_020MA_W0", [(UNDERWORLD, "AB_020bMA_W0"), ("AID_タリムーン冥将", "AB_020bMA_W0")]),   # タリムーン [Talimun], 冥将 [Underworld general]
    "AID_オルヘル": ("AB_021FA_W0", []),   # オルヘル [Orchel]
    "AID_セオドラ": ("AB_022FA_W0", []),   # セオドラ [Theodora]
    "AID_レダ": ("AB_023FA_W0", [(UNDERWORLD, "AB_023bFA_W0"), ("AID_レダ冥将", "AB_023bFA_W0")]),   # レダ [Leda], 冥将 [Underworld general]
    "AID_アナトリア": ("AB_024FA_W0", []),   # アナトリア [Anatolia]

    MAHNA_AID: ("AB_104kFA_W0", [(UNDERWORLD, "AB_104mFA_W0"), ("AID_マリア冥将", "AB_104mFA_W0")]),   # マリア [Maria], 冥将 [Underworld general]
    COHEN_AID: ("AB_175MA_W0", []),
}
NO_OVERBLAZE = (MAHNA_AID, COHEN_AID)

# >> new sets with only the Blaze Arts, for those who keep their own Overblaze; Mahna's sets hold her idle and dance too <<
NEW_SETS = {
    "AB_017MA_W0": "AB_017kMA_W0", "AB_717MA_W0": "AB_717kMA_W0", "AB_018MA_W0": "AB_018kMA_W0", "AB_019MA_W0": "AB_019kMA_W0",
    "AB_020MA_W0": "AB_020kMA_W0", "AB_021FA_W0": "AB_021kFA_W0", "AB_022FA_W0": "AB_022kFA_W0", "AB_023FA_W0": "AB_023kFA_W0",
    "AB_024FA_W0": "AB_024kFA_W0", "AB_104FA_W0": "AB_104kFA_W0", "AB_104bFA_W0": "AB_104mFA_W0",
}

# >> the sets' motion files; each gets a copy for the other sex <<
FILES = {
    "AB_017MA_W0": ("BlazeArts1", "BlazeArts2", OVERBLAZE), "AB_717MA_W0": ("BlazeArts1",), "AB_018MA_W0": ("BlazeArts1", OVERBLAZE),
    "AB_019MA_W0": ("BlazeArts1", "BlazeArts2", OVERBLAZE), "AB_020MA_W0": ("BlazeArts1", OVERBLAZE), "AB_020bMA_W0": ("BlazeArts1",),
    "AB_021FA_W0": ("BlazeArts1", "BlazeArts2", OVERBLAZE), "AB_022FA_W0": ("BlazeArts1", "BlazeArts2", OVERBLAZE),
    "AB_023FA_W0": ("BlazeArts1", "BlazeArts2", OVERBLAZE), "AB_023bFA_W0": ("BlazeArts1", "BlazeArts2"),
    "AB_024FA_W0": ("BlazeArts1", "BlazeArts2", "BlazeArts3", OVERBLAZE), "AB_104FA_W0": ("BlazeArts1",),
    "AB_104bFA_W0": ("BlazeArts1",), "AB_175MA_W0": ("BlazeArts1",),
}
BODIES = {"M": "AB_999MA_W0_IdleLoop", "F": "AB_999FA_W0_IdleLoop"}   # the bone positions are read from these

# >> what sits on the ground, not on another bone: the hip is scaled by the leg length, the others only in height <<
HIP = "Jnt_C_Hip"
GROUND_BONES = ("Loc_C_Center", "Loc_L_Camera", "Loc_R_Camera", "Loc_Reserve")
ROOT_BONES = ("Grp_Jnt", "Loc_C_Trans")   # the unit's own place on the map stays
LEG_BONES = ("Jnt_L_Leg2", "Jnt_L_Foot")
BONE_SIZE, CURVE_SIZE, POSITION = 56, 48, 0x10


def otherSex(name):
    """AB_017MA_W0 -> AB_017FA_W0; also for a motion of the set."""
    at = name.index("A_W") - 1
    return name[:at] + {"M": "F", "F": "M"}[name[at]] + name[at + 1:]


def motionPath(name):
    _, body, weapon, _ = name.split("_")
    return "Animation/AB/%s/%s/%s.bfres.zst" % (body, weapon, name)


def motionBones(data):
    head = data.index(b"FSKA")
    first, count = struct.unpack_from("<Q", data, head + 0x28)[0], struct.unpack_from("<H", data, head + 0x4C)[0]
    out = {}
    for rec in range(first, first + BONE_SIZE * count, BONE_SIZE):
        name, curves, base = struct.unpack_from("<3Q", data, rec)
        size = struct.unpack_from("<H", data, name)[0]
        out[data[name + 2:name + 2 + size].decode()] = (base, [curves + CURVE_SIZE * k for k in range(data[rec + 46])])
    return out


def bonePositions(data):
    return {name: struct.unpack_from("<3f", data, base + 28) for name, (base, _) in motionBones(data).items()}


def fitMotion(data, name, own, other):
    """A copy of the motion for the other sex."""
    out = bytearray(data.replace(name.encode(), otherSex(name).encode()))
    ratio = sum(abs(other[b][0]) for b in LEG_BONES) / sum(abs(own[b][0]) for b in LEG_BONES)

    for bone, (base, curves) in motionBones(data).items():
        scaled = (0, 1, 2) if bone == HIP else (1,) if bone.startswith(GROUND_BONES) else ()
        if not scaled and (bone in ROOT_BONES or bone not in own or bone not in other):
            continue

        for axis in range(3):
            factor = ratio if axis in scaled else 1.0
            shift = 0.0 if scaled else other[bone][axis] - own[bone][axis]
            at = base + 28 + 4 * axis
            struct.pack_into("<f", out, at, struct.unpack_from("<f", data, at)[0] * factor + shift)

            for curve in curves:
                if struct.unpack_from("<I", data, curve + 20)[0] == POSITION + 4 * axis:
                    step, offset, delta = struct.unpack_from("<3f", data, curve + 32)
                    struct.pack_into("<3f", out, curve + 32, step * factor, offset * factor + shift, delta * factor)
    return bytes(out)


def fitMotions(load):
    """All of them, or none when a file is missing."""
    try:
        bodies = {sex: bonePositions(load(motionPath(name))) for sex, name in BODIES.items()}
        names = [src + "_" + m for src, motions in FILES.items() for m in motions]
        sexes = {name: name[name.index("A_W") - 1] for name in names}
        return {otherSex(name): fitMotion(load(motionPath(name)), name, bodies[sex], bodies["F" if sex == "M" else "M"])
                for name, sex in sexes.items()}
    except FileNotFoundError:
        return {}


def blazeSwaps(mapping):
    return [(o.aid, r.aid, "%s -> %s" % (o.ident, r.ident), o.gender != r.gender) for o, r in mapping
            if o.aid in SLOTS and o.ident != r.ident and r.aid]


def newSets():
    out = [(src, new, MOTIONS) for src, new in NEW_SETS.items()]
    out += [(src, otherSex(src), MOTIONS + (OVERBLAZE,)) for src in FILES if src not in ("AB_104FA_W0", "AB_104bFA_W0")]
    return out + [(src, otherSex(new), MOTIONS) for src, new in NEW_SETS.items()]


def applySets(data):
    """Adds the new sets to AnimSet.bin."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_ANIMSET)
    recs = list(t.records())
    rows = {b.key(r): r for r in recs}
    sets = newSets()
    if not all(src in rows and new not in rows for src, new, _ in sets):
        return bytes(data), 0

    end, size, count = recs[-1] + t.rec_size, t.rec_size, len(recs)
    lastRow = b.u32(recs[-1] + 0x14) >> 16
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == T_ANIMSET) + 0x10, (count + len(sets)) << 16)
    e.insert(end, bytes(size * len(sets)))

    for i, (src, new, motions) in enumerate(sets):
        rec, old = end + size * i, rows[src]
        e.set_ptr(rec + 8, new)
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (lastRow + 1 + i) << 16 | (b.u32(old + 0x14) & 0xFFFF))

        for m in motions:
            off = t.field(m).off
            motion = b.string(old + off)
            if not motion:
                continue
            if motion.startswith("&"):   # "&" stands for the set's own name -> write the source's
                motion = src + "&" if motion == "&" else src + "_" + motion[1:]
            e.set_ptr(rec + off, motion if new[-5] == src[-5] else otherSex(motion))
        e.add_label(rec, new)
    return e.build(), len(sets)


def lookEntries(swaps):
    out = []
    for slot, rep, _, crossed in swaps:
        own, others = SLOTS[slot]
        keeps = rep in (KASUMI_AID, SECOND_AID) or (rep in SLOTS and rep not in NO_OVERBLAZE)
        for terms, name in [([rep], own)] + [([rep, term], name) for term, name in others]:
            name = NEW_SETS.get(name, name) if keeps else name
            out.append((terms, otherSex(name) if crossed else name))
    return out


def applyLooks(data, swaps):
    return addLooks(data, lookEntries(swaps))


def addLooks(data, entries):
    """The entries go to the end of AssetTable.bin's table, where they win."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("アセットテーブル")   # アセットテーブル [asset table]
    if not {"条件", "アニメ"} <= {f.name for f in t.fields}:   # 条件 [condition], アニメ [animations]
        return bytes(data), 0
    cond, anim = t.field("条件").off, t.field("アニメ").off
    recs, size = list(t.records()), t.rec_size
    onlyAnim = {cond + 8, anim + 8}
    template = next((r for r in recs if {o for o in range(0, size, 8) if r + o in b.ptrs} == onlyAnim), None)
    if template is None or not entries:
        return bytes(data), 0

    H, end, count = gamedata_bin.HEADER, recs[-1] + size, len(recs)
    lastRow = b.u32(recs[-1] + 0x14) >> 16
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == "アセットテーブル") + 0x10, (count + len(entries)) << 16)
    e.insert(b.data_size, bytes(sum(24 + 8 * len(terms) for terms, _ in entries)))
    e.insert(end, bytes(b.d[H + template:H + template + size]) * len(entries))

    lists = b.data_size + size * len(entries)
    for i, (terms, name) in enumerate(entries):
        rec = end + size * i
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (lastRow + 1 + i) << 16)

        e.u32(rec + cond, 1 | 16 << 16)
        e.set_ptr(rec + cond + 8, lists)
        e.u32(lists, len(terms) | 8 << 16)
        e.set_ptr(lists + 8, lists + 16)
        for k, term in enumerate(terms):
            e.set_ptr(lists + 16 + 8 * k, term)
        lists += 16 + 8 * len(terms)

        e.u32(rec + anim, 1 | 8 << 16)
        e.set_ptr(rec + anim + 8, lists)
        e.set_ptr(lists, name)
        lists += 8
    return e.build(), len(entries)


def setsLine(n, edited):
    return "randomizer: AnimSet.bin: %d Blaze Arts sets added (fnv1a64 %016x)" % (n, fnv1a64(edited))


def looksLine(swaps, n, edited):
    return "randomizer: AssetTable.bin: Blaze Arts: %s; %d look entries (fnv1a64 %016x)" % (
        ", ".join(names + (" (fitted)" if crossed else "") for _, _, names, crossed in swaps) or "none", n, fnv1a64(edited))


def motionsLine(motions):
    total = 0
    for data in motions.values():
        total ^= fnv1a64(data)
    return "randomizer: Animation: %d Blaze Arts motions fitted to the other sex (fnv1a64 %016x)" % (len(motions), total)
