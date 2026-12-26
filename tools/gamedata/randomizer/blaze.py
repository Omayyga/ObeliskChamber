"""Blaze Arts and Overblaze animations: whoever takes a slot that has them gets that slot's.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_blaze.cpp.

Those with an Overblaze animation of their own keep it. Swaps between a man and a woman are left out: their skeletons differ.
"""
import gamedata_bin
import gamedata_edit

from .assets import MAHNA_AID, UNDERWORLD
from .common import fnv1a64
from .units import KASUMI_AID

T_ANIMSET = "AnimSet(バトル用)"   # バトル用 [for battle]
MOTIONS = ("BlazeArts1", "BlazeArts2", "BlazeArts3")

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


def blazeSwaps(mapping):
    return [(o.aid, r.aid, "%s -> %s" % (o.ident, r.ident)) for o, r in mapping
            if o.aid in SLOTS and o.ident != r.ident and r.aid and o.gender == r.gender]


def applySets(data):
    """Adds the new sets to AnimSet.bin."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_ANIMSET)
    recs = list(t.records())
    rows = {b.key(r): r for r in recs}
    if not all(src in rows and new not in rows for src, new in NEW_SETS.items()):
        return bytes(data), 0

    fields = [t.field(n).off for n in MOTIONS]
    end, size, count = recs[-1] + t.rec_size, t.rec_size, len(recs)
    lastRow = b.u32(recs[-1] + 0x14) >> 16
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == T_ANIMSET) + 0x10, (count + len(NEW_SETS)) << 16)
    e.insert(end, bytes(size * len(NEW_SETS)))

    for i, (src, new) in enumerate(NEW_SETS.items()):
        rec, old = end + size * i, rows[src]
        e.set_ptr(rec + 8, new)
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (lastRow + 1 + i) << 16 | (b.u32(old + 0x14) & 0xFFFF))

        for off in fields:
            motion = b.string(old + off)
            if motion:   # "&" stands for the set's own name -> write the source's
                e.set_ptr(rec + off, src + "&" if motion == "&" else src + "_" + motion[1:])
        e.add_label(rec, new)
    return e.build(), len(NEW_SETS)


def lookEntries(swaps):
    out = []
    for slot, rep, _ in swaps:
        own, others = SLOTS[slot]
        keeps = rep == KASUMI_AID or (rep in SLOTS and rep not in NO_OVERBLAZE)
        for terms, name in [([rep], own)] + [([rep, term], name) for term, name in others]:
            out.append((terms, NEW_SETS.get(name, name) if keeps else name))
    return out


def applyLooks(data, swaps):
    """The entries go to the end of AssetTable.bin's table, where they win."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("アセットテーブル")   # アセットテーブル [asset table]
    if not {"条件", "アニメ"} <= {f.name for f in t.fields}:   # 条件 [condition], アニメ [animations]
        return bytes(data), 0
    cond, anim = t.field("条件").off, t.field("アニメ").off
    recs, size = list(t.records()), t.rec_size
    onlyAnim = {cond + 8, anim + 8}
    template = next((r for r in recs if {o for o in range(0, size, 8) if r + o in b.ptrs} == onlyAnim), None)
    entries = lookEntries(swaps)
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
        ", ".join(names for _, _, names in swaps) or "no swap within one sex", n, fnv1a64(edited))
