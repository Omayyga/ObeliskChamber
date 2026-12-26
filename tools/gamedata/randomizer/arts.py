"""Combat arts ([rand] randomize_arts): Growth.bin, Person.bin, Smyrnos's boost tutorial (Script/hub/Hub_000_DIT.bin).
Runtime twin: runtime/games/ObeliskChamber/randomizer/randomizer_arts.cpp.

    weapon arts      a row keeps its weapon and rank; shuffle: an art of the same tier; full: any art of the weapon
    support arts     the Lend arts, Orders, Teach arts, stances and moves are one pool; at most two per list, the other rows go
    on-foot arts     only for lists whose characters are on foot in every class of their line
    new lists        for the pool characters with no arts: an art at D, C, B and A for each weapon
    forced arts      drawn again in their tier; a reclassed boss's all become one weapon type its class can use
    excluded arts    a weapon art becomes what its row teaches now; a support art stays in its list

With randomize_duels, the arts the duels teach are taught nowhere else: a row that would teach one takes the next free art.
Person.bin's edit comes first and makes the plan (Plan); Growth.bin's late edit draws the lists.
Each list has its own shuffle, so Person.bin's edit knows what a row teaches without reading the list.
The arts of weapons and classes, Dance, Leda's songs and the duels' hidden arts stay as they are.
"""
import gamedata_bin
import gamedata_edit

from .common import F_AID, F_CLASS, F_GENDER, F_IDENT, F_LISTS, F_REUSE, SplitMix64, fnv1a64
from . import asf, classes as rc
from .spells import (ENEMY_LIST_SUFFIX, F_KIND, F_LEVEL, F_RANK, F_SKILL, GENERIC_LISTS, NEW_LIST_IDENTS, RANK_NAMES, T_LEARN, _array,
                     write_arrays)
from .units import KASUMI_SLOT

SWORD, LANCE, AXE, BOW, GAUNTLETS = range(5)
KIND_NAMES = ["Sword", "Lance", "Axe", "Bow", "Gauntlets"]
LOW, HIGH = 0, 1

# >> the weapon arts, in Skill.bin's order: name after SID_, weapon, tier, English <<
# >> low is usually taught at C or below; left out: the hidden arts and the arts of weapons and classes <<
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

# >> the support pool: the Lend arts, by stat, then the single arts <<
LEND_STATS = [("攻勢指揮", "Lend Strength"), ("防衛指揮", "Lend Defense"), ("魔法指揮", "Lend Magic"), ("攻速指揮", "Lend Speed"),
              ("技術指揮", "Lend Dexterity"), ("命運指揮", "Lend Luck")]
LEND_LEVELS = ["", "＋", "＋＋"]   # a Lend art's three levels

SINGLE_ARTS = [
    ("入れ替え", "Swap"), ("引き寄せ", "Draw Back"), ("体当たり", "Shove"), ("守備の構え", "Defense Stance"),
    ("魔盾の構え", "Resist Stance"), ("応急手当の構え", "Patch-Up Stance"), ("守護騎士の教え", "Teach Guardian"),
    ("鎧葬流の教え", "Teach Requiem"), ("助太刀の構え", "Brave-Assist Stance"), ("先手必勝の号令", "Quick-Draw Order"),
    ("一発勝負の教え", "Teach One Chance"), ("破戒僧の教え", "Teach Monk Havoc"), ("強行突破の号令", "Barging Order"),
    ("反撃の号令", "Counter Order"), ("用心棒の構え", "Caretaker Stance"), ("集中の号令", "Clarity Order"), ("狩人の号令", "Hunter's Order"),
    ("強者の号令", "Veteran's Order"), ("大技の号令", "Power-Arts Order"), ("雲手の教え", "Teach Yun Shou"), ("暴虐の号令", "Tyranny Order"),
    ("治癒の号令", "Healing Order"), ("安全策の号令", "Safety-First Order"), ("疾風の号令", "Squall Order"), ("ぶっ飛ばし", "Propel"),
]

# >> these need a unit on foot <<
FOOT_ARTS = ["入れ替え", "引き寄せ", "体当たり", "守備の構え", "魔盾の構え", "ぶっ飛ばし"]   # [Swap], [Draw Back], [Shove], [Defense Stance], [Resist Stance], [Propel]

SUPPORT_MAX = 2   # per list
NEW_LIST_PREFIX = "LID_戦技_"   # [combat arts]
NEW_LIST_RANKS = [(kind, rank) for kind in range(5) for rank in (3, 5, 7, 9)]   # for each weapon: D, C, B and A
LOW_RANK_MAX = 5   # a new list's row at C or below wants a low art
DUEL_PREFIX = "PID_DB_"   # the duelists' records; duels.py draws their arts
ART_SALT = 0x41525453   # "ARTS"

# >> Smyrnos's boost tutorial: its gift must cover the dearest art, or a unit with only dear arts cannot finish it <<
TUTORIAL_SCRIPT = "Script/hub/Hub_000_DIT.bin"
TUTORIAL_ITEM = "魔響石"   # [Magic Echo Shard]
TUTORIAL_SHARDS = (40, 70)   # vanilla, ours

MODES = ("shuffle", "full")
LINES_PER_ENTRY = 10

F_FORCE, F_EXCLUDE = "強制戦技", "除外戦技"   # [forced arts], [excluded arts]
H = gamedata_bin.HEADER


def rng_for(seed, key):
    """The generator of one draw, by its key: a list's name, "forced|<PID>"."""
    return SplitMix64(seed ^ ART_SALT ^ fnv1a64(key.encode()))


# >> the catalogue <<
class Art:
    def __init__(self, name, kind, tier, english):
        self.name, self.kind, self.tier, self.english = name, kind, tier, english

    @property
    def sid(self):
        return "SID_" + self.name


class Support:
    """An entry of the support pool: a Lend art's three levels, or a single art."""

    def __init__(self, names, english, chain):
        self.names, self.english, self.chain = names, english, chain
        self.foot = names[0] in FOOT_ARTS

    def sid(self, level=0):
        return "SID_" + self.names[min(level, len(self.names) - 1)]


CATALOGUE = [Art(*a) for a in WEAPON_ARTS]
_BY_SID = {a.sid: a for a in CATALOGUE}
POOL = [Support([n + x for x in LEND_LEVELS], e, True) for n, e in LEND_STATS] + [Support([n], e, False) for n, e in SINGLE_ARTS]
_LEND_OF = {"SID_" + n + x: (n, lv) for n, _ in LEND_STATS for lv, x in enumerate(LEND_LEVELS)}   # key -> stat, level
_SUPPORT_SIDS = set(_LEND_OF) | {"SID_" + n for n, _ in SINGLE_ARTS}
_ENGLISH = {a.sid: a.english for a in CATALOGUE}
_ENGLISH.update({"SID_" + n + x: e + x.replace("＋", "+") for n, e in LEND_STATS for x in LEND_LEVELS})
_ENGLISH.update({"SID_" + n: e for n, e in SINGLE_ARTS})


def art_by_sid(sid):
    return _BY_SID.get(sid)


def is_art_row(sid):
    """Whether the row is drawn again: a weapon art or a support art."""
    return sid in _BY_SID or sid in _SUPPORT_SIDS


def pick(rng, cands):
    return cands[rng.next() % len(cands)]


def weapon_pool(kind, tier):
    """A weapon's arts of a tier, in order; None: any tier."""
    return [a for a in CATALOGUE if a.kind == kind and (tier is None or a.tier == tier)]


def permutation(seed, name, kind, tier):
    """A list's own shuffle of those arts. Returns (pool, shuffled): an art becomes the one in its place."""
    pool = weapon_pool(kind, tier)
    out = list(pool)
    rng = rng_for(seed, "%s|%d|%s" % (name, kind, "-" if tier is None else tier))
    for i in range(len(out) - 1, 0, -1):
        j = rng.next() % (i + 1)
        out[i], out[j] = out[j], out[i]
    return pool, out


def weapon_art(seed, mode, name, sid):
    """What a list teaches now where it taught sid."""
    a = art_by_sid(sid)
    pool, out = permutation(seed, name, a.kind, None if mode == "full" else a.tier)
    return out[pool.index(a)]


def _walk(seed, mode, name, a, avoid, used):
    """The next free art after that one in the list's shuffle; if none is left, any of the weapon's."""
    pool, perm = permutation(seed, name, a.kind, None if mode == "full" else a.tier)
    i = pool.index(a)
    cands = [perm[(i + k) % len(perm)] for k in range(1, len(perm))] + weapon_pool(a.kind, None)
    return next(c for c in cands if c.sid not in avoid and c.sid not in used)


def excluded_art(seed, mode, name, sid, avoid, taken):
    """The same for an excluded art: Person.bin comes first, so this is settled without reading the list.
    taken: the list's excluded arts settled before."""
    x = weapon_art(seed, mode, name, sid)
    return x if x.sid not in avoid and x.sid not in taken else _walk(seed, mode, name, art_by_sid(sid), avoid, taken)


def weapon_arts(seed, mode, name, sids, avoid=frozenset(), fixed=None):
    """What a list's weapon arts become: {vanilla art: Art}. fixed: the rows Person.bin settled.
    A row that would teach a duel's art (avoid) or a fixed one takes the next free art."""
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
    """A Lend art's levels count as one unit."""
    return _LEND_OF[sid][0] if sid in _LEND_OF else sid


def entry_of(sid):
    """The pool's entry a support art belongs to."""
    key = unit_key(sid)
    return next(p for p in POOL if p.names[0] == key or (not p.chain and "SID_" + p.names[0] == key))


def draw_list(seed, mode, name, rows, foot, pins=(), avoid=frozenset(), fixed=None):
    """A list's new arts, in its rows' order; None for a row that goes. rows: (kind, rank, vanilla art; None in a new list).
    foot: on-foot arts allowed; pins: the support units that stay; avoid, fixed: as in weapon_arts."""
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

    units = []   # unit, its rows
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
    """A record's forced arts drawn again, never a duel's (avoid). Returns (weapon type or None, new arts).
    kinds: the weapon types its class can use; one is drawn for all the arts. None: each art keeps its type."""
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
    """The characters and bosses randomize_classes reclasses."""
    return set(rc.class_idents(kasumi)) | set(rc.BOSS_IDENTS) | set(rc.BOSS_RECORDS)


# >> Person.bin <<
class Plan:
    """What Person.bin's edit leaves for Growth.bin's."""

    def __init__(self):
        self.foot = {}   # list -> whether its characters are on foot
        self.pins = {}   # list -> its support units that stay
        self.new = []   # the characters that get a new list
        self.fixed = {}   # list -> {excluded art: what its row teaches now}; only with the duels

    def foot_of(self, name):
        if name in self.foot:
            return self.foot[name]
        if name.endswith(ENEMY_LIST_SUFFIX):   # no record names this enemy list: goes by its character's
            return self.foot.get(name[:-len(ENEMY_LIST_SUFFIX)], False)
        return False


def _ranks(b, t, rec):
    return [b.d[H + rec + rc.typed_field(t, n, "u8").off] for n in rc.PERSON_RANKS]


def forced_kinds(person_data, seed, job_data, item_data, kasumi=False):
    """{PID: the weapon type its forced arts drew}, for the reclassed bosses; their maps give them such a weapon.
    person_data: Person.bin after the classes' edit."""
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
    """Names the new lists and draws forced and excluded arts again. Returns (bytes, log lines, Plan).
    job_data, item_data: the vanilla files; avoid: the duels' arts."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS, F_LISTS, F_FORCE, F_EXCLUDE)}

    jobs, weapons = rc.Jobs(job_data), rc.Weapons(item_data)
    drawn = set(rc.class_idents(kasumi))
    recs, base = rc.own_records(b, t, f)
    owners = rc.list_owners(b, t, f)

    def foot_of(ident):
        rs = recs.get(ident, [])
        first = base.get(ident, rs[0] if rs else None)
        if first is None:
            return False
        female = b.d[H + first + f[F_GENDER]] == rc.FEMALE
        keys = rc.drawn_line(seed, ident, jobs, female) if classes and ident in drawn else rc.own_classes(b, f, rs, jobs)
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


# >> Growth.bin <<
def _learn_table(b):
    at = next((at for at, name in b.labels if name == T_LEARN), None)
    t = next((t for t in b.tables() if t.name == T_LEARN), None)
    if at is None or t is None or t.depth != 2:
        return None, None
    return at, t


def apply_growth(data, seed, mode, plan, avoid=frozenset()):
    """Draws every list with arts again, removes the rows that go and adds the new lists. Returns (bytes, log lines)."""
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


# >> Script/hub/Hub_000_DIT.bin <<
def apply_tutorial(data):
    """The decompressed script with our gift, TUTORIAL_SHARDS[1]. Returns (bytes, log line)."""
    out, n = asf.set_count(data, TUTORIAL_ITEM, *TUTORIAL_SHARDS)
    if not n:
        return bytes(data), "randomizer: %s.zst: arts: no boost tutorial gift found, left as it is" % TUTORIAL_SCRIPT
    return out, "randomizer: %s.zst: arts: the boost tutorial gives %d magic echo shards (was %d) (fnv1a64 %016x)" % (
        TUTORIAL_SCRIPT, TUTORIAL_SHARDS[1], TUTORIAL_SHARDS[0], fnv1a64(out))

