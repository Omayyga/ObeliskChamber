"""Classes ([rand] randomize_classes): one draw per character, carried through all its records.
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_classes.cpp.

    draw      boons and banes, then a class line: an Advanced, a Master and a Divine class as one, weighted so the classes of a
              tier come out about even, then down the tree to Beginner
    records   each takes the line's class of its own tier, and its ranks rise to what that class needs; dragons stay
    weapons   drawn again at the unit's own rank and upgraded by the story stage; special weapons stay
    magic     a class that uses no weapon gets a forced attack spell, and an item instead of a weapon
    maps      bosses carry weapons they can use, a mount of the wrong kind goes, the Prologue makes room for 2x2 units
    others    the flamelords stay Commoner until their exam; the named bosses outside the pool change too; no class bans anyone

The sex comes from the look the slot wears, so the unit swap comes first.
"""
import gamedata_bin
import gamedata_edit

from .common import (F_AID, F_CARRY, F_CLASS, F_EARLY, F_GENDER, F_IDENT, F_ITEMS, F_LISTS, F_PERSON, F_REUSE, T_ITEM, T_JOB, T_PERSON,
                     T_PLACE, SplitMix64, fnv1a64)
from .units import KASUMI_SLOT, POOL
from .spells import BLACK, CATALOGUE, F_FORCE, GENERIC_LISTS, LOW, WALL, _array, spell_by_iid, write_arrays

# >> the types in the files' order; Person.bin writes Riding as 騎馬 <<
TYPES = ["剣", "槍", "斧", "弓", "格闘", "黒魔", "白魔", "特殊", "歩兵", "騎兵", "重装", "飛行", "指揮"]   # [Swords], [Spears], [Axes], [Bows], [Fists], [Black Magic], [White Magic], [Special], [Infantry], [Riding], [Armored], [Flying], [command]
PERSON_RANKS = ["剣", "槍", "斧", "弓", "格闘", "黒魔", "白魔", "特殊", "歩兵", "騎馬", "重装", "飛行", "指揮"]
TYPE_NAMES = ["Sword", "Lance", "Axe", "Bow", "Gauntlets", "Black", "White", "Special", "Infantry", "Cavalry", "Armor", "Flying",
              "Command"]
SPECIAL = 7
BOON_TYPES = [i for i in range(len(TYPES)) if i != SPECIAL]   # nothing in the game has one in Special
WEAPON_KINDS = 5   # swords, spears, axes, bows, fists

# >> count, weight; about the game's own odds <<
BOON_COUNTS = [(1, 10), (2, 25), (3, 45), (4, 15), (5, 4), (6, 1)]
BANE_COUNTS = [(0, 50), (1, 30), (2, 15), (3, 5)]
WEIGHT_BASE, WEIGHT_MATCH = 1, 2   # boons that match pull, banes that match push
BOON_WEAPON_WEIGHT = 2   # a type with a boon is twice as likely

COMMONER = "JID_無職"   # [Commoner]
ELEPHANT = "JID_戦象兵"   # [Elephant Rider]; an Advanced class with no Master
DISMOUNT_SUFFIX = "下馬"   # [dismounted]
FEMALE = 2
MASTER, DIVINE = 4, 5
ADVANCED = 3

# >> beside Job.bin's own links, these Masters can also follow these Advanced classes <<
EXTRA_ADVANCED = {"JID_ハイエピタフ": "JID_フォレストナイト",   # [High Savant], [Forest Knight]
                  "JID_覚者": "JID_ウァテス",   # [Awakened], [Ovate]
                  "JID_セーレ": "JID_カタフラクト",   # [Seere], [Cataphract]
                  "JID_ドラゴンマスター": "JID_ウォーリアー"}   # [Bau Lord], [Warrior]
# >> a Master strong in White Magic can also take a Divine class strong in it <<
WHITE = 6
WHITE_MASTER, WHITE_DIVINE = 2, 3

# >> how much the boons pull a class, in tenths; scaled so every class is as easy to pull <<
PULL_BASE, PULL_MATCH = 10, 20
# >> in hundredths; fitted so the classes of a tier come out about even; CLASS_NAMES has their English <<
BALANCE = {
    # >> Advanced <<
    "JID_シドー": 25, "JID_スナイパー": 103, "JID_フォレストナイト": 25, "JID_レンジャー": 233, "JID_踊り子": 282, "JID_ガーディアン": 400, "JID_ヘヴィアーマー": 131,
    "JID_ウォーリアー": 28, "JID_鍛冶師": 400, "JID_ウァテス": 51, "JID_ビショップ": 27, "JID_バーディンガー": 49, "JID_カタフラクト": 60, "JID_トルバドール": 400,
    "JID_カラドリオス": 400, "JID_ドラグーン": 25, "JID_戦象兵": 208,

    # >> Master <<
    "JID_ソードマスター": 400, "JID_マスターアーチ": 25, "JID_ホーリーランサー": 25, "JID_ハイエピタフ": 350, "JID_ボウナイト": 99, "JID_シャドーシーカー": 25,
    "JID_トリックスター": 83, "JID_バトルマスター": 25, "JID_フォートレス": 25, "JID_バトルモンク": 400, "JID_ドルイド": 400, "JID_ワイズマン": 284, "JID_覚者": 126,
    "JID_オリハルディア": 400, "JID_グレートナイト": 400, "JID_セーレ": 105, "JID_ヴァルキュリウム": 25, "JID_バイヴ・カハ": 34, "JID_聖天翼兵": 400, "JID_ドラゴンマスター": 53,

    # >> Divine <<
    "JID_ザ・ブレイド": 135, "JID_ザ・カラミティ": 106, "JID_ザ・トライデント": 66, "JID_ジ・アプサラス": 241, "JID_ジ・エターナル": 180, "JID_ザ・ゴッドハンド": 72,
    "JID_ジ・アヴァタール": 50, "JID_ザ・キャバリアー": 67,
}

# >> cutscene and monster weapons, story copies, a lord's own <<
NOT_DRAWN_FLAGS = 0x4 | 0x100 | 0x4000
SIGNATURE_FLAGS = 0x2 | 0x400 | 0x4000   # legendary, unique and lords' weapons, and their copies; these stay
DROP_ODDS = 20   # 1 in 20 enemies with no drop drops its weapon

# >> a magic-only unit gets an item instead of a weapon it cannot use <<
# >> per mille: weapons, equipment, consumables, materials, valuables, class items <<
MAGIC_ONLY_WEIGHTS = (0, 200, 200, 0, 0, 5)
MAGIC_ONLY_DROP = 30   # per cent, for an enemy's item; a class item always drops

# >> upgrade level and its weight, by story stage: Part 1, its late chapters, Part 2, Part 3, the Prologue; 4 is "4 and up" <<
STAGE_ODDS = {1: [(0, 100)], 2: [(0, 70), (1, 25), (2, 5)], 3: [(0, 35), (1, 30), (2, 25), (3, 10)],
              4: [(0, 15), (1, 15), (2, 20), (3, 20), (4, 30)], 5: [(1, 30), (2, 20), (3, 20), (4, 30)]}
PROLOGUE = 5
PLAIN_STAGE = 1   # plain weapons only
# >> Prologue Ch. 2's Flame Lords draw plain weapons; the chapter is hard enough <<
PLAIN_WEAPON_RECORDS = ["PID_SC00_05_カイ", "PID_SC00_05_ディートリヒ", "PID_SC00_05_セオドラ", "PID_SC00_05_レダ"]   # [Cai], [Dietrich], [Theodora], [Leda]
UPGRADE_MARK = "＋"

# >> a story variant, such as IID_ウゴウの弓（SC11_09強） [Ugo's Bow, strong]: enemies only, and it never drops <<
VARIANT_MARK = "（"
STAGE_CHAPTER = 8   # Part 1 is stage 2 from this chapter on

# >> each story map's stage; story_stages() works them out <<
MAP_STAGES = {stage: m.split() for stage, m in (
    (1, """BD11_00 BD11_02 BD11_08 BD12_02 BD12_04 BD12_06 BD12_07 BD13_04 BD13_05 BD14_02 BD15_08 DN11_00 DN12_00 DN14_00 SC11_01
           SC11_03 SC11_04 SC11_05 SC11_06 SC11_07 SC11_09 SC12_00 SC12_01 SC12_03 SC12_06 SC12_08 SC12_09 SC12_10 SC13_00 SC13_01
           SC13_02 SC13_03 SC13_04 SC13_06 SC13_07 SC13_08 SC14_00 SC14_01 SC14_03 SC14_05 SC14_06 SC14_08 SC14_09 WD11_08 WD14_02
           WD16_06"""),
    (2, """BD11_10 BD11_12 BD12_13 BD12_16 BD14_10 DN13_00 SC11_10 SC11_11 SC11_12 SC11_13 SC11_14 SC12_12 SC12_14 SC12_15 SC12_16
           SC12_17 SC13_09 SC13_10 SC13_11 SC13_12 SC13_13 SC14_11 SC14_12 SC14_13 SC14_14 SC14_15 SCXX_00 SCXX_01 SCXX_02 SCXX_03
           SCXX_04 SCXX_05 SCXX_06 SCXX_07 SCXX_08 WD15_11"""),
    (3, "DN20_00 SC30_00 SC30_01 SC30_03 SC30_05 SC30_06 SC30_07 SC30_08"),
    (4, "DN30_00 SC00_06 SC00_07 SC00_08 SC00_09 SC00_10 SC00_11 SC00_12 SC00_13 SC00_14 SC00_15 SC00_16"),
    (5, "DN00_00 SC00_00 SC00_01 SC00_02 SC00_03 SC00_04 SC00_05"))}

# >> the stage each recruit joins in, 1 for everyone else; story_stages() works them out <<
RECRUIT_STAGES = {stage: m.split() for stage, m in (
    (2, "Gat Max Dan Lou Sim Fia Sol Mar Aur Pep Ven Jas Ale Ann Kra Zen Znz Qui"),
    (3, "Dag Lyr Gil Lin"),
    (4, "Asw Gra Tah Cir Che Shi Hyo Bou Maｄ Ara Hno Ban Bre Dra Coh Mhm"),
    (5, "Kou Tro Ism"))}

PROTAGONIST = "PID_イシュマール"   # [Eshmel]; joins at the start of the Prologue
SIDE_STORY_STAGE = (1, 9)   # part, chapter
_MAP_STAGE = {m: st for st, ms in MAP_STAGES.items() for m in ms}
_RECRUIT_STAGE = {i: st for st, ids in RECRUIT_STAGES.items() for i in ids}
PLAYER_ARMY = 0
LARGE = 2   # a 2x2 class or slot

# >> the Prologue's fixed deploy maps, and who fills their open slots; a 2x2 unit only spawns in a 2x2 slot <<
ROOM_MAPS = {"SC00_04": [], "SC00_05": ["PID_トロイア", "PID_コウカ"]}   # [Troy], [Hong Hua]
# >> a 2x2 unit also takes the tiles at +x and +z; where it has no room, this slot moves <<
# >> map, PID (None -> an open slot), from, to, whose 2x2 class needs it <<
ROOM_MOVES = [
    ("SC00_04", "PID_コウカ", (15, 21), (15, 22), ["PID_イシュマール"]),   # [Hong Hua], [Eshmel]; Eshmel's 2x2 would cover this slot
    ("SC00_05", None, (11, 29), (10, 29), ["PID_トロイア", "PID_コウカ"]),   # [Troy], [Hong Hua]; beside Eshmel
]

ESHMEL = "Ism"
# >> the flamelords stay Commoner until their tutorial's exam; their standing is drawn <<
EXAM_LORDS = ["Kai", "Dit", "Seo", "Led"]
STANDINGS = ["Commoner", "Noble", "God"]   # 1, 2 and 3 in the file
F_STANDING = "身分"   # [standing]
# >> recruits who start in a Master class: their Master is drawn first <<
MASTER_STARTERS = ["Tro", "Tah"]

# >> named bosses outside the pool: they keep their looks, but their classes change <<
BOSS_IDENTS = ["Har", "Ger", "Hoo", "Jan", "Win", "Yas"]   # Harrison, Gervasio, Huver, Ianuarius, Vinicius, Jarcham
BOSS_RECORDS = ["PID_SC11_01_ネロ", "PID_SC11_03_ボス", "PID_SC12_00_ブリガンド_boss", "PID_SC13_02_盗賊頭"]   # [Nero], [Whill], [Tarek], [Idi]
CLASS_SALT = 0x434C4153534553   # "CLASSES"

CLASS_NAMES = dict([
    ("無職", "Commoner"), ("闘士", "Gladiator"), ("兵士", "Soldier"), ("猟兵", "Hunter"), ("呪い師", "Diviner"), ("飛駝兵", "Ornius Rider"),
    ("剣士", "Myrmidon"), ("アーチャー", "Archer"), ("ローグ", "Rogue"), ("重装歩兵", "Armored Knight"), ("ブリガンド", "Brigand"),
    ("セスタス", "Pugilist"), ("シャーマン", "Shaman"), ("プリースト", "Priest"), ("騎甲駝兵", "Armored Ornius Rider"),
    ("軽騎兵", "Light Cavalry"), ("天翼兵", "Wing Soldier"), ("戦車兵", "Charioteer"), ("シドー", "Shido"), ("スナイパー", "Sniper"),
    ("フォレストナイト", "Forest Knight"), ("レンジャー", "Ranger"), ("踊り子", "Dancer"), ("ガーディアン", "Guardian"),
    ("ヘヴィアーマー", "Dreadnought"), ("ウォーリアー", "Warrior"), ("鍛冶師", "Blacksmith"), ("ウァテス", "Ovate"), ("ビショップ", "Bishop"),
    ("バーディンガー", "Bardinger"), ("カタフラクト", "Cataphract"), ("トルバドール", "Troubadour"), ("カラドリオス", "Caladrius"),
    ("ドラグーン", "Dragoon"), ("戦象兵", "Elephant Rider"), ("ソードマスター", "Swordmaster"), ("マスターアーチ", "Bow Adept"),
    ("ホーリーランサー", "Sentinel"), ("ハイエピタフ", "High Savant"), ("ボウナイト", "Bow Knight"), ("シャドーシーカー", "Shadow Seeker"),
    ("トリックスター", "Trickster"), ("バトルマスター", "Battlemaster"), ("フォートレス", "Castle Knight"), ("バトルモンク", "War Monk"),
    ("ドルイド", "Druid"), ("ワイズマン", "Wiseman"), ("覚者", "Awakened"), ("オリハルディア", "Orichaldia"),
    ("グレートナイト", "Great Knight"), ("セーレ", "Seere"), ("ヴァルキュリウム", "Valkyrium"), ("バイヴ・カハ", "Badhbh Cath"),
    ("聖天翼兵", "Celestial Trooper"), ("ドラゴンマスター", "Bau Lord"), ("ザ・ブレイド", "The Blade"), ("ザ・カラミティ", "The Calamity"),
    ("ザ・トライデント", "The Trident"), ("ジ・アプサラス", "The Apsara"), ("ジ・エターナル", "The Eternal"),
    ("ザ・ゴッドハンド", "The Godhand"), ("ジ・アヴァタール", "The Avatar"), ("ザ・キャバリアー", "The Cavalier"),
])

# >> a magic-only class's forced attack spell: a low-tier black one <<
FORCED_SPELLS = [s.iid for s in CATALOGUE if s.type == BLACK and s.tier == LOW and s.base != WALL]
E_RANK = 1

T_RIDE = "乗り物"   # [mount]
F_LATE, F_FOCUS = "後期デフォルト兵種", "自動成長適用技能"   # [late default classes], [skills auto-levelling trains]
F_PLAN, T_PLAN, PLAN_CLASSES = "成長リスト", "成長リスト", 0   # [growth list]; Person.bin's field, Growth.bin's table and its class rows
F_ARMY, F_MOUNT = "軍", "乗り物"   # [army], [mount]
F_SIZE = "占有サイズ"   # [size]; 2 -> a 2x2 class
F_PLACE_X, F_PLACE_Z, F_PLACE_SIZE = "配置X", "配置Z", "サイズ"   # [placement X], [placement Z], [size]
F_DROP = ["落下１", "落下２", "落下３", "落下４", "落下５"]   # [drop 1-5]
H = gamedata_bin.HEADER


def rng_for(seed, key):
    return SplitMix64(seed ^ CLASS_SALT ^ fnv1a64(key.encode()))


def typed_field(t, name, typ):
    """Job.bin and Person.bin name an aptitude and a rank the same."""
    return next(f for f in t.fields if f.name == name and f.type == typ)


def stage_of(part, chapter):
    """The story stage of a part and chapter."""
    if part == 1:
        return 1 if chapter < STAGE_CHAPTER else 2
    return {0: PROLOGUE, 2: 3, 3: 4}.get(part, 1)


def weapon_stage(pid, stage):
    """The Flame Lords stay at plain weapons."""
    return PLAIN_STAGE if pid in PLAIN_WEAPON_RECORDS else stage


def map_stage(name):
    """SC11_05, SC11_05_Display and SC11_05.bin are one map."""
    n = name[:-4] if name.endswith(".bin") else name
    n = n[:-8] if n.endswith("_Display") else n
    return _MAP_STAGE.get(n, 1)


def record_stage(pid, ident, base):
    """A recruit: when it joins; a story record: its map's stage, which its PID names."""
    if not base and pid.startswith("PID_"):
        m = pid[4:].split("_")
        if len(m) >= 3 and m[0][:2] in ("SC", "BD", "WD", "DN") and "%s_%s" % (m[0], m[1]) in _MAP_STAGE:
            return _MAP_STAGE["%s_%s" % (m[0], m[1])]
    return _RECRUIT_STAGE.get(ident, 1)


def story_stages(read, dispos_names, idents):
    """MAP_STAGES and RECRUIT_STAGES as the game's files give them; the tests compare.
    Returns ({map: stage}, {identifier: stage})."""
    import json
    import re
    maps, joins = {}, {PROTAGONIST: [stage_of(0, 1)]}
    pat = re.compile(r"(?:SC|BD|WD|DN)\d\d_\d\d")

    for name in ("Timeline_Part0_Ism.bin", "Timeline_Part1_Dit.bin", "Timeline_Part1_Kai.bin", "Timeline_Part1_Led.bin",
                 "Timeline_Part1_Seo.bin", "Timeline_Part2.bin", "Timeline_Part3_Ism.bin"):
        b = gamedata_bin.GameDataBin(read(name))
        t = next(t for t in b.tables() if t.name == "タイムライン")   # [timeline]
        for _, rs in t.groups:
            part = chap = 0
            for r in rs:
                x = b.record(t, r)
                part, chap = x.get("部") or part, x.get("章") or chap
                for m in pat.findall(json.dumps(x, ensure_ascii=False)):
                    maps.setdefault(m, (part, chap))
                if x.get("種類") == 19:   # units join the party
                    for n in x.get("引数") or []:
                        joins.setdefault("PID_" + n, []).append(stage_of(part, chap))

    b = gamedata_bin.GameDataBin(read("SideStory.bin"))
    t = b.table("外伝")   # [Paralogue]
    for r in t.records():
        maps.setdefault(b.record(t, r)["戦場"], SIDE_STORY_STAGE)

    b = gamedata_bin.GameDataBin(read("Recommend.bin"))
    t = b.table("おすすめ")   # [recommended]
    for r in t.records():
        x = b.record(t, r)
        if "スカウト" in (x["$key"] or "") and x.get("フェイス"):
            joins.setdefault(x["フェイス"], []).append(stage_of(x["部"], x["開始章"]))
    stages = {m: stage_of(*pc) for m, pc in maps.items()}
    b = gamedata_bin.GameDataBin(read("Person.bin"))
    t = b.table(T_PERSON)
    ident = {b.key(r): b.value(r, t.field(F_IDENT)) for r in t.records()}

    first_player, first_any = {}, {}
    for n in dispos_names:
        m = n[:-4]
        if m not in stages:
            continue
        d = gamedata_bin.GameDataBin(read("Dispos/" + n))
        dt = d.table(T_PLACE)
        for r in dt.records():
            pid = d.value(r, dt.field(F_PERSON))
            if d.value(r, dt.field(F_ARMY)) == PLAYER_ARMY:
                first_player[pid] = min(first_player.get(pid, 9), stages[m])
            if ident.get(pid):
                first_any[ident[pid]] = min(first_any.get(ident[pid], 9), stages[m])

    recruits = {}
    for i in idents:
        base = next((k for k, x in ident.items() if x == i and "_" not in k[4:]), None)
        j = joins.get(base)
        recruits[i] = min(j) if j else min([x for x in (first_player.get(base), first_any.get(i)) if x] or [1])
    return stages, recruits


def class_name(key):
    return CLASS_NAMES.get(key[4:] if key and key.startswith("JID_") else key, key)


# >> Job.bin <<
class Job:
    __slots__ = ("key", "rec", "tier", "sex", "lower", "upper", "twin", "mount", "family", "apt", "least", "own", "size")


class Jobs:
    """The classes, in file order, and the mounts."""

    def __init__(self, data):
        b = gamedata_bin.GameDataBin(bytes(data))
        t = b.table(T_JOB)
        by_rec = {r: b.key(r) for r in t.records()}
        f = {n: t.field(n).off for n in ("ランク", "性別", "下級職", "上級職", "下馬先", "乗り物", "系統", "専用装備", F_SIZE)}   # [tier], [sex], [lower class], [higher class], [dismounts into], [mount], [family], [own weapons]
        apt = [typed_field(t, n, "s8").off for n in TYPES]
        least = [typed_field(t, n, "u8").off for n in TYPES]

        self.list, self.by_key = [], {}
        for r in t.records():
            j = Job()
            j.key, j.rec = b.key(r), r
            j.tier, j.sex, j.family = b.d[H + r + f["ランク"]], b.d[H + r + f["性別"]], b.d[H + r + f["系統"]]
            j.lower, j.upper, j.twin = (by_rec.get(b.ptr(r + f[n])) for n in ("下級職", "上級職", "下馬先"))
            j.mount = b.string(r + f["乗り物"])
            j.apt = [b.d[H + r + o] - 256 if b.d[H + r + o] > 127 else b.d[H + r + o] for o in apt]
            j.least = [b.d[H + r + o] for o in least]
            j.own = [x for x in _array(b, r + f["専用装備"]) if x]
            j.size = b.d[H + r + f[F_SIZE]]
            self.list.append(j)
            self.by_key[j.key] = j

        rt = b.table(T_RIDE)
        fk = rt.field("種類").off   # [kind]
        self.ride_kind = {b.key(r): b.d[H + r + fk] for r in rt.records()}
        self.own_weapons = {k for j in self.list for k in j.own}

    def drawable(self, k):
        j = self.by_key.get(k)
        return j is not None and 1 <= j.tier <= DIVINE and not j.key.endswith(DISMOUNT_SUFFIX)

    def tier_of(self, k):
        """Commoner is 0; no class, monsters and dragons are None."""
        if k == COMMONER:
            return 0
        j = self.by_key.get(k)
        if j is None or not 1 <= j.tier <= DIVINE:
            return None
        return j.tier

    def mount_kind(self, k):
        """The kind of mount a class rides, or None."""
        j = self.by_key.get(k)
        return self.ride_kind.get(j.mount) if j is not None and j.mount else None


def apply_job(data):
    """Lifts every class-change ban. Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_JOB)
    fb = t.field("CC禁止キャラ").off   # [characters it bans]
    e = gamedata_edit.Editor(bytes(data))
    lifted = 0
    for r in t.records():
        at = r + fb
        if not b.u32(at) & 0xFFFF:
            continue
        e.u32(at, b.u32(at) & 0xFFFF0000)   # count 0, as the game's own empty arrays
        e.data[at + 8:at + 16] = bytes(8)
        e.clear_ptr(at + 8)
        lifted += 1

    out = e.build() if lifted else bytes(data)
    return out, ["randomizer: Job.bin: class-change bans lifted on %d classes (fnv1a64 %016x)" % (lifted, fnv1a64(out))]


# >> Item.bin <<
class Weapon:
    __slots__ = ("key", "kind", "need", "flags", "skill", "copies")

    def drawn(self):
        return self.kind < WEAPON_KINDS and not self.skill and not self.flags & NOT_DRAWN_FLAGS

    def signature(self):
        return bool(self.skill or self.flags & SIGNATURE_FLAGS)

    def variant(self):
        """Enemies only."""
        return VARIANT_MARK in self.key

    def usable(self, job, ranks):
        """A unit of this class and these ranks can attack with it."""
        if self.kind >= WEAPON_KINDS:
            return self.key in job.own
        return job.apt[self.kind] >= 0 and self.wieldable(ranks)

    def wieldable(self, ranks):
        return all(ranks[i] >= n for i, n in enumerate(self.need) if n)


class Weapons:
    """The attacks a unit can carry, in file order."""

    def __init__(self, data):
        b = gamedata_bin.GameDataBin(bytes(data))
        t = b.table(T_ITEM)
        fk, fu, ff, fs = (t.field(n).off for n in ("種類", "用途", "フラグ", "必要スキル"))   # [kind], [use], [flags], [skill it needs]
        need = [t.field(n).off for n in TYPES[:8]]
        self.list, self.by_key = [], {}

        for r in t.records():
            kind, use = b.d[H + r + fk], b.d[H + r + fu]
            if use != 1 or not (kind < WEAPON_KINDS or kind == 7):
                continue
            w = Weapon()
            w.key, w.kind = b.key(r), kind
            w.need = [b.d[H + r + o] for o in need] + [0] * (len(TYPES) - 8)
            w.flags = b.u32(r + ff)
            w.skill = bool(b.u32(r + fs) & 0xFFFF)
            self.list.append(w)
            self.by_key[w.key] = w

        # >> the plain weapons a draw picks from, and each one's forged copies <<
        self.pool = {k: [w for w in self.list if w.drawn() and w.kind == k and UPGRADE_MARK not in w.key] for k in range(WEAPON_KINDS)}
        for w in self.list:
            w.copies = {}
        for w in self.list:
            if w.drawn() and UPGRADE_MARK in w.key:
                base, _, level = w.key.rpartition(UPGRADE_MARK)
                b = self.by_key.get(base)
                if b is not None and b.drawn() and level.isdigit():
                    b.copies[int(level)] = w.key


# >> the draw <<
class Draw:
    """boons and banes in the order drawn; line: {tier: class}."""

    def __init__(self, boons, banes, line):
        self.boons, self.banes, self.line = boons, banes, line

    def reclass(self, jobs, old):
        """The line's class of the old one's tier; a dismounted twin gets the new class's twin."""
        new = self.line[max(jobs.tier_of(old), 1)]
        if old.endswith(DISMOUNT_SUFFIX):
            new = jobs.by_key[new].twin or new
        return new

    def aptitude(self, i):
        return 1 if i in self.boons else -1 if i in self.banes else 0

    def focus(self, jobs):
        """The types auto-levelling trains: what the line needs, and the boons."""
        bits = 0
        for k in self.line.values():
            for i, n in enumerate(jobs.by_key[k].least):
                if n:
                    bits |= 1 << i
        for i in self.boons:
            bits |= 1 << i
        return bits


def count(rng, table):
    total = sum(w for _, w in table)
    r = rng.next() % total
    for n, w in table:
        if r < w:
            return n
        r -= w
    return table[-1][0]


def weight(job, boons, banes):
    """Boons that match pull, banes that match push."""
    good = sum(max(0, job.apt[i]) for i in boons)
    bad = sum(max(0, job.apt[i]) for i in banes)
    return max(1, WEIGHT_BASE + WEIGHT_MATCH * (good - bad))


def pick_weighted(rng, cands, boons, banes):
    ws = [weight(c, boons, banes) for c in cands]
    r = rng.next() % sum(ws)
    for c, w in zip(cands, ws):
        if r < w:
            return c
        r -= w
    return cands[-1]


def pick_by(rng, items, ws):
    """One of items, by these weights."""
    r = rng.next() % sum(ws)
    for x, w in zip(items, ws):
        if r < w:
            return x
        r -= w
    return items[-1]


def aptitude_total(job):
    """What a class's boons can pull on."""
    return sum(max(0, job.apt[i]) for i in BOON_TYPES)


def tier_mean(jobs, tier):
    """As a fraction; the Elephant Rider counts as a Master too."""
    cs = [j for j in jobs.list if jobs.drawable(j.key) and (j.tier == tier or (tier == MASTER and j.key == ELEPHANT))]
    return sum(aptitude_total(j) for j in cs), len(cs)


def pull(job, mean, boons, banes):
    """In tenths."""
    g = sum(max(0, job.apt[i]) for i in boons) - sum(max(0, job.apt[i]) for i in banes)
    if g <= 0:
        return PULL_BASE
    return PULL_BASE + PULL_MATCH * g * mean[0] // (aptitude_total(job) * mean[1])


def linked(up, low):
    """Job.bin links low below up."""
    return up.lower == low.key or low.upper == up.key


def top_lines(jobs, female):
    """Every (Advanced, Master, Divine) line a character can draw; their order is part of every seed.
    The Elephant Rider is its own Master."""
    def tier(t):
        return [j for j in jobs.list if jobs.drawable(j.key) and j.tier == t and (j.sex != FEMALE or female)]

    advs, divs = tier(ADVANCED), tier(DIVINE)
    out = []
    for m in tier(MASTER):
        below = [a for a in advs if linked(m, a)]
        extra = jobs.by_key.get(EXTRA_ADVANCED.get(m.key))
        if extra is not None and extra in advs and extra not in below:
            below.append(extra)
        for a in below:
            above = [d for d in divs if linked(d, m) or linked(d, a)]
            if m.apt[WHITE] >= WHITE_MASTER and any(linked(d, m) for d in divs):
                above += [d for d in divs if d not in above and d.apt[WHITE] >= WHITE_DIVINE]
            out += [(a, m, d) for d in above or divs]

    el = jobs.by_key.get(ELEPHANT)
    if el is not None and el in advs:
        out += [(el, el, d) for d in divs]
    return out


def line_weight(line, means, boons, banes):
    """The Elephant Rider's line has no Master, so it counts only once."""
    a, m, d = line
    w = BALANCE.get(a.key, 100) * BALANCE.get(d.key, 100)
    w *= pull(a, means[ADVANCED], boons, banes) * pull(d, means[DIVINE], boons, banes)
    if m is not a:
        w *= BALANCE.get(m.key, 100) * pull(m, means[MASTER], boons, banes)
    else:
        w *= 100 * PULL_BASE
    return w


def draw_character(seed, ident, jobs, female):
    rng = rng_for(seed, "class|" + ident)
    nb, nn = count(rng, BOON_COUNTS), count(rng, BANE_COUNTS)
    free = list(BOON_TYPES)
    picked = []
    for _ in range(nb + nn):
        picked.append(free.pop(rng.next() % len(free)))
    boons, banes = picked[:nb], picked[nb:]

    def ok(j):
        return j.sex != FEMALE or female

    def drawable(tier):
        return [j for j in jobs.list if jobs.drawable(j.key) and j.tier == tier and ok(j)]

    # >> the top first (Advanced, Master and Divine as one), then down the tree <<
    lines = top_lines(jobs, female)
    means = {t: tier_mean(jobs, t) for t in (ADVANCED, MASTER, DIVINE)}
    if ident in MASTER_STARTERS:
        # >> the Master first, by the boons alone <<
        masters = []
        for x in lines:
            if x[1] not in masters:
                masters.append(x[1])
        master = pick_by(rng, masters, [pull(x, means[MASTER], boons, banes) for x in masters])
        lines = [x for x in lines if x[1] is master]
    a, m, d = pick_by(rng, lines, [line_weight(x, means, boons, banes) for x in lines])
    line = {ADVANCED: a.key, MASTER: m.key, DIVINE: d.key}

    cur = a
    for tier in (2, 1):
        allowed = drawable(tier)
        cands = [j for j in allowed if linked(cur, j)]
        if not cands:
            cands = [j for j in allowed if j.family == cur.family] or allowed
        if not cands:
            line[tier] = cur.key
            continue
        cur = pick_weighted(rng, cands, boons, banes)
        line[tier] = cur.key

    # >> a bane the line cannot have, such as Bows on a Ranger, moves to a free type or goes away <<
    needed = {i for t in range(1, DIVINE + 1) for i in BOON_TYPES if jobs.by_key[line[t]].least[i]}
    for k, b in enumerate(list(banes)):
        if b not in needed:
            continue
        free = [i for i in BOON_TYPES if i not in needed and i not in boons and i not in banes]
        banes[k] = free[rng.next() % len(free)] if free else None
    banes = [b for b in banes if b is not None]
    return Draw(boons, banes, line)


def upgrade(rng, w, stage):
    """The copy this stage gives: the highest one up to the level drawn."""
    r = rng.next() % 100
    level = STAGE_ODDS[stage][-1][0]
    for lv, weight in STAGE_ODDS[stage]:
        if r < weight:
            level = lv
            break
        r -= weight

    copies = w.copies
    if level >= 4:
        high = sorted(n for n in copies if n >= 4)
        if high:
            return copies[high[rng.next() % len(high)]]
    below = [n for n in copies if n <= level]
    return copies[max(below)] if below else w.key


def draw_weapon(rng, weapons, jobs, job, ranks, boons, stage, player=False, only=None):
    """pick_weapon(), upgraded by the story stage; None -> none."""
    w = pick_weapon(rng, weapons, jobs, job, ranks, boons, player, only)
    return None if w is None else upgrade(rng, w, stage)


def wield_kinds(weapons, jobs, job, ranks, player=False, exclude=()):
    """The weapon types a unit draws from: the ones its class needs, else any it can use, with a rank and a weapon to wield."""
    j = jobs.by_key[job]
    kinds = [k for k in range(WEAPON_KINDS) if j.least[k] and ranks[k] and j.apt[k] >= 0]
    kinds = kinds or [k for k in range(WEAPON_KINDS) if ranks[k] and j.apt[k] >= 0]
    return [k for k in kinds
            if any(w.wieldable(ranks) for w in weapons.pool[k] if not (player and w.variant()) and w.key not in exclude)]


def pick_weapon(rng, weapons, jobs, job, ranks, boons, player=False, only=None, exclude=()):
    """A plain weapon of the unit's own level, or None.
    player: no story variant; only: this type, if possible; exclude: what the receiver already has."""
    def drawable(k):
        return [w for w in weapons.pool[k] if not (player and w.variant()) and w.key not in exclude]

    kinds = wield_kinds(weapons, jobs, job, ranks, player, exclude)
    if not kinds:
        return None
    if only in kinds:
        kinds = [only]

    ws = [BOON_WEAPON_WEIGHT if k in boons else 1 for k in kinds]
    r = rng.next() % sum(ws)
    kind = kinds[-1]
    for k, w in zip(kinds, ws):
        if r < w:
            kind = k
            break
        r -= w

    pool = [w for w in drawable(kind) if w.wieldable(ranks)]
    band = max(w.need[kind] for w in pool)
    pool = [w for w in pool if w.need[kind] == band]
    return pool[rng.next() % len(pool)]


def class_idents(kasumi):
    """Whose classes change."""
    return list(POOL) + [ESHMEL] + ([KASUMI_SLOT] if kasumi else [])


def boss_keys():
    """The bosses outside the pool, in the order drawn."""
    return BOSS_IDENTS + BOSS_RECORDS


def draw_line(ident, d):
    traits = " ".join(["+" + TYPE_NAMES[i] for i in d.boons] + ["-" + TYPE_NAMES[i] for i in d.banes]) or "-"
    return "randomizer: classes:   %s: %s | %s" % (ident, traits, " > ".join(class_name(d.line[t]) for t in range(1, DIVINE + 1)))


# >> items <<
def is_weapon(k, weapons, jobs):
    """A unit's attack: one of the five weapon types, or a class's own weapon."""
    w = weapons.by_key.get(k) if k else None
    return w is not None and (w.kind < WEAPON_KINDS or k in jobs.own_weapons)


def new_items(rng, items, weapons, jobs, job, ranks, boons, ensure, fixed, stage, player=False, want=None, pool=None, recruit=False):
    """The items with their weapons drawn again. Returns (new items, how many drawn or added, the slots that now hold an item).
    Special weapons stay; one is added beside a special weapon on its own, or (ensure) when the unit has none it can wield.
    fixed: a map's five slots, None for an empty one; want: a type it must carry, for its forced arts.
    pool: a magic-only unit gets a usable item instead, and a recruit always gets one."""
    j = jobs.by_key[job]
    out = list(items)
    changed = 0
    own = list(j.own)
    usable = kept = False
    has_want = want is None
    swapped = []

    for i, k in enumerate(items):
        if not is_weapon(k, weapons, jobs):
            continue
        w = weapons.by_key[k]
        if w.signature():
            usable = usable or w.usable(j, ranks)
            has_want = has_want or (w.kind == want and w.usable(j, ranks))
            kept = True
            continue

        n = own.pop(0) if own else draw_weapon(rng, weapons, jobs, job, ranks, boons, stage, player, None if has_want else want)
        if n is None:
            if pool is not None:
                out[i] = pool.weighted(rng, MAGIC_ONLY_WEIGHTS)
                swapped.append(i)
            continue
        out[i] = n
        changed += 1
        usable = True
        has_want = has_want or weapons.by_key[n].kind == want

    if has_want and not (kept and not changed) and not (ensure and not usable):
        return out, changed, swapped
    if not has_want:
        add = draw_weapon(rng, weapons, jobs, job, ranks, boons, stage, player, want)
    else:
        add = j.own[0] if j.own else draw_weapon(rng, weapons, jobs, job, ranks, boons, stage, player)
    item = add is None
    if item:
        # >> magic only: one item at most <<
        if pool is None or swapped or not ((kept and not usable) or recruit):
            return out, changed, swapped
        add = pool.weighted(rng, MAGIC_ONLY_WEIGHTS)

    if not fixed:
        at = len(out)
        out.append(add)
    elif None in out:
        at = out.index(None)
        out[at] = add
    else:
        return out, changed, swapped

    if item:
        swapped.append(at)
        return out, changed, swapped
    return out, changed + 1, swapped


# >> Person.bin <<
class Record:
    """What the maps need to know about a record."""
    __slots__ = ("ident", "job", "ranks", "boons", "base")


def best_weapon_kind(job):
    """The type a class is best at; None -> magic only."""
    kinds = [k for k in range(WEAPON_KINDS) if job.apt[k] >= 0]
    return max(kinds, key=lambda k: (job.apt[k], -k)) if kinds else None


def has_attack_spell(items):
    return any(s is not None and s.type == BLACK and s.base != WALL for s in map(spell_by_iid, items))


def apply_person(data, seed, jobs, weapons, kasumi=False, pool=None):
    """Returns (bytes, log lines, {PID: Record}); pool: the item pool, for the magic-only units."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS, F_EARLY, F_LATE, F_ITEMS, F_FOCUS, F_FORCE,
                                     F_STANDING)}
    rank_f = [typed_field(t, n, "u8").off for n in PERSON_RANKS]
    apt_f = [typed_field(t, n, "s8").off for n in TYPES]

    idents = class_idents(kasumi)
    keys = idents + boss_keys()
    recs = {}
    base = {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT]) or b.key(rec)   # a boss with no identifier goes by its PID
        if ident not in keys:
            continue
        recs.setdefault(ident, []).append(rec)
        if ident in BOSS_RECORDS:   # a story record on its own; no base record
            continue
        if ident not in base and b.ptr(rec + f[F_AID]) is not None and b.ptr(rec + f[F_REUSE]) is None:
            base[ident] = rec

    e = gamedata_edit.Editor(bytes(data))
    arrays, lines, records, lords = [], [], {}, []
    n_recs = n_weapons = n_spells = n_swapped = drawn = bosses = 0
    for ident in keys:
        rs = recs.get(ident)
        if not rs:
            continue
        first = base.get(ident, rs[0])
        female = b.d[H + first + f[F_GENDER]] == FEMALE
        d = draw_character(seed, ident, jobs, female)
        if ident in idents:
            drawn += 1
        else:
            bosses += 1
        lines.append(draw_line(ident, d))
        focus = d.focus(jobs)

        for rec in rs:
            old = b.string(rec + f[F_CLASS])
            if jobs.tier_of(old) is None:
                continue
            new = d.reclass(jobs, old)
            n_recs += 1

            exam = old == COMMONER and ident in EXAM_LORDS and rec == base.get(ident)
            if new != old and not exam:
                e.set_ptr(rec + f[F_CLASS], new)
            if exam:
                standing = 1 + rng_for(seed, "standing|" + ident).next() % len(STANDINGS)
                e.data[rec + f[F_STANDING]] = standing
                lords.append("%s %s" % (ident, STANDINGS[standing - 1]))

            for i, o in enumerate(apt_f):
                if i != SPECIAL:
                    e.data[rec + o] = d.aptitude(i) & 0xFF
            nj = jobs.by_key[new]
            ranks = [max(b.d[H + rec + o], nj.least[i]) for i, o in enumerate(rank_f)]
            best = best_weapon_kind(nj)
            if best is not None and not any(ranks[k] and nj.apt[k] >= 0 for k in range(WEAPON_KINDS)):
                ranks[best] = E_RANK   # E in its best type, so it can attack
            for i, o in enumerate(rank_f):
                e.data[rec + o] = ranks[i]

            forced = _array(b, rec + f[F_FORCE])
            if best is None and not nj.own and None not in forced and not has_attack_spell(forced):
                rng = rng_for(seed, "magic|" + b.key(rec))
                arrays.append((rec + f[F_FORCE], forced + [FORCED_SPELLS[rng.next() % len(FORCED_SPELLS)]]))
                n_spells += 1

            e.data[rec + f[F_FOCUS]:rec + f[F_FOCUS] + 2] = focus.to_bytes(2, "little")
            for fld in (F_EARLY, F_LATE):
                old_list = _array(b, rec + f[fld])
                if None in old_list:   # a null element; the game has none
                    continue
                new_list = []
                for k in old_list:
                    m = k if k == COMMONER or jobs.tier_of(k) is None else d.reclass(jobs, k)
                    if not new_list or new_list[-1] != m:
                        new_list.append(m)
                if new_list != old_list:
                    arrays.append((rec + f[fld], new_list))

            items = _array(b, rec + f[F_ITEMS])
            is_base = rec == base.get(ident)
            if (items or is_base) and None not in items:
                rng = rng_for(seed, "items|" + b.key(rec))
                stage = weapon_stage(b.key(rec), record_stage(b.key(rec), ident, is_base))
                new_list, n, swapped = new_items(rng, items, weapons, jobs, new, ranks, d.boons, is_base, False, stage, player=True,
                                                 pool=pool, recruit=is_base and ident in idents)
                if new_list != items:
                    arrays.append((rec + f[F_ITEMS], new_list))
                    n_weapons += n
                    n_swapped += len(swapped)

            r = Record()
            r.ident, r.job, r.ranks, r.boons, r.base = ident, new, ranks, d.boons, is_base
            records[b.key(rec)] = r

    write_arrays(e, b.data_size, arrays)
    out = e.build()
    head = "randomizer: classes: seed %d: %d characters, %d bosses outside the pool" % (seed, drawn, bosses)
    if lords:
        lines.append("randomizer: classes: route lords start in their standing until their exam: " + ", ".join(lords))
    return out, [head] + lines + ["randomizer: Person.bin: classes on %d records, %d weapons drawn, %d items given to magic-only "
                                  "units, %d attack spells forced (fnv1a64 %016x)" % (n_recs, n_weapons, n_swapped, n_spells,
                                                                                     fnv1a64(out))], records


# >> Growth.bin: the class plans <<
def own_records(b, t, f, idents=None):
    """Each character's records, and the base record: the first with a model of its own.
    Returns ({identifier: [record]}, {identifier: record}); idents None -> everyone."""
    recs, base = {}, {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if not ident or (idents is not None and ident not in idents):
            continue
        recs.setdefault(ident, []).append(rec)
        if ident not in base and b.ptr(rec + f[F_AID]) is not None and b.ptr(rec + f[F_REUSE]) is None:
            base[ident] = rec
    return recs, base


def list_owners(b, t, f, idents=None):
    """{learning list: who names it}, without the generic ones."""
    owners = {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if not ident or (idents is not None and ident not in idents):
            continue
        for x in _array(b, rec + f[F_LISTS]):
            if x and x not in GENERIC_LISTS and ident not in owners.setdefault(x, []):
                owners[x].append(ident)
    return owners


def drawn_line(seed, ident, jobs, female):
    """The drawn line's classes, Beginner to Divine."""
    line = draw_character(seed, ident, jobs, female).line
    return [line[tier] for tier in range(1, DIVINE + 1)]


def own_classes(b, f, recs, jobs):
    """The classes a character's records have, each once."""
    return list(dict.fromkeys(k for k in (b.string(rec + f[F_CLASS]) for rec in recs) if jobs.tier_of(k)))


def plan_draws(person_data, seed, jobs, kasumi=False):
    """Returns ({class plan: Draw}, the plans two characters share, which stay)."""
    b = gamedata_bin.GameDataBin(bytes(person_data))
    t = b.table(T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_PLAN)}
    idents = class_idents(kasumi)
    recs, base = own_records(b, t, f, idents)
    owner, out = {}, {}

    for ident in idents:
        rs = recs.get(ident)
        if not rs:
            continue
        glids = []
        for rec in rs:
            g = b.string(rec + f[F_PLAN])
            if g and g not in glids:
                glids.append(g)
        if not glids:
            continue

        first = base.get(ident, rs[0])
        d = draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == FEMALE)
        for g in glids:
            owner.setdefault(g, []).append(ident)
            out.setdefault(g, d)

    shared = [g for g, who in owner.items() if len(who) > 1]
    for g in shared:
        del out[g]
    return out, shared


def apply_growth_plans(data, draws, shared, jobs):
    """Each class plan follows its character's line; the game levels a late recruit up through it. Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = next((t for t in b.tables() if t.name == T_PLAN), None)
    if t is None or t.depth != 2:
        return bytes(data), "randomizer: Growth.bin: no class plans"
    f_cat = t.field("カテゴリ").off   # [category]
    cols = [f for f in t.fields if f.type == "string"]

    e = gamedata_edit.Editor(bytes(data))
    plans = cells = 0
    for g, recs in t.groups:
        d = draws.get(g)
        if d is None:
            continue

        for rec in recs:
            if b.d[H + rec + f_cat] != PLAN_CLASSES:
                continue
            changed = False
            for c in cols:
                name = b.string(rec + c.off)
                if not name or "JID_" + name == COMMONER or jobs.tier_of("JID_" + name) is None:
                    continue
                new = d.reclass(jobs, "JID_" + name)[4:]
                if new != name:
                    e.set_ptr(rec + c.off, new)
                    cells += 1
                    changed = True
            plans += changed

    out = e.build() if cells else bytes(data)
    return out, "randomizer: Growth.bin: class plans: %d remapped (%d levels), %d shared left as they are (fnv1a64 %016x)" % (
        plans, cells, len(shared), fnv1a64(out))


# >> Dispos/*.bin <<
def apply_dispos(data, seed, records, jobs, weapons, name, want=None, pool=None):
    """The bosses' weapons are drawn again; some drops are added, mounts of the wrong kind removed, room made for 2x2 units.
    want: {PID: the weapon type its forced arts need}. Returns (bytes, (weapons, drops, mounts, slots changed for a 2x2 class,
    weapons swapped for items, those items dropping))."""
    b = gamedata_bin.parse(bytes(data))
    none = (bytes(data), (0, 0, 0, 0, 0, 0))
    if b is None:
        return none
    t = next((t for t in b.tables() if t.name == T_PLACE), None)
    if t is None:
        return none

    try:
        f_person, f_army, f_mount, f_x, f_z, f_size = (t.field(n).off for n in (F_PERSON, F_ARMY, F_MOUNT, F_PLACE_X, F_PLACE_Z,
                                                                                F_PLACE_SIZE))
        f_items = [t.field(n).off for n in F_CARRY]
        f_drops = [t.field(n).off for n in F_DROP]
    except KeyError:
        return none

    e = gamedata_edit.Editor(bytes(data))
    n_weapons = n_drops = n_mounts = n_swapped = n_item_drops = 0
    for rec in t.records():
        pid = b.string(rec + f_person)
        r = records.get(pid)
        if r is None:
            continue
        army = b.d[H + rec + f_army]
        if army == PLAYER_ARMY and r.base:
            continue

        items = [b.string(rec + o) for o in f_items]
        drops = [b.u32(rec + o) for o in f_drops]
        slots = [i for i, k in enumerate(items) if is_weapon(k, weapons, jobs)]

        # >> the key names weapons only: the spells edit the same map first <<
        rng = rng_for(seed, "carry|%s|%s" % (pid, "|".join("%d:%s" % (i, items[i]) for i in slots)))
        had = any(drops[i] for i in slots)
        player = army == PLAYER_ARMY or had   # its weapons may end up with the player
        new, n, swapped = new_items(rng, items, weapons, jobs, r.job, r.ranks, r.boons, True, True, weapon_stage(pid, map_stage(name)),
                                    player, (want or {}).get(pid), pool)

        for o, old, now in zip(f_items, items, new):
            if now != old:
                e.set_ptr(rec + o, now)
        n_weapons += n
        n_swapped += len(swapped)

        if army != PLAYER_ARMY:
            now_slots = [i for i, k in enumerate(new) if is_weapon(k, weapons, jobs)]
            if not had and now_slots and rng.next() % DROP_ODDS == 0 and not weapons.by_key[new[now_slots[0]]].variant():
                e.u32(rec + f_drops[now_slots[0]], 1)
                n_drops += 1
            for i in swapped:   # a class item always drops
                if drops[i] or new[i] in pool.classes or rng.next() % 100 < MAGIC_ONLY_DROP:
                    if not drops[i]:
                        e.u32(rec + f_drops[i], 1)
                    n_item_drops += 1

        mount = b.string(rec + f_mount)
        if mount and jobs.ride_kind.get(mount) != jobs.mount_kind(r.job):
            e.data[rec + f_mount:rec + f_mount + 8] = bytes(8)
            e.clear_ptr(rec + f_mount)
            n_mounts += 1

    here = name[:-4] if name.endswith(".bin") else name
    room = set()   # placements changed for a 2x2 class

    def large(pid):
        return pid in records and jobs.by_key[records[pid].job].size >= LARGE

    if here in ROOM_MAPS:
        for m, pid, at, to, needs in ROOM_MOVES:
            if m != here or not any(large(p) for p in needs):
                continue
            for rec in t.records():
                if (b.string(rec + f_person) == pid and b.d[H + rec + f_army] == PLAYER_ARMY and
                        (b.d[H + rec + f_x], b.d[H + rec + f_z]) == at):
                    e.data[rec + f_x], e.data[rec + f_z] = to
                    room.add(rec)

        for rec in t.records():
            if b.d[H + rec + f_army] != PLAYER_ARMY or b.d[H + rec + f_size] == LARGE:
                continue
            pid = b.string(rec + f_person)
            if large(pid) if pid else any(large(p) for p in ROOM_MAPS[here]):
                e.data[rec + f_size] = LARGE
                room.add(rec)

    if not (n_weapons or n_drops or n_mounts or room or n_swapped):
        return none
    return e.build(), (n_weapons, n_drops, n_mounts, len(room), n_swapped, n_item_drops)


def dispos_line(rel, counts, out):
    moved = ", %d slots changed for a 2x2 class" % counts[3] if counts[3] else ""
    moved += ", %d items given to magic-only units (%d dropping)" % (counts[4], counts[5]) if counts[4] else ""
    return "randomizer: %s: classes: %d boss weapons drawn, %d drops added, %d mounts removed%s (fnv1a64 %016x)" % (
        (rel,) + tuple(counts[:3]) + (moved, fnv1a64(out)))
