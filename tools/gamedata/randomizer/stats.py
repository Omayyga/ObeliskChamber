# SPDX-License-Identifier: GPL-3.0-or-later
"""Stats and growth rates ([fefw] randomize_stats, randomize_growths): Person.bin. The runtime:
runtime/games/ObeliskChamber/randomizer/randomizer_stats.cpp.

How stats work. Person.bin (table 個人) gives each record blocks of 11 s16 stats (STATS, then 視界 vision and 移動 move, which stay 0
on a person): block 0 the personal bases (absolute: Cai starts with his 27 HP whatever his class), blocks 1-3 small per-difficulty
offsets, block 4 the growth rates in percent, block 5 the caps (99). A character's bases and growths are the same on all its records
but for a few story buffs (Beltran's SC13_06 boss: Def 14, Res 10) and stand-ins with no stats (0). The game levels a record up to its
level (固定成長, 相対成長) with the growths, so a boss's stats follow its growths. Job.bin (table 兵種) gives each class blocks of
11 s16 too; block 4 is its growth modifiers (a Curse Mage adds 15 to Magic), which the class-based mode reads.

What changes (the owner's rules, docs/randomizer/HANDOFF.md step 5c): two settings, the bases (randomize_stats) and the growths
(randomize_growths), each one of MODES:
  - shuffle: the character's own values change places between the stats (but HP);
  - redistribute: its own total (but HP) split anew among the stats, by random weights (1 to RANDOM_WEIGHT each);
  - random: the total drawn within BASES.window / GROWTHS.window of its own (owner: bases +-20, growths +-40), split the same way;
  - class: the total drawn the same way, split by the character's class line: each stat's weight is W_FLOOR, plus the line's growth
    modifiers (each class's, 0 at least, averaged over the line's classes), plus NUDGE for each weapon or magic type a class of the
    line needs and for each boon in a type the line uses (needs, or is strong in) pointing to it (BOON_STATS: a sword gives Speed and
    one of Strength or Dexterity, drawn per character), minus NUDGE for each bane (owner, 2026-12-01: a Dragoon with magic boons had
    Mag 39; the boons stay its proficiencies, but its stats follow the lance); 1 at least; plus a
    jitter (0 to CLASS_JITTER - 1). A magic line (Magic's weight above Strength's) adds MAGE_DEF_NUDGE to Defence (owner,
    2026-12-04: its secondary defence). Each stat gets its share of the total by weight, the rest one step at a time by weight.
The difficulty offsets (Person.bin blocks 1-3: vanilla nerfs a boss's attack stat, Cai's Str -8 in Prologue Ch. 2) follow the draw:
with growths shuffled they move in the growths' order; else, when the attack stat (primary: Strength or Magic, by growth, or by base
with growths off) changes, the Strength and Magic offsets swap. HP is never in the split: shuffle and redistribute keep it; random draws it within vanilla's range (BASES.hp, GROWTHS.hp); class too,
shifted by the line's HP modifier and the boons'/banes' (HP_MID, HP_SHIFT). Prologue Ch. 2's enemies (CEILING_RECORDS) have two ceilings on their
difficulty offsets: their attack (CEILING) and their Defence / Resistance (the player team's best Strength / Magic, DEFENCE_MARGIN). The split gives each stat `floor` at least and `cap` at
most (bases 1-15, growths 5-70 in steps of 5: vanilla's most), one step at a time, each to a stat drawn by weight.
Which characters: the pool (classes.class_idents: the pool, Eshmel, Kumos's slot while the second Eshmel is in) and, with
randomize_classes, the named bosses outside the pool that have stats of their own (classes.BOSS_IDENTS: Harrison, Gervasio, Huver,
Ianuarius, Jarcham; owner, 2026-12-05: in the same modes; the bosses with no stats, classes.BOSS_RECORDS, take theirs from their
class as in vanilla), one draw per character carried to all its records: a record keeps its own difference to the base record's stats (a story buff stays a buff); a
record with no stats (all 0) stays so. The difficulty offsets and the caps stay. The class line: with randomize_classes on, the
character's drawn line and boons/banes (classes.draw_character, the same draw); off, its records' vanilla classes and its base
record's vanilla boons/banes. Every draw has its own generator (the seed, STATS_SALT, "bases|<ident>", "growths|<ident>",
"statline|<ident>"), so nothing else changes.
"""
import gamedata_bin

from .common import SplitMix64, fnv1a64
from . import classes as rc

STATS = ["HP", "力", "魔力", "技", "速さ", "幸運", "守備", "魔防", "魅力"]       # the stats the randomizer changes, in the files' order
STAT_NAMES = ["HP", "Str", "Mag", "Dex", "Spd", "Lck", "Def", "Res", "Cha"]
HP, STR, MAG, DEX, SPD, LCK, DEF, RES, CHA = range(9)
BASE_BLOCK, GROWTH_BLOCK = 0, 4           # Person.bin: the n-th block of s16 stats
OFFSET_BLOCKS = (1, 2, 3)                 # Person.bin: the difficulty offsets (Normal, Hard, Lunatic most likely)
JOB_BONUS_BLOCK = 1                       # Job.bin: a class's flat bonus (the Dragoon's Mov +2)
# Prologue Ch. 2's ceiling (owner, 2026-12-02: the lords were near impossible, "some difficulty would be ideal"): on each difficulty, a
# record's Strength and Magic at its level stay at most CEILING above its vanilla attack (its higher of the two there). A record's
# stat at its level is modelled as the game levels it up: its base, then one level-up a level from 1 (growth + the modifier of the
# class its plan gives at that level; with randomize_classes the plan's classes are the line's of their tiers, Commoner stays; no
# plan: its own class), then its class's flat bonus and its difficulty offset; the excess comes off the offset. Here: the records,
# their vanilla class and their class plan (Growth.bin 成長リスト, level -> class).
CEILING = 13
CEILING_RECORDS = {
    "PID_SC00_05_カイ": ("JID_オリハルディア", [(1, "JID_無職"), (5, "JID_飛駝兵"), (20, "JID_軽騎兵"), (35, "JID_バーディンガー"),
                                             (45, "JID_オリハルディア"), (55, "JID_ザ・キャバリアー")]),
    "PID_SC00_05_ディートリヒ": ("JID_ソードマスター", [(1, "JID_無職"), (5, "JID_闘士"), (20, "JID_剣士"), (35, "JID_シドー"),
                                                 (45, "JID_ソードマスター"), (55, "JID_ザ・ブレイド")]),
    "PID_SC00_05_セオドラ": ("JID_ホーリーランサー", [(1, "JID_無職"), (5, "JID_兵士"), (20, "JID_重装歩兵"), (35, "JID_ガーディアン"),
                                                (45, "JID_ホーリーランサー")]),
    "PID_SC00_05_レダ": ("JID_踊り子", [(1, "JID_無職"), (5, "JID_猟兵"), (20, "JID_ローグ"), (35, "JID_レンジャー"),
                                      (45, "JID_シャドーシーカー"), (55, "JID_ジ・アプサラス")]),
    "PID_SC00_05_リンド": ("JID_ハイエピタフ", []),
}
# Prologue Ch. 2's defence ceiling (owner, 2026-12-11: a Flame Lord on a tanky class was near unbeatable for a physical team, and one
# death ends the chapter): on each difficulty, a CEILING_RECORDS record's Defence at its level stays at most the player team's best
# Strength + DEFENCE_MARGIN, its Resistance at most the team's best Magic + DEFENCE_MARGIN, so the team's best attacker of each kind
# always gets through (the margin: sometimes a slightly tankier Lord). The team: Eshmel and the two open slots, always Hong Hua and
# Troy (classes.ROOM_MAPS), modelled the same way (level_stat; no difficulty offsets on the player's side): their vanilla class and
# class plan. Only the enemies' offsets go down; nothing is raised.
DEFENCE_MARGIN = 2
TEAM_RECORDS = {
    "PID_イシュマール": ("JID_ガーディアン", [(1, "JID_無職"), (5, "JID_兵士"), (20, "JID_重装歩兵"), (35, "JID_ガーディアン"),
                                         (45, "JID_ホーリーランサー"), (55, "JID_ザ・トライデント")]),
    "PID_コウカ": ("JID_ウァテス", [(1, "JID_無職"), (5, "JID_呪い師"), (20, "JID_シャーマン"), (35, "JID_ウァテス"), (45, "JID_ドルイド")]),
    "PID_トロイア": ("JID_バトルモンク", [(1, "JID_無職"), (5, "JID_呪い師"), (20, "JID_プリースト"), (35, "JID_ビショップ"),
                                       (45, "JID_バトルモンク")]),
}
F_LEVEL = "固定成長"
JOB_MOD_BLOCK = 4                         # Job.bin: the growth modifiers
MODES = ["off", "shuffle", "redistribute", "random", "class"]
OFF, SHUFFLE, REDISTRIBUTE, RANDOM, CLASS = range(5)


class Kind:
    """Bases or growths: the step a split moves by, a stat's least and most, the total's window, HP's vanilla range."""

    def __init__(self, key, step, floor, cap, window, hp_lo, hp_hi):
        self.key, self.step, self.floor, self.cap, self.window, self.hp_lo, self.hp_hi = key, step, floor, cap, window, hp_lo, hp_hi


# The ranges: vanilla's (104 pool characters' base records): bases HP 22-32, each other stat 1-15; growths HP 30-70, each other 1-70
BASES = Kind("bases", 1, 1, 15, 20, 22, 32)
GROWTHS = Kind("growths", 5, 5, 70, 40, 30, 70)
RANDOM_WEIGHT = 8                         # redistribute / random: each stat's weight 1 to this
W_FLOOR, NUDGE = 10, 10                   # class: a stat's least weight; what a boon adds (a bane takes)
# class: a magic line (Magic's weight above Strength's) adds this to Defence's weight (owner, 2026-12-04: mages "can't really survive
# ANY physical hits"; over 5 seeds their Def went from base 3.9 / growth 22% to 6.2 / 34%, vanilla's mages 6.0 / 30%; physical units
# keep theirs, their stronger attacks balance it)
MAGE_DEF_NUDGE = 15
CLASS_JITTER = 15                         # class: each weight gets 0 to this - 1 more, drawn per character and block
HP_MID, HP_SHIFT = 15, 5                  # class: HP moves one step (1 base HP, 5% growth) per HP_SHIFT of the line's HP above HP_MID
SWORD_PICK = (STR, DEX)
LINE_TYPES = 7                            # the weapon and magic types (classes.TYPES 0-6) a line's needs push
# The stats each boon or bane points to (classes.TYPES order); the sword's second is SWORD_PICK's draw (owner, 2026-12-01)
BOON_STATS = [[SPD, None], [STR, DEF], [STR, HP], [DEX, STR], [STR, SPD], [MAG, RES], [MAG, RES], [], [DEX, LCK], [STR, DEX],
              [DEF, HP], [SPD, RES], [CHA, LCK]]
STATS_SALT = 0x5354415453                 # "STATS"
F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS = "識別子", "性別", "アセットフラグ", "アセット流用", "兵種"
H = gamedata_bin.HEADER


def mode_of(name):
    """A mode's number from its name (off, shuffle, redistribute, random, class)."""
    return MODES.index(name or "off")


def rng_for(seed, key):
    return SplitMix64(seed ^ STATS_SALT ^ fnv1a64(key.encode()))


def stat_fields(t, block):
    """The data offsets in a record of the block's stats (STATS): the block-th s16 field of each name."""
    return [[f for f in t.fields if f.name == n and f.type == "s16"][block].off for n in STATS]


def read_stats(b, rec, offs):
    return [int.from_bytes(b.d[H + rec + o:H + rec + o + 2], "little", signed=True) for o in offs]


def job_mods(job_data):
    """{class key: [growth modifier per stat]} and {class key: tier} from Job.bin."""
    b = gamedata_bin.GameDataBin(bytes(job_data))
    t = b.table(rc.T_JOB)
    offs = stat_fields(t, JOB_MOD_BLOCK)
    tier = t.field("ランク").off
    return {b.key(r): read_stats(b, r, offs) for r in t.records()}, {b.key(r): b.d[H + r + tier] for r in t.records()}


def job_bonuses(job_data):
    """{class key: [flat bonus per stat]} from Job.bin."""
    b = gamedata_bin.GameDataBin(bytes(job_data))
    t = b.table(rc.T_JOB)
    offs = stat_fields(t, JOB_BONUS_BLOCK)
    return {b.key(r): read_stats(b, r, offs) for r in t.records()}


def level_stat(base, growth, plan, own, level, mods, bonus, s):
    """Stat s at `level`: the base, a level-up a level from 1 (growth + the modifier of the class `plan` gives then: the last entry at
    or below the level; none: `own`), rounded to the nearest, then the flat bonus of `own` (the record's class)."""
    tot = base[s] * 100
    for lv in range(1, level):
        cls = own
        for at, k in plan:
            if at <= lv:
                cls = k
        tot += growth[s] + mods.get(cls, [0] * len(STATS))[s]
    return (tot + 50) // 100 + bonus.get(own, [0] * len(STATS))[s]


class Profile:
    """A character's class-based weights: one per split stat (STR..CHA), and its HP lean."""

    def __init__(self, weights, hp):
        self.weights, self.hp = weights, hp


def line_types(line, jobs):
    """The weapon and magic types some class of the line needs (a least rank), and every type one of them needs or is strong in."""
    js = [jobs.by_key[k] for k in line if k in jobs.by_key]
    needed = [i for i in range(LINE_TYPES) if any(j.least[i] for j in js)]
    used = [i for i in rc.BOON_TYPES if any(j.least[i] or j.apt[i] > 0 for j in js)]
    return needed, used


def profile(line, mods, boons, banes, sword, needed=(), used=None):
    """The weights from the line's classes (keys, repeats count), the weapon and magic types it needs (each pushes its stats as a
    boon does), the boons in a type it uses (`used`; None: every boon) and every bane (classes.TYPES indices), and the sword's pick."""
    lm = [mods[k] for k in line if k in mods]
    cls = [sum(max(0, m[s]) for m in lm) // len(lm) if lm else 0 for s in range(len(STATS))]
    nudge = [0] * len(STATS)
    for types, sign in ((needed, 1), ([i for i in boons if used is None or i in used], 1), (banes, -1)):
        for i in types:
            for s in BOON_STATS[i]:
                nudge[sword if s is None else s] += sign * NUDGE
    weights = [max(1, W_FLOOR + cls[s] + nudge[s]) for s in range(STR, len(STATS))]
    if weights[MAG - STR] > weights[0]:
        weights[DEF - STR] += MAGE_DEF_NUDGE
    return Profile(weights, cls[HP] + nudge[HP])


def allocate(rng, units, weights, floor, cap, share=False):
    """`units` steps split among the stats: each gets `floor` first; with `share`, then each its share of the rest by weight (at most
    `cap`); then one step at a time to a stat under `cap`, drawn by weight."""
    vals = [floor] * len(weights)
    left = units - floor * len(weights)
    if share and left > 0:
        total = sum(weights)
        for i, w in enumerate(weights):
            add = min(cap - vals[i], left * w // total)
            vals[i] += add
        left -= sum(vals) - floor * len(weights)
    while left > 0:
        open_ = [i for i in range(len(weights)) if vals[i] < cap]
        if not open_:
            break
        r = rng.next() % sum(weights[i] for i in open_)
        for i in open_:
            if r < weights[i]:
                break
            r -= weights[i]
        vals[i] += 1
        left -= 1
    return vals


def shuffle_order(rng, n):
    """Shuffle's order: new stat i (of the n split stats) takes old stat order[i]."""
    order = list(range(n))
    for i in range(n - 1):
        j = i + rng.next() % (n - i)
        order[i], order[j] = order[j], order[i]
    return order


def draw_vector(mode, kind, vanilla, prof, rng):
    """The new stats (STATS order) for a character whose base record has `vanilla`."""
    if mode == SHUFFLE:
        order = shuffle_order(rng, len(STATS) - 1)
        return [vanilla[HP]] + [vanilla[1 + k] for k in order]
    hp = vanilla[HP]
    if mode in (RANDOM, CLASS):
        hp = kind.hp_lo + kind.step * (rng.next() % ((kind.hp_hi - kind.hp_lo) // kind.step + 1))
        if mode == CLASS:
            hp = min(kind.hp_hi, max(kind.hp_lo, hp + kind.step * ((prof.hp - HP_MID) // HP_SHIFT)))
    units = sum(vanilla[1:]) // kind.step
    if mode in (RANDOM, CLASS):
        w = kind.window // kind.step
        units += rng.next() % (2 * w + 1) - w
    if mode == CLASS:
        weights = [w + rng.next() % CLASS_JITTER for w in prof.weights]
    else:
        weights = [1 + rng.next() % RANDOM_WEIGHT for _ in range(len(STATS) - 1)]
    vals = allocate(rng, units, weights, kind.floor // kind.step, kind.cap // kind.step, mode == CLASS)
    return [hp] + [u * kind.step for u in vals]


def stats_line(ident, parts):
    """A character's log line: for bases and growths, its base record's stats before and after."""
    def show(v):
        return "%d | %s (%d)" % (v[HP], " ".join(str(x) for x in v[1:]), sum(v[1:]))
    return "randomizer: stats:   %s: %s" % (ident, "; ".join("%s %s -> %s" % (k, show(a), show(b)) for k, a, b in parts))


def primary(v):
    """A stat vector's attack stat: Strength or Magic, the higher (Strength on a tie)."""
    return STR if v[STR] >= v[MAG] else MAG


def move_offsets(o, growths, order, before, after):
    """A record's difficulty offsets (one block, STATS order) after the draw: with growths shuffled, in the growths' order; else
    Strength's and Magic's swapped when the attack stat (primary) changed."""
    if growths == SHUFFLE and order is not None:
        return [o[HP]] + [o[1 + k] for k in order]
    if primary(before) != primary(after):
        o = list(o)
        o[STR], o[MAG] = o[MAG], o[STR]
    return list(o)


def apply_person(data, seed, stats, growths, job_data, classes=False, kasumi=False):
    """Person.bin with each character's bases (mode `stats`) and growths (mode `growths`) drawn anew. job_data: vanilla Job.bin.
    Returns (bytes, log lines)."""
    b = gamedata_bin.GameDataBin(bytes(data))
    t = b.table(rc.T_PERSON)
    f = {n: t.field(n).off for n in (F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS)}
    apt_f = [rc.typed_field(t, n, "s8").off for n in rc.TYPES]
    blocks = [(BASES, stats, stat_fields(t, BASE_BLOCK)), (GROWTHS, growths, stat_fields(t, GROWTH_BLOCK))]
    offset_blocks = [stat_fields(t, k) for k in OFFSET_BLOCKS]
    mods, tiers = job_mods(job_data)
    jobs = rc.Jobs(job_data) if CLASS in (stats, growths) else None
    idents = rc.class_idents(kasumi) + (rc.BOSS_IDENTS if classes else [])
    recs, base = {}, {}
    for rec in t.records():
        ident = b.string(rec + f[F_IDENT])
        if ident not in idents:
            continue
        recs.setdefault(ident, []).append(rec)
        if ident not in base and b.ptr(rec + f[F_AID]) is not None and b.ptr(rec + f[F_REUSE]) is None:
            base[ident] = rec
    out = bytearray(data)
    lines, n_recs, drawn, moved = [], 0, 0, 0
    lines_of = {}
    for ident in idents:
        rs = recs.get(ident)
        if not rs:
            continue
        first = base.get(ident, rs[0])
        prof = None
        if CLASS in (stats, growths):
            sword = SWORD_PICK[rng_for(seed, "statline|" + ident).next() % len(SWORD_PICK)]
            if classes:
                d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
                line, boons, banes = [d.line[tier] for tier in range(1, rc.DIVINE + 1)], d.boons, d.banes
            else:
                line = []
                for rec in rs:
                    k = b.string(rec + f[F_CLASS])
                    if k in tiers and 1 <= tiers[k] <= rc.DIVINE and k not in line:
                        line.append(k)
                apt = [int.from_bytes(b.d[H + first + o:H + first + o + 1], "little", signed=True) for o in apt_f]
                boons = [i for i in rc.BOON_TYPES if apt[i] > 0]
                banes = [i for i in rc.BOON_TYPES if apt[i] < 0]
            prof = profile(line, mods, boons, banes, sword, *line_types(line, jobs))
        parts, touched = [], set()
        for kind, mode, offs in blocks:
            if mode == OFF:
                continue
            ref = read_stats(b, first, offs)
            if not any(ref):
                ref = next((v for v in (read_stats(b, r, offs) for r in rs) if any(v)), None)
            if ref is None:
                continue
            new = draw_vector(mode, kind, ref, prof, rng_for(seed, kind.key + "|" + ident))
            parts.append((kind.key, ref, new))
            for rec in rs:
                v = read_stats(b, rec, offs)
                if not any(v):
                    continue
                for s, o in enumerate(offs):
                    x = max(0, new[s] + v[s] - ref[s])
                    out[H + rec + o:H + rec + o + 2] = x.to_bytes(2, "little", signed=True)
                touched.add(rec)
        if parts:
            drawn += 1
            n_recs += len(touched)
            lines.append(stats_line(ident, parts))
            if classes and any(b.key(r) in CEILING_RECORDS or b.key(r) in TEAM_RECORDS for r in rs):
                if jobs is None:
                    jobs = rc.Jobs(job_data)
                d = rc.draw_character(seed, ident, jobs, b.d[H + first + f[F_GENDER]] == rc.FEMALE)
                lines_of[ident] = d.line
            # the difficulty offsets follow (owner, 2026-12-02: the Prologue Ch. 2 lords' nerf stayed on a Strength they no longer use)
            by = {k: (ref, new) for k, ref, new in parts}
            before, after = by.get(GROWTHS.key) or by[BASES.key]
            order = shuffle_order(rng_for(seed, GROWTHS.key + "|" + ident), len(STATS) - 1) \
                if growths == SHUFFLE and GROWTHS.key in by else None
            for rec in rs:
                changed = False
                for offs in offset_blocks:
                    o = read_stats(b, rec, offs)
                    if not any(o):
                        continue
                    n = move_offsets(o, growths, order, before, after)
                    if n != o:
                        for s, x in zip(offs, n):
                            out[H + rec + s:H + rec + s + 2] = x.to_bytes(2, "little", signed=True)
                        changed = True
                moved += changed
    capped, capped_recs, caps = 0, 0, None
    if drawn:
        capped, capped_recs, caps = apply_ceiling(b, t, f, out, mods, tiers, job_bonuses(job_data), lines_of)
    out = bytes(out)
    head = "randomizer: stats: seed %d: bases %s, growths %s: %d characters" % (seed, MODES[stats], MODES[growths], drawn)
    return out, [head] + lines + [
        "randomizer: Person.bin: Prologue Ch. 2 ceiling: %d stats capped on %d records%s" % (
            capped, capped_recs, " (Def <= %d, Res <= %d)" % caps if caps else ""),
        "randomizer: Person.bin: stats on %d records, difficulty offsets moved on %d (fnv1a64 %016x)" % (n_recs, moved, fnv1a64(out))]


def apply_ceiling(b, t, f, out, mods, tiers, bonus, lines_of):
    """CEILING_RECORDS' Strength and Magic offsets lowered where the drawn stats pass the attack ceiling, and their Defence and
    Resistance offsets where they pass the defence ceiling (TEAM_RECORDS) (`out`: Person.bin being edited; `b`: as it came in, vanilla
    stats). lines_of: {identifier: its drawn class line} with randomize_classes. Returns (stats capped, records, (Def cap, Res cap) or
    None when the team's records are missing)."""
    f_level = t.field(F_LEVEL).off
    base_f, growth_f = stat_fields(t, BASE_BLOCK), stat_fields(t, GROWTH_BLOCK)
    offset_f = [stat_fields(t, k) for k in OFFSET_BLOCKS]
    nb = gamedata_bin.GameDataBin(bytes(out))

    def plan_of(rec, plan):
        line = lines_of.get(b.string(rec + f[F_IDENT]))
        if line is None:
            return plan
        return [(at, k if tiers.get(k, 0) == 0 else line[max(tiers.get(k, 1), 1)]) for at, k in plan]

    def drawn_at_level(rec, own, plan, stats):
        level = b.d[H + rec + f_level]
        nbase, ngrowth = read_stats(nb, rec, base_f), read_stats(nb, rec, growth_f)
        return [level_stat(nbase, ngrowth, plan_of(rec, plan), b.string(rec + f[F_CLASS]) or own, level, mods, bonus, s) for s in stats]
    team = [drawn_at_level(rec, *TEAM_RECORDS[b.key(rec)], (STR, MAG)) for rec in t.records() if b.key(rec) in TEAM_RECORDS]
    caps = (max(x[0] for x in team) + DEFENCE_MARGIN, max(x[1] for x in team) + DEFENCE_MARGIN) if team else None
    capped = recs_n = 0
    for rec in t.records():
        pid = b.key(rec)
        if pid not in CEILING_RECORDS:
            continue
        own, plan = CEILING_RECORDS[pid]
        level = b.d[H + rec + f_level]
        vb, vg = read_stats(b, rec, base_f), read_stats(b, rec, growth_f)
        vanilla = [level_stat(vb, vg, plan, own, level, mods, bonus, s) for s in (STR, MAG)]
        drawn_ = drawn_at_level(rec, own, plan, (STR, MAG, DEF, RES))
        changed = False
        for offs in offset_f:
            vo, no = read_stats(b, rec, offs), read_stats(nb, rec, offs)
            cap = max(vanilla[0] + vo[STR], vanilla[1] + vo[MAG]) + CEILING
            limits = [(STR, cap), (MAG, cap)] + ([(DEF, caps[0]), (RES, caps[1])] if caps else [])
            for i, (s, limit) in enumerate(limits):
                over = drawn_[i] + no[s] - limit
                if over > 0:
                    x = no[s] - over
                    o = offs[s]
                    out[H + rec + o:H + rec + o + 2] = x.to_bytes(2, "little", signed=True)
                    capped += 1
                    changed = True
        recs_n += changed
    return capped, recs_n, caps
