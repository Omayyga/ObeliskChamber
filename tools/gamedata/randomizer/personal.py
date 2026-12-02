# SPDX-License-Identifier: GPL-3.0-or-later
"""Personal skills ([fefw] randomize_personal, randomize_personal_fit): Growth.bin, Person.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_personal.cpp.

How personal skills work. A personal skill is a skill of 種類 10 (Skill.bin スキル). A character learns it from its own learning list
(Growth.bin 技能習得, LID_コウカ: SID_朱き魔力 Zhu Ming at level 1, type 0, rank 0; the lords at level 0), with, on most lists, two
skills themed on it at levels 20 and 35 (the kit: Tiara's Tactician's Wit, then Tactician's Insight and Tactician's Insight＋; a
follow-up can upgrade the personal one); four have it on their records instead (強制スキル: Castor's Windstorm, Lon's Qi Mastery,
Cirnesh's and Chelsea's Siblings in Step). 44 of the pool have none.

What changes (the owner's rules, docs/randomizer/HANDOFF.md step 5g): every character (the pool, Kumos's slot while the second
Eshmel is in; classes.class_idents but Eshmel) draws an item of the pool: one of the 68 kits (KITS: a character's personal skill(s)
and, but for the lords (LORDS, who keep their Blaze Art skills), its level 20/35 skills), or one of SINGLES (the master and thermae
skills with a trigger %). Left out: the monster ones, Siblings in Step, Eshmel's Light of Salvation (Eshmel keeps it and draws one
extra skill of SINGLES, a secondary skill he can unequip). Modes: "shuffle" deals every item once (never a character's own while
another fits), then the rest draw with repeats; "random" draws with repeats. Fit: "random" (anything), or "class": an item whose
condition (its personal skill's 必要スキル: a weapon type, magic, healing magic, cavalry, the charioteer or elephant rider) the
character's class line cannot meet is left out of its draw (CONDITIONS; the line as the stats read it: with randomize_classes the
drawn one, else its records' classes). Heavyweight Class (HEAVYWEIGHT: no mounted or flying class change) never goes to a line with
a mounted or flying class, in both fits (owner).
The files: every learning list of these characters (but LID_汎用) loses its kit rows (any row teaching a skill of KITS), their records
lose the forced personal skills (FORCED_PERSONAL), and each character gets a new list, NEW_LIST_PREFIX + identifier, with its item's
rows (the personal skill(s) at level 0 for a lord, 1 for the others; the follow-ups at their levels; a single skill as its personal
copy, PERSONAL_SUFFIX, added to Skill.bin), named on all its records and on
any other record (the stand-ins, 代理) that names a list of that character alone. One generator (the seed and PERSONAL_SALT) deals
in character order; Eshmel's extra has its own ("personal|Ism").
"""
import gamedata_bin
import gamedata_edit

from .common import PAIRS_PER_LINE, SplitMix64, fnv1a64
from . import classes as rc, stats as rst
from .spells import write_arrays, _array

# The kits, in the pool's order (owner, English name, personal skill(s), follow-ups (level, skill), the personal skill's 必要スキル
# alternatives): read from the vanilla files (tests: TestPersonalInGame checks them)
KITS = [
    ("Kai", "Brio", ["SID_活発"], [], ()),
    ("Tia", "Tactician's Wit", ["SID_軍師の才"], [(20, "SID_軍師の炯眼"), (35, "SID_軍師の炯眼＋")], (("SID_戦技[補]",),)),
    ("Pet", "Steady Aim", ["SID_狙い撃ち"], [(20, "SID_誤差修正"), (35, "SID_誤差修正＋")], (("SID_弓", "SID_戦技[攻]",),)),
    ("Hur", "Patch Up", ["SID_応急手当"], [(20, "SID_無事の祈り"), (35, "SID_無事の祈り＋")], ()),
    ("Bel", "Requiem Style", ["SID_鎧葬流"], [(35, "SID_先の先")], ()),
    ("Gat", "Brave Assist", ["SID_助太刀"], [(20, "SID_牙閃"), (35, "SID_牙閃＋")], ()),
    ("Max", "Blink of an Eye", ["SID_瞬転"], [(20, "SID_瞬刃"), (35, "SID_瞬刃＋")], ()),
    ("Gol", "Heavyweight Class", ["SID_重量級の戦士"], [(20, "SID_抑えつけ"), (35, "SID_抑えつけ＋")], ()),
    ("Dan", "Stage Directions", ["SID_戦場の作劇"], [(20, "SID_追加演出"), (35, "SID_追加演出＋")], ()),
    ("Dit", "Murderous Intent", ["SID_殺意"], [], ()),
    ("Fab", "Dark Calling", ["SID_闇呼び"], [(20, "SID_闇の秘術"), (35, "SID_闇の秘術＋")], ()),
    ("Esm", "Brawn", ["SID_怪力"], [(20, "SID_槍投げの達人"), (35, "SID_槍投げの達人＋")], ()),
    ("Mic", "Veteran's Mettle", ["SID_歴戦の強者"], [(20, "SID_鉄血"), (35, "SID_鉄血＋")], ()),
    ("Orh", "Solid and Sturdy", ["SID_機械の体"], [(20, "SID_調魂＋"), (35, "SID_機構共鳴")], ()),
    ("Die", "Caretaker", ["SID_用心棒"], [(20, "SID_容赦無し"), (35, "SID_容赦無し＋")], ()),
    ("Lor", "Steadfast", ["SID_心の余裕"], [(20, "SID_絶好調"), (35, "SID_絶好調＋")], ()),
    ("Set", "Ready for Battle", ["SID_臨戦態勢"], [(20, "SID_正義の執行"), (35, "SID_正義の執行＋")], ()),
    ("Nin", "Spirits' Voices", ["SID_精霊の声"], [(20, "SID_精霊の導き"), (35, "SID_精霊の導き＋")], ()),
    ("Seo", "Royal Resolve", ["SID_不退の覚悟"], [], ()),
    ("Bon", "Sage Advice", ["SID_入れ知恵"], [(20, "SID_補足説明"), (35, "SID_補足説明＋")], ()),
    ("Tob", "Power Arts", ["SID_大技"], [(20, "SID_本気の一発"), (35, "SID_本気の一発＋")], (("SID_戦技[攻]",),)),
    ("Lil", "Safety First", ["SID_安全策"], [(20, "SID_なんかいい感じ"), (35, "SID_なんかいい感じ＋")], ()),
    ("Lys", "Racing Attack", ["SID_疾走攻撃"], [(20, "SID_加速"), (35, "SID_加速＋")], ()),
    ("Tal", "Swashbuckler's Luck", ["SID_冒険王の英運"], [(20, "SID_勝利の風")], ()),
    ("Urs", "Management Skills", ["SID_商会の支配人"], [(20, "SID_好機"), (35, "SID_好機＋")], ()),
    ("Lou", "Falcon", ["SID_はやぶさ"], [(20, "SID_見切り"), (35, "SID_見切り＋")], ()),
    ("Sim", "Close Call", ["SID_死にそびれ"], [(20, "SID_悪運"), (35, "SID_悪運＋")], ()),
    ("Fia", "Graceful Light", ["SID_淑光"], [(20, "SID_信仰の賜物"), (35, "SID_信仰の賜物＋")], (("SID_回復魔法",),)),
    ("Led", "Blindside", ["SID_闇討ち"], [], ()),
    ("Buc", "Guardian's Duty", ["SID_守護騎士の務め"], [(20, "SID_返礼の一撃"), (35, "SID_返礼の一撃＋")], ()),
    ("Sci", "Goddess's Favor", ["SID_女神の恩寵"], [(20, "SID_風任せ"), (35, "SID_風任せ＋")], ()),
    ("Oly", "Competitive Zeal", ["SID_負けず嫌い"], [(20, "SID_情動のリザイア"), (35, "SID_情動のリザイア＋")], (("SID_魔法[全]",),)),
    ("Moo", "Signs of Growth", ["SID_成長の兆し"], [(20, "SID_強戦士の血"), (35, "SID_強戦士の血＋")], ()),
    ("Anh", "Celestial Flow", ["SID_流気功１", "SID_流気功２", "SID_流気功３"], [(20, "SID_連貫円滑＋"), (35, "SID_経路増築")], ()),
    ("Naz", "Quick Draw", ["SID_先手必勝"], [(20, "SID_俺は止まらねぇ"), (35, "SID_俺は止まらねぇ＋")], ()),
    ("Sar", "Cooler Heads", ["SID_引き留め役"], [(20, "SID_注意喚起"), (35, "SID_注意喚起＋")], ()),
    ("Dai", "One Chance", ["SID_一発勝負"], [(20, "SID_全力"), (35, "SID_全力＋")], ()),
    ("Hal", "Adaptability", ["SID_順応"], [(20, "SID_足止め"), (35, "SID_足止め＋")], ()),
    ("Kou", "Zhu Ming", ["SID_朱き魔力"], [], (("SID_魔法[全]",),)),
    ("Tro", "Yun Shou", ["SID_雲手"], [], (("SID_格闘",),)),
    ("Mar", "Warrior's Eyes", ["SID_戦神の眼"], [], ()),
    ("Aur", "Blinking Star", ["SID_神秘の加護"], [], ()),
    ("Guj", "Hot-Headed", ["SID_気分屋"], [(20, "SID_気分は上々"), (35, "SID_気分は上々＋")], ()),
    ("Yan", "Monkly Havoc", ["SID_破戒僧"], [(20, "SID_活力結界"), (35, "SID_活力結界＋")], (("SID_撃破済み",),)),
    ("Iio", "With My Steed", ["SID_愛馬との連携"], [(20, "SID_騎乗突撃"), (35, "SID_騎乗突撃＋")], (("SID_騎兵",),)),
    ("Pep", "Hunter's Snare", ["SID_狩人の待ち伏せ"], [(20, "SID_王の威光"), (35, "SID_王の威光＋")], ()),
    ("Noc", "Warrior's Clarity", ["SID_集中"], [(20, "SID_ゾーン"), (35, "SID_ゾーン＋")], ()),
    ("Sop", "Healing Knowledge", ["SID_治癒の心得"], [(20, "SID_遠隔治癒"), (35, "SID_遠隔治癒＋")], (("SID_回復魔法",),)),
    ("Cat", "Punishing Squall", ["SID_疾風"], [(20, "SID_風を味方に"), (35, "SID_風を味方に＋")], ()),
    ("Ned", "Barge Through", ["SID_強行突破"], [(20, "SID_疾駆"), (35, "SID_疾駆＋")], (("SID_騎兵",),)),
    ("Zac", "Hatchet Man", ["SID_斧包丁"], [(20, "SID_卑劣"), (35, "SID_卑劣＋")], (("SID_斧",),)),
    ("Maj", "Hellbent Axe", ["SID_暴れ斧"], [(20, "SID_恐れ知らず"), (35, "SID_恐れ知らず＋")], (("SID_斧",),)),
    ("Ven", "Wheeled Warrior", ["SID_車上の戦闘術"], [(20, "SID_戦車乗り"), (35, "SID_戦車乗り＋")], (("SID_戦車兵専用",),)),
    ("Ini", "Heavy-Bow User", ["SID_強弓使い"], [(20, "SID_ぶち抜き"), (35, "SID_ぶち抜き＋")], (("SID_弓",),)),
    ("Jas", "Expert Counter", ["SID_熟練の反撃術"], [(20, "SID_怒涛の反撃"), (35, "SID_怒涛の反撃＋")], ()),
    ("Ale", "Silver Maiden", ["SID_白銀の乙女"], [(20, "SID_飛翔"), (35, "SID_飛翔＋")], ()),
    ("Nuz", "Har Hali Wisdom", ["SID_部族の秘技"], [(20, "SID_秘奥"), (35, "SID_秘奥＋")], (("SID_有効",), ("SID_特効",))),
    ("Cen", "Sturdy Corundum", ["SID_鋼玉の守護"], [], ()),
    ("Asw", "Princess of Arrows", ["SID_弓姫"], [], (("SID_弓",),)),
    ("Nat", "Headlong Rush", ["SID_猪突猛進"], [], ()),
    ("Hri", "Steady Hands", ["SID_冷静沈着"], [], ()),
    ("Kir", "Tyranny", ["SID_暴虐"], [(20, "SID_威迫"), (35, "SID_威迫＋")], ()),
    ("Ann", "Elephant Rush", ["SID_戦象の進撃"], [], (("SID_戦象兵専用",),)),
    ("Gra", "Duke's Ambition", ["SID_覇気"], [], ()),
    ("Kra", "Spirit of Silver", ["SID_銀の精神"], [], ()),
    ("Tah", "Python Technique", ["SID_ピュトーンの流儀"], [], (("SID_格闘", "SID_戦技[攻]",),)),
    ("Cas", "Windstorm", ["SID_暴風"], [], ()),
    ("Lon", "Qi Mastery", ["SID_気の熟知"], [], ()),
]
SINGLES = [
    ("SID_反撃射撃", "Countershot", (("SID_弓",),)),
    ("SID_業師", "Makeshift", (("SID_戦技[攻]",),)),
    ("SID_聖盾", "Aegis", ()),
    ("SID_大盾", "Pavise", ()),
    ("SID_暗月", "Dark Moon", ()),
    ("SID_魔力掌握", "Dominate Magic", ()),
    ("SID_猛盾", "Fierce Shield", ()),
    ("SID_吸収の効能", "Absorption", (("SID_魔法[全]",),)),
    ("SID_戦技尖鋭の効能", "Arts Durability", (("SID_戦技[攻]",),)),
    ("SID_超活性の効能", "Revitalize", ()),
    ("SID_傷癒の効能", "Heal Effect", ()),
    ("SID_静心の効能", "Calm", (("SID_魔法[全]",),)),
    ("SID_大治癒の効能", "Max Healing", ()),
    ("SID_吸収の効能＋", "Absorption+", (("SID_魔法[全]",),)),
    ("SID_超活性の効能＋", "Revitalize+", ()),
    ("SID_傷癒の効能＋", "Heal Effect+", ()),
    ("SID_静心の効能＋", "Calm+", (("SID_魔法[全]",),)),
]

LORDS = ["Kai", "Dit", "Seo", "Led"]      # their personal skill at level 0; their level 20/35 skills are Blaze Art ones and stay
FORCED_PERSONAL = ["SID_暴風", "SID_気の熟知", "SID_兄妹の連携", "SID_妹兄の連携"]
HEAVYWEIGHT = "SID_重量級の戦士"
ESHMEL = "Ism"
NEW_LIST_PREFIX = "LID_個性_"
# A single skill drawn as a personal one is a copy of it (Skill.bin, apply_skill) of 種類 10 (the personal slot), not exclusive (排他習得
# 0: the thermae ones are 2, the baths' rule) and with no equip priority (装備優先 0, as the personal skills); Eshmel's extra, when a
# thermae skill, a copy that is only not exclusive (it stays a secondary skill). Owner, 2026-12-02: "show it as a personal skill".
PERSONAL_SUFFIX, LASTING_SUFFIX = "[個性]", "[常時]"
THERMAE_MARK = "の効能"
# A skill with no icon name (表示アイコン) shows the sprite ICON_PREFIX + its key (Layout/Textures/Icon_Skill.arc); a copy has a key of
# its own, so it names its original's sprite (owner's report 2026-12-02: Eshmel's Heal Effect had no icon). Nothing else in the files
# or the executable names these skills: their behaviour is all in the fields the copy takes.
ICON_PREFIX = "IconSkill_"
PERSONAL_KIND = 10
GENERIC_LISTS = ["LID_汎用", "LID_無し"]
PERSONAL_SALT = 0x504552534F4E           # "PERSON"
MODES = ["off", "shuffle", "random"]
FITS = ["random", "class"]
OFF, SHUFFLE, RANDOM = range(3)
FIT_RANDOM, FIT_CLASS = range(2)
# What a condition needs of the class line: a type it uses (classes.TYPES: needs or is strong in), or a class in it; anything else
# (combat arts, a defeated foe, effectiveness) any line meets
CONDITION_TYPES = {"SID_剣": [0], "SID_槍": [1], "SID_斧": [2], "SID_弓": [3], "SID_格闘": [4], "SID_魔法[全]": [5, 6],
                   "SID_回復魔法": [6], "SID_騎兵": [9]}
CONDITION_CLASSES = {"SID_戦車兵専用": "JID_戦車兵", "SID_戦象兵専用": rc.ELEPHANT}
T_LEARN, F_LEVEL, F_KIND, F_RANK, F_SKILL = "技能習得", "レベル", "技能タイプ", "技能レベル", "スキル"
F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS, F_LISTS, F_FORCED = "識別子", "性別", "アセットフラグ", "アセット流用", "兵種", "技能習得", "強制スキル"
H = gamedata_bin.HEADER


class Item:
    """A kit or a single skill: its skills, its owner (None for a single) and its condition."""

    def __init__(self, owner, name, personal, follow, conditions):
        self.owner, self.name, self.conditions = owner, name, conditions
        self.personal, self.follow = list(personal), list(follow)

    def rows(self, level):
        """A drawing character's rows: a single skill as its personal copy (PERSONAL_SUFFIX)."""
        if self.owner is None:
            return [(level, s + PERSONAL_SUFFIX) for s in self.personal]
        return [(level, s) for s in self.personal] + list(self.follow)

    def extra_rows(self, level):
        """Eshmel's extra (a single, a secondary skill): a thermae skill as its lasting copy (LASTING_SUFFIX)."""
        return [(level, s + LASTING_SUFFIX if THERMAE_MARK in s else s) for s in self.personal]


ITEMS = [Item(o, n, p, f, c) for o, n, p, f, c in KITS] + [Item(None, n, [k], [], c) for k, n, c in SINGLES]
SINGLE_ITEMS = [i for i in ITEMS if i.owner is None]
KIT_SKILLS = {s for o, n, p, f, c in KITS for s in p + [x for _, x in f]}


def mode_of(name):
    return MODES.index(name or "off")


def fit_of(name):
    return FITS.index(name or "random")


def new_list_name(ident):
    return NEW_LIST_PREFIX + ident


def personal_idents(kasumi):
    """The characters who draw: the pool, Kumos's slot while the second Eshmel is in (not Eshmel: he keeps his and draws an extra)."""
    return [i for i in rc.class_idents(kasumi) if i != ESHMEL]


class Line:
    """What a character's class line can do: the types it uses, its classes, whether one rides (a mount: horse, ornius, pegasus...)."""

    def __init__(self, keys, jobs):
        self.keys = keys
        self.used = set(rst.line_types(keys, jobs)[1])
        self.mounted = any(jobs.mount_kind(k) is not None for k in keys)


def meets(item, line, fit):
    if item.personal[0] == HEAVYWEIGHT and line.mounted:
        return False
    if fit == FIT_RANDOM or not item.conditions:
        return True
    for alt in item.conditions:
        ok = True
        for c in alt:
            if c in CONDITION_TYPES:
                ok = ok and any(t in line.used for t in CONDITION_TYPES[c])
            elif c in CONDITION_CLASSES:
                ok = ok and CONDITION_CLASSES[c] in line.keys
        if ok:
            return True
    return False


def draw(seed, mode, fit, lines, eshmel_line=None):
    """{identifier: Item} for the characters of `lines` ({identifier: Line}, in order), and Eshmel's extra (an Item of SINGLE_ITEMS,
    when eshmel_line is given). Returns (draws, extra, repeats)."""
    rng = SplitMix64(seed ^ PERSONAL_SALT)
    used, out, repeats = set(), {}, 0
    for ident, line in lines.items():
        fits = [i for i, it in enumerate(ITEMS) if meets(it, line, fit)]
        others = [i for i in fits if ITEMS[i].owner != ident] or fits
        cands = [i for i in others if i not in used] if mode == SHUFFLE else []
        if not cands:
            cands = others
            repeats += mode == SHUFFLE
        k = cands[rng.next() % len(cands)]
        used.add(k)
        out[ident] = ITEMS[k]
    extra = None
    if eshmel_line is not None:
        r = SplitMix64(seed ^ PERSONAL_SALT ^ fnv1a64(("personal|" + ESHMEL).encode()))
        cands = [it for it in SINGLE_ITEMS if meets(it, eshmel_line, fit)] or SINGLE_ITEMS
        extra = cands[r.next() % len(cands)]
    return out, extra, repeats


def draw_lines(seed, mode, fit, draws, extra, repeats):
    lines = ["randomizer: personal: seed %d, %s, fit %s: %d characters, %d repeats" % (seed, MODES[mode], FITS[fit], len(draws),
                                                                                          repeats)]
    items = ["%s %s" % (ident, it.name) for ident, it in draws.items()]
    if extra is not None:
        items.append("%s +%s" % (ESHMEL, extra.name))
    for i in range(0, len(items), PAIRS_PER_LINE):
        lines.append("randomizer: personal:   " + ", ".join(items[i:i + PAIRS_PER_LINE]))
    return lines


class Plan:
    """What Person.bin's edit leaves for Growth.bin's: the lists to clear of kit rows, the new lists and their rows."""

    def __init__(self):
        self.clear, self.new = [], []     # [list name], [(list name, [(level, skill)])]


def apply_person(data, seed, mode, fit, job_data, classes=False, kasumi=False):
    """Person.bin with every character's new list named on its records (and on records naming one of its lists alone), and the
    forced personal skills gone. job_data: vanilla Job.bin. Returns (bytes, log lines, Plan)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS, F_LISTS, F_FORCED)}
    jobs = rc.Jobs(job_data)
    tiers = {j.key: j.tier for j in jobs.list}
    idents = personal_idents(kasumi)
    recs, base, owners = {}, {}, {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if ident not in idents and ident != ESHMEL:
            continue
        recs.setdefault(ident, []).append(rec)
        if ident not in base and b.ptr(rec + f[F_AID]) is not None and b.ptr(rec + f[F_REUSE]) is None:
            base[ident] = rec
        if ident != ESHMEL:
            for x in _array(b, rec + f[F_LISTS]):
                if x and x not in GENERIC_LISTS:
                    owners.setdefault(x, [])
                    if ident not in owners[x]:
                        owners[x].append(ident)

    def line_of(ident):
        rs = recs.get(ident, [])
        first = base.get(ident, rs[0] if rs else None)
        if classes and first is not None:
            d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
            keys = [d.line[tier] for tier in range(1, rc.DIVINE + 1)]
        else:
            keys = []
            for rec in rs:
                k = b.string(rec + f[F_CLASS])
                if k in tiers and 1 <= tiers[k] <= rc.DIVINE and k not in keys:
                    keys.append(k)
        return Line(keys, jobs)

    lines = {i: line_of(i) for i in idents if i in recs}
    draws, extra, repeats = draw(seed, mode, fit, lines, line_of(ESHMEL) if ESHMEL in recs else None)
    plan = Plan()
    plan.clear = list(owners)
    for ident, it in draws.items():
        plan.new.append((new_list_name(ident), it.rows(0 if ident in LORDS else 1)))
    if extra is not None:
        plan.new.append((new_list_name(ESHMEL), extra.extra_rows(1)))
    alone = {x: who[0] for x, who in owners.items() if len(who) == 1}
    arrays, named, removed = [], 0, 0
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        lists = _array(b, rec + f[F_LISTS])
        if None in lists:
            continue
        mine = ident if ident in draws or (ident == ESHMEL and extra is not None) else None
        if mine is None and ident not in idents:
            mine = next((alone[x] for x in lists if x in alone and alone[x] in draws), None)
        if mine is not None and new_list_name(mine) not in lists:
            arrays.append((rec + f[F_LISTS], lists + [new_list_name(mine)]))
            named += 1
        if ident in draws:
            forced = _array(b, rec + f[F_FORCED])
            kept = [x for x in forced if x not in FORCED_PERSONAL]
            if None not in forced and kept != forced:
                arrays.append((rec + f[F_FORCED], kept))
                removed += len(forced) - len(kept)
    e = gamedata_edit.Editor(bytes(data))
    write_arrays(e, b.data_size, arrays)
    out = e.build() if arrays else bytes(data)
    return out, draw_lines(seed, mode, fit, draws, extra, repeats) + [
        "randomizer: Person.bin: personal skills: a new list on %d records, %d forced personal skills removed (fnv1a64 %016x)" % (
            named, removed, fnv1a64(out))], plan


def apply_growth(data, plan):
    """Growth.bin with the plan's lists cleared of kit rows (the rows after one move up, the list's count drops) and its new lists
    added after the last group. Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    at = next((at for at, name in b.labels if name == T_LEARN), None)
    t = next((t for t in b.tables() if t.name == T_LEARN), None)
    if at is None or t is None or t.depth != 2:
        return bytes(data), "randomizer: Growth.bin: no level-up skill table: the personal skills are left as they are"
    f = {n: t.field(n).off for n in (F_LEVEL, F_KIND, F_RANK, F_SKILL)}
    first = b.ptr(at + 0x28)
    count = b.u32(at + 0x10) >> 16
    e = gamedata_edit.Editor(bytes(data))
    clear = set(plan.clear)
    removed = lists = 0
    for g, (name, recs) in enumerate(t.groups):
        if name not in clear:
            continue
        keep = [r for r in recs if b.string(r + f[F_SKILL]) not in KIT_SKILLS]
        if len(keep) == len(recs):
            continue
        copies, clears = [], []
        for j, src in enumerate(keep):
            dst = recs[j]
            if dst == src:
                continue
            e.data[dst + 0x20:dst + t.rec_size] = b.d[H + src + 0x20:H + src + t.rec_size]
            for o in range(0x20, t.rec_size, 8):
                if src + o in b.ptrs:
                    copies.append((dst + o, src + o))
                elif dst + o in b.ptrs:
                    clears.append(dst + o)
        e.copy_ptrs(copies)
        for x in clears:
            e.clear_ptr(x)
        go = first + 0x30 * g
        e.u32(go + 0x10, (e.u32(go + 0x10) & 0xFFFF) | len(keep) << 16)
        removed += len(recs) - len(keep)
        lists += 1
    new = [(n, rows) for n, rows in plan.new if n not in {g for g, _ in t.groups}]
    if new:
        row = 0
        for g in range(count):
            go = first + 0x30 * g
            row = max(row, b.u32(go + 0x14) >> 16)
            child, n = b.ptr(go + 0x20), b.u32(go + 0x10) >> 16
            for i in range(n if child is not None else 0):
                row = max(row, b.u32(child + t.rec_size * i + 0x14) >> 16)
        tpl = next(r for _, recs in t.groups for r in recs)
        gend = first + 0x30 * count
        e.u32(at + 0x10, (b.u32(at + 0x10) & 0xFFFF) | (count + len(new)) << 16)
        e.insert(gend, bytes(0x30 * len(new)))
        rec = t.rec_size
        k = len(e.data)
        e.insert(k, bytes(rec * sum(len(rows) for _, rows in new)))
        for j, (name, rows) in enumerate(new):
            go = gend + 0x30 * j
            row += 1
            e.set_ptr(go + 8, name)
            e.u32(go + 0x10, (count + j) | len(rows) << 16)
            e.u32(go + 0x14, row << 16)
            e.set_ptr(go + 0x20, k)
            e.add_label(go, name)
            for i, (level, skill) in enumerate(rows):
                e.data[k + 0x20:k + rec] = b.d[H + tpl + 0x20:H + tpl + rec]
                row += 1
                e.set_ptr(k + 8, name)
                e.u32(k + 0x10, 0x10000 | i)
                e.u32(k + 0x14, row << 16 | 1)
                e.data[k + f[F_LEVEL]] = level
                e.data[k + f[F_KIND]] = 0
                e.data[k + f[F_RANK]] = 0
                e.set_ptr(k + f[F_SKILL], skill)
                k += rec
    out = e.build() if (removed or new) else bytes(data)
    return out, "randomizer: Growth.bin: personal skills: %d rows removed from %d lists, %d new lists (fnv1a64 %016x)" % (
        removed, lists, len(new), fnv1a64(out))


def apply_skill(data):
    """Skill.bin with the copies of SINGLES: each one's personal copy, and each thermae one's lasting copy (see PERSONAL_SUFFIX),
    after the last record (labelled, as every record is). Returns (bytes, log line)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table("スキル")
    recs = {b.key(r): r for r in t.records()}
    want = [(k, PERSONAL_SUFFIX) for k, _, _ in SINGLES] + [(k, LASTING_SUFFIX) for k, _, _ in SINGLES if THERMAE_MARK in k]
    want = [(k, x) for k, x in want if k in recs and k + x not in recs]
    if not want:
        return bytes(data), "randomizer: Skill.bin: personal skills: 0 copies added (fnv1a64 %016x)" % fnv1a64(data)
    f_kind, f_excl, f_equip, f_icon = (t.field(n).off for n in ("種類", "排他習得", "装備優先", "表示アイコン"))
    end = list(t.records())[-1] + t.rec_size
    row = max(b.u32(r + 0x14) >> 16 for r in t.records())
    count = len(list(t.records()))
    e = gamedata_edit.Editor(bytes(data))
    e.u32(next(at for at, name in b.labels if name == "スキル") + 0x10, (count + len(want)) << 16)
    e.insert(end, b"".join(bytes(b.d[H + recs[k]:H + recs[k] + t.rec_size]) for k, _ in want))
    for i, (k, x) in enumerate(want):
        rec, src = end + t.rec_size * i, recs[k]
        e.copy_ptrs([(rec + o, src + o) for o in range(0, t.rec_size, 8) if src + o in b.ptrs])
        e.u32(rec + 0x10, 0x10000 | (count + i))
        e.u32(rec + 0x14, (row + 1 + i) << 16 | (b.u32(src + 0x14) & 0xFFFF))
        e.set_ptr(rec + 8, k + x)
        e.data[rec + f_excl] = 0
        if b.string(src + f_icon) is None:
            e.set_ptr(rec + f_icon, ICON_PREFIX + k)
        if x == PERSONAL_SUFFIX:
            e.data[rec + f_kind] = PERSONAL_KIND
            e.data[rec + f_equip] = 0
        e.add_label(rec, k + x)
    out = e.build()
    return out, "randomizer: Skill.bin: personal skills: %d copies added (fnv1a64 %016x)" % (len(want), fnv1a64(out))
