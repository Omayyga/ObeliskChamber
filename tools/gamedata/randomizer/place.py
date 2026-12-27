"""The second Eshmel's own slot ([rand] randomize_eshmel): new rows, added before any other edit.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_place.cpp.
"""
import gamedata_bin
import gamedata_edit

from . import classes as rc
from .common import F_AID, F_GENDER, F_IDENT, F_NAME, fnv1a64
from .titles import F_PROFILE, F_TITLE, TITLE_LABELS
from .units import KASUMI_IDENT, STAND_IDENT, myEshmel

PLACE_PID = "PID_SC00_15_カスミ"   # [Kasumi]
PLACE_PROFILE = "PRF_カスミ"   # [Kasumi]
STAND_PID = "PID_SC00_15_カスミ2"   # [Kasumi 2]
STAND_PROFILE = "PRF_カスミ2"   # [Kasumi 2]
PLACE_MAP = "Dispos/SC00_15.bin"
LEFT, MIDDLE, RIGHT = (14, 14), (15, 14), (16, 14)
PLACE_CLASS = "JID_ザ・トライデント"   # [The Trident]
PLACE_WEAPON = "IID_闇槍ヴェンデッタ"   # [Dark Vendetta]

# >> what a Master class carries here: the best that is neither cursed nor legendary, forged up to +3 <<
SILVER = {"IID_銀の剣", "IID_銀の槍", "IID_銀の斧", "IID_銀の弓", "IID_銀の籠手"}   # [Silver] Sword, Spear, Axe, Bow, Gauntlets
# >> without a weapon type: strong, accurate and more than one cast <<
BLACK_SPELLS = ["IID_エクスカリバー", "IID_アロー", "IID_デスΓ", "IID_硝子の車輪", "IID_アイスブレード"]   # [Excalibur], [Sagittae], [Death], [Glass Wheel], [Ice Blade]
WHITE_SPELLS = ["IID_オーラ", "IID_スターライト"]   # [Aura], [Starlight]

BASE_RECORD = "PID_SC00_15_ホーリーランサー"   # [Sentinel]
SKILL_RECORD = "PID_SC00_15_セオドラ"   # [Theodora]
BASE_ROW = "PID_SC00_15_バトルマスター"   # [Battlemaster]
BLANK_PROFILE = "PRF_コン・ムー"   # [Kumos]; no birthday, career or gifts

GROUP = "Enemy"
HOLDS = "AI_AC_AttackRange"
USES_ARTS = ("AI_AT_ArtsAttack", "1")


class Place:
    def __init__(self, ident, pid, profile, look, at):
        self.ident, self.pid, self.profile, self.look, self.at = ident, pid, profile, look, at
        self.weapon = PLACE_WEAPON


def places(look):
    """look: the second Eshmel's, or None."""
    if look is None:
        return [Place(STAND_IDENT, STAND_PID, STAND_PROFILE, myEshmel(), MIDDLE)]
    if look.hood:
        return [Place(KASUMI_IDENT, PLACE_PID, PLACE_PROFILE, look, MIDDLE)]
    return [Place(KASUMI_IDENT, PLACE_PID, PLACE_PROFILE, look, LEFT), Place(STAND_IDENT, STAND_PID, STAND_PROFILE, myEshmel(), RIGHT)]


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


def add_person(data, place):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("個人")   # [person]
    recs = {b.key(r): r for r in t.records()}
    skilled = recs[SKILL_RECORD]
    e = gamedata_edit.Editor(data)
    rec = _add_record(b, t, e, recs[BASE_RECORD], place.pid)

    for name, text in ((F_NAME, place.look.mpid()), (F_IDENT, place.ident), (F_AID, place.look.aid()), (rc.F_CLASS, PLACE_CLASS),
                       (F_PROFILE, place.profile)):
        e.set_ptr(rec + t.field(name).off, text)
    for name in ("死亡タイプ", "相対成長"):   # [death type], [relative level]
        off = t.field(name).off
        e.data[rec + off] = b.d[gamedata_bin.HEADER + skilled + off]
    e.data[rec + t.field(F_GENDER).off] = place.look.gender()

    skills, variant = t.field("強制スキル").off, t.field("バリエーション").off   # [forced abilities], [variation]
    e.u32(rec + skills, b.u32(skilled + skills))
    e.copy_ptr(rec + skills + 8, skilled + skills + 8)
    e.clear_ptr(rec + variant)
    e.data[rec + variant:rec + variant + 8] = bytes(8)
    return e.build()


def add_unit(data, place):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("配置")   # [placement]
    n = next(i for i, (name, _) in enumerate(t.groups) if name == GROUP)
    rows = t.groups[n][1]
    f = {name: t.field(name).off for name in ("個人", "配置X", "配置Z", "アイテム１", "条件", "攻撃", "攻撃引数")}   # [person], [place], [item], [condition], [attack], [its argument]
    source = next(r for r in rows if b.string(r + f["個人"]) == BASE_ROW)
    first = b.ptr(next(o for o, name in b.labels if name == t.name) + 0x28)
    e = gamedata_edit.Editor(data)
    rec = rows[-1] + t.rec_size
    _add_row(b, t, e, source, rec, GROUP, first + 0x30 * n + 0x10, False)

    for name, text in (("個人", place.pid), ("アイテム１", place.weapon), ("条件", HOLDS), ("攻撃", USES_ARTS[0]), ("攻撃引数", USES_ARTS[1])):
        e.set_ptr(rec + f[name], text)
    e.data[rec + f["配置X"]], e.data[rec + f["配置Z"]] = place.at
    return e.build()


def add_profile(data, place):
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(F_PROFILE)
    e = gamedata_edit.Editor(data)
    rec = _add_record(b, t, e, next(r for r in t.records() if b.key(r) == BLANK_PROFILE), place.profile)
    e.set_ptr(rec + t.field(F_TITLE).off, TITLE_LABELS[KASUMI_IDENT + "Hood" if place.look.hood else KASUMI_IDENT])
    return e.build()


def addAll(edit, data, crowd):
    for place in crowd:
        data = edit(data, place)
    return data


def drawMaster(person, seed, jobs, weapons):
    """The second Eshmel's slot, once somebody else is in it: a Master class and a weapon for it.
    Returns (bytes, weapon, class)."""
    b = gamedata_bin.GameDataBin(bytes(person))
    t = b.table("個人")   # [person]
    rec = next(r for r in t.records() if b.key(r) == PLACE_PID)
    female = b.d[gamedata_bin.HEADER + rec + t.field(F_GENDER).off] == rc.FEMALE
    ident = KASUMI_IDENT
    draw = rc.draw_character(seed, ident, jobs, female)
    while jobs.tier_of(draw.line[rc.MASTER]) != rc.MASTER:   # the Elephant Rider's line has none
        ident += "+"
        draw = rc.draw_character(seed, ident, jobs, female)
    job = draw.line[rc.MASTER]
    least = jobs.by_key[job].least

    rng = rc.rng_for(seed, "place|" + PLACE_PID)
    silver = rc.pick_weapon(rng, weapons, jobs, job, least, draw.boons, exclude={w.key for w in weapons.list} - SILVER)
    if silver is not None:
        weapon = rc.upgrade(rng, silver, rc.map_stage("SC00_15"))
    else:
        spells = BLACK_SPELLS if least[rc.BLACK] else WHITE_SPELLS
        weapon = spells[rng.next() % len(spells)]

    e = gamedata_edit.Editor(person)
    e.set_ptr(rec + t.field(rc.F_CLASS).off, job)
    return e.build(), weapon, job


def place_line(name, crowd, out):
    return "randomizer: %s: %d rows added (fnv1a64 %016x)" % (name, len(crowd), fnv1a64(out))


def masterLine(job, weapon, out):
    return "randomizer: Person.bin: the second Eshmel's slot: %s, %s (fnv1a64 %016x)" % (rc.class_name(job), weapon, fnv1a64(out))
