"""Second records of the recruitable characters and five more ([rand] randomize_bal), made from the finished files after every other part.
Runtime twin: runtime/games/ObeliskChamber/randomizer/Randomise_Bal/Randomise_Bal.cpp.
"""
import re

import gamedata_bin
import gamedata_edit

from . import script as rs
from .. import classes as rc
from ..common import F_AID, F_CARRY, F_FORCED, F_GENDER, F_IDENT, F_NAME, F_PERSON, T_PERSON, T_PLACE, fnv1a64
from ..place import BASE_RECORD, F_DEATH, WHITE_SPELLS, lineDraw
from ..spells import _array, write_arrays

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
# >> five who can't be recruited; they come after the others, the last two together <<
OTHERS = {"JID_ハイエピタフ": "Lin", None: "Bjo Lyr Ish Gan"}   # [High Savant]
RECRUITS = " ".join(MASTERS.values()).split()
IDENTS = RECRUITS + " ".join(OTHERS.values()).split()
PAIR = IDENTS.index("Ish")
# >> behind them, each recruitable one again in every Master class, for the class the player gave them <<
CLASSES = [key for key in MASTERS if key]

STRONG = "SID_強敵"   # [formidable foe]; the icon by the portrait and more experience, no stats
NAMED_DEATH = 3   # as the named ones there; a soldier has 0
PID_PREFIX = "PID_SC00_15_Bal_"
GROUP, MARK = "Bal", "Bal_"
BAL_SCRIPT = "Script/bmap/SC00_15.bin"
WAVE = re.compile(r".+S[0-3]")
# >> who can have a row of their own in the script, and its number <<
LORDS = {"Dit": ("ディートリヒ", 2), "Bel": ("ベルトラン", 3), "Tal": ("タリムーン", 4), "Seo": ("セオドラ", 5), "Kai": ("カイ", 6), "Led": ("レダ", 7),   # [Dietrich], [Bertrand], [Tal], [Theodora], [Cai], [Leda]
         "Anh": ("アナトリア", 8), "Sar": ("サラン", 8)}   # [Anatolia], [Sha Lan]
EFFECT = "Bmap_Summon_Hades_Hit"
GET_MODE = [("b", ord("f")), ("s", b"GameModeGet"), rs.INT, ("v", 0), ("v", rs.IMPORT_KIND), ("b", 0), ("s", b""), ("s", b"BmapCommon")]
CLASSIC = [("s", b"Classic"), ("s", b"game::gamemode"), rs.CONST_INT, ("b", 0)]
DEAD = 5   # game::force::Dead
FLAG_NAMES = (b"DisposFlag_Focus", b"DisposFlag_Warp", b"DisposFlag_Summon", b"DisposFlag_Covered")
ROW_X, ROW_Z, ROW = 12, 28, 52   # the script function's own variables

# >> what the plain soldiers carry there <<
ARMS = ["IID_銀の剣", "IID_銀の槍", "IID_スレンドスピア", "IID_銀の斧", "IID_サガリス", "IID_銀の弓", "IID_銀の籠手"]   # [Silver Sword], [Silver Spear], [Slend Spear], [Silver Axe], [Sagaris], [Silver Bow], [Silver Gauntlets]
BLACK_SPELL, HEAL_SPELL = "IID_ボルガノン", "IID_リカバー"   # [Bolganone], [Recover]

F_VARIANT, F_PROFILE = "バリエーション", "プロフィール"   # [variation], [profile]
F_WHEN, F_ATTACK, F_ATTACK_ARG, F_MOVE = "条件", "攻撃", "攻撃引数", "移動"   # [condition], [attack], [its argument], [movement]
F_X, F_Z, F_TURNED = "配置X", "配置Z", "向き"   # [placement X, Z], [facing]
PLAIN_ROW = {F_WHEN: "AI_AC_Everytime", F_ATTACK: "AI_AT_Attack", F_MOVE: "AI_MV_Hero"}
HEALS = ("AI_AT_HealToAttack", "1")

H = gamedata_bin.HEADER


class Fighter:
    def __init__(self, ident, rec, job, items, number=None):
        self.ident, self.rec, self.job, self.items = ident, rec, job, items
        self.pid = PID_PREFIX + str(IDENTS.index(ident) if number is None else number)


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
    own = {ident: key for key, idents in [*MASTERS.items(), *OTHERS.items()] for ident in idents.split()}
    out = []
    for ident in IDENTS:
        rec = base[ident]
        key = None if classes else own[ident]
        if key is None:
            key = lineDraw(seed, ident, jobs, b.d[H + rec + f[F_GENDER]] == rc.FEMALE, rc.MASTER).line[rc.MASTER]
        out.append(Fighter(ident, rec, key, drawItems(seed, ident, jobs.by_key[key], weapons)))

    for ident in RECRUITS:
        for key in CLASSES:
            out.append(Fighter(ident, base[ident], key, drawItems(seed, ident, jobs.by_key[key], weapons), len(out)))
    return out


def addPeople(person, fighters):
    b = gamedata_bin.GameDataBin(bytes(person))
    t = b.table(T_PERSON)
    recs = list(t.records())
    src = next(r for r in recs if b.key(r) == BASE_RECORD)
    at, last = recs[-1] + t.rec_size, recs[-1]
    count = next(o for o, name in b.labels if name == t.name) + 0x10
    f = {n: t.field(n).off for n in (F_NAME, F_IDENT, F_AID, F_PROFILE, F_GENDER, F_FORCED, F_DEATH, rc.F_CLASS, F_VARIANT)}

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
        e.data[rec + f[F_DEATH]] = NAMED_DEATH
        e.set_ptr(rec + f[rc.F_CLASS], fighter.job)
        e.clear_ptr(rec + f[F_VARIANT])
        e.data[rec + f[F_VARIANT]:rec + f[F_VARIANT] + 8] = bytes(8)

    skills = _array(b, src + f[F_FORCED]) + [STRONG]
    write_arrays(e, b.data_size + t.rec_size * len(fighters), [(at + t.rec_size * i + f[F_FORCED], skills) for i in range(len(fighters))])
    return e.build()


def groupName(who, x, z):
    return GROUP + str(who * 1024 + x * 32 + z)


def addRows(data, fighters):
    """Groups of one row, the pair's of two: the script's command places a whole group."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_PLACE)
    f = {n: t.field(n).off for n in (F_PERSON, F_X, F_Z, F_TURNED, F_WHEN, F_ATTACK, F_ATTACK_ARG, F_MOVE, *F_CARRY[:2])}
    rows = list(t.records())
    plain = next(r for r in rows if all(b.string(r + f[n]) == v for n, v in PLAIN_ROW.items()) and not b.string(r + f[F_CARRY[1]]))
    spots, seconds, new = {}, {}, []
    for name, recs in t.groups:
        for i, r in enumerate(recs if WAVE.fullmatch(name) else ()):
            spot = tuple(b.d[H + r + f[n]] for n in (F_X, F_Z, F_TURNED))
            if i == 0:
                lead = spots.setdefault(spot[:2], spot)
            elif i == 1:
                seconds.setdefault(lead[:2], spot)
            new.append((name + str(i), [(r, None, None)]))
    for who, fighter in enumerate(fighters):
        if fighter.ident == IDENTS[PAIR + 1]:
            continue
        for at, spot in spots.items():
            both = [(plain, fighter, spot)]
            if fighter.ident == IDENTS[PAIR]:
                both.append((plain, fighters[who + 1], seconds[at]))
            new.append((groupName(who, *at), both))

    obj = next(o for o, name in b.labels if name == t.name)
    first, groups, size = b.ptr(obj + 0x28), len(t.groups), t.rec_size
    number = max(b.u32(o + 0x14) >> 16 for o in rows + [first + 0x30 * g for g in range(groups)])
    head, grown = first + 0x30 * groups, 0x30 * len(new)
    sources = [src for _, members in new for src, _, _ in members]
    ptrs = {src: [o for o in range(0x18, size, 8) if src + o in b.ptrs] for src in set(sources)}

    e = gamedata_edit.Editor(bytes(data))
    e.u32(obj + 0x10, b.u32(obj + 0x10) + 0x10000 * len(new))
    e.insert(b.data_size, b"".join(bytes(b.d[H + src:H + src + size]) for src in sources))
    e.insert(head, bytes(grown))
    rec = b.data_size + grown
    for i, (name, members) in enumerate(new):
        at = head + 0x30 * i
        number += 1
        e.set_ptr(at + 8, name)
        e.u32(at + 0x10, (groups + i) | len(members) << 16)
        e.u32(at + 0x14, number << 16)
        e.set_ptr(at + 0x20, rec)
        e.add_label(at, name)

        for k, (src, fighter, place) in enumerate(members):
            now = src + (grown if src >= head else 0)
            number += 1
            e.copy_ptrs([(rec + o, now + o) for o in ptrs[src]])
            e.set_ptr(rec + 8, name)
            e.u32(rec + 0x10, (b.u32(src + 0x10) & 0xFFFF0000) | k)
            e.u32(rec + 0x14, number << 16 | (b.u32(src + 0x14) & 0xFFFF))
            if fighter is not None:
                e.data[rec + f[F_X]], e.data[rec + f[F_Z]], e.data[rec + f[F_TURNED]] = place
                e.set_ptr(rec + f[F_PERSON], fighter.pid)
                for field, item in zip(F_CARRY, fighter.items):
                    e.set_ptr(rec + f[field], item)
                if HEAL_SPELL in fighter.items:
                    e.set_ptr(rec + f[F_ATTACK], HEALS[0])
                    e.set_ptr(rec + f[F_ATTACK_ARG], HEALS[1])
            rec += size
    return e.build()


class _Code:
    """Instructions for a new function; the numbers in the calls are the script's own."""

    def __init__(self, script):
        self.script, self.ops, self.blocks = script, [], []
        names = [u[1][1] for u in script.sections["used"]]
        self.make, self.destroy = names.index(b"$beh0"), names.index(b"$beh2")
        self.equal = names.index(b"opEquals")
        self.join = next(i for i, u in enumerate(script.sections["used"]) if u[1][1] == b"opAdd" and u[4] == LONG)

    def op(self, name, *args):
        self.ops.append((OPS[name], list(args)))

    def call(self, name, first=None):
        """first: of commands with the same name, the one whose first argument is of this type."""
        found = [i for i, x in enumerate(self.script.sections["imports"]) if x[1][1] == name.encode() and (first is None or x[4] == first)]
        self.op("CALLBND", found[0])

    def answer(self, name, first=None):
        self.call(name, first)
        self.op("CpyRtoV4", ANSWER)

    def equals(self, text, at):
        """A jump if the variable's text is this one."""
        self.op("PGA", 2 * self.script.addItem("constants", [("s", text.encode())]))
        self.op("PSF", at)
        self.op("CALLSYS", self.equal)
        return self.skip("JLowNZ")

    def local(self, text, at):
        """A text in a variable of its own; destroy it after use."""
        self.op("PGA", 2 * self.script.addItem("constants", [("s", text.encode())]))
        self.op("PSF", at)
        self.op("CALLSYS", self.make)
        self.blocks.append((len(self.ops), at, 1))

    def drop(self, at):
        self.op("PSF", at)
        self.op("CALLSYS", self.destroy)
        self.blocks.append((len(self.ops), at, 0))

    def text(self, text, at, spare, now=True):
        """Pushes a text as an argument; now: nothing else is pushed after it."""
        self.op("PSF", at)
        self.local(text, spare)
        self.op("PSF", spare)
        self.op("ALLOC", 0, 1)
        self.drop(spare)
        self.op("VAR", at)
        if now:
            self.op("GETOBJ", 0)

    def copy(self, at, handle):
        """Pushes a variable's text as an argument."""
        self.op("PSF", handle)
        self.op("PSF", at)
        self.op("ALLOC", 0, 1)
        self.op("VAR", handle)
        self.op("GETOBJ", 0)

    def joined(self, text, number):
        """Text and number in NAME; destroy it after use."""
        self.local(text, SPARE)
        self.op("iTOi64", WIDE, number)
        self.op("PshV8", WIDE)
        self.op("PSF", NAME)
        self.op("PSF", SPARE)
        self.op("CALLSYS", self.join)
        self.blocks.append((len(self.ops), NAME, 1))
        self.drop(SPARE)

    def number(self, variable, at):
        """at: where the script's variable goes."""
        self.text(variable, HANDLE, SPARE)
        self.call("VariableGet")
        self.op("CpyRtoV4", at)

    def unitAt(self, x, z, at):
        """The unit on a tile, -1 for none."""
        self.op("PshV4", z)
        self.op("PshV4", x)
        self.call("UnitGetIndex", rs.INT)
        self.op("CpyRtoV4", at)

    def skip(self, name):
        """A jump whose target land() fills in."""
        self.op(name, 0)
        return len(self.ops) - 1

    def land(self, *jumps):
        for x in jumps:
            self.ops[x][1][0] = len(self.ops) - x - 1


OPS = {"PshV4": 3, "PSF": 4, "CALL": 9, "RET": 10, "JMP": 11, "JZ": 12, "JNZ": 13, "ADDi": 115, "ADDIi": 130, "SUBIi": 131, "MULIi": 132, "PshC4": 2, "CMPi": 53, "CMPIi": 54, "CALLSYS": 61, "CALLBND": 62, "SUSPEND": 63,
       "ALLOC": 64, "FREE": 65, "GETOBJ": 68, "SetV4": 77, "CpyVtoV4": 80, "CpyRtoV4": 85, "CpyGtoV4": 87, "PGA": 98, "VAR": 100, "iTOi64": 147, "PshV8": 179,
       "JLowNZ": 188, "PshVPtr": 48}
LONG = ("t", (("v", 0x47), ("b", 0)))
# >> the new function's variables <<
HANDLE, OTHER, SPARE, NAME, NEXT, FOUND, WIDE, FLAGS, FLAG, ANSWER, LOST, JOB = range(4, 52, 4)
NOBODY = 9999
ROW_ARG, X_ARG, Z_ARG = -1, -2, -3


def order(seed):
    """The recruitable ones, then the others; the pair counts as one."""
    rng, out = rc.rng_for(seed, "bal|order"), []
    for part in (list(range(len(RECRUITS))), list(range(len(RECRUITS), PAIR + 1))):
        for i in range(len(part) - 1, 0, -1):
            k = rng.next() % (i + 1)
            part[i], part[k] = part[k], part[i]
        out += part
    return out


def placeCode(script, seed, pids):
    """BalPlace(group, row, x, z): one row."""
    c = _Code(script)
    c.op("SUSPEND")
    c.op("SetV4", FOUND, NOBODY)
    c.op("SetV4", LOST, NOBODY)
    c.op("CMPIi", ROW_ARG, 0)
    done = [c.skip("JNZ")]
    c.number(GROUP, NEXT)

    # >> 1. on Classic: who is gone for good <<
    script.addItem("imports", GET_MODE)
    c.answer("GameModeGet")
    c.op("CpyGtoV4", FLAG, 2 * script.addItem("engineGlobals", CLASSIC) + 1)
    c.op("CMPi", ANSWER, FLAG)
    nobody, theirs = [c.skip("JNZ")], []
    for who in order(seed)[:len(RECRUITS)]:
        pid = pids[IDENTS[who]]
        c.op("SUSPEND")
        c.number(MARK + str(who), ANSWER)
        c.op("CMPIi", ANSWER, 0)
        away = [c.skip("JNZ")]
        c.text(pid, HANDLE, SPARE)
        c.answer("UnitGetForce", rs.TEXT)
        c.op("CMPIi", ANSWER, DEAD)
        away.append(c.skip("JNZ"))

        c.text(pid, HANDLE, SPARE, now=False)
        c.op("PSF", JOB)
        c.op("GETOBJ", 1)
        c.call("UnitGetJID", rs.TEXT)
        c.blocks.append((len(c.ops), JOB, 1))
        c.op("SetV4", LOST, who)
        theirs.append(c.skip("JMP"))
        c.land(*away)
    nobody.append(c.skip("JMP"))

    # >> 2. in the Master class they had, else in the seed's <<
    c.land(*theirs)
    c.op("CpyVtoV4", FOUND, LOST)
    known = []
    for k, key in enumerate(CLASSES):
        c.op("SUSPEND")
        same = [c.equals(key + end, JOB) for end in ("", rc.DISMOUNT_SUFFIX)]
        other = c.skip("JMP")
        c.land(*same)
        c.op("MULIi", FOUND, LOST, len(CLASSES))
        c.op("ADDIi", FOUND, FOUND, len(IDENTS) + k)
        known.append(c.skip("JMP"))
        c.land(other)
    c.land(*known)
    c.drop(JOB)
    done.append(c.skip("JMP"))

    # >> 3. else the next one of the order <<
    c.land(*nobody)
    for step, who in enumerate(order(seed)):
        ident = IDENTS[who]
        c.op("SUSPEND")
        c.op("CMPIi", NEXT, step)
        away = [c.skip("JNZ")]
        c.op("SetV4", NEXT, step + 1)
        c.text(pids[ident], HANDLE, SPARE)
        c.call("UnitIsJoined", rs.TEXT)
        away.append(c.skip("JLowNZ"))

        if ident in LORDS:
            name, gate = LORDS[ident]
            c.number("敵対_" + name, ANSWER)   # [hostile]
            c.op("CMPIi", ANSWER, 1)
            here = c.skip("JNZ")
            c.number("第%d門クリア" % gate, ANSWER)   # [gate cleared]
            c.op("CMPIi", ANSWER, 0)
            away.append(c.skip("JZ"))
            c.land(here)
        c.op("SetV4", FOUND, who)
        done.append(c.skip("JMP"))
        c.land(*away)
    c.land(*done)

    # >> 4. the group's name <<
    c.op("SUSPEND")
    c.op("CMPIi", FOUND, NOBODY)
    none = c.skip("JZ")
    c.op("MULIi", FLAGS, FOUND, 1024)   # as groupName
    c.op("MULIi", FLAG, X_ARG, 32)
    c.op("ADDi", FLAGS, FLAGS, FLAG)
    c.op("ADDi", FLAGS, FLAGS, Z_ARG)
    c.joined(GROUP, FLAGS)

    # >> the pair needs both spots, else it waits for the next time <<
    c.op("CMPIi", FOUND, PAIR)
    ready = [c.skip("JNZ")]
    c.unitAt(X_ARG, Z_ARG, ANSWER)
    c.op("CMPIi", ANSWER, -1)
    taken = c.skip("JNZ")
    for command, at in (("DisposGetPosX", ANSWER), ("DisposGetPosZ", FLAG)):
        c.op("PshC4", 1)
        c.copy(NAME, HANDLE)
        c.call(command)
        c.op("CpyRtoV4", at)
    c.unitAt(ANSWER, FLAG, ANSWER)
    c.op("CMPIi", ANSWER, -1)
    ready.append(c.skip("JZ"))
    c.land(taken)
    c.op("SetV4", FOUND, NOBODY)
    c.op("SUBIi", NEXT, NEXT, 1)
    c.drop(NAME)

    c.land(none)
    c.op("iTOi64", WIDE, ROW_ARG)
    c.op("PshV8", WIDE)
    c.op("PSF", NAME)
    c.op("PshVPtr", 0)
    c.op("CALLSYS", c.join)
    c.blocks.append((len(c.ops), NAME, 1))
    c.land(*ready)

    # >> 5. onto the map <<
    c.op("SUSPEND")
    c.text(EFFECT, HANDLE, SPARE, now=False)
    for i, flag in enumerate(FLAG_NAMES):
        number = next(k for k, x in enumerate(script.sections["engineGlobals"]) if x[0][1] == flag)
        c.op("CpyGtoV4", FLAG if i else FLAGS, 2 * number + 1)
        if i:
            c.op("ADDi", FLAGS, FLAGS, FLAG)
    for at in (FLAGS, Z_ARG, X_ARG):
        c.op("PshV4", at)
    c.copy(NAME, OTHER)
    c.op("GETOBJ", 4)
    c.call("DisposSingle")
    c.op("SUSPEND")
    c.call("CameraWait")
    c.op("SUSPEND")
    c.drop(NAME)

    # >> 6. if the spot was taken: again next time <<
    c.op("CMPIi", ROW_ARG, 0)
    end = c.skip("JNZ")
    c.op("CMPIi", FOUND, NOBODY)
    kept = [c.skip("JZ")]
    c.joined(PID_PREFIX, FOUND)
    c.copy(NAME, HANDLE)
    c.answer("UnitExistOnMap", rs.TEXT)
    c.drop(NAME)
    c.op("CMPIi", ANSWER, 0)
    came = c.skip("JNZ")
    c.op("CMPIi", LOST, NOBODY)
    kept.append(c.skip("JNZ"))
    c.op("SUBIi", NEXT, NEXT, 1)
    c.land(came)
    c.op("CMPIi", LOST, NOBODY)
    kept.append(c.skip("JZ"))
    c.joined(MARK, LOST)
    c.op("PshC4", 1)
    c.copy(NAME, HANDLE)
    c.call("VariableSet")
    c.drop(NAME)
    c.land(*kept)
    c.op("SUSPEND")
    c.op("PshV4", NEXT)
    c.text(GROUP, HANDLE, SPARE)
    c.call("VariableSet")
    c.land(end)
    c.op("FREE", 0, 0)
    c.op("RET", 0)
    objects = [("v", 5)] + [x for at in (HANDLE, OTHER, SPARE, NAME, JOB) for x in (*rs.STRING, ("v", at))] + [("v", 2)]
    return script.addFunction("BalPlace", c.ops, 48, objects, c.blocks, (rs.TEXT, rs.INT, rs.INT, rs.INT))


def applyScript(data, seed, pids):
    """pids: {identifier: its own record's key}. None -> not the script we know."""
    script = rs.read(data)
    f, entry = (script.function(n) if script else None for n in ("SummonGateDisposNormalChk", "Startup_VariableEntry"))
    if f is None or entry is None:
        return None
    imports = [x[1][1] for x in script.sections["imports"]]
    group, column = imports.index(b"Dispos"), imports.index(b"DisposGetPosZ")
    codes = [(code, args[0] if args else None) for code, args in f.ops]
    whole = max(i for i, x in enumerate(codes) if x == (OPS["CALLBND"], group))
    skip = max(i for i in range(whole) if codes[i][0] == OPS["JNZ"])
    place = next(i for i in range(max(i for i, x in enumerate(codes) if x == (OPS["CALLBND"], column)), len(codes)) if codes[i][0] == OPS["JNZ"])
    if f.ops[skip][1] != [whole + 2 - skip] or f.ops[place - 1] != (OPS["CMPIi"], [-2, 0]):
        return None

    call = placeCode(script, seed, pids)
    f.ops[skip] = (OPS["JMP"], f.ops[skip][1])   # no whole group at once
    c = _Code(script)
    c.op("SUSPEND")
    for at in (ROW_Z, ROW_X, ROW):
        c.op("PshV4", at)
    c.copy(4, 20)
    c.op("CALL", call)
    script.insertOps(f.name, place + 1, c.ops)

    c = _Code(script)
    for name in [GROUP] + [MARK + str(who) for who in range(len(RECRUITS))]:
        c.op("SUSPEND")
        c.op("PshC4", 0)
        c.text(name, 12, 8)
        c.call("VariableEntry")
    end = len(entry.ops) - 2
    script.insertOps(entry.name, end, c.ops)
    entry.blocks += [(end + at, offset, what) for at, offset, what in c.blocks]
    return script.write()


def scriptLine(out):
    return "randomizer: %s: bal (fnv1a64 %016x)" % (BAL_SCRIPT, fnv1a64(out))


def balLine(name, fighters, out):
    return "randomizer: %s: bal: %d rows added (fnv1a64 %016x)" % (name, len(fighters), fnv1a64(out))
