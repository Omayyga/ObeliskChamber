"""The second Eshmel's own place ([rand] randomize_eshmel): a miniboss in front of Balor in Balor's Last Stand.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_place.cpp.

Three new rows, added before any other edit: a character, a unit on the map and a profile, which holds the title.
With the units on, the place joins the pool as a slot: whoever is drawn for it stands there.
"""
import gamedata_bin
import gamedata_edit

from .common import F_AID, F_GENDER, F_IDENT, F_NAME, fnv1a64
from .titles import F_PROFILE, F_TITLE, TITLE_LABELS
from .units import KASUMI_AID, KASUMI_IDENT

PLACE_PID = "PID_SC00_15_カスミ"   # [Kasumi]
PLACE_PROFILE = "PRF_カスミ"   # [Kasumi]
PLACE_MAP = "Dispos/SC00_15.bin"
PLACE_AT = (15, 14)   # between Balor and his guards
PLACE_CLASS = "JID_ザ・トライデント"   # [The Trident]
PLACE_WEAPON = "IID_闇槍ヴェンデッタ"   # [Dark Vendetta]

# >> a soldier of this fight has no stats of its own, only its class's; the boss skills and level are the lords' <<
SOLDIER = "PID_SC00_15_ホーリーランサー"   # [Sentinel]
LORD = "PID_SC00_15_セオドラ"   # [Theodora]
GUARD = "PID_SC00_15_バトルマスター"   # [Battlemaster]
BLANK_PROFILE = "PRF_コン・ムー"   # [Kumos]; no birthday, career or gifts

ENEMIES = "Enemy"
HOLDS = "AI_AC_AttackRange"   # stands still until someone is in reach
USES_ARTS = ("AI_AT_ArtsAttack", "1")


def _add_row(b, t, e, src, at, key, count_at, label):
    """A copy of record src at `at`, right behind its table's or group's last one."""
    last = at - t.rec_size
    e.u32(count_at, b.u32(count_at) + 0x10000)
    e.insert(at, bytes(b.d[gamedata_bin.HEADER + src:gamedata_bin.HEADER + src + t.rec_size]))
    e.copy_ptrs([(at + o, src + o) for o in range(0, t.rec_size, 8) if src + o in b.ptrs])
    e.u32(at + 0x10, b.u32(last + 0x10) + 1)
    e.u32(at + 0x14, b.u32(last + 0x14) + 0x10000)
    e.set_ptr(at + 8, key)
    if label:
        e.add_label(at, key)


def _add_record(b, t, e, src, key):
    recs = list(t.records())
    at = recs[-1] + t.rec_size
    _add_row(b, t, e, src, at, key, next(o for o, name in b.labels if name == t.name) + 0x10, True)
    return at


def add_person(data, look):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("個人")   # [person]
    recs = {b.key(r): r for r in t.records()}
    lord = recs[LORD]
    e = gamedata_edit.Editor(data)
    rec = _add_record(b, t, e, recs[SOLDIER], PLACE_PID)

    for name, text in ((F_NAME, look.mpid()), (F_IDENT, KASUMI_IDENT), (F_AID, KASUMI_AID), ("兵種", PLACE_CLASS), (F_PROFILE, PLACE_PROFILE)):   # [class]
        e.set_ptr(rec + t.field(name).off, text)
    for name in ("死亡タイプ", "相対成長"):   # [death type], [relative level]
        off = t.field(name).off
        e.data[rec + off] = b.d[gamedata_bin.HEADER + lord + off]
    e.data[rec + t.field(F_GENDER).off] = look.gender()

    skills, variant = t.field("強制スキル").off, t.field("バリエーション").off   # [forced abilities], [variation]
    e.u32(rec + skills, b.u32(lord + skills))
    e.copy_ptr(rec + skills + 8, lord + skills + 8)
    e.clear_ptr(rec + variant)
    e.data[rec + variant:rec + variant + 8] = bytes(8)
    return e.build()


def add_unit(data):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("配置")   # [placement]
    n = next(i for i, (name, _) in enumerate(t.groups) if name == ENEMIES)
    rows = t.groups[n][1]
    f = {name: t.field(name).off for name in ("個人", "配置X", "配置Z", "アイテム１", "条件", "攻撃", "攻撃引数")}   # [person], [place], [item], [condition], [attack], [its argument]
    guard = next(r for r in rows if b.string(r + f["個人"]) == GUARD)
    first = b.ptr(next(o for o, name in b.labels if name == t.name) + 0x28)
    e = gamedata_edit.Editor(data)
    rec = rows[-1] + t.rec_size
    _add_row(b, t, e, guard, rec, ENEMIES, first + 0x30 * n + 0x10, False)

    for name, text in (("個人", PLACE_PID), ("アイテム１", PLACE_WEAPON), ("条件", HOLDS), ("攻撃", USES_ARTS[0]), ("攻撃引数", USES_ARTS[1])):
        e.set_ptr(rec + f[name], text)
    e.data[rec + f["配置X"]], e.data[rec + f["配置Z"]] = PLACE_AT
    return e.build()


def add_profile(data, look):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(F_PROFILE)
    e = gamedata_edit.Editor(data)
    rec = _add_record(b, t, e, next(r for r in t.records() if b.key(r) == BLANK_PROFILE), PLACE_PROFILE)
    e.set_ptr(rec + t.field(F_TITLE).off, TITLE_LABELS[KASUMI_IDENT + "Hood" if look.hood else KASUMI_IDENT])
    return e.build()


def place_line(name, out):
    return "randomizer: %s: the second Eshmel's place added (fnv1a64 %016x)" % (name, fnv1a64(out))
