# SPDX-License-Identifier: GPL-3.0-or-later
"""Combat arts ([fefw] randomize_arts): Growth.bin, Person.bin, Smyrnos's boost tutorial (Script/hub/Hub_000_DIT.bin). The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_arts.cpp.

How combat arts work. An art is a skill of 種類 2 (Skill.bin スキル); its 必要スキル names the weapon it needs (SID_剣 sword, SID_槍
lance, SID_斧 axe, SID_弓 bow, SID_格闘 gauntlets; a throw also a throwing weapon), or none (the Lend arts, the Orders, the Teach
arts), or SID_歩兵 (on foot: Swap, Draw Back, Shove, Propel, Defense Stance, Resist Stance). Units learn arts from their learning
lists (Growth.bin 技能習得, the lists spells.py edits too): a row with 技能タイプ 0-4 (sword .. gauntlets) teaches its art at that
weapon rank (技能レベル), most lists one art each at D, C, B and A for every weapon; the support arts sit in command rows (type 12),
armour rows (type 10) or two level rows (Maxime's Swap, Saran's Draw Back at level 1). Person.bin gives a record forced arts (強制戦技:
the bosses, the stand-ins) and excluded ones (除外戦技: the Prologue Ch. 2 lords). Arts on weapons (Item.bin 使用スキル), the class
masteries, Dance, Leda's songs and the duels' hidden arts (duels.py) are none of these and stay (owner, docs/randomizer/HANDOFF.md "Combat
arts: FINAL DESIGN").

What changes (the owner's rules there):
  - every list with an art row is drawn again (the lords' enemy copies, LID_…_敵, are lists of their own): each weapon row keeps its
    weapon type and rank and gets an art of that weapon (WEAPON_ARTS): "shuffle" of the same tier (LOW: usually taught at E/D/C, HIGH:
    B/A/S), "full" any. The draw is a seeded shuffle of the pool per list (the seed, ART_SALT, the list's name, the weapon and the
    tier: permutation()) that maps each vanilla art to a new one: one to one, so no art twice in a list, and Person.bin's edit knows
    what a row of a given vanilla art teaches without reading the list (Growth.bin is edited after Person.bin).
  - the support rows (the Lend chains, the Orders and Teach arts, the stances, the moves: one pool, POOL, the same in both modes): the
    list's support units (a Lend chain, X / X＋ / X＋＋ of one stat, is one unit; any other row one) are drawn again in row order (the
    list's own generator), at most SUPPORT_MAX of them (the rows of the units after that go); each gets a random entry of the pool
    (none twice): a Lend chain fills the unit's rows (a row of a vanilla chain keeps its level, else the levels in order), any other
    entry the unit's first row (its other rows go). The on-foot entries (FOOT_ARTS) only for a list whose characters' class lines are
    on foot throughout (no class with a mount, dismounted twins counting as mounted; with randomize_classes the drawn line, else the
    records' classes). A unit a record's excluded arts name stays as it is (pinned: Krapka's Lend Defense), so the exclusion holds.
  - each pool character with no art row (NEW_LIST_IDENTS: spells.py's 41, Kumos's slot while the second Eshmel is in) gets a new list,
    NEW_LIST_PREFIX + identifier, with an art at D, C, B and A for each weapon (NEW_LIST_RANKS: the permutation's first arts of the
    tier), named on all its records.
  - forced arts: every weapon art of a record's 強制戦技 (but the duelists', DUEL_PREFIX) is drawn again in its tier (both modes), none
    twice. A record the classes reclass (randomize_classes: classes.class_idents, BOSS_IDENTS, BOSS_RECORDS) draws one weapon type
    among those its class on that record can wield (classes.wield_kinds) and all its weapon arts are of it; the classes' map edit
    makes that boss carry a weapon of the type (forced_kinds). Any other record: each art keeps its weapon type.
  - excluded weapon arts follow their row: each becomes what the record's own list (the first it names but LID_汎用) teaches in its
    place, the permutation's image (an art the list does not teach maps to one it does not teach either).
  - with randomize_duels (duels.py), the catalogue arts the duels teach (duels.avoid_arts, seeded alone) are taught only there: a row
    whose image is one takes the next art of its shuffle the list does not teach (weapon_arts), a new list's rows and the forced arts
    skip them. Person.bin's edit cannot read the lists (Growth.bin comes after it), so it settles what an excluded art's row teaches
    without them (excluded_art: its image, or the next free art of its shuffle) and Growth.bin's edit keeps that (Plan.fixed), moving
    any other row that would teach it. With no duel arts, every draw is the one above.
Person.bin's edit makes the plan (Plan: which lists may draw the on-foot arts, the pinned units, the new lists); Growth.bin's late edit
draws and applies it.
"""
import gamedata_bin
import gamedata_edit

from .common import SplitMix64, fnv1a64
from . import asf, classes as rc
from .spells import NEW_LIST_IDENTS, RANK_NAMES, _array, write_arrays
from .units import KASUMI_SLOT

SWORD, LANCE, AXE, BOW, GAUNTLETS = range(5)
KIND_NAMES = ["Sword", "Lance", "Axe", "Bow", "Gauntlets"]
LOW, HIGH = 0, 1
# Every weapon art a list teaches, in Skill.bin's order (a draw picks by index): (skill without SID_, weapon, tier, English name).
# The tier is the rank most lists teach it at (C and below LOW; Ward Arrow, as often B as A, HIGH). Left out: the hidden arts (the
# duels), the arts of weapons and classes (none is in a list).
WEAPON_ARTS = [
    ("剛撃", SWORD, LOW, "Wrath Strike"), ("両断", SWORD, LOW, "Sunder"), ("霞切り", SWORD, LOW, "Haze Slice"), ("峰打ち", SWORD, LOW, "Subdue"),
    ("影詰め", SWORD, LOW, "Shadow Gambit"), ("ぶった斬り", SWORD, LOW, "Chop"), ("燕返し", SWORD, LOW, "Grounder"),
    ("虎切り", SWORD, LOW, "Tiger Slash"), ("鎧通し", SWORD, LOW, "Rend Armor"), ("秘剣", SWORD, LOW, "Finesse Blade"),
    ("クロスワイズ", SWORD, LOW, "Crosswise Cut"), ("デストレッツァ", SWORD, LOW, "Destreza"), ("烈炎の一撃", SWORD, HIGH, "Blaze Blow"),
    ("疾風の一撃", SWORD, HIGH, "Gale Blow"), ("必閃の一撃", SWORD, HIGH, "Flash Blow"), ("波紋斬り", SWORD, HIGH, "Ripple Slash"),
    ("極一閃", SWORD, HIGH, "Vicious Flash"), ("魔刃", SWORD, HIGH, "Hexblade"), ("ミストリーパー", SWORD, HIGH, "Mist Reaper"),
    ("空割り", SWORD, HIGH, "Skysplit"), ("風薙ぎ", SWORD, HIGH, "Windsweep"), ("双刃", SWORD, HIGH, "Twin Blades"),
    ("陽炎", SWORD, HIGH, "Heat Haze"), ("大剛撃", SWORD, HIGH, "Furious Strike"), ("一刀両断", SWORD, HIGH, "Single Sunder"),
    ("大魔刃", SWORD, HIGH, "Greater Hexblade"), ("踏み込み烈風", SWORD, HIGH, "Lunging Gale"), ("ダークレイズ", SWORD, HIGH, "Dark Ray"),
    ("ブレードスラム", SWORD, HIGH, "Blade Slam"), ("命運の一撃", SWORD, HIGH, "Fateful Strike"),
    ("旋風槍", LANCE, LOW, "Tempest Spear"), ("烈風槍", LANCE, LOW, "Gale Spear"), ("流風槍", LANCE, LOW, "Flowing Spear"),
    ("スティンガー", LANCE, LOW, "Stinger"), ("集中投擲", LANCE, LOW, "Focused Throw"), ("守護突槍", LANCE, LOW, "Defending Spear"),
    ("金剛の一撃", LANCE, LOW, "Armored Blow"), ("護身槍", LANCE, LOW, "Protective Spear"), ("突き押し", LANCE, LOW, "Jab"),
    ("早突き", LANCE, LOW, "Quick Thrust"), ("守護旋風", LANCE, HIGH, "Protective Storm"), ("大一番槍", LANCE, HIGH, "Vanguard Spear"),
    ("二連投擲", LANCE, HIGH, "Double Throw"), ("聖突槍", LANCE, HIGH, "Holy Spear"), ("氷槍", LANCE, HIGH, "Frozen Spear"),
    ("流麗の一撃", LANCE, HIGH, "Graceful Blow"), ("光輝の一撃", LANCE, HIGH, "Brilliant Strike"), ("ハムシン", LANCE, HIGH, "Khamsin"),
    ("大投擲", LANCE, HIGH, "Yawning Throw"), ("葬騎の連撃", LANCE, HIGH, "Knightkneel"), ("風切りの氷槍", LANCE, HIGH, "Frozen-Spear Slice"),
    ("翔閃槍", LANCE, HIGH, "Flying Spear"), ("ソードブレイク", LANCE, HIGH, "Sword Breaker"), ("テンペスト", LANCE, HIGH, "Raging Tempest"),
    ("転撃", LANCE, HIGH, "Pivot Strike"),
    ("スパイク", AXE, LOW, "Spike"), ("スマッシュ", AXE, LOW, "Smash"), ("ハーフスパイク", AXE, LOW, "Half Spike"), ("投撃", AXE, LOW, "Hurl"),
    ("兜割り", AXE, LOW, "Helm Splitter"), ("セーフアタック", AXE, LOW, "Careful Attack"), ("無我夢中", AXE, LOW, "Wild Abandon"),
    ("見極めの一撃", AXE, LOW, "Discerning Blow"), ("ダブルアタック", AXE, HIGH, "Double Attack"), ("レイジアップ", AXE, LOW, "Enrage"),
    ("投げ魔斧", AXE, LOW, "Magic Throw"), ("ライオット", AXE, HIGH, "Riot"), ("戦刃の一撃", AXE, HIGH, "Battleblade Strike"),
    ("ガードスパイク", AXE, HIGH, "Guard Spike"), ("槍崩し", AXE, HIGH, "Spear Buster"), ("大物砕き", AXE, HIGH, "Giant Breaker"),
    ("魔風連刃", AXE, HIGH, "Devilwind Flurry"), ("クラッシュ", AXE, HIGH, "Crash"), ("雷斧", AXE, HIGH, "Lightning Axe"),
    ("パワースパイク", AXE, HIGH, "Power Spike"), ("キラースパイク", AXE, HIGH, "Killer Spike"), ("剛腕投擲", AXE, HIGH, "Power Throw"),
    ("ダブルイーグル", AXE, HIGH, "Double Swing"), ("明鏡止水", AXE, HIGH, "Focused Strike"), ("マージブレイク", AXE, HIGH, "Magic Breaker"),
    ("瞬撃", AXE, HIGH, "Instant Strike"), ("三段スパイク", AXE, HIGH, "Triple Spike"), ("逆転乱舞", AXE, HIGH, "Reflecting Dance"),
    ("血風鉄火", AXE, HIGH, "Bloodbath"),
    ("曲射", BOW, LOW, "Curved Shot"), ("急所撃ち", BOW, LOW, "Vital Shot"), ("警戒射撃", BOW, LOW, "Warning Shot"),
    ("囲いの矢", BOW, LOW, "Encloser"), ("スナイプ", BOW, LOW, "Snipe"), ("鉛の矢", BOW, LOW, "Lead Arrow"), ("奇襲の矢", BOW, LOW, "Surprise Shot"),
    ("離脱射撃", BOW, LOW, "Breakaway Shot"), ("脚射ち", BOW, LOW, "Leg Shot"), ("全力一射", BOW, HIGH, "Mighty Shot"),
    ("影眩みの矢", BOW, HIGH, "Shadow Arrow"), ("螺旋射ち", BOW, HIGH, "Spiral Shot"), ("ハイドショット", BOW, HIGH, "Sneaky Shot"),
    ("ブレイクアロー", BOW, HIGH, "Arrowcrack"), ("魔法の矢", BOW, HIGH, "Magic Arrow"), ("流麗双射", BOW, HIGH, "Twin-Shot Flow"),
    ("大強弓", BOW, HIGH, "Leaden Draw"), ("精霊弓", BOW, HIGH, "Spirit Bow"), ("弓殺しの矢", BOW, HIGH, "Bowbreaker Arrow"),
    ("乱射", BOW, HIGH, "Haphazard"), ("凪呼び", BOW, HIGH, "Calm Call"), ("封魔の矢", BOW, HIGH, "Ward Arrow"),
    ("豪拳一撃", GAUNTLETS, LOW, "Mighty Fist"), ("活殺一撃", GAUNTLETS, LOW, "Deal Death"), ("用心一撃", GAUNTLETS, LOW, "Cautious Blow"),
    ("バトルブロー", GAUNTLETS, LOW, "Battle Blow"), ("フェイント", GAUNTLETS, LOW, "Feint"), ("タイマン", GAUNTLETS, LOW, "One-on-One"),
    ("マジックカット", GAUNTLETS, LOW, "Curtail Magic"), ("バックブロー", GAUNTLETS, LOW, "Fading Blow"), ("鎧砕拳", GAUNTLETS, LOW, "Crush Armor"),
    ("ビートアップ", GAUNTLETS, LOW, "Beatdown"), ("ノックアウト", GAUNTLETS, HIGH, "Knockout"), ("マジックブロー", GAUNTLETS, HIGH, "Mystic Blow"),
    ("剃刀鉄拳", GAUNTLETS, HIGH, "Razor Fist"), ("精霊拳", GAUNTLETS, HIGH, "Spirit Fist"), ("ジャックヒット", GAUNTLETS, HIGH, "Jack Hit"),
    ("心眼の一撃", GAUNTLETS, HIGH, "Mind's-Eye Blow"), ("バックアサルト", GAUNTLETS, HIGH, "Fading Assault"),
    ("バトルラッシュ", GAUNTLETS, HIGH, "Battle Rush"), ("リバイバル", GAUNTLETS, HIGH, "Revival"), ("パワーコンボ", GAUNTLETS, HIGH, "Power Combo"),
    ("マジックコンボ", GAUNTLETS, HIGH, "Magic Combo"), ("暗殺拳", GAUNTLETS, HIGH, "Assassin's Fist"), ("精魂一撃", GAUNTLETS, HIGH, "Spirit Blow"),
    ("活人拳", GAUNTLETS, HIGH, "Saving Fist"), ("カウンター", GAUNTLETS, HIGH, "One-Two Punch"),
]
# The support pool (owner, 2026-12-10: one pool, at most two per character): the Lend chains, by stat (X, X＋, X＋＋), then the
# single arts (Skill.bin's order). FOOT_ARTS need the unit on foot (必要スキル SID_歩兵).
LEND_STATS = [("攻勢指揮", "Lend Strength"), ("防衛指揮", "Lend Defense"), ("魔法指揮", "Lend Magic"), ("攻速指揮", "Lend Speed"),
              ("技術指揮", "Lend Dexterity"), ("命運指揮", "Lend Luck")]
LEND_LEVELS = ["", "＋", "＋＋"]
SINGLE_ARTS = [
    ("入れ替え", "Swap"), ("引き寄せ", "Draw Back"), ("体当たり", "Shove"), ("守備の構え", "Defense Stance"),
    ("魔盾の構え", "Resist Stance"), ("応急手当の構え", "Patch-Up Stance"), ("守護騎士の教え", "Teach Guardian"),
    ("鎧葬流の教え", "Teach Requiem"), ("助太刀の構え", "Brave-Assist Stance"), ("先手必勝の号令", "Quick-Draw Order"),
    ("一発勝負の教え", "Teach One Chance"), ("破戒僧の教え", "Teach Monk Havoc"), ("強行突破の号令", "Barging Order"),
    ("反撃の号令", "Counter Order"), ("用心棒の構え", "Caretaker Stance"), ("集中の号令", "Clarity Order"), ("狩人の号令", "Hunter's Order"),
    ("強者の号令", "Veteran's Order"), ("大技の号令", "Power-Arts Order"), ("雲手の教え", "Teach Yun Shou"), ("暴虐の号令", "Tyranny Order"),
    ("治癒の号令", "Healing Order"), ("安全策の号令", "Safety-First Order"), ("疾風の号令", "Squall Order"), ("ぶっ飛ばし", "Propel"),
]
FOOT_ARTS = ["入れ替え", "引き寄せ", "体当たり", "守備の構え", "魔盾の構え", "ぶっ飛ばし"]
SUPPORT_MAX = 2
NEW_LIST_PREFIX = "LID_戦技_"
NEW_LIST_RANKS = [(kind, rank) for kind in range(5) for rank in (3, 5, 7, 9)]   # D, C, B, A
LOW_RANK_MAX = 5                         # a new list's row at C or below wants a LOW art (shuffle)
DUEL_PREFIX = "PID_DB_"                  # the Dietrich route duelists: their arts are the duels' step (duels.py)
ENEMY_LIST_SUFFIX = "_敵"
GENERIC_LISTS = ["LID_汎用", "LID_無し"]
ART_SALT = 0x41525453                    # "ARTS"
# Smyrnos's boost tutorial (Dietrich's route) gives TUTORIAL_SHARDS[0] magic echo shards, then makes a unit boost an art; with the
# arts drawn again a unit may hold only arts that cost more (high ones cost 50 or 70), and the tutorial cannot be finished (owner,
# 2026-12-12). With randomize_arts on it gives TUTORIAL_SHARDS[1], what the dearest art costs.
TUTORIAL_SCRIPT = "Script/hub/Hub_000_DIT.bin"
TUTORIAL_ITEM = "魔響石"
TUTORIAL_SHARDS = (40, 70)
MODES = ("shuffle", "full")
LINES_PER_ENTRY = 10

T_LEARN, F_LEVEL, F_KIND, F_RANK, F_SKILL = "技能習得", "レベル", "技能タイプ", "技能レベル", "スキル"
F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS = "識別子", "性別", "アセットフラグ", "アセット流用", "兵種"
F_LISTS, F_FORCE, F_EXCLUDE = "技能習得", "強制戦技", "除外戦技"
H = gamedata_bin.HEADER


def rng_for(seed, key):
    """The generator of one draw: the seed, ART_SALT and the draw's key (a list's name, "forced|<PID>")."""
    return SplitMix64(seed ^ ART_SALT ^ fnv1a64(key.encode()))


# ---- the catalogue ------------------------------------------------------------------------------------------------------------------
class Art:
    def __init__(self, name, kind, tier, english):
        self.name, self.kind, self.tier, self.english = name, kind, tier, english

    @property
    def sid(self):
        return "SID_" + self.name


class Support:
    """An entry of the support pool: a Lend chain (its three levels) or a single art."""

    def __init__(self, names, english, chain):
        self.names, self.english, self.chain = names, english, chain
        self.foot = names[0] in FOOT_ARTS

    def sid(self, level=0):
        return "SID_" + self.names[min(level, len(self.names) - 1)]


CATALOGUE = [Art(*a) for a in WEAPON_ARTS]
_BY_SID = {a.sid: a for a in CATALOGUE}
POOL = [Support([n + x for x in LEND_LEVELS], e, True) for n, e in LEND_STATS] + [Support([n], e, False) for n, e in SINGLE_ARTS]
_LEND_OF = {"SID_" + n + x: (n, lv) for n, _ in LEND_STATS for lv, x in enumerate(LEND_LEVELS)}   # sid -> (stat, level)
_SUPPORT_SIDS = set(_LEND_OF) | {"SID_" + n for n, _ in SINGLE_ARTS}
_ENGLISH = {a.sid: a.english for a in CATALOGUE}
_ENGLISH.update({"SID_" + n + x: e + x.replace("＋", "+") for n, e in LEND_STATS for x in LEND_LEVELS})
_ENGLISH.update({"SID_" + n: e for n, e in SINGLE_ARTS})


def art_by_sid(sid):
    return _BY_SID.get(sid)


def is_art_row(sid):
    """A row this step draws again: a weapon art of the catalogue or a support art."""
    return sid in _BY_SID or sid in _SUPPORT_SIDS


def pick(rng, cands):
    return cands[rng.next() % len(cands)]


def weapon_pool(kind, tier):
    """The catalogue's arts of a weapon and tier (None: any tier), in order."""
    return [a for a in CATALOGUE if a.kind == kind and (tier is None or a.tier == tier)]


def permutation(seed, name, kind, tier):
    """List `name`'s shuffle of the pool of a weapon and tier (None: any): (pool, shuffled), the pool's i-th art becoming the shuffled
    one's i-th. Fisher-Yates from the last, with the generator of "<name>|<kind>|<tier or ->"."""
    pool = weapon_pool(kind, tier)
    out = list(pool)
    rng = rng_for(seed, "%s|%d|%s" % (name, kind, "-" if tier is None else tier))
    for i in range(len(out) - 1, 0, -1):
        j = rng.next() % (i + 1)
        out[i], out[j] = out[j], out[i]
    return pool, out


def weapon_art(seed, mode, name, sid):
    """The art list `name`'s row of vanilla art `sid` (a weapon art of the catalogue) teaches now."""
    a = art_by_sid(sid)
    pool, out = permutation(seed, name, a.kind, None if mode == "full" else a.tier)
    return out[pool.index(a)]


def _walk(seed, mode, name, a, avoid, used):
    """The next art of list `name`'s shuffle after vanilla art `a`'s image (around), neither in `avoid` nor in `used` (sids); none left:
    the weapon's catalogue order, any tier."""
    pool, perm = permutation(seed, name, a.kind, None if mode == "full" else a.tier)
    i = pool.index(a)
    cands = [perm[(i + k) % len(perm)] for k in range(1, len(perm))] + weapon_pool(a.kind, None)
    return next(c for c in cands if c.sid not in avoid and c.sid not in used)


def excluded_art(seed, mode, name, sid, avoid, taken):
    """What list `name`'s row of vanilla art `sid` teaches, for an excluded art (Person.bin's edit, which cannot read the list):
    weapon_art()'s, unless that is an art of `avoid` or of `taken` (the list's excluded arts settled before): then _walk()'s."""
    x = weapon_art(seed, mode, name, sid)
    return x if x.sid not in avoid and x.sid not in taken else _walk(seed, mode, name, art_by_sid(sid), avoid, taken)


def weapon_arts(seed, mode, name, sids, avoid=frozenset(), fixed=None):
    """{vanilla sid: the art (Art) list `name`'s rows of it teach now}, for the list's weapon arts `sids` (its vanilla rows). fixed:
    {vanilla sid: sid} that Person.bin's edit settled (excluded_art; the list's rows of those teach that). Every other row: weapon_art()'s,
    unless that is an art of `avoid` (the duels', duels.avoid_arts) or a fixed one: then _walk()'s (not one the list teaches already),
    rows taken in the pool's order. No avoid and nothing fixed: weapon_art()'s, every one."""
    fixed = fixed or {}
    out, groups = {}, {}
    for sid in sids:
        a = art_by_sid(sid)
        key = (a.kind, None if mode == "full" else a.tier)
        if a not in groups.setdefault(key, []):
            groups[key].append(a)
    for (kind, tier), arts in groups.items():
        pool, perm = permutation(seed, name, kind, tier)
        used = set(fixed.values())
        rest = []
        for a in sorted(arts, key=pool.index):
            if a.sid in fixed:
                out[a.sid] = art_by_sid(fixed[a.sid])
            else:
                rest.append(a)
        for a in rest:
            x = perm[pool.index(a)]
            if x.sid not in avoid and x.sid not in used:
                out[a.sid] = x
                used.add(x.sid)
        for a in rest:
            if a.sid not in out:
                out[a.sid] = _walk(seed, mode, name, a, avoid, used)
                used.add(out[a.sid].sid)
    return out


def unit_key(sid):
    """A support row's unit: a Lend chain by its stat, any other art by itself."""
    return _LEND_OF[sid][0] if sid in _LEND_OF else sid


def entry_of(sid):
    """The support pool's entry a support art is part of."""
    key = unit_key(sid)
    return next(p for p in POOL if p.names[0] == key or (not p.chain and "SID_" + p.names[0] == key))


def draw_list(seed, mode, name, rows, foot, pins=(), avoid=frozenset(), fixed=None):
    """New arts for the art rows of list `name`. rows: [(kind, rank, vanilla sid or None for a new list's row)] in row order; foot: the
    on-foot entries may be drawn; pins: the support units that stay (unit_key); avoid, fixed: the arts no row may teach and the rows
    Person.bin's edit settled (weapon_arts; a new list's rows skip `avoid`). Returns [sid, or None for a row that goes]."""
    out = [None] * len(rows)
    taken_new = {}
    images = weapon_arts(seed, mode, name, [sid for _, _, sid in rows if art_by_sid(sid) is not None], avoid, fixed)
    for i, (kind, rank, sid) in enumerate(rows):
        if sid is None:
            tier = None if mode == "full" else (LOW if rank <= LOW_RANK_MAX else HIGH)
            _, perm = permutation(seed, name, kind, tier)
            k = taken_new.get((kind, tier), 0)
            taken_new[(kind, tier)] = k + 1
            out[i] = [a for a in perm if a.sid not in avoid][k].sid
        elif art_by_sid(sid) is not None:
            out[i] = images[sid].sid
    units = []                                       # [(key, [row index])]
    for i, (_, _, sid) in enumerate(rows):
        if sid not in _SUPPORT_SIDS:
            continue
        key = unit_key(sid)
        unit = next((u for u in units if u[0] == key), None)
        if unit is None:
            units.append((key, [i]))
        else:
            unit[1].append(i)
    kept = units[:SUPPORT_MAX]
    taken = {entry_of(rows[idx[0]][2]).english for key, idx in kept if key in pins}
    rng = rng_for(seed, name)
    for key, idx in kept:
        if key in pins:
            for i in idx:
                out[i] = rows[i][2]
            continue
        e = pick(rng, [p for p in POOL if p.english not in taken and (foot or not p.foot)])
        taken.add(e.english)
        if e.chain:
            for j, i in enumerate(idx):
                old = _LEND_OF.get(rows[i][2])
                out[i] = e.sid(old[1] if old is not None else j)
        else:
            out[idx[0]] = e.sid()
    return out


def draw_forced(seed, pid, forced, kinds, avoid=frozenset()):
    """A record's forced arts drawn again: kinds, the weapon types its class can wield (one is drawn and every weapon art becomes of
    it), or None (each keeps its type); never an art of `avoid` (the duels'). Returns (the type drawn or None, the new list)."""
    rng = rng_for(seed, "forced|" + pid)
    want = kinds[rng.next() % len(kinds)] if kinds else None
    used, out = set(), []
    for sid in forced:
        a = art_by_sid(sid)
        if a is None:
            out.append(sid)
            continue
        kind = a.kind if want is None else want
        cands = [c for c in weapon_pool(kind, a.tier) if c.name not in used and c.sid not in avoid]
        cands = cands or [c for c in weapon_pool(kind, None) if c.name not in used and c.sid not in avoid]
        c = pick(rng, cands)
        used.add(c.name)
        out.append(c.sid)
    return want, out


def english(sid):
    return _ENGLISH.get(sid, sid[4:] if sid else "-")


def new_list_name(ident):
    return NEW_LIST_PREFIX + ident


def new_list_idents(kasumi):
    return list(NEW_LIST_IDENTS) + ([KASUMI_SLOT] if kasumi else [])


def reclassed(kasumi):
    """The identifiers and PIDs the classes reclass (with randomize_classes)."""
    return set(rc.class_idents(kasumi)) | set(rc.BOSS_IDENTS) | set(rc.BOSS_RECORDS)


# ---- Person.bin ----------------------------------------------------------------------------------------------------------------------
class Plan:
    """What Person.bin's edit leaves for Growth.bin's: the lists that may draw the on-foot arts (by the lists the records name), the
    pinned support units of each list, the characters that get a new list."""

    def __init__(self):
        self.foot = {}                   # list name -> its characters' lines are on foot
        self.pins = {}                   # list name -> {unit_key}
        self.new = []                    # [identifier]
        self.fixed = {}                  # list name -> {vanilla sid: sid}: its excluded arts' rows, with the duels (excluded_art)

    def foot_of(self, name):
        if name in self.foot:
            return self.foot[name]
        if name.endswith(ENEMY_LIST_SUFFIX):           # an enemy copy no record names: its character's
            return self.foot.get(name[:-len(ENEMY_LIST_SUFFIX)], False)
        return False


def _ranks(b, t, rec):
    return [b.d[H + rec + rc.typed_field(t, n, "u8").off] for n in rc.PERSON_RANKS]


def forced_kinds(person_data, seed, job_data, item_data, kasumi=False):
    """{PID: the weapon type drawn for its forced arts}, for each record the classes reclass whose forced arts have a weapon art and
    whose class can wield a weapon. person_data: Person.bin after the classes' edit (its classes and ranks). The classes' map edit
    gives each of these bosses a weapon of that type."""
    b = gamedata_bin.GameDataBin(bytes(person_data))
    t = b.table(rc.T_PERSON)
    f_ident, f_class, f_force = (t.field(n).off for n in (F_IDENT, F_CLASS, F_FORCE))
    jobs, weapons = rc.Jobs(job_data), rc.Weapons(item_data)
    keys = reclassed(kasumi)
    out = {}
    for rec in t.records():
        pid = b.key(rec)
        forced = _array(b, rec + f_force)
        if pid.startswith(DUEL_PREFIX) or None in forced or not any(art_by_sid(s) for s in forced):
            continue
        if (b.string(rec + f_ident) or pid) not in keys:
            continue
        job = b.string(rec + f_class)
        if jobs.tier_of(job) is None:
            continue
        kinds = rc.wield_kinds(weapons, jobs, job, _ranks(b, t, rec))
        want, _ = draw_forced(seed, pid, forced, kinds)
        if want is not None:
            out[pid] = want
    return out


def _mounted(jobs, k):
    return jobs.mount_kind(k) is not None or k.endswith(rc.DISMOUNT_SUFFIX)


def apply_person(data, seed, mode, job_data, item_data, classes=False, kasumi=False, avoid=frozenset()):
    """Person.bin with the new lists named on their characters' records, forced and excluded arts drawn again; and the Plan for
    Growth.bin. job_data, item_data: vanilla Job.bin and Item.bin. avoid: the duels' arts (duels.avoid_arts), which no forced art
    and no row takes; with them, what an excluded art's row teaches is settled here (excluded_art, Plan.fixed). Returns (bytes, log
    lines, Plan)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS, F_LISTS, F_FORCE, F_EXCLUDE)}
    jobs, weapons = rc.Jobs(job_data), rc.Weapons(item_data)
    tiers = {j.key: j.tier for j in jobs.list}
    drawn = set(rc.class_idents(kasumi))
    recs, base, owners = {}, {}, {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if not ident:
            continue
        recs.setdefault(ident, []).append(rec)
        if ident not in base and b.ptr(rec + f[F_AID]) is not None and b.ptr(rec + f[F_REUSE]) is None:
            base[ident] = rec
        for x in _array(b, rec + f[F_LISTS]):
            if x and x not in GENERIC_LISTS:
                owners.setdefault(x, [])
                if ident not in owners[x]:
                    owners[x].append(ident)

    def foot_of(ident):
        rs = recs.get(ident, [])
        first = base.get(ident, rs[0] if rs else None)
        if first is None:
            return False
        if classes and ident in drawn:
            d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
            keys = [d.line[tier] for tier in range(1, rc.DIVINE + 1)]
        else:
            keys = []
            for rec in rs:
                k = b.string(rec + f[F_CLASS])
                if k in tiers and 1 <= tiers[k] <= rc.DIVINE and k not in keys:
                    keys.append(k)
        return bool(keys) and not any(_mounted(jobs, k) for k in keys)

    plan = Plan()
    feet = {}
    for name, who in owners.items():
        plan.foot[name] = all(feet.setdefault(i, foot_of(i)) for i in who)
    plan.new = [i for i in new_list_idents(kasumi) if i in recs]
    arrays, forced_lines = [], []
    named = n_forced = n_kind = n_excl = 0
    keys = reclassed(kasumi)
    for rec in t.records():
        pid = b.key(rec)
        ident = b.string(rec + f[F_IDENT])
        lists = _array(b, rec + f[F_LISTS])
        if ident in plan.new and None not in lists and new_list_name(ident) not in lists:
            arrays.append((rec + f[F_LISTS], lists + [new_list_name(ident)]))
            named += 1
        forced = _array(b, rec + f[F_FORCE])
        if not pid.startswith(DUEL_PREFIX) and None not in forced and any(art_by_sid(s) for s in forced):
            kinds = None
            job = b.string(rec + f[F_CLASS])
            if classes and (ident or pid) in keys and jobs.tier_of(job) is not None:
                kinds = rc.wield_kinds(weapons, jobs, job, _ranks(b, t, rec)) or None
            want, new = draw_forced(seed, pid, forced, kinds, avoid)
            if new != forced:
                arrays.append((rec + f[F_FORCE], new))
            n_forced += 1
            n_kind += want is not None
            forced_lines.append("%s %s%s" % (pid, "%s: " % KIND_NAMES[want] if want is not None else "",
                                             ", ".join(english(s) for s in new if art_by_sid(s))))
        excl = _array(b, rec + f[F_EXCLUDE])
        own = next((x for x in lists if x and x not in GENERIC_LISTS), None)
        if None not in excl and own is not None and any(is_art_row(s) for s in excl):
            fixed = plan.fixed.setdefault(own, {})
            new = []
            for s in excl:
                if art_by_sid(s) and avoid:
                    if s not in fixed:
                        fixed[s] = excluded_art(seed, mode, own, s, avoid, set(fixed.values())).sid
                    n = fixed[s]
                else:
                    n = weapon_art(seed, mode, own, s).sid if art_by_sid(s) else s
                if s in _SUPPORT_SIDS:
                    plan.pins.setdefault(own, set()).add(unit_key(s))
                if n not in new:
                    new.append(n)
            if new != excl:
                arrays.append((rec + f[F_EXCLUDE], new))
            n_excl += 1
    e = gamedata_edit.Editor(bytes(data))
    write_arrays(e, b.data_size, arrays)
    out = e.build() if arrays else bytes(data)
    lines = ["randomizer: arts: seed %d, %s: forced arts on %d records (%d in a weapon type of their class)" % (
        seed, mode, n_forced, n_kind)]
    for i in range(0, len(forced_lines), LINES_PER_ENTRY):
        lines.append("randomizer: arts:   " + "; ".join(forced_lines[i:i + LINES_PER_ENTRY]))
    lines.append("randomizer: Person.bin: arts: a new list on %d records, forced arts drawn on %d, excluded on %d (fnv1a64 %016x)" % (
        named, n_forced, n_excl, fnv1a64(out)))
    return out, lines, plan


def _list_line(name, rows, new):
    parts = []
    for kind in range(5):
        xs = ["%s %s" % (RANK_NAMES.get(rank, str(rank)), english(s)) for (k, rank, old), s in zip(rows, new)
              if (art_by_sid(old).kind == kind if art_by_sid(old) else old is None and k == kind)]
        if xs:
            parts.append("%s %s" % (KIND_NAMES[kind], ", ".join(xs)))
    sup = [english(s) if s else "-" for (_, _, old), s in zip(rows, new) if old in _SUPPORT_SIDS]
    if sup:
        parts.append("Support " + ", ".join(sup))
    return "randomizer: arts:   %s: %s" % (name, " | ".join(parts))


# ---- Growth.bin ----------------------------------------------------------------------------------------------------------------------
def _learn_table(b):
    at = next((at for at, name in b.labels if name == T_LEARN), None)
    t = next((t for t in b.tables() if t.name == T_LEARN), None)
    if at is None or t is None or t.depth != 2:
        return None, None
    return at, t


def apply_growth(data, seed, mode, plan, avoid=frozenset()):
    """Growth.bin with every list that has an art row (is_art_row) drawn again (draw_list; avoid: the duels' arts, taught by no row):
    its art rows take their new arts, the rows that go removed (the rows after one move up, the list's count drops); the new lists
    added after the last group. Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    at, t = _learn_table(b)
    if t is None:
        return bytes(data), ["randomizer: Growth.bin: no level-up skill table: the arts are left as they are"]
    f = {n: t.field(n).off for n in (F_LEVEL, F_KIND, F_RANK, F_SKILL)}
    first = b.ptr(at + 0x28)
    count = b.u32(at + 0x10) >> 16
    e = gamedata_edit.Editor(bytes(data))
    lines = []
    lists = n_arts = changed = removed = 0
    for g, (name, recs) in enumerate(t.groups):
        art_recs = [r for r in recs if is_art_row(b.string(r + f[F_SKILL]))]
        if not art_recs:
            continue
        rows = [(b.d[H + r + f[F_KIND]], b.d[H + r + f[F_RANK]], b.string(r + f[F_SKILL])) for r in art_recs]
        new = draw_list(seed, mode, name, rows, plan.foot_of(name), plan.pins.get(name, ()), avoid, plan.fixed.get(name))
        lists += 1
        n_arts += sum(1 for s in new if s is not None)
        lines.append(_list_line(name, rows, new))
        for r, s, row in zip(art_recs, new, rows):
            if s is not None and s != row[2]:
                e.set_ptr(r + f[F_SKILL], s)
                changed += 1
        drop = {r for r, s in zip(art_recs, new) if s is None}
        if not drop:
            continue
        keep = [r for r in recs if r not in drop]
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
        removed += len(drop)
    names = {g for g, _ in t.groups}
    new_lists = []
    for ident in plan.new:
        name = new_list_name(ident)
        if name in names:
            continue
        rows = [(kind, rank, None) for kind, rank in NEW_LIST_RANKS]
        new = draw_list(seed, mode, name, rows, False, avoid=avoid)
        new_lists.append((name, [(kind, rank, s) for (kind, rank, _), s in zip(rows, new)]))
        lines.append(_list_line(name, rows, new))
    if new_lists:
        row = 0
        for g in range(count):
            go = first + 0x30 * g
            row = max(row, b.u32(go + 0x14) >> 16)
            child, n = b.ptr(go + 0x20), b.u32(go + 0x10) >> 16
            for i in range(n if child is not None else 0):
                row = max(row, b.u32(child + t.rec_size * i + 0x14) >> 16)
        tpl = next(r for _, recs in t.groups for r in recs)
        gend = first + 0x30 * count
        e.u32(at + 0x10, (b.u32(at + 0x10) & 0xFFFF) | (count + len(new_lists)) << 16)
        e.insert(gend, bytes(0x30 * len(new_lists)))
        rec = t.rec_size
        k = len(e.data)
        e.insert(k, bytes(rec * sum(len(rows) for _, rows in new_lists)))
        for j, (name, rows) in enumerate(new_lists):
            go = gend + 0x30 * j
            row += 1
            e.set_ptr(go + 8, name)
            e.u32(go + 0x10, (count + j) | len(rows) << 16)
            e.u32(go + 0x14, row << 16)
            e.set_ptr(go + 0x20, k)
            e.add_label(go, name)
            for i, (kind, rank, skill) in enumerate(rows):
                e.data[k + 0x20:k + rec] = b.d[H + tpl + 0x20:H + tpl + rec]
                row += 1
                e.set_ptr(k + 8, name)
                e.u32(k + 0x10, 0x10000 | i)
                e.u32(k + 0x14, row << 16 | 1)
                e.data[k + f[F_LEVEL]] = 0
                e.data[k + f[F_KIND]] = kind
                e.data[k + f[F_RANK]] = rank
                e.set_ptr(k + f[F_SKILL], skill)
                k += rec
    out = e.build() if (changed or removed or new_lists) else bytes(data)
    head = "randomizer: arts: seed %d, %s: %d lists drawn again (%d arts, %d support rows go), %d new lists" % (
        seed, mode, lists, n_arts, removed, len(new_lists))
    return out, [head] + lines + ["randomizer: Growth.bin: arts (fnv1a64 %016x)" % fnv1a64(out)]


# ---- Script/hub/Hub_000_DIT.bin --------------------------------------------------------------------------------------------------
def apply_tutorial(data):
    """Smyrnos's boost tutorial script (decompressed) giving TUTORIAL_SHARDS[1] shards. Returns (bytes, log line)."""
    out, n = asf.set_count(data, TUTORIAL_ITEM, *TUTORIAL_SHARDS)
    if not n:
        return bytes(data), "randomizer: %s.zst: arts: no boost tutorial gift found, left as it is" % TUTORIAL_SCRIPT
    return out, "randomizer: %s.zst: arts: the boost tutorial gives %d magic echo shards (was %d) (fnv1a64 %016x)" % (
        TUTORIAL_SCRIPT, TUTORIAL_SHARDS[1], TUTORIAL_SHARDS[0], fnv1a64(out))

