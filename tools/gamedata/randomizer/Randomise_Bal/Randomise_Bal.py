"""Second records of the recruitable characters ([rand] randomize_bal), made from the finished files after every other part.
Runtime twin: runtime/games/ObeliskChamber/randomizer/Randomise_Bal/Randomise_Bal.cpp.
"""
import gamedata_bin
import gamedata_edit

from .. import classes as rc
from ..common import F_AID, F_CARRY, F_GENDER, F_IDENT, F_NAME, F_PERSON, T_PERSON, T_PLACE, fnv1a64
from ..place import BASE_RECORD, WHITE_SPELLS, lineDraw

# >> the recruitable characters of the pool, by the Master class their level-up plan ends in <<
MASTERS = {
    "JID_ソードマスター": "Max Dit Lou Naz Guj Gra",   # [Swordmaster]
    "JID_マスターアーチ": "Pet Lil Ini Asw",   # [Bow Adept]
    "JID_ホーリーランサー": "Hur Esm Seo Kra",   # [Sentinel]
    "JID_ハイエピタフ": "Bon Sci Cle",   # [High Savant]
    "JID_ボウナイト": "Hal",   # [Bow Knight]
    "JID_シャドーシーカー": "Die Urs Led Pep Nuz Kir",   # [Shadow Seeker]
    "JID_トリックスター": "Tal",   # [Trickster]
    "JID_バトルマスター": "Bel Mic Sim Dai Zac Maj Tah",   # [Battlemaster]
    "JID_フォートレス": "Gol Jas",   # [Castle Knight]
    "JID_バトルモンク": "Moo Tro Noc",   # [War Monk]
    "JID_ドルイド": "Dan Fab Anh Kou Mys",   # [Druid]
    "JID_ワイズマン": "Tia Orh Oly Sar Sop",   # [Wiseman]
    "JID_覚者": "Yan",   # [Awakened]
    "JID_オリハルディア": "Kai Gat Iio Hri",   # [Orichaldia]
    "JID_グレートナイト": "Tob Buc Nat",   # [Great Knight]
    "JID_セーレ": "Nin",   # [Seere]
    "JID_ヴァルキュリウム": "Fia",   # [Valkyrium]
    "JID_バイヴ・カハ": "Ned",   # [Badhbh Cath]
    "JID_聖天翼兵": "Lor Cat Ale",   # [Celestial Trooper]
    "JID_ドラゴンマスター": "Set Lys",   # [Bau Lord]
    None: "Ven",   # his plan ends below it
}
IDENTS = " ".join(MASTERS.values()).split()
PID_PREFIX = "PID_SC00_15_Bal_"
GROUP = "Bal"

# >> what the plain soldiers carry there <<
ARMS = ["IID_銀の剣", "IID_銀の槍", "IID_スレンドスピア", "IID_銀の斧", "IID_サガリス", "IID_銀の弓", "IID_銀の籠手"]   # [Silver Sword], [Silver Spear], [Slend Spear], [Silver Axe], [Sagaris], [Silver Bow], [Silver Gauntlets]
BLACK_SPELL, HEAL_SPELL = "IID_ボルガノン", "IID_リカバー"   # [Bolganone], [Recover]

F_VARIANT, F_PROFILE = "バリエーション", "プロフィール"   # [variation], [profile]
F_WHEN, F_ATTACK, F_ATTACK_ARG, F_MOVE = "条件", "攻撃", "攻撃引数", "移動"   # [condition], [attack], [its argument], [movement]
PLAIN_ROW = {F_WHEN: "AI_AC_Everytime", F_ATTACK: "AI_AT_Attack", F_MOVE: "AI_MV_Hero"}
HEALS = ("AI_AT_HealToAttack", "1")

H = gamedata_bin.HEADER


class Fighter:
    def __init__(self, ident, rec, job, items):
        self.ident, self.rec, self.job, self.items = ident, rec, job, items
        self.pid = PID_PREFIX + ident


def drawItems(seed, ident, job, weapons):
    rng = rc.rng_for(seed, "bal|" + ident)
    arms = [k for k in ARMS if k in weapons.by_key and weapons.by_key[k].usable(job, job.least)]
    if arms:
        return [arms[rng.next() % len(arms)]]
    if job.least[rc.BLACK]:
        return [BLACK_SPELL]
    return [WHITE_SPELLS[rng.next() % len(WHITE_SPELLS)], HEAL_SPELL]


def drawFighters(person, seed, jobs, weapons, classes):
    """classes: the seed's, else their own."""
    b = gamedata_bin.GameDataBin(bytes(person))
    t = b.table(T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, rc.F_REUSE)}
    _, base = rc.own_records(b, t, f, IDENTS)
    own = {ident: key for key, idents in MASTERS.items() for ident in idents.split()}
    out = []
    for ident in IDENTS:
        rec = base.get(ident)
        if rec is None:
            continue
        key = None if classes else own[ident]
        if key is None:
            key = lineDraw(seed, ident, jobs, b.d[H + rec + f[F_GENDER]] == rc.FEMALE, rc.MASTER).line[rc.MASTER]
        out.append(Fighter(ident, rec, key, drawItems(seed, ident, jobs.by_key[key], weapons)))
    return out


def addPeople(person, fighters):
    b = gamedata_bin.GameDataBin(bytes(person))
    t = b.table(T_PERSON)
    recs = list(t.records())
    src = next(r for r in recs if b.key(r) == BASE_RECORD)
    at, last = recs[-1] + t.rec_size, recs[-1]
    count = next(o for o, name in b.labels if name == t.name) + 0x10
    f = {n: t.field(n).off for n in (F_NAME, F_IDENT, F_AID, F_PROFILE, F_GENDER, rc.F_CLASS, F_VARIANT)}

    e = gamedata_edit.Editor(bytes(person))
    e.u32(count, b.u32(count) + 0x10000 * len(fighters))
    e.insert(at, bytes(b.d[H + src:H + src + t.rec_size]) * len(fighters))
    for i, fighter in enumerate(fighters):
        rec = at + t.rec_size * i
        e.copy_ptrs([(rec + o, src + o) for o in range(0x18, t.rec_size, 8) if src + o in b.ptrs])
        e.u32(rec + 0x10, b.u32(last + 0x10) + 1 + i)
        e.u32(rec + 0x14, b.u32(last + 0x14) + 0x10000 * (1 + i))
        e.set_ptr(rec + 8, fighter.pid)
        e.add_label(rec, fighter.pid)

        for name in (F_NAME, F_IDENT, F_AID, F_PROFILE):
            if fighter.rec + f[name] in b.ptrs:
                e.copy_ptr(rec + f[name], fighter.rec + f[name])
        e.data[rec + f[F_GENDER]] = b.d[H + fighter.rec + f[F_GENDER]]
        e.set_ptr(rec + f[rc.F_CLASS], fighter.job)
        e.clear_ptr(rec + f[F_VARIANT])
        e.data[rec + f[F_VARIANT]:rec + f[F_VARIANT] + 8] = bytes(8)
    return e.build()


def addRows(data, fighters):
    """A group of their own at the end, one row each."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_PLACE)
    f = {n: t.field(n).off for n in (F_PERSON, F_WHEN, F_ATTACK, F_ATTACK_ARG, F_MOVE, *F_CARRY[:2])}
    rows = list(t.records())
    src = next(r for r in rows if all(b.string(r + f[n]) == v for n, v in PLAIN_ROW.items()) and not b.string(r + f[F_CARRY[1]]))
    obj = next(o for o, name in b.labels if name == t.name)
    first, groups = b.ptr(obj + 0x28), len(t.groups)
    row = max(b.u32(o + 0x14) >> 16 for o in rows + [first + 0x30 * g for g in range(groups)])

    e = gamedata_edit.Editor(bytes(data))
    head = first + 0x30 * groups
    e.u32(obj + 0x10, b.u32(obj + 0x10) + 0x10000)
    e.insert(head, bytes(0x30))
    src += 0x30 if src >= head else 0
    child, raw = len(e.data), bytes(e.data[src:src + t.rec_size])
    ptrs = [o for o in range(0x18, t.rec_size, 8) if src + o in e.vals]
    e.insert(child, raw * len(fighters))

    e.set_ptr(head + 8, GROUP)
    e.u32(head + 0x10, groups | len(fighters) << 16)
    e.u32(head + 0x14, (row + 1) << 16)
    e.set_ptr(head + 0x20, child)
    e.add_label(head, GROUP)

    for i, fighter in enumerate(fighters):
        rec = child + t.rec_size * i
        e.copy_ptrs([(rec + o, src + o) for o in ptrs])
        e.set_ptr(rec + 8, GROUP)
        e.u32(rec + 0x10, (e.u32(src + 0x10) & 0xFFFF0000) | i)
        e.u32(rec + 0x14, (row + 2 + i) << 16 | (e.u32(src + 0x14) & 0xFFFF))
        e.set_ptr(rec + f[F_PERSON], fighter.pid)
        for name, item in zip(F_CARRY, fighter.items):
            e.set_ptr(rec + f[name], item)
        if HEAL_SPELL in fighter.items:
            e.set_ptr(rec + f[F_ATTACK], HEALS[0])
            e.set_ptr(rec + f[F_ATTACK_ARG], HEALS[1])
    return e.build()


def balLine(name, fighters, out):
    return "randomizer: %s: bal: %d rows added (fnv1a64 %016x)" % (name, len(fighters), fnv1a64(out))
